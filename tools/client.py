#!/usr/bin/env python3
"""Run local adapters and a user-provided isolated game build."""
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
p.add_argument('--credentials', type=Path, required=True)
p.add_argument('--local-ip', required=True)
for name in ('auth-host','game-host','relay-host'):
    p.add_argument('--'+name, required=True)
for name in ('auth-port','game-port','relay-port'):
    p.add_argument('--'+name, type=int, required=True)
for name in ('dmhost','program','romfs','fonts','shader-cache','shader-map','run-root','save','temp'):
    p.add_argument('--'+name, type=Path, required=True)
a = p.parse_args()
ip = ipaddress.IPv4Address(a.local_ip)
if ip.is_unspecified or ip.is_loopback or ip.is_multicast:
    p.error('local-ip must be the IPv4 address of the active interface')
for port in (a.auth_port,a.game_port,a.relay_port):
    if not 1 <= port <= 65535: p.error('invalid port')
c = a.credentials.expanduser().resolve()
account = json.loads((c/'account.json').read_text())
pid = account['identity']['pid']
if pid not in (1001,1002) or account['expires_at'] <= time.time()+60:
    sys.exit('Invalid or expired test identity')
for path in (a.dmhost,a.program,a.romfs,a.fonts,a.shader_cache,a.shader_map,a.run_root,a.save,a.temp):
    if not path.expanduser().exists(): sys.exit(f'Missing required path: {path}')
auth_port, game_port, udp_port = (18443,18080,41001) if pid == 1001 else (18444,18081,41002)
peer = 'g250f8f00-lp1.s.n.srv.nintendo.net'
commands = [
    [sys.executable,str(root/'backend/natcheck.py')],
    [sys.executable,str(root/'backend/local_proxy.py'),'--cert',str(c/'server.pem'),'--key',str(c/'server.key'),'--ca',str(c/'backend-ca.pem'),'--peer',peer,'--credential',str(c/'transport-token'),'--auth-port',str(auth_port),'--game-port',str(game_port),'--backend-auth-host',a.auth_host,'--backend-auth-port',str(a.auth_port),'--backend-game-host',a.game_host,'--backend-game-port',str(a.game_port)],
    [sys.executable,str(root/'backend/private_relay.py'),'adapter','--pid',str(pid),'--udp-host',a.local_ip,'--udp-port',str(udp_port),'--credential',str(c/'transport-token'),'--ca',str(c/'backend-ca.pem'),'--peer',peer,'--broker-host',a.relay_host,'--broker-port',str(a.relay_port)],
]
env = os.environ.copy()
env.update({'DM_ROOT':str(a.run_root.expanduser().resolve()),'DM_SAVE':str(a.save.expanduser().resolve()),'DM_TEMP':str(a.temp.expanduser().resolve()),'DM_ROMFS':str(a.romfs.expanduser().resolve()),'DM_FONT_DIR':str(a.fonts.expanduser().resolve()),'DM_MSL_DIR':str(a.shader_cache.expanduser().resolve()),'DM_NVN_SHMAP':str(a.shader_map.expanduser().resolve()),'DM_NETWORK':'nextendo','DM_OPMODE':'0','DM_LOCAL_NNCS_ALIAS':'1','DM_NEXTENDO_ROUTES':str(c/'routes.tsv'),'DM_LOCAL_TEST_ACCOUNT_FILE':str(c/'account.json'),'DM_LOCAL_TEST_AUTH_PORT':str(auth_port)})
children=[]
def stop(_signum, _frame):
    raise KeyboardInterrupt
signal.signal(signal.SIGTERM, stop)
try:
    for cmd in commands: children.append(subprocess.Popen(cmd, env=env))
    time.sleep(2)
    if any(child.poll() is not None for child in children): sys.exit('A local adapter failed to start')
    game = subprocess.Popen([str(a.dmhost.expanduser().resolve()), str(a.program.expanduser().resolve())], env=env, cwd=a.run_root.expanduser().resolve())
    children.append(game)
    print('Game started; Ctrl-C stops the test.', flush=True)
    while game.poll() is None:
        if any(child.poll() is not None for child in children[:-1]): sys.exit('An adapter stopped unexpectedly')
        time.sleep(1)
    sys.exit(game.returncode)
except KeyboardInterrupt:
    pass
finally:
    for child in reversed(children):
        if child.poll() is None: child.terminate()
    for child in children:
        try: child.wait(timeout=5)
        except subprocess.TimeoutExpired: child.kill(); child.wait()
