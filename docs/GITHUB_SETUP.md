# GitHub publication

The repository is private. Removing Nextendo does not by itself clear it for release. Resolve the original-source and patch provenance review, validate the replacement against two actual clients, and review licenses for the source distribution you plan to share.

History still includes the original Nextendo implementation under PolyForm Shield. Changing visibility exposes that history too. A deletion commit does not remove it. Do not rewrite remote history without the owner's explicit authorization; a separate reviewed source-only repository is another option. Preserve notices for any code distributed.

For a source-only preflight, export the exact revision to a temporary directory and run `python3 tools/audit_candidate.py` there. Run a separate secret scanner against all refs in the real checkout, for example `gitleaks git --redact --log-opts=--all .`. Review the full tree and patches manually; scans do not establish provenance or find every secret.

Never upload test state, game builds, saves, nonpublic source, SDKs, keys, certificates, screenshots or raw logs. If a credential is committed, revoke it and follow [GitHub's sensitive-data removal guidance](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository); a later deletion is insufficient.
