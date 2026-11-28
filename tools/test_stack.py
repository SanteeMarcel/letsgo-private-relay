"""Local test of freshly provisioned player certificates and backend proxies."""
import base64
import os
import socket
import ssl
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PEER = 'g250f8f00-lp1.s.n.srv.nintendo.net'

class StackTest(unittest.TestCase):
    def test_each_player_can_reach_backend_with_separate_local_cert(self):
        with tempfile.TemporaryDirectory() as temp:
            state = Path(temp)/'state'
            subprocess.run([sys.executable, str(ROOT/'tools/provision.py'), str(state)], check=True, stdout=subprocess.DEVNULL)
            env = os.environ.copy()
            env['LETSGO_NEX_ACCESS_KEY'] = 'synthetic-access-key-for-test'
            cmds = [[sys.executable,str(ROOT/'tools/host.py'),'--state',str(state),'--first-ip','192.0.2.10','--second-ip','198.51.100.20']]
            for pid, ap, gp in ((1001,18443,18080),(1002,18444,18081)):
                c = state/f'player-{pid}'
                cmds.append([sys.executable,str(ROOT/'backend/local_proxy.py'),'--cert',str(c/'server.pem'),'--key',str(c/'server.key'),'--ca',str(c/'backend-ca.pem'),'--peer',PEER,'--credential',str(c/'transport-token'),'--auth-port',str(ap),'--game-port',str(gp)])
            processes=[]
            try:
                for cmd in cmds:
                    processes.append(subprocess.Popen(cmd,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL))
                deadline=time.monotonic()+8
                while True:
                    try:
                        with socket.create_connection(('127.0.0.1',28443),timeout=.2): break
                    except OSError:
                        if time.monotonic()>deadline: self.fail('host failed to start')
                        time.sleep(.1)
                for pid,port in ((1001,18443),(1002,18444)):
                    c=state/f'player-{pid}'
                    ctx=ssl.create_default_context(cafile=str(c/'server.pem'))
                    deadline=time.monotonic()+5
                    while True:
                        try: raw=socket.create_connection(('127.0.0.1',port), timeout=1); break
                        except OSError:
                            if time.monotonic()>deadline: raise
                            time.sleep(.1)
                    with raw, ctx.wrap_socket(raw,server_hostname=PEER) as conn:
                        nonce=base64.b64encode(os.urandom(16)).decode()
                        conn.sendall(('GET / HTTP/1.1\r\nHost: '+PEER+'\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Version: 13\r\nSec-WebSocket-Key: '+nonce+'\r\n\r\n').encode())
                        response=conn.recv(1024)
                        self.assertTrue(response.startswith(b'HTTP/1.1 101'),response[:100])
                self.assertTrue(all(p.poll() is None for p in processes))
            finally:
                for p in processes: p.terminate()
                for p in processes:
                    try: p.wait(timeout=5)
                    except subprocess.TimeoutExpired: p.kill(); p.wait()

if __name__ == '__main__': unittest.main()
