# Let's Go private relay — migration candidate

An experimental two-player, self-hosted matchmaking backend and UDP-over-TLS relay for Pokémon: Let's Go, Eevee! 1.0.2 on Apple Silicon Macs using an appropriately modified NX-Port-Studio host. The backend now uses MIT-licensed NintendoClients instead of Nextendo. Independent fan research; not affiliated with Nintendo, GAME FREAK, The Pokémon Company, Nextendo, NintendoClients, or NX-Port-Studio.

**Status: private migration candidate; real game trade not yet retested.** A two-Mac trade through ngrok succeeded with the prior Nextendo-based revision. That result does not validate this replacement backend. Synthetic TLS, PRUDP-Lite, authentication, matchmaking and relay tests cover the new implementation; see [validation](docs/VALIDATION.md) and [migration scope](docs/DEPENDENCY_MIGRATION.md). Exactly two synthetic accounts are supported. No retail Switch, other game versions, independent tester, remote battle, multi-room, account registration service, or production hosting has been validated.

No game files, game keys, SDK, nonpublic game source files, save files, certificates, or test credentials were intentionally included. See the licensing and provenance review before sharing; automated scans cannot establish that every code expression is independently distributable. The operator must supply the game's NEX access key privately and players need their own authorized game materials and independently prepared client builds. Do not use Nintendo or Nextendo account credentials. Do not publish generated client binaries containing game code or assets.

## Important release review

This is a prepared candidate, not a legal clearance or permission to publish: review provenance of the patch and all project code, especially work informed by nonpublic game source. At the owner's request, this private repository was deleted and recreated from the verified Nextendo-free snapshot. The old commit hashes are no longer retrievable from this repository through authenticated GitHub APIs or direct Git fetches; see [the publication review](docs/PUBLIC_RELEASE_REVIEW.md). `client/NX-PORT-STUDIO-LICENSE` preserves the MIT notice for the client patch. The owner has selected MIT as the proposed license for original contributions, subject to rights and provenance review; see `LICENSE-ORIGINAL` and `docs/LICENSING_AND_PROVENANCE.md` for its limited scope. Removing a dependency does not establish independent provenance.

The server, relay, and launcher are research code. Invite only one trusted tester, on trusted networks, using copied saves. TLS and per-player secrets protect the backend connection, but the local UDP adapter's source-address check is not authentication. There is no abuse prevention suitable for an open public service, no general-purpose account enrollment or revocation, and no assurance against save corruption. Stop tunnels after the test and rotate credentials between testers. See [security and operational limits](docs/SECURITY.md), and the [licensing and provenance review](docs/LICENSING_AND_PROVENANCE.md).

## Build

Requirements: Apple Silicon Mac, Python 3.12 or later, OpenSSL, and a prepared compatible macOS client as described in [client preparation](docs/CLIENT.md). Go is no longer needed. The original experiment required macOS 26.6 or later for its client build. The tester also needs a compatible build and independent game materials. Host-only ngrok setup requires an account with TCP endpoints enabled. Read [ngrok's current pricing and limits](https://ngrok.com/docs/pricing-limits).

From the repository root, on **both Macs**:

```sh
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
(cd backend && python3 -m unittest test_server.py test_local_proxy.py test_private_relay.py)
python3 -m unittest tools/test_provision.py tools/test_stack.py
```

The stack test binds fixed loopback ports; stop other instances first. Nothing requires access to a real game for these tests.

## Private two-player test

Follow [the first-tester checklist](docs/FIRST_TESTER.md) and [the detailed host and tester instructions](docs/TESTING.md). They cover generating fresh credentials outside the checkout, transferring only the tester's credentials securely, setting up ngrok, and starting each client's local adapters and game. The host must privately provide the game's NEX access key through `LETSGO_NEX_ACCESS_KEY`; this repository does not provide or extract it. Endpoint addresses and player local IPv4 addresses change, so the operator must confirm them for each test.

Do not commit generated files: `.gitignore` is only a safeguard, not a security audit. Before any publication, review the complete contents, dependencies, patches, and Git history for private material and the rights to distribute them. See [GitHub preparation](docs/GITHUB_SETUP.md).
