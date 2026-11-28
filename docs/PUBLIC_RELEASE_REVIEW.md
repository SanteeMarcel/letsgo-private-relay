# Public release review — November 28, 2026

## Nextendo history removal

The owner authorized removing Nextendo from Git history. Both `main` and `release/remove-nextendo` were force-updated atomically with exact expected-head leases to a new parentless source-only root. The source files match the migration candidate that passed all 14 tests; only review documentation changed afterward.

The superseded PR #1 was closed. Its advertised head now points to the clean root, and its old merge ref disappeared. A fresh GitHub mirror including every advertised ref contains no original commits, `backend/nex/`, `backend/nncs/`, Go source or Go module files. Gitleaks scanned that reachable history with zero findings. GitHub reports no forks, wiki or Pages deployment. The repository remains private.

**Server-side purge remains incomplete.** Authenticated GitHub API requests still retrieve the original commit and former PR merge commit by SHA, even though neither is reachable from the advertised refs. Ordinary clone history is clean; deleting references has not erased every server copy. Do not treat this rewrite as proof those commits would stay inaccessible after making the repository public.

[GitHub's removal documentation](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository) confirms that cached SHA views and PR references can survive a rewrite. GitHub Support controls server garbage collection and cached-reference cleanup, and its published policy limits assistance to qualifying sensitive data. This code's eligibility is not established. No support message was sent, and the repository was not deleted or recreated.

Other existing clones can still hold old history. Re-clone or carefully clean them before pushing; do not merge old branches into the replacement history.

## What still blocks public source distribution

1. **Original-source and patch provenance remains unresolved.** The existing project notes say game-specific work was developed with access to nonpublic game source. A short exact-line comparison does not establish distribution rights. The original Python tools and client patch need review by someone with the necessary authorship/source context. The replacement used public NintendoClients code and schemas, but the implementer inspected the prior integration, so no clean-room independence claim is made. This is an unresolved rights question, not a finding that any particular line is infringing.
2. **Old orphaned commits remain retrievable on GitHub.** The advertised history no longer contains Nextendo, but full removal from GitHub has not been achieved. Resolve this retention before relying on Nextendo's absence as a publication condition. Replacing the GitHub repository with a new repository is an alternative to investigate; it would delete repository metadata and needs separate owner approval. No destructive replacement was performed.

## What limits claims but does not block an experimental source repository

The replacement has not completed a real two-Mac game trade or independent client build. Advanced NEX search and various service calls are intentionally unsupported. These limit compatibility and readiness claims; they are not, by themselves, prerequisites to publishing accurately labeled experimental source.

The service remains unsuitable for an open public deployment: local UDP source checks are not authentication; enrollment, revocation, abuse handling and production isolation are incomplete. Public source hosting is distinct from running a public service.

## Checks that are clear

- No secrets found in the fresh advertised Git history or migration tree; source preflight found zero blocked assets.
- All 14 tests passed from a clean source export before the rewrite; runtime code, requirements, client patch and dependency notices are byte-identical to that tested snapshot.
- The 13 pinned Python runtime dependencies passed `pip check` and had no known vulnerabilities in `pip-audit` during this review session.
- The retained NX-Port-Studio MIT notice exactly matches the pinned public upstream revision. The patch applies cleanly to the corresponding public files. This verifies notice accuracy and patch applicability, not the independent provenance of all added expressions.
- The current dependency tree has no Nextendo backend or Go dependencies. Remaining `nextendo` strings are the upstream client configuration/API identifiers or historical documentation.

The provenance question and server retention require external information or a repository-lifecycle decision. No public visibility change was made.
