#!/usr/bin/env python3
"""Show the command for the second Mac from the local ngrok agent API."""
import json
import urllib.request
from urllib.parse import urlparse

opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
with opener.open('http://127.0.0.1:4040/api/tunnels', timeout=3) as response:
    tunnels = json.load(response)['tunnels']
by_name = {t['name']: t['public_url'] for t in tunnels}
values = []
for name in ('letsgo-auth', 'letsgo-game', 'letsgo-relay'):
    try:
        url = urlparse(by_name[name])
        if url.scheme != 'tcp' or not url.hostname or not url.port:
            raise ValueError('not a TCP endpoint')
    except (KeyError, ValueError) as exc:
        raise SystemExit(f'{name} is not ready: {exc}')
    values.extend((url.hostname, str(url.port)))
print('Give these endpoint arguments to the invited client (they change when ngrok restarts):')
print(' '.join('--%s %s --%s-port %s' % (name+'-host', host, name, port)
               for name, (host, port) in zip(('auth','game','relay'), zip(values[::2], values[1::2]))))
