# GitHub publication

The repository is private. Resolve the original-source and patch provenance review before public source distribution. Retest the replacement against actual clients before claiming game compatibility; this is separate from publishing experimental source.

The owner authorized deleting the old private repository and recreating it at the same path from the verified clean snapshot. The recreated repository remains private. Old commits and PR #1 are no longer accessible through the checked authenticated API and Git interfaces; see `PUBLIC_RELEASE_REVIEW.md`. Other old clones must not be merged or pushed into the new repository.

For a source-only preflight, export the exact revision to a temporary directory and run `python3 tools/audit_candidate.py` there. Run a separate secret scanner against all refs in the real checkout, for example `gitleaks git --redact --log-opts=--all .`. Review the full tree and patches manually; scans do not establish provenance or find every secret.

Never upload test state, game builds, saves, nonpublic source, SDKs, keys, certificates, screenshots or raw logs. If a credential is committed, revoke it and follow [GitHub's sensitive-data removal guidance](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository); a later deletion is insufficient.
