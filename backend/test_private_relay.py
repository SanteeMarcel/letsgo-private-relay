import os
import socket
import ssl
import struct
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def free_port(kind):
    with socket.socket(socket.AF_INET, kind) as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


class PrivateRelayIntegration(unittest.TestCase):
    def test_bidirectional_udp_through_authenticated_tls(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            cfg = root / 'openssl.cnf'
            cfg.write_text('[req]\ndistinguished_name=dn\n[v3]\nsubjectAltName=DNS:relay.test\n[dn]\n')
            cert, key = root/'cert.pem', root/'key.pem'
            subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-keyout',str(key),'-out',str(cert),'-days','1','-subj','/CN=relay.test','-config',str(cfg),'-extensions','v3'], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            files = [root/'one',root/'two']
            for i, f in enumerate(files):
                f.write_text(('a' if i == 0 else 'b') * 48)
                os.chmod(f, 0o600)
            tcp, udp1, udp2 = free_port(socket.SOCK_STREAM), free_port(socket.SOCK_DGRAM), free_port(socket.SOCK_DGRAM)
            procs = []
            def start(*args):
                procs.append(subprocess.Popen(['python3',str(ROOT/'private_relay.py'),*map(str,args)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL))
            try:
                start('broker','--port',tcp,'--cert',cert,'--key',key,'--credential1',files[0],'--credential2',files[1])
                time.sleep(.4)
                ctx = ssl.create_default_context(cafile=str(cert))
                with socket.create_connection(('127.0.0.1', tcp), timeout=3) as raw:
                    with ctx.wrap_socket(raw, server_hostname='relay.test') as rejected:
                        wrong = ('1001 ' + 'b' * 48).encode()
                        rejected.sendall(struct.pack('!H', len(wrong)) + wrong)
                        self.assertEqual(rejected.recv(2), b'', 'a different participant proof must be rejected')
                for pid, port, proof in [('1001',udp1,files[0]),('1002',udp2,files[1])]:
                    start('adapter','--pid',pid,'--udp-port',port,'--broker-port',tcp,'--credential',proof,'--ca',cert,'--peer','relay.test')
                a = socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
                b = socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
                self.addCleanup(a.close); self.addCleanup(b.close)
                a.bind(('127.0.0.1',0)); b.bind(('127.0.0.1',0))
                a.settimeout(.25); b.settimeout(.25)
                received_a = received_b = False
                deadline = time.monotonic() + 8
                while time.monotonic() < deadline and not (received_a and received_b):
                    a.sendto(b'from-first',('127.0.0.1',udp1))
                    b.sendto(b'from-second',('127.0.0.1',udp2))
                    for sock, expected, flag in ((a,b'from-second','a'),(b,b'from-first','b')):
                        try:
                            data, addr = sock.recvfrom(128)
                            if data == expected:
                                if flag == 'a': received_a = True
                                else: received_b = True
                                self.assertEqual(addr[0], '127.0.0.1')
                        except socket.timeout:
                            pass
                self.assertTrue(received_a and received_b, 'both adapters must receive their peer datagrams')
                # A failed Pia probe may reopen its UDP socket on a new port.
                # The same adapter must deliver the next peer packet there.
                replacement = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                self.addCleanup(replacement.close)
                replacement.bind(('127.0.0.1', 0))
                replacement.settimeout(.5)
                deadline = time.monotonic() + 5
                rebound = False
                while time.monotonic() < deadline and not rebound:
                    replacement.sendto(b'rebind', ('127.0.0.1', udp1))
                    time.sleep(.05)
                    b.sendto(b'after-rebind', ('127.0.0.1', udp2))
                    try:
                        rebound = replacement.recvfrom(128)[0] == b'after-rebind'
                    except socket.timeout:
                        pass
                self.assertTrue(rebound, 'relay must follow the replacement game socket')
                self.assertTrue(all(p.poll() is None for p in procs), 'relay processes remained alive')
            finally:
                for p in procs: p.terminate()
                for p in procs: p.wait(timeout=3)

if __name__ == '__main__': unittest.main()
