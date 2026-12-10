# Task Workflow

## States

```text
Draft → Ready → In Progress → Complete
                     ↓
                   Paused
                     ↓
                In Progress

Draft / Ready / In Progress / Paused
  → Cancelled or Superseded
```

`Draft` is editable. `Ready` freezes the goal, scope, exclusions, completion
criteria and minimum verification. Track one active task in
`docs/CURRENT_TASK.md` per working branch; this repository does not use
TASK_ID claims or a task-ID register.

If a frozen task must materially change, do not silently rewrite its agreement.
Pause, cancel or supersede it as appropriate, preserve the reason in its record,
and create an accurately scoped replacement task. Do not invent an identity to
do so.

## Necessity Gate

Every substantive change must be necessary. Before writing or modifying code,
pass this gate; for documentation-only changes, apply the same scope discipline.
Default to minimalism and simplicity.

1. Justify why the change is needed for the active task.
2. Prefer the simplest direct implementation; avoid speculative abstractions,
   future-proofing and unrequested dependencies.
3. Do not refactor surrounding code, fix unrelated issues or add unasked-for
   features.
4. Before implementation, ask whether the change is necessary, whether a
   simpler solution suffices, and whether new dependencies/files/abstractions
   can be avoided. If not necessary, stop and simplify.
5. Avoid premature abstraction, ghost features and excessive defensive logic
   outside the task's requirements.

Missing authority or behavior fails the gate. A reference, shared keyword or
filled field alone does not establish necessity. Review the reasoning and
observable behavior.

### Engineering judgment

Extensibility, robustness, architectural elegance and future-proofing are not
independent requirements. Hypothetical abstractions, generalized infrastructure,
invented prioritization and fallbacks that change semantics fail without a
current required outcome. Compatibility needs an existing supported behavior
or an accepted migration obligation. Multiple representations need a concrete
purpose, one canonical owner and an explicit derivation or reconciliation rule.

## Routing Discovered Work

Every discovery gets one of four destinations. Do not silently add work to a
frozen charter.

```text
Is it required by the frozen charter?
├─ Yes → add a checklist step and do it
└─ No
   ├─ Does it block the charter?
   │  ├─ Yes → pause the parent and record the blocker/resume condition
   │  └─ No
   │     ├─ In project scope, later → docs/backlog/
   │     └─ Outside project scope   → docs/concepts_sandbox/
```

A backlog proposal records discovery context, proposed outcome, why it is
outside the active task, dependencies and suggested verification. Add it to
`docs/backlog/README.md` in the same change; an unindexed proposal is invisible.

Resolve proposals by updating their `Status:` line and index row. Do not rename
or move a proposal after it is cited; references in historical records may not
be changed.

## Pause

A pause records the blocker, next step, verifications not run and explicit
condition that resumes the task. Move the frozen charter to `docs/paused/` and
preserve its goal, scope and completion criteria. When the resume condition is
met, restore that charter to `docs/CURRENT_TASK.md` without changing its scope.

## Completion

- Review the actual change set against the active task and necessity gate.
- Verify in proportion to risk. State what was not verified and why.
- Update every affected owning document in the same change.
- Archive the task under `docs/finished/` as `YYYY-MM-DD_task-slug.md`; do not
  add a task ID or alter the record after it is cited.
- Restore `docs/CURRENT_TASK.md` from `docs/template_CURRENT_TASK.md`, or put
  the next approved task there.
- Append a journal entry only when its date, authorship and evidence are
  accurate and the journal's local format is followed.

A task is not complete because the work feels done. The repository should show
what was produced, what was verified, what remains and the next action.
