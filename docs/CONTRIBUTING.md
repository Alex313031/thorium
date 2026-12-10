# Contributing

## Before starting

Read `AGENTS.md` and the reading order it names. Check `docs/CURRENT_TASK.md` for the active scope; an issue title or a copied example is not authorization to expand it.

## Working loop

1. Define the goal, scope, exclusions and observable completion checks in `docs/CURRENT_TASK.md`. No TASK_ID claim or register edit is used or required.
2. Apply the necessity and scope checks in `docs/TASK_WORKFLOW.md`; mark the task `Ready` only when its charter is clear and stable.
3. Make the smallest change that satisfies the task. Keep the checklist and verification record truthful.
4. Review the actual diff against the charter. Run proportionate checks, including `git diff --check` for documentation changes, and state what was not checked.
5. Update the owning documentation in the same change when repository facts, build instructions or decisions change.
6. For a handoff or completion, follow `docs/TASK_WORKFLOW.md`. Preserve historical records and do not fabricate dates, authorship, tests or approvals.

## Scope and routing

A `Ready` task is scope-frozen. If new work is needed, record whether it is required, blocks the task, belongs in `docs/backlog/`, or is outside project scope. Do not silently expand the task.

## Repository evidence

- Use the relevant build guides, scripts and source as authority for browser/build claims; copied governance examples are not technical evidence.
- Distinguish current implementation from plans and upstream behavior.
- Do not rename, move or delete files cited by append-only or archived records without an authorized migration plan.
- Preserve applicable copyright, license and third-party notices. The tracked `LICENSE.md` and each component's own terms govern; this guide grants no blanket relicensing permission.

## Verification

Choose checks appropriate to the change. For documentation-only work, review paths and links introduced by the change and run `git diff --check`. For build or runtime changes, follow the relevant platform guide and report exactly which checks ran and did not run. Never claim a build or test passed without observed evidence.
