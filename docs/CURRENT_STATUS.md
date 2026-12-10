# Current Status

This describes the repository state observed during the governance adaptation. It is not a plan, and it does not claim that the browser has been built or tested in this work session.

## What this repository is

The tracked repository at `HEAD` is Thorium, a cross-platform Chromium fork. This checkout is intended to serve the `vtb` fork. The canonical technical entry point is the Thorium documentation and source tree, not the copied docs-first protocol materials.

## What exists

| Area | Verified repository evidence |
| --- | --- |
| Browser source and project overlays | `src/`, `thorium_shell/`, `patch_scripts/` and the top-level Thorium build/configuration files are present. |
| Build and sync workflow | `docs/BUILDING.md` documents Chromium checkout, Thorium setup and build steps; platform-specific guides are present under `docs/`. |
| Platform and release guidance | `docs/BUILDING_WIN.md`, `docs/BUILDING_MAC.md`, `docs/BUILDING_WIN_CROSS.md`, `arm/README.md` and `docs/ABOUT_RELEASES.md` are present. |
| Repository governance | `AGENTS.md` and the active `docs/` governance documents define the local documentation workflow; some copied documents are being adapted in the current task. |
| Source project identity | The tracked `README.md` at `HEAD` identifies Thorium as a Chromium fork. |

## Known discrepancies and gaps

- The current `README.md` content describes an unrelated docs-first continuity protocol, unlike the browser-oriented repository documentation. Git status showed that it differed from base `HEAD` during this review. This governance task leaves it untouched; reconcile it separately and update this status when resolved.
- The root contains an Apache-2.0 `LICENSE` alongside `LICENSE.md`, whose text at base `HEAD` is BSD 3-Clause. Git status showed `LICENSE` untracked during this review. This task makes no licensing decision; resolve the conflicting license files separately.
- `docs/JOURNAL.md` and `docs/adr/0001-apache-2.0-open-source-distribution.md` contain imported docs-first protocol history/decision material. ADR 0001's accepted Apache-2.0 statement applies to that protocol project, not this browser repository; see `docs/adr/README.md`. The browser repository's tracked `LICENSE.md` at `HEAD` states BSD 3-Clause.
- No browser build or runtime test was run as part of this documentation task. Build success and release state are not asserted here.
- The external source directory `C:\code\docs-first` was unavailable in this environment, so the copied governance documents could not be compared against that source.

## Boundaries

- Verify browser behavior and build instructions against relevant source, scripts and technical docs.
- Distinguish this fork's observed state from upstream Thorium behavior and from planned work.
- Do not infer an approved product rename or new feature from a copied document.
- This file is the current-state summary; task scope and verification belong in `docs/CURRENT_TASK.md`.
