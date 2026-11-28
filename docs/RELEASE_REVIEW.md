# Release review

Review date: November 28, 2026. **The repository is public experimental source. The replacement backend has synthetic validation only; game compatibility has not been revalidated.** No production-ready release or hosted public service is claimed.

The migration removes Nextendo NEX/NNCS and the Go dependency tree from the current revision. A smaller Python backend uses MIT-licensed NintendoClients for NEX, with a separate Python NAT-check responder. See `DEPENDENCY_MIGRATION.md` for scope, references and omitted functionality. The old private repository was deleted and recreated from the verified clean snapshot, then made public at the owner's request. A fresh mirror contains no old commits or Nextendo backend source; all three old hashes are unavailable through authenticated APIs and direct Git fetch. See `PUBLIC_RELEASE_REVIEW.md`.

The original project was developed with access to nonpublic game source. The client patch and original contributions still require review by someone with the necessary context and rights. Removing Nextendo is not proof of independent provenance. The earlier long-line comparison was not comprehensive, and this migration is not a clean-room process. See `LICENSING_AND_PROVENANCE.md`.

Automated checks of the original single-commit candidate found no secrets using Gitleaks in the working tree and all available Git history, and the source-only preflight found no blocked assets. Both Go modules passed race-enabled tests, vet and module verification; all six original Python tests passed. The original Go scan found two module advisories in `klauspost/compress` but no affected imported packages or reachable symbols. Those dependencies are absent from the replacement.

The replacement has new synthetic wire tests and retains relay/proxy, provisioning and TLS stack tests. Final results are recorded in `VALIDATION.md`. During the original private review, GitHub had no CI runs, releases, issues, tags or stored Actions artifacts, and hosted secret scanning was disabled. Those observations describe the private-review stage. Automated scans are incomplete and do not establish distribution rights.

Before claiming working game compatibility, repeat the two-Mac trade with the new backend, fresh credentials and disposable saves. Public availability of this experimental source does not imply that a game test succeeded. A successful trade with the old implementation does not validate this migration. Do not expose the service to untrusted players; review `SECURITY.md` and stop tunnels after tests.
