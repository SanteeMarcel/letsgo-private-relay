#!/usr/bin/env python3
"""Loopback-only NAT-check responder using the public 16-byte NCS format.

Reference: NintendoClients nintendo/nex/natcheck.py (MIT).
No Nextendo source, observation database, or NAT classification is used.
"""
import selectors
import socket
import struct


def probe_response(data, source, server_ip):
    if len(data) != 16:
        return None
    kind, _, _, _ = struct.unpack('!IIII', data)
    address, port = source
    packed_ip = int.from_bytes(socket.inet_aton(address), 'big')
    packed_server = int.from_bytes(socket.inet_aton(server_ip), 'big')
    return struct.pack('!IIII', kind, port, packed_ip, packed_server)


def main():
    with selectors.DefaultSelector() as selector:
        sockets = []
        try:
            for port, address in ((10025, '127.0.0.1'), (10125, '127.0.0.1'),
                                  (11025, '127.0.0.2'), (11125, '127.0.0.2'),
                                  (33334, None), (33335, None)):
                sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                sockets.append(sock)
                sock.bind(('127.0.0.1', port))
                selector.register(sock, selectors.EVENT_READ, address)
            while True:
                for key, _ in selector.select():
                    data, source = key.fileobj.recvfrom(129)
                    if key.data is not None:
                        reply = probe_response(data, source, key.data)
                        if reply is not None:
                            key.fileobj.sendto(reply, source)
        finally:
            for sock in sockets:
                sock.close()


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        pass
