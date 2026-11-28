# Release review

Review date: November 28, 2026. **Keep the repository private pending provenance review and resolution of retained old-commit exposure.** No public release is claimed.

The migration removes Nextendo NEX/NNCS and the Go dependency tree from the current revision. A smaller Python backend uses MIT-licensed NintendoClients for NEX, with a separate Python NAT-check responder. See `DEPENDENCY_MIGRATION.md` for scope, references and omitted functionality. Both branch histories have now been replaced with a source-only root at the owner's request. A fresh mirror including PR refs has no old commits or Nextendo backend source. GitHub still serves old orphaned commits by SHA; see `PUBLIC_RELEASE_REVIEW.md`.

The original project was developed with access to nonpublic game source. The client patch and original contributions still require review by someone with the necessary context and rights. Removing Nextendo is not proof of independent provenance. The earlier long-line comparison was not comprehensive, and this migration is not a clean-room process. See `LICENSING_AND_PROVENANCE.md`.

Automated checks of the original single-commit candidate found no secrets using Gitleaks in the working tree and all available Git history, and the source-only preflight found no blocked assets. Both Go modules passed race-enabled tests, vet and module verification; all six original Python tests passed. The original Go scan found two module advisories in `klauspost/compress` but no affected imported packages or reachable symbols. Those dependencies are absent from the replacement.

The replacement has new synthetic wire tests and retains relay/proxy, provisioning and TLS stack tests. Final results are recorded in `VALIDATION.md`. GitHub had no CI runs, releases, issues, tags or stored Actions artifacts at review time; hosted secret scanning was disabled. Automated scans are incomplete and do not establish distribution rights.

Before claiming working game compatibility, repeat the two-Mac trade with the new backend, fresh credentials and disposable saves. A source-only experimental publication does not require a successful game test, provided its limitations are clear. A successful trade with the old implementation does not validate this migration. Do not expose the service to untrusted players; review `SECURITY.md` and stop tunnels after tests.
