import hashlib
import json
import stat
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class ProvisionTest(unittest.TestCase):
    def test_distinct_identities_certificates_and_no_host_key_in_tester_bundle(self):
        with tempfile.TemporaryDirectory() as temp:
            state = Path(temp)/'state'
            subprocess.run(['python3', str(ROOT/'tools/provision.py'), str(state)], check=True, stdout=subprocess.DEVNULL)
            h, a, b = state/'host', state/'player-1001', state/'player-1002'
            self.assertEqual(stat.S_IMODE(state.stat().st_mode), 0o700)
            for item in (h/'server.key', a/'server.key', b/'server.key', a/'transport-token', b/'transport-token', a/'account.json', b/'account.json'):
                self.assertEqual(stat.S_IMODE(item.stat().st_mode), 0o600)
            self.assertEqual(len({(d/'server.key').read_bytes() for d in (h,a,b)}), 3)
            self.assertEqual((b/'backend-ca.pem').read_bytes(), (h/'server.pem').read_bytes())
            self.assertNotIn((h/'server.key').read_bytes(), b''.join(p.read_bytes() for p in b.iterdir() if p.is_file()))
            self.assertNotEqual((a/'transport-token').read_bytes(), (b/'transport-token').read_bytes())
            self.assertEqual(json.loads((b/'account.json').read_text())['identity']['pid'], 1002)
            self.assertGreater(json.loads((b/'account.json').read_text())['expires_at'], time.time())
            for player in (a,b):
                self.assertIn(hashlib.sha256((player/'server.der').read_bytes()).hexdigest(), (player/'routes.tsv').read_text())
            second = subprocess.run(['python3', str(ROOT/'tools/provision.py'), str(state)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            self.assertNotEqual(second.returncode, 0)

if __name__ == '__main__': unittest.main()
