# Licensing and provenance review

Updated November 28, 2026. The repository is now public experimental source. This inventory records unresolved provenance questions; public availability is not a legal opinion, rights clearance or clean-room certification.

## Current dependencies

The current tree no longer contains Nextendo NEX/NNCS, the Nextendo-based Go harness or Go modules. The replacement backend imports [NintendoClients](https://github.com/kinnay/NintendoClients) 5.2.0 under MIT. Its codecs, transport, protocol schemas and public server example supply the protocol implementation. The WebSocket server uses BSD-3-Clause `websockets`. Runtime versions and bundled notices are listed in `requirements.txt` and `third_party/README.md`. See `DEPENDENCY_MIGRATION.md` for implementation references and compatibility limits.

NX-Port-Studio still uses identifiers containing `nextendo` for its network mode and route configuration. These identifiers are an interface to the separate client project, not an import of the removed libraries. The client and its own dependencies need a separate distribution review.

## Removed Nextendo history

The owner authorized deleting and recreating the private repository from the verified clean snapshot after a branch rewrite left old commits retrievable by SHA. The recreated repository has a new GitHub repository ID and contains only clean `main` history. It was subsequently made public on November 28, 2026; the old hashes remained unavailable through the unauthenticated commit API after that change. All three old hashes return HTTP 422 with an explicit no-commit-found message through the authenticated commit API, HTTP 404 through the Git-object API, and `not our ref` through direct Git fetch. The former PR returns HTTP 404. See `PUBLIC_RELEASE_REVIEW.md` for the tested hashes and evidence.

The original Nextendo backend and its historical commits are not accessible through these interfaces in the recreated repository. This is not proof of destruction of old clones or GitHub internal backups. Copies elsewhere retain their original licenses and must not be pushed back into this repository. The separate original-source and patch provenance question below is unchanged.

## Client patch and original contributions

The patch targets NX-Port-Studio commit `d0d59e373a1d19da6d50a154f03fa66e95575a19`. `client/NX-PORT-STUDIO-LICENSE` retains its MIT notice. The earlier review verified the notice and patch applicability at that revision. The patch also contains Bluetooth stubs for another game and a Metal module-cache change whose necessity has not been established. They remain unchanged; removing them requires a new client build and retest.

The original game-specific work used nonpublic game source. Omitting that source, assets, SDK files and access keys does not settle rights in all derived expression. The earlier comparison checked only 69 substantive lines at least 100 characters long against one source tree and found no exact full-line match. It did not cover shorter or modified excerpts, algorithms, structure or other repositories, and is not clearance.

The replacement backend uses public NintendoClients code and protocol definitions without consulting new nonpublic game source. The implementer also inspected the prior implementation to understand the integration; this is not a clean-room claim. Provenance review of the patch, existing Python tools and original contributions by someone with the necessary context and rights remains outstanding; making the repository public did not complete that review.

`LICENSE-ORIGINAL` records the owner's proposed MIT grant only for contributions whose rights the contributors can grant. It does not replace dependency licenses, upstream patch-context rights or unresolved third-party rights. GitHub's MIT detection does not classify every file and historical revision.

## Sensitive material and validation

Local Gitleaks scans of the original tree and available history found no secrets; its source preflight found no blocked assets or credentials. These scans are incomplete. Generated credentials, state, game files, nonpublic source, SDKs, saves, binaries, certificates, keys, logs and screenshots must remain outside the repository.

The November 22 trade used the old backend. Only synthetic protocol and transport checks have run on the replacement; a new game trade and independent client build are outstanding. See `VALIDATION.md` and `RELEASE_REVIEW.md`.
