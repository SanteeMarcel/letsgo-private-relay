#!/usr/bin/env python3
"""Create fresh private two-player credentials outside the source tree."""
import argparse
import base64
import hashlib
import json
import os
import secrets
import subprocess
import time
from pathlib import Path

PEER = 'g250f8f00-lp1.s.n.srv.nintendo.net'

def write(path, data):
    path.write_bytes(data if isinstance(data, bytes) else data.encode())
    path.chmod(0o600)

def cert(directory):
    conf = directory / 'openssl.cnf'
    write(conf, '[req]\ndistinguished_name=dn\n[v3]\nsubjectAltName=DNS:' + PEER + '\n[dn]\n')
    subprocess.run(['openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-sha256', '-keyout', str(directory/'server.key'), '-out', str(directory/'server.pem'), '-days', '30', '-subj', '/CN='+PEER, '-config', str(conf), '-extensions', 'v3'], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    (directory/'server.key').chmod(0o600)
    (directory/'server.pem').chmod(0o600)
    der = subprocess.check_output(['openssl', 'x509', '-in', str(directory/'server.pem'), '-outform', 'DER'])
    write(directory/'server.der', der)
    conf.unlink()
    return hashlib.sha256(der).hexdigest()

def main():
    p = argparse.ArgumentParser()
    p.add_argument('destination', type=Path, help='new private directory outside the repository')
    args = p.parse_args()
    root = args.destination.expanduser().resolve()
    repo = Path(__file__).resolve().parents[1]
    if root == repo or repo in root.parents:
        p.error('credentials must be created outside the repository')
    os.umask(0o077)
    root.mkdir(mode=0o700, parents=False, exist_ok=False)
    host = root/'host'
    host.mkdir(mode=0o700)
    cert(host)
    now = int(time.time())
    for pid in (1001, 1002):
        player = root/f'player-{pid}'
        player.mkdir(mode=0o700)
        digest = cert(player)
        token = 'nx2.' + base64.urlsafe_b64encode(f'{pid}.local-test.{now+7*86400}'.encode()).rstrip(b'=').decode() + '.' + secrets.token_urlsafe(32)
        account = {'schema_version': 1, 'token_kind': 'nex', 'token': token, 'identity': {'pid': pid, 'username': 'local-test'}, 'created_at': now-1, 'expires_at': now+7*86400, 'scopes': []}
        write(player/'account.json', json.dumps(account))
        write(player/'transport-token', secrets.token_urlsafe(32))
        write(player/'backend-ca.pem', (host/'server.pem').read_bytes())
        write(player/'routes.tsv', '\n'.join(['NXNEXTENDO_ROUTES_2', f'pinned-exact\t{PEER}\t127.0.0.1\t{PEER}\tserver.der\t{digest}', f'pinned-address\t127.0.0.1\t127.0.0.1\t{PEER}\tserver.der\t{digest}', 'exact\tnncs1-lp1.n.n.srv.nintendo.net\t127.0.0.1\t-\t-\t-', 'exact\tnncs2-lp1.n.n.srv.nintendo.net\t127.0.0.2\t-\t-\t-'])+'\n')
    print(f'Created private credentials in {root}')
    print('Transfer only player-1002 securely to the invited tester. Never transfer host/server.key or player-1001.')
    print('Account proofs expire in 7 days; certificates expire in 30 days.')

if __name__ == '__main__':
    main()
