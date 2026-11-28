# GitHub publication

The repository is private. Resolve the original-source and patch provenance review, and the retained orphaned-commit exposure, before public source distribution. Retest the replacement against actual clients before claiming game compatibility; this is separate from publishing experimental source.

The owner authorized replacing both branch histories. A fresh mirror contains no Nextendo backend source in advertised refs, including the former PR head. GitHub still serves orphaned commits by SHA; a normal force-push cannot certify their removal. See `PUBLIC_RELEASE_REVIEW.md` for the measured result. Other old clones must not be merged or pushed into this repository.

For a source-only preflight, export the exact revision to a temporary directory and run `python3 tools/audit_candidate.py` there. Run a separate secret scanner against all refs in the real checkout, for example `gitleaks git --redact --log-opts=--all .`. Review the full tree and patches manually; scans do not establish provenance or find every secret.

Never upload test state, game builds, saves, nonpublic source, SDKs, keys, certificates, screenshots or raw logs. If a credential is committed, revoke it and follow [GitHub's sensitive-data removal guidance](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository); a later deletion is insufficient.
