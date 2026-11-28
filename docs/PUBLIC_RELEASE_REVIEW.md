# Public release review — November 28, 2026

## Completed repository recreation and publication

The owner explicitly approved deleting the old private repository and recreating it from the verified clean snapshot. The original repository ID was `1468151426`; the new repository ID is `1476089865`. The repository URL is unchanged. It was recreated as private, then made public on November 28, 2026, at the owner's explicit request. Unauthenticated requests to both the repository API and web page returned HTTP 200, and the API reported public visibility. Basic description and repository feature settings were preserved. Old PR history was not restored.

The restored snapshot is the Nextendo-free source candidate with parentless root `89b1de6a1a3688c9eacff4f5d7195fb32cbf7723` and review commit `b102504ed31225a91d4a1ccee3d08c1d86997482`. Only review documentation was changed afterward. No old Nextendo-containing commit was pushed into the new repository. A fresh mirror contains only `main`; there are no PR refs, tags, Actions runs or stored Actions artifacts. The old PR #1 returns HTTP 404.

## Old commit accessibility checks

Before publication, the authenticated API could retrieve the restored current commit, establishing access to the recreated repository. Each old hash was tested separately using the commit API, Git-object API and direct Git fetch from a fresh mirror:

| Old commit | Commit API | Git-object API | Direct Git fetch |
| --- | --- | --- | --- |
| `febd621f6015bd9132be7474c3643a02998ed404` — original source | 422: No commit found | 404: Not Found | Rejected: not our ref |
| `ed44b181c4346db1bce5dd4c18116f2b65dbc023` — migration with old parent | 422: No commit found | 404: Not Found | Rejected: not our ref |
| `cec70a5da17561313f48aa249fd59eca06573b7b` — former PR merge | 422: No commit found | 404: Not Found | Rejected: not our ref |

The tested old commits are no longer retrievable through those interfaces in the recreated repository. This is an observed accessibility result, not a claim that every old clone or GitHub internal backup was destroyed. Do not merge or push old clones back into this repository. The earlier branch rewrite alone had left these hashes accessible; the repository recreation changed that result.

After the visibility change, unauthenticated commit API requests for all three old hashes still returned HTTP 422 with no commit found. These checks distinguish the removed commits from the publicly accessible current source.

## Unresolved provenance questions

**Original-source and client-patch provenance remains unresolved.** Existing project notes say game-specific work was developed with access to nonpublic game source. A limited exact-line comparison does not establish distribution rights. The original Python tools and client patch still need review by someone with the relevant authorship/source context. The replacement uses public NintendoClients code and schemas, but the implementer inspected the prior integration, so no clean-room independence claim is made. This is an unresolved rights question, not a finding that a particular line infringes third-party rights. GitHub's MIT detection is not legal clearance.

The historical Nextendo-code accessibility checks passed before and after publication as described above. The current runtime has no Nextendo backend or Go dependencies. Remaining `nextendo` strings are upstream client configuration/API identifiers or historical documentation.

## Limitations on compatibility and service claims

The replacement has not completed a real two-Mac game trade or independent client build. Advanced NEX search and various service calls are intentionally unsupported. The public repository therefore remains an experimental source publication, with no claim that the replacement works with actual game clients. The visibility change did not resolve the provenance questions above.

The service is unsuitable for an open public deployment: local UDP source checks are not authentication; enrollment, revocation, abuse handling and production isolation are incomplete. Public source hosting is distinct from running a public service.

## Validation

- The clean snapshot passed all 14 tests from a clean export. Runtime code, requirements, client patch and dependency notices are unchanged by the history rewrite and recreation.
- Gitleaks found no secrets in the clean source and reachable history; the source-only preflight found zero blocked assets.
- The 13 pinned runtime distributions passed `pip check` and had no known vulnerabilities in `pip-audit` during this review session.
- The retained NX-Port-Studio MIT notice exactly matches the pinned public upstream revision, and the patch applies to those files. This verifies notice accuracy and applicability, not independent provenance of every added expression.
- The recreated repository is public. Public access was verified without authentication; the removed hashes remained unavailable through the unauthenticated commit API.
