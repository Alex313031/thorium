# Current Task — Adapt Copied Governance Documents

Status: Complete
Owner: mrWhite (requested); A008 (documentation work)
Created: Not recorded
Last updated: 2026-11-03

## Read First
- `AGENTS.md`
- `docs/CONTRIBUTING.md`
- `docs/TASK_WORKFLOW.md`
- `docs/CURRENT_STATUS.md`
- `docs/SYSTEMDOC.md`
- `docs/FILESTRUCTURE.md`

## Task Summary
Adapt the copied, active docs-first governance documents so they describe this Thorium/Chromium browser-fork repository rather than the source protocol project or unrelated projects. This is needed before the copied workflow is used for further repository work. This repository does not use TASK_ID claims; task identity allocation must not be made a prerequisite for starting or tracking work.

## Goal And Success Criteria
- The active task, status, system, workflow, contribution, template and repository-map documents refer to this repository and its actual files.
- Governance distinguishes repository facts from plans and avoids unsupported browser-feature or architecture claims.
- No new TASK_ID claim is made; existing historical IDs and append-only journal content are not rewritten.
- Repo-specific technical/build guidance points to existing browser documentation and source, not copied protocol examples.
- The changed documents are read back and checked for stale project references, broken internal references introduced by this work, and whitespace errors.

## Scope
Adapt `docs/CURRENT_TASK.md`, `docs/CURRENT_STATUS.md`, `docs/SYSTEMDOC.md`, `docs/TASK_WORKFLOW.md`, `docs/CONTRIBUTING.md`, `docs/template_CURRENT_TASK.md`, `docs/TASK_IDS.md`, `docs/FILESTRUCTURE.md`, and the relevant collection guides under `docs/finished/`, `docs/paused/`, `docs/backlog/` and `docs/adr/` as needed to establish consistent local governance. Preserve the already adapted root `AGENTS.md` and `docs/AGENTS.md` pointer.

## Out Of Scope
- Browser code, build configuration, product branding or runtime behavior.
- Changes to the upstream project, the external `C:\code\docs-first` source, releases, remotes or commits.
- Rewriting immutable historical journal/archive/ADR records or allocating task IDs.
- Adapting specialized or legacy templates that are not used by the active browser-repository workflow; record any discovered follow-up rather than expanding this task.

## References
- `AGENTS.md` — repository entry point and TASK_ID exception.
- `README.md` at `HEAD`, relevant build documentation under `docs/`, and the source tree — repository-specific evidence.
- `docs/CONTRIBUTING.md` and `docs/TASK_WORKFLOW.md` — local governance owners, to be reconciled by this task.

## Checklist
- [x] Read the repository entry point and identify the next copied governance documents requiring adaptation.
- [x] Adapt this active task and the in-scope governance documents without TASK_ID claims.
- [x] Read back the changed documents and check consistency with the repository and its governance.
- [x] Record verification limits and the next handoff action.

## Decisions And Notes
- TASK_ID claims are intentionally not used in this repository. Track this task by `docs/CURRENT_TASK.md` and the branch/worktree, without inventing a replacement identity scheme.
- Existing IDs in historical records remain historical references; they do not authorize new claims.
- `C:\code\docs-first` is not available in this environment, so comparison with that external source is not part of this task.

## Verification
- [x] Read back each changed governance document, including the adapted current task.
- [x] Checked introduced repository paths against the tree and relevant build guide.
- [x] Ran `git diff --check` successfully. It covers tracked changes; copied governance files are untracked in this checkout and were checked by read-back and path review.
- Browser build/runtime tests were not run; they are outside this documentation-only task.


## Documentation Updates
- [x] Adapt the owning governance documents in scope.
- [x] Leave the append-only journal untouched; no verifiable journal author/signature is available for a new entry.

## Handoff / Follow-Ups
- Current state: in-scope governance documents are adapted and read back; no TASK_ID claim was made. The root README and license discrepancies remain untouched, and the external source was unavailable.
- Next recommended step: reconcile the README and conflicting license files under separate authorization; compare with the external `C:\\code\\docs-first` source if it becomes available.
- Blockers: external `C:\code\docs-first` source is unavailable here.
- Open questions: whether inactive/specialized copied templates should be retained, adapted or archived; keep them outside this task unless they prove necessary to the active workflow.

## Finalize When Complete
Do not assign a TASK_ID. After verification, preserve the completed task record using the repository's locally adapted archive convention, restore `docs/CURRENT_TASK.md` from the adapted active template, and report verification and limitations. Do not claim completion until the required documentation and handoff are actually present.
