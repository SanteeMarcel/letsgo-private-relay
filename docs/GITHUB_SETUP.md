# Public repository maintenance

The repository is public as of November 28, 2026. It publishes experimental source, with synthetic validation of the replacement backend and no completed game-client retest. The documented original-source and patch provenance questions remain unresolved. Public source availability does not establish game compatibility or readiness for an open public service.

The owner authorized deleting the old private repository and recreating it at the same path from the verified clean snapshot. The recreated repository was subsequently made public at the owner's request. Old commits and PR #1 are no longer accessible through the checked authenticated API and Git interfaces. The old hashes also remained unavailable through the unauthenticated commit API after publication. See `PUBLIC_RELEASE_REVIEW.md`. Other old clones must not be merged or pushed into the new repository.

For a source-only preflight, export the exact revision to a temporary directory and run `python3 tools/audit_candidate.py` there. Run a separate secret scanner against all refs in the real checkout, for example `gitleaks git --redact --log-opts=--all .`. Review the full tree and patches manually; scans do not establish provenance or find every secret.

Never upload test state, game builds, saves, nonpublic source, SDKs, keys, certificates, screenshots or raw logs. If a credential is committed, revoke it and follow [GitHub's sensitive-data removal guidance](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository); a later deletion is insufficient.
