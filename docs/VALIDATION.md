# Validation and remaining work

## Public experimental status

The repository became public on November 28, 2026. Publication changed source visibility; it did not add game-client validation or a hosted public service.

## November 28 Nextendo-free migration

The current tree replaces the Go/Nextendo backend with NintendoClients 5.2.0 and a Python NAT-check responder. It has not been validated with actual game clients. The successful historical trade below used the removed implementation and does not establish compatibility of this migration.

Checks passed on macOS arm64 with Python 3.14 in an isolated environment:

- 8 new backend tests: bearer ambiguity/rejection, account-proof envelopes, cross-account ticket rejection, custom-data and parameter-based authentication over TLS/PRUDP-Lite, two-player matching and notifications, authorization, relay station routing and link-code changes.
- 4 existing local-proxy and authenticated UDP-over-TLS relay tests.
- 2 existing provisioning and two-player TLS/WebSocket stack tests, updated to use the active Python interpreter and replacement backend.
- `pip check` and `pip-audit` for all 13 exact runtime distributions: no broken requirements or known vulnerabilities reported.
- Gitleaks directory scan: no secrets found in the migration tree. The original single-commit history was separately scanned with no findings. A source-only archive preflight found zero findings, and the final pre-rewrite history scan found no secrets. After the authorized rewrite and subsequent private repository recreation, fresh mirrors contained no old commits or Nextendo backend paths. All three old hashes were unavailable through authenticated commit APIs, Git-object APIs and direct Git fetch.

The pinned PRUDP client may log harmless duplicate-disconnect packets after a test client unbinds its port. Tests still verify the required responses and fail on timeouts. No game files, access key or private source were used for these checks. Python 3.12, other operating systems and a full patched client build were not tested.

Before claiming working game compatibility, repeat a two-Mac game trade with fresh identities and disposable saves. The now-public source still has unresolved original-source/client-patch provenance questions. The orphaned-commit exposure was resolved for the checked repository interfaces by deleting and recreating the private repository from the clean snapshot. Public access was verified without authentication after the visibility change, and all three old hashes remained unavailable through the unauthenticated commit API. Advanced search and various NEX methods remain unsupported; remote battle, physical Switch and unattended hosting remain unvalidated; see `DEPENDENCY_MIGRATION.md`.

## Historical November 22 trade (old backend)

On 22 November 2026, two actual Let’s Go, Eevee! 1.0.2 clients on two Apple Silicon Macs authenticated with freshly generated, distinct test identities and separate local TLS keys. The first Mac was on Wi-Fi; the second used a phone hotspot. The release-candidate launchers connected the second client via three temporary ngrok TCP endpoints to the backend and UDP-over-TLS relay. Both reached the trade interface, exchanged Weedle and Kakuna, and returned to their Pokémon lists showing the exchange. Tailscale was used only for remote management of the second Mac during this test; backend and game traffic used the specified ngrok endpoints. We did not verify whether the hotspot had an independent upstream internet connection.

The test used two game builds and isolated save copies prepared by the same operator, not an independently built client or an outside tester. The client patch was checked against a clean copy of the pinned upstream revision but its full build-from-scratch flow was not reproduced as part of this release-candidate test. Earlier versions completed a local single battle; a battle through this release-candidate relay was not tested. A physical Nintendo Switch and other game versions were not tested.

The historical tests covered the backend and NEX Go modules, authenticated relay forwarding and retry behavior, distinct credential generation and file permissions, and TLS/WebSocket access through each local proxy. They do not replace a security audit, verify legal provenance, or establish suitability for unattended internet service. A first outside tester still needs to independently build the compatible client, supply their own game, prepare a disposable save, privately receive their credentials and verify the backend certificate.
