# Decision Records

Discoverability: index. Every member of this directory is listed below.
Member state: required. Every member declares a `Status:` line under its title.

Use a decision record for a choice that constrains future work, such as
compatibility, build policy, licensing mechanics or a costly-to-reverse
architectural choice. State context, decision, alternatives and consequences.

Imported records are not automatically decisions for this browser repository.
Confirm project-specific context and adoption before treating a record as
current authority. Superseded or non-applicable records remain available as
historical context; do not silently rewrite them.

## Records

- `0001-apache-2.0-open-source-distribution.md` — imported decision about the
docs-first continuity protocol's Apache-2.0 distribution. Its `Accepted` status
records that source project's state; it is not an adopted VTB/browser licensing
decision. The repository has conflicting root license texts, so do not treat this imported ADR as resolving browser-repository licensing.
