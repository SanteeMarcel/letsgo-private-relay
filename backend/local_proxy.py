#!/usr/bin/env python3
"""Single-account loopback TLS adapter for the experimental NEX backend.

The game sends its ordinary WebSocket upgrade to this adapter. The adapter
adds a private per-account bearer credential over verified TLS to the backend.
It does not expose an Internet listener or modify later WebSocket frames.
"""
import argparse
import os
import select
import socket
import ssl
import stat
import threading

MAX_HEADER = 16384

def credential(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_uid != os.geteuid() or stat.S_IMODE(st.st_mode) != 0o600 or st.st_size > 512:
            raise ValueError("credential file must be owner-only and regular")
        value = os.read(fd, 513).decode("ascii").strip()
        if len(value) < 32 or len(value) > 512 or any(not (c.isalnum() or c in "-_" ) for c in value):
            raise ValueError("invalid transport credential")
        return value
    finally:
        os.close(fd)

def add_authorization(header, token):
    if not header.endswith(b"\r\n\r\n") or len(header) > MAX_HEADER:
        raise ValueError("invalid HTTP header")
    lines = header[:-4].split(b"\r\n")
    if not lines[0].startswith(b"GET ") or any(line.lower().startswith(b"authorization:") for line in lines[1:]):
        raise ValueError("unexpected or already authorized request")
    return b"\r\n".join(lines + [b"Authorization: Bearer " + token.encode("ascii"), b"", b""])

def relay(client, upstream, server_context, client_context, peer, token):
    try:
        with client, server_context.wrap_socket(client, server_side=True) as local:
            local.settimeout(10)
            buf = b""
            while b"\r\n\r\n" not in buf:
                part = local.recv(4096)
                if not part: return
                buf += part
                if len(buf) > MAX_HEADER: raise ValueError("request header too large")
            header, tail = buf.split(b"\r\n\r\n", 1)
            with socket.create_connection(upstream, timeout=10) as raw:
                with client_context.wrap_socket(raw, server_hostname=peer) as remote:
                    remote.sendall(add_authorization(header+b"\r\n\r\n", token)+tail)
                    local.settimeout(None); remote.settimeout(None)
                    while True:
                        ready = [s for s in (local, remote) if s.pending()]
                        if not ready:
                            ready, _, _ = select.select([local, remote], [], [], 60)
                        if not ready: continue
                        for src in ready:
                            data = src.recv(65536)
                            if not data: return
                            (remote if src is local else local).sendall(data)
    except (OSError, ValueError, ssl.SSLError):
        return

def main():
    p = argparse.ArgumentParser()
    for name in ("cert", "key", "ca", "peer", "credential"): p.add_argument("--"+name, required=True)
    p.add_argument("--auth-port", type=int, default=18443)
    p.add_argument("--game-port", type=int, default=18080)
    p.add_argument("--backend-host", default="127.0.0.1")
    p.add_argument("--backend-auth-host", help="override backend host for the authentication endpoint")
    p.add_argument("--backend-game-host", help="override backend host for the game endpoint")
    p.add_argument("--backend-auth-port", type=int, default=28443)
    p.add_argument("--backend-game-port", type=int, default=28080)
    a = p.parse_args()
    token = credential(a.credential)
    server = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); server.minimum_version=ssl.TLSVersion.TLSv1_2; server.load_cert_chain(a.cert, a.key)
    client = ssl.create_default_context(cafile=a.ca); client.minimum_version=ssl.TLSVersion.TLSv1_2
    listeners=[]
    try:
        for port, target in ((a.auth_port,(a.backend_auth_host or a.backend_host,a.backend_auth_port)),(a.game_port,(a.backend_game_host or a.backend_host,a.backend_game_port))):
            sock=socket.socket(); sock.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1); sock.bind(("127.0.0.1",port)); sock.listen(16); listeners.append((sock,target))
        while True:
            ready,_,_=select.select([s for s,_ in listeners],[],[])
            for sock in ready:
                connection,_=sock.accept(); target=next(port for candidate,port in listeners if candidate is sock)
                threading.Thread(target=relay,args=(connection,target,server,client,a.peer,token),daemon=True).start()
    finally:
        for sock,_ in listeners: sock.close()

if __name__ == "__main__": main()
