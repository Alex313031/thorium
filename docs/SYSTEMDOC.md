# System Document

This document describes the Thorium-derived browser repository and its documented build flow. It does not define a separate docs-first protocol or approve a product rebrand. Verify browser behavior against source and the relevant technical documentation.

## Repository identity

The tracked repository at `HEAD` identifies Thorium as a cross-platform Chromium fork. This checkout is intended to be the `vtb` fork. The repository name does not itself establish a new product name, branding decision or divergence from Thorium; those require explicit project authority.

Three sources must remain distinct:

- **Chromium** is the upstream browser code and dependency base.
- **Thorium** supplies this repository's project-specific overlays, patches, build defaults and documentation.
- **This fork's worktree** may contain local changes that are not part of tracked `HEAD`; inspect Git status and the actual diff before treating them as project decisions.

## Browser and build model

This is a source/build repository, not a packaged browser artifact. The documented workflow is broadly:

```text
prepare Chromium checkout and depot_tools
  → select the Chromium revision pinned or requested by Thorium
  → run Thorium setup to copy overlays and apply the ordered patch series
  → configure and build for a supported platform/profile
  → verify the resulting artifact on the intended platform and CPU
```

`docs/BUILDING.md` documents the Linux workflow and links to Windows, macOS, Windows cross-build and ARM/Android guides. It describes `get_repo.py` and `version.py`/`trunk.py` as checkout and revision-selection helpers; `setup.py` applies overlays, patches and translation merges; `build.py` is the build entry point. The relevant platform guide and script help are authoritative for commands, options and destructive effects. Do not run checkout/setup operations over local Chromium work that must be preserved.

`docs/ABOUT_RELEASES.md` describes CPU/SIMD profiles and package selection. A profile label is a compatibility constraint, not a guarantee that every release publishes that variant. A successful build or a claim of runtime compatibility requires evidence from the actual target environment.

## Documentation ownership

| Concern | Owner |
| --- | --- |
| Repository operating rules and reading order | `AGENTS.md` |
| Active task scope and verification | `docs/CURRENT_TASK.md` |
| Task states, scope discipline, routing and completion | `docs/TASK_WORKFLOW.md` |
| Contribution and verification guidance | `docs/CONTRIBUTING.md` |
| Verified current state and known discrepancies | `docs/CURRENT_STATUS.md` |
| Repository map | `docs/FILESTRUCTURE.md` |
| Build, platform, patch and release behavior | Technical guides under `docs/`, build scripts and source |
| Durable repository decisions | Applicable, explicitly adopted records in `docs/adr/` |
| Future proposals and paused/completed work | Indexed collection guides under `docs/backlog/`, `docs/paused/` and `docs/finished/` |

A copied or imported document is not automatically technical authority or an adopted decision. In particular, imported docs-first protocol records describe their source project unless explicitly adopted for this browser repository. The record `docs/adr/0001-apache-2.0-open-source-distribution.md` concerns that protocol project's Apache-2.0 distribution; its source-project `Accepted` status does not override the browser repository's tracked `LICENSE.md`.

## Local governance model

The repository uses docs-first task governance for its own work:

- Keep one active charter in `docs/CURRENT_TASK.md` per working branch.
- `Draft` is editable; `Ready` freezes the goal, scope, exclusions and completion criteria.
- Route blocking or unrelated discoveries using `docs/TASK_WORKFLOW.md`; do not silently expand a frozen task.
- Do not claim TASK_IDs. `docs/TASK_IDS.md` is a retired imported register, not an allocator.
- Archive finalized tasks with descriptive filenames as defined by `docs/finished/README.md`.
- Keep current-state claims in the owning status/technical document; preserve historical records as provenance, not as current implementation evidence.

This governance process supports continuity; it is not the product or architecture being built by the browser source tree.

## Evidence and limits

The build guides describe intended procedures, not proof that a particular checkout has completed them. Record the Chromium revision, platform/profile and checks actually run when reporting a build. This document makes no claim that this worktree has built or run the browser.

The current `README.md` content describes an unrelated docs-first protocol rather than the browser repository. Git status showed it differed from base `HEAD` during this review; this task leaves it untouched. An Apache-2.0 `LICENSE` is also present alongside tracked `LICENSE.md` (BSD 3-Clause at base `HEAD`). These content discrepancies are recorded in `docs/CURRENT_STATUS.md`; neither imported document is treated as authority for browser identity or licensing here.
