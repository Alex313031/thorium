# AGENTS.md

This repository uses a docs-first workflow to maintain a Thorium/Chromium-based
browser fork. Start every task with `docs/CURRENT_TASK.md`; use the repository's
technical documentation and source tree—not copied protocol examples—as the
authority for browser behavior and build instructions.

## Project context

- Repository: `https://github.com/zackemannen81/vtb` (`origin` in this checkout).
- The committed README identifies the source project as Thorium, a cross-platform
  Chromium fork. `vtb` is the repository name; do not treat a proposed product
  name or rebranding as an implemented or approved decision without an
  authoritative task or accepted ADR.
- This is a browser source/build repository. Check the relevant README, build
  guide, scripts, patches and source code before making project-specific claims.

## Start here

1. `docs/CURRENT_TASK.md` — active task, scope and verification.
2. `docs/CONTRIBUTING.md` and `docs/TASK_WORKFLOW.md` — working rules and task
   lifecycle.
3. `docs/CURRENT_STATUS.md` and `docs/SYSTEMDOC.md` — current project state and
   system description; verify them against the tree if they appear stale.
4. Read the relevant technical documents, such as `README.md`, `docs/BUILDING.md`,
   platform-specific build guides, `docs/PATCHES.md` and `docs/ABOUT_RELEASES.md`.
5. Read applicable accepted decisions under `docs/adr/`.

## Documentation ownership

- `docs/CURRENT_TASK.md`: the active task and its scope, checklist, verification
  and handoff. Keep it truthful as work proceeds.
- `docs/TASK_WORKFLOW.md`: task states, scope freeze, routing, pause and
  completion procedure.
- `docs/CURRENT_STATUS.md`: verified current state and known gaps.
- `docs/SYSTEMDOC.md`: durable description of this repository's system and
  architecture; distinguish implemented behavior from intent.
- `docs/JOURNAL.md`: dated work history and handoffs; append entries rather than
  rewriting history.
- `docs/FILESTRUCTURE.md`: repository map; update it when documented structure
  changes.
- `docs/adr/`: durable decisions, alternatives and consequences.
- `docs/backlog/`: in-scope work not activated by the current task.
- `docs/concepts_sandbox/`: ideas not adopted as project requirements.
- `docs/paused/` and `docs/finished/`: paused work and completed task records,
  following the locally adapted workflow.
- `docs/AGENTS.md`: pointer to this file, not a second source of rules.

Technical behavior is owned by the relevant source code, build scripts and
technical documentation. A copied governance document does not establish a
browser feature or architecture merely by describing it.

## Task workflow

- Keep one active task per branch in `docs/CURRENT_TASK.md`. Begin with a clear
  goal, bounded scope, exclusions, concrete checklist and proportionate
  verification criteria.
- Apply the necessity and scope checks in `docs/TASK_WORKFLOW.md` before
  substantive changes. Prefer the smallest change that meets the task; do not
  add speculative features, abstractions, dependencies or unrelated cleanup.
- Treat a task marked `Ready` as scope-frozen according to the workflow. Route
  discoveries that are outside scope rather than silently expanding the task.
- Update the owning documentation in the same change as the behavior or decision
  it describes. Record verification results and limitations.
- For pauses and handoffs, record blockers, next action, verification gaps and
  resume conditions in the active task; append the required journal entry.

### Task identity exception

This repository does **not** use TASK_ID claims. Do not allocate or claim IDs in
`docs/TASK_IDS.md`, and do not make an ID claim a prerequisite for starting or
freezing a task. The copied workflow may still contain source-project ID or
`DFC` naming instructions; those clauses are not applicable here and must not
be followed. Adapt the owning workflow and archive conventions to this
repository before relying on them. The active task remains tracked in
`docs/CURRENT_TASK.md`.

## Change and safety rules

- Stay within the authorized task. Do not refactor unrelated code or change
  project branding, defaults, release behavior or security posture without an
  explicit task and appropriate review.
- Verify changes in proportion to their risk. For build or runtime changes, use
  the relevant platform/build instructions and state which checks were and were
  not run; do not claim a build or test passed without observed evidence.
- Preserve applicable upstream licenses, copyright notices and third-party
  attribution when modifying or distributing code.
- Never add credentials, personal data or private material to the repository.
  External actions such as releases, announcements or publishing require
  explicit approval.
- Keep changes reviewable, and inspect the final diff for unintended changes.
