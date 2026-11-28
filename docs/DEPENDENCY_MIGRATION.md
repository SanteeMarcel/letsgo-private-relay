# Removing the Nextendo dependency

The migration replaces the Nextendo-based Go backend with `backend/server.py`, using MIT-licensed [NintendoClients 5.2.0](https://pypi.org/project/nintendoclients/5.2.0/) for NEX codecs, PRUDP-Lite, Kerberos ticket formats and generated service schemas. `backend/natcheck.py` implements the public 16-byte NAT-check exchange. The Nextendo NEX and NNCS source directories, their Go harness and tests, all Go module files and old Go dependency notices are removed from the current tree. The Python relay and local TLS proxy remain.

The replacement coordinator implements a small two-account subset: authenticated WebSockets, custom-data and parameter-based login, secure registration and station updates, basic two-player matching, participation notifications, participant queries and per-player relay station addresses. It uses exact link-code, attribute and password matching. Advanced search criteria and unsupported service calls return an explicit error. This is not a feature-complete replacement for Nextendo.

The entry points use the active Python virtual environment; no compiled backend or NNCS binary is required. `DM_NETWORK=nextendo`, `DM_NEXTENDO_ROUTES`, and `NXNEXTENDO_ROUTES_2` remain client configuration identifiers required by NX-Port-Studio. Their spelling does not fetch, import, or execute a Nextendo backend dependency.

## References and limits

The replacement uses the public NintendoClients package, its MIT server example, and its public [NEX protocol documentation](https://github.com/kinnay/NintendoClients/wiki/NEX-Protocols), including [notifications](https://github.com/kinnay/NintendoClients/wiki/Notification-Protocol). The pinned PRUDP library has no public hook for binding connection identity to an authenticated WebSocket. The `BoundStream`/`WebSocketTransport` adapter isolates the necessary subclass and private stream API integration. Review and retest it before changing the pinned version. A queue cleanup workaround closes the pinned library's receive streams after a connection exits.

No new nonpublic game source was consulted for this migration. However, the implementer inspected the previous Nextendo-based code and tests to understand the integration. This is not a clean-room rewrite or certification of legal independence. The historical client patch and other original contributions retain their existing provenance questions. Runtime distribution notices are recorded in `third_party/`.

## Validation and compatibility limits

Synthetic tests exercise both accounts over TLS and PRUDP-Lite, credential rejection, session matching, link-code isolation, participant notifications, room authorization, station rewriting, NAT framing and the existing relay/proxy and provisioning stack. They use fresh credentials and an invented access key, and require no game files.

The November 22 trade used the old backend. Repeat a two-Mac trade with the replacement before claiming the migration works with the game. An independent client build, remote battle, physical Switch, advanced matchmaking and unattended hosting remain unvalidated.

At the owner's explicit request, the old private GitHub repository was deleted and a new repository created at the same path from the verified clean snapshot. It was initially private and made public on November 28, 2026, at the owner's request. A fresh mirror contains only the clean `main` history. All three old commit hashes are unavailable through authenticated GitHub commit APIs, Git-object APIs and direct Git fetches. The old PR no longer exists in the recreated repository. After publication, the unauthenticated repository API and web page were accessible, while all three old hashes remained unavailable through the unauthenticated commit API. This verifies current repository accessibility, not destruction of copies in old clones or GitHub's internal backups. See `PUBLIC_RELEASE_REVIEW.md` for results and the remaining provenance question.
