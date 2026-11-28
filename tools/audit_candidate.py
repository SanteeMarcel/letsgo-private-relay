#!/usr/bin/env python3
"""Basic publication preflight; cannot establish rights or guarantee secret detection."""
import re
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
blocked = {'.pem','.key','.der','.p12','.pfx','.nsp','.xci','.nca','.nro','.nso','.romfs','.save','.log','.png'}
patterns = [
    re.compile(rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE '+b'KEY-----'),
    re.compile(rb'gh[pousr]_[A-Za-z0-9]{30,}'),
    re.compile(rb'AKIA[0-9A-Z]{16}'),
    re.compile(rb'/Users/'+b'[A-Za-z0-9._-]+/'),
]
issues=[]
for path in root.rglob('*'):
    if path.is_symlink():
        issues.append((path, 'symlink requires manual review'))
        continue
    if not path.is_file(): continue
    if '.git' in path.relative_to(root).parts:
        issues.append((path,'Git history must be reviewed separately'))
        continue
    if path.suffix.lower() in blocked:
        issues.append((path,'sensitive or generated file extension'))
    if path == Path(__file__).resolve(): continue
    if any(p.search(path.read_bytes()) for p in patterns):
        issues.append((path,'possible secret or personal path'))
for path, reason in issues:
    print(f'{path.relative_to(root)}: {reason}')
print(f'Preflight findings: {len(issues)}. This scan is incomplete; manual provenance, license and history review is still required.')
sys.exit(1 if issues else 0)
