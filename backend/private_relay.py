#!/usr/bin/env python3
"""Opt-in two-player UDP bridge over an authenticated TLS stream.

For a private test only. The broker listens on loopback; a remote adapter may
reach it through a TCP tunnel. Adapters bind a specified local IPv4 address,
and accept datagrams whose source address matches it. That source-address
check does not authenticate local UDP traffic. Game datagrams are opaque.
"""
import argparse
import hmac
import logging
import os
import select
import socket
import ssl
import struct
import threading
import time

from local_proxy import credential

MAX_DATAGRAM = 65507
MAX_CONNECTIONS = 16


def read_exact(sock, count):
    buf = bytearray()
    while len(buf) < count:
        chunk = sock.recv(count - len(buf))
        if not chunk:
            raise EOFError
        buf.extend(chunk)
    return bytes(buf)


def send_frame(sock, data):
    if len(data) > MAX_DATAGRAM:
        raise ValueError('oversized datagram')
    sock.sendall(struct.pack('!H', len(data)) + data)


class Broker:
    def __init__(self, proofs):
        self.proofs = proofs
        self.lock = threading.Lock()
        self.peers = {}

    def client(self, raw, context):
        peer_id = None
        conn = None
        try:
            raw.settimeout(10)
            conn = context.wrap_socket(raw, server_side=True)
            size = struct.unpack('!H', read_exact(conn, 2))[0]
            if not 1 <= size <= 520:
                return
            hello = read_exact(conn, size).decode('ascii').split(' ', 1)
            if len(hello) != 2 or hello[0] not in self.proofs or not hmac.compare_digest(hello[1], self.proofs[hello[0]]):
                return
            peer_id = hello[0]
            conn.settimeout(None)
            holder = (conn, threading.Lock())
            # Publish the peer while holding its write lock so no relayed frame
            # can overtake the authentication acknowledgement.
            with holder[1]:
                with self.lock:
                    if peer_id in self.peers:
                        return
                    self.peers[peer_id] = holder
                send_frame(conn, b'OK')
            logging.info('participant %s connected', peer_id)
            other = '1002' if peer_id == '1001' else '1001'
            forwarded = 0
            while True:
                size = struct.unpack('!H', read_exact(conn, 2))[0]
                if size > MAX_DATAGRAM:
                    raise ValueError('oversized datagram')
                data = read_exact(conn, size)
                with self.lock:
                    dest = self.peers.get(other)
                if dest:
                    try:
                        with dest[1]:
                            send_frame(dest[0], data)
                        forwarded += 1
                        if forwarded == 1 or forwarded % 100 == 0:
                            logging.info('participant %s forwarded %d datagrams', peer_id, forwarded)
                    except (OSError, ssl.SSLError):
                        pass
        except (EOFError, OSError, ValueError, UnicodeError, ssl.SSLError):
            pass
        finally:
            if peer_id and conn:
                with self.lock:
                    if self.peers.get(peer_id, (None,))[0] is conn:
                        del self.peers[peer_id]
                logging.info('participant %s disconnected', peer_id)
            try:
                (conn or raw).close()
            except OSError:
                pass


def broker(args):
    proofs = {'1001': credential(args.credential1), '1002': credential(args.credential2)}
    if hmac.compare_digest(proofs['1001'], proofs['1002']):
        raise ValueError('relay identities require distinct credentials')
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    ctx.load_cert_chain(args.cert, args.key)
    state = Broker(proofs)
    slots = threading.BoundedSemaphore(MAX_CONNECTIONS)

    def serve(raw):
        try:
            state.client(raw, ctx)
        finally:
            slots.release()

    with socket.socket() as listener:
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listener.bind(('127.0.0.1', args.port))
        listener.listen(8)
        logging.info('broker listening on loopback:%d', args.port)
        while True:
            raw, _ = listener.accept()
            if not slots.acquire(blocking=False):
                raw.close()
                continue
            threading.Thread(target=serve, args=(raw,), daemon=True).start()


def adapter(args):
    proof = credential(args.credential)
    ctx = ssl.create_default_context(cafile=args.ca)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp:
        udp.bind((args.udp_host, args.udp_port))
        logging.info('participant %s UDP adapter on %s:%d', args.pid, args.udp_host, args.udp_port)
        while True:
            try:
                with socket.create_connection((args.broker_host, args.broker_port), timeout=5) as raw:
                    with ctx.wrap_socket(raw, server_hostname=args.peer) as conn:
                        hello = (args.pid + ' ' + proof).encode('ascii')
                        conn.sendall(struct.pack('!H', len(hello)) + hello)
                        if read_exact(conn, 2) != b'\x00\x02' or read_exact(conn, 2) != b'OK':
                            raise ValueError('broker rejected identity')
                        conn.settimeout(None)
                        sender = None
                        pending = bytearray()
                        logging.info('participant %s relay connected', args.pid)
                        while True:
                            ready = [conn] if conn.pending() else []
                            # SSL may already hold decrypted records even when its
                            # underlying socket is no longer readable. Never wait
                            # for select when there is buffered plaintext.
                            selected, _, _ = select.select([udp, conn], [], [], 0 if ready else 1)
                            ready += selected
                            if udp in ready:
                                data, address = udp.recvfrom(MAX_DATAGRAM + 1)
                                if os.environ.get('LETSGO_RELAY_TRACE') == '1':
                                    logging.info('udp from %s length=%d sender=%s', address, len(data), sender)
                                if address[0] == args.udp_host and len(data) <= MAX_DATAGRAM:
                                    # Pia closes and reopens its socket on a retry.
                                    # The adapter is dedicated to one local game.
                                    sender = address
                                    send_frame(conn, data)
                            if conn in ready:
                                data = conn.recv(65536)
                                if not data:
                                    raise EOFError
                                pending.extend(data)
                                while len(pending) >= 2:
                                    length = struct.unpack('!H', pending[:2])[0]
                                    if length > MAX_DATAGRAM:
                                        raise ValueError('oversized datagram')
                                    if len(pending) < 2 + length:
                                        break
                                    packet = bytes(pending[2:2+length]); del pending[:2+length]
                                    if os.environ.get('LETSGO_RELAY_TRACE') == '1':
                                        logging.info('udp to %s length=%d', sender, len(packet))
                                    if sender:
                                        udp.sendto(packet, sender)
            except (EOFError, OSError, ValueError, ssl.SSLError) as exc:
                logging.info('relay connection lost (%s); retrying', type(exc).__name__)
                time.sleep(1)


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest='mode', required=True)
    b = sub.add_parser('broker')
    for name in ('cert', 'key', 'credential1', 'credential2'):
        b.add_argument('--' + name, required=True)
    b.add_argument('--port', type=int, default=29000)
    a = sub.add_parser('adapter')
    for name in ('credential', 'ca', 'peer'):
        a.add_argument('--' + name, required=True)
    a.add_argument('--pid', choices=('1001','1002'), required=True)
    a.add_argument('--udp-port', type=int, required=True)
    a.add_argument('--udp-host', default='127.0.0.1', help='local test interface; accepts packets only from this address')
    a.add_argument('--broker-port', type=int, default=29000)
    a.add_argument('--broker-host', default='127.0.0.1')
    args = p.parse_args()
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(message)s')
    (broker if args.mode == 'broker' else adapter)(args)


if __name__ == '__main__':
    main()
