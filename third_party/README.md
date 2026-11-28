# Third-party dependencies

The current source tree contains no Nextendo NEX or NNCS implementation and no Go dependencies. The Python runtime is pinned in `requirements.txt`. Installed dependencies are downloaded separately; their code and bundled certificates are not vendored here.

NEX codecs, PRUDP transport and generated protocol definitions come from [NintendoClients](https://github.com/kinnay/NintendoClients), under MIT. The WebSocket server uses [websockets](https://github.com/python-websockets/websockets), under BSD-3-Clause. The following notices were extracted from the exact installed runtime distributions; they include additional bundled notices where supplied. Consult the distributions for binary redistribution requirements.

| Distribution | Version | Declared license | Notices |
| --- | --- | --- | --- |
| anyio | 4.16.0 | MIT | [Notices](licenses/anyio.txt) |
| anynet | 1.2.2 | MIT | [Notices](licenses/anynet.txt) |
| cffi | 2.1.1 | MIT-0 | [Notices](licenses/cffi.txt) |
| cryptography | 50.0.2 | Apache-2.0 OR BSD-3-Clause | [Notices](licenses/cryptography.txt) |
| idna | 3.20 | BSD-3-Clause | [Notices](licenses/idna.txt) |
| multidict | 7.2.1 | Apache-2.0 | [Notices](licenses/multidict.txt) |
| netifaces | 0.11.0 | MIT License | [Notices](licenses/netifaces.txt) |
| nintendoclients | 5.2.0 | MIT | [Notices](licenses/nintendoclients.txt) |
| pycparser | 3.12 | BSD-3-Clause | [Notices](licenses/pycparser.txt) |
| pycryptodome | 4.6.0 | BSD-2-Clause AND Unlicense AND MIT | [Notices](licenses/pycryptodome.txt) |
| pyOpenSSL | 26.4.0 | Apache License, Version 2.0 | [Notices](licenses/pyopenssl.txt) |
| typing_extensions | 4.16.0 | PSF-2.0 | [Notices](licenses/typing_extensions.txt) |
| websockets | 17.4 | BSD-3-Clause | [Notices](licenses/websockets.txt) |

The client patch retains the separate upstream notice in `client/NX-PORT-STUDIO-LICENSE`. It still requires provenance review. See `docs/LICENSING_AND_PROVENANCE.md` and `docs/DEPENDENCY_MIGRATION.md`. The old private repository was deleted and recreated from the verified Nextendo-free snapshot, then made public on November 28, 2026. Old commits are unavailable through the checked authenticated GitHub APIs and direct Git fetches. See `docs/PUBLIC_RELEASE_REVIEW.md`.
