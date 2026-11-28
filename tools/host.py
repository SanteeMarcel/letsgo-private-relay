#!/usr/bin/env python3
"""Start the two-account loopback backend and authenticated relay broker."""
import argparse
import ipaddress
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

root = Path(__file__).resolve().parents[1]
p = argparse.ArgumentParser()
p.add_argument('--state', required=True, type=Path)
p.add_argument('--first-ip', required=True)
p.add_argument('--second-ip', required=True)
a = p.parse_args()
for value in (a.first_ip, a.second_ip):
    ip = ipaddress.IPv4Address(value)
    if ip.is_unspecified or ip.is_loopback or ip.is_multicast:
        p.error('provide each client local unicast IPv4 address')
key = os.environ.get('LETSGO_NEX_ACCESS_KEY', '')
if not key:
    sys.exit('Set LETSGO_NEX_ACCESS_KEY privately before starting; never commit or post it.')
state = a.state.expanduser().resolve()
env = os.environ.copy()
for pid, suffix in ((1001,''),(1002,'_2')):
    player = state/f'player-{pid}'
    env['LETSGO_TEST_PROOF'+suffix] = json.loads((player/'account.json').read_text())['token']
    env['LETSGO_TRANSPORT_PROOF'+suffix] = (player/'transport-token').read_text().strip()
host = state/'host'
commands = [
    [sys.executable,str(root/'backend/server.py'),'--port','28080','--auth-port','28443','--first-ip',a.first_ip,'--second-ip',a.second_ip,'--tls-cert',str(host/'server.pem'),'--tls-key',str(host/'server.key')],
    [sys.executable,str(root/'backend/private_relay.py'),'broker','--cert',str(host/'server.pem'),'--key',str(host/'server.key'),'--credential1',str(state/'player-1001/transport-token'),'--credential2',str(state/'player-1002/transport-token')],
]
children = []
def stop(_signum, _frame):
    raise KeyboardInterrupt
signal.signal(signal.SIGTERM, stop)
try:
    for cmd in commands:
        children.append(subprocess.Popen(cmd, env=env))
    print('Backend and relay started. Ctrl-C stops them.', flush=True)
    while True:
        for child in children:
            if child.poll() is not None:
                raise SystemExit(f'Service exited with status {child.returncode}')
        time.sleep(1)
except KeyboardInterrupt:
    pass
finally:
    for child in children:
        if child.poll() is None: child.terminate()
    for child in children:
        child.wait(timeout=5)
