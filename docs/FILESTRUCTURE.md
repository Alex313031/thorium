# File Structure

This is a navigation map for the Thorium-derived browser repository. It lists
important areas, not every source file. Update it when the repository structure
or the role of a listed path changes.

```text
vtb/
├── AGENTS.md                 repository entry point and governance
├── README.md                 project entry point; content discrepancy is noted in CURRENT_STATUS.md
├── LICENSE.md                tracked Thorium license at HEAD (BSD 3-Clause)
├── LICENSE                   untracked imported Apache-2.0 file; conflicting, not authoritative
├── src/                      Chromium source checkout/tree
├── thorium_shell/             Thorium browser source and resources
├── patch_scripts/             Thorium patch application/support scripts
├── arm/                       ARM and Android build guidance/tools
├── build.py                   build entry point
├── get_repo.py                checkout/bootstrap helper
├── setup.py                   apply Thorium overlays and patch series
├── version.py / trunk.py      select or download Chromium revisions
├── docs/                      technical documentation and local governance
│   ├── BUILDING.md            Linux build guide
│   ├── BUILDING_WIN.md        Windows build guide
│   ├── BUILDING_MAC.md        macOS build guide
│   ├── BUILDING_WIN_CROSS.md  Windows cross-build guide
│   ├── ABOUT_RELEASES.md      release and CPU-profile guidance
│   ├── PATCHES.md             patch-series documentation
│   ├── CURRENT_TASK.md        one active task charter per working branch
│   ├── CURRENT_STATUS.md      verified current state and known discrepancies
│   ├── SYSTEMDOC.md            repository and build-system description
│   ├── TASK_WORKFLOW.md        task states, scope, routing and completion
│   ├── CONTRIBUTING.md         contribution and verification workflow
│   ├── template_CURRENT_TASK.md task charter template (no task-ID claim)
│   ├── TASK_IDS.md             retired register; no claims are made
│   ├── FILESTRUCTURE.md        this navigation map
│   ├── JOURNAL.md              imported docs-first project history; historical only
│   ├── adr/                    decisions and imported records; check applicability
│   ├── backlog/                indexed future proposals
│   ├── paused/                 indexed paused tasks
│   ├── finished/               descriptive-name task archive
│   ├── concepts_sandbox/       undecided/non-authoritative material
│   ├── _Legacy/                legacy documentation
│   ├── imgs/, info/            documentation assets and supporting material
│   └── remaining technical guides, references and notes
├── args.gn                     example/default GN arguments
├── gclient                     Chromium checkout configuration template
└── TODO.md                     repository work notes
```

## Reading paths

- For browser behavior, start at the relevant source and `docs/README.md`, then
  follow component-specific documentation.
- For builds, start at `docs/BUILDING.md` or the matching platform guide. The
  build guides describe Chromium checkout/sync, Thorium setup and build steps.
- For governance, start at root `AGENTS.md`, then `docs/CURRENT_TASK.md` and the
  active governance owners it names. Do not infer browser behavior from copied
  docs-first protocol examples.

## Task archive and decision records

The `docs/finished/` collection uses `YYYY-MM-DD_task-slug.md`; no TASK_ID is
assigned or required. Collection guides under `backlog/`, `paused/`, `finished/`
and `adr/` define their indexes and applicability. Imported historical entries
are not automatically current browser-repository authority.
