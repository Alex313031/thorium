# Build Thorium on Linux

<img src="https://github.com/Alex313031/thorium/blob/main/logos/NEW/build_light.svg#gh-dark-mode-only" alt="Build Thorium" width="48"> <img src="https://github.com/Alex313031/thorium/blob/main/logos/NEW/build_dark.svg#gh-light-mode-only" alt="Build Thorium" width="48">

This guide covers the repository's supported Linux workflow. See the
[Windows](BUILDING_WIN.md), [macOS](BUILDING_MAC.md), [Windows cross-build](BUILDING_WIN_CROSS.md),
and [ARM/Android](../arm/README.md) guides for other targets.

## Requirements

- A 64-bit Linux host with enough memory and disk space for a Chromium build.
- Git and Python 3.11 or newer.
- A supported Chromium build distribution and its build dependencies.

Chromium's current requirements are authoritative:

- [Linux build instructions](https://chromium.googlesource.com/chromium/src/+/main/docs/linux/build_instructions.md)
- [Linux build dependencies](https://chromium.googlesource.com/chromium/src/+/main/build/install-build-deps.py)

Large builds may require a higher open-file limit. Inspect it with `ulimit -Sn`
and `ulimit -Hn`; raise it only within limits allowed by the host.

## Paths and environment

By default the Python tools use:

```text
Thorium:     the repository containing the scripts
Chromium:    ~/chromium/src
depot_tools: PATH lookup, then ~/depot_tools
Output:      ~/chromium/src/out/thorium
```

Override these defaults when needed:

```shell
export THOR_DIR=/path/to/thorium
export CR_DIR=/path/to/chromium/src
export DEPOT_TOOLS_DIR=/path/to/depot_tools
export PATH="$PATH:$DEPOT_TOOLS_DIR"
```

Use absolute paths. The scripts also accept explicit path options shown by
`--help`.

Checkout paths are shared by setup, build, maintenance and patch tools.
Explicit path arguments take precedence over environment variables. Thorium
uses `THOR_DIR` or the repository containing the scripts. Chromium checks
`CR_DIR`, `CR_SRC_DIR`, `CHROMIUM_SRC` and `CHROMIUM_SRC_DIR` in that order, then
uses `~/chromium/src` (`C:\src\chromium\src` on Windows). Paths expand environment
variables and `~`; they do not depend on the caller's working directory unless
you supply a relative path.

The macOS icon builder follows these rules as well; its Thorium path option is
`--repo-root`. Depot_tools lookup is shared by bootstrap, sync and reset tools:
`--depot-tools`, then `DEPOT_TOOLS_DIR`, then the `gclient` location in `PATH`,
then `~/depot_tools` (`C:\src\depot_tools` on Windows).

Release and debug builds preserve a custom `NINJA_STATUS` environment variable.
If unset, both use Thorium's progress format. Both remove `GOPATH` and `GOROOT`
from the build subprocess environment so Chromium uses its bundled Go toolchain;
importing the build helpers does not modify the caller's environment.

## Create or validate the checkout

Clone Thorium, then run its bootstrap helper:

```shell
git clone --recursive https://github.com/Alex313031/thorium.git ~/thorium
cd ~/thorium
python3 get_repo.py
```

On Debian-derived Linux systems, `get_repo.py` can install Chromium build
dependencies through `sudo`. Pass `--skip-build-deps` to manage them yourself.
It also creates or validates the Chromium checkout, prepares depot_tools, and
enables `checkout_pgo_profiles` in the Chromium solution's `.gclient` entry.

Review `python3 get_repo.py --help` before using `--sync-existing` or
`--recover-incomplete`; recovery may reset checkout state.

### Download only the pinned revision

`get_repo.py` also installs depot_tools and build dependencies. When those are
already present, `version.py --download` creates the Chromium checkout on its
own and fetches only the revision Thorium is pinned to, with no Git history:

```shell
python3 version.py --download
```

This writes `~/chromium/.gclient` from the repository's [`gclient`](../gclient)
template, replacing `target_os` with the host operating system so hooks skip
dependencies for platforms you are not building. It then fetches the single
pinned Chromium commit, runs `gclient sync --no-history`, runs hooks, and
installs the Linux sysroots, leaving the tree ready for `setup.py`. A
single-revision checkout is a fraction of the size of one with full history,
which is enough to build one Thorium release.

`trunk.py --download` does the same without the sysroot step, and takes
`--revision` for any tag, branch, or commit:

```shell
python3 trunk.py --download --revision main          # tip-of-tree instead
```

Both accept `--target-os` and `--full-history`:

```shell
python3 version.py --download --target-os linux,win  # cross-build dependencies
python3 version.py --download --full-history         # complete Git history
```

Pass `--target-os` for every platform you intend to build; the host operating
system is always included. The [Windows cross-build guide](BUILDING_WIN_CROSS.md)
needs `--target-os linux,win`.

`--download` only ever writes into an empty directory. It aborts without
printing or touching anything if `--chromium-src` is a non-empty directory, if
a `.gclient` already exists beside it, or if the path does not end in `src`, so
it cannot overwrite a checkout. A download that fails partway is not
resumable; remove both paths it names before retrying.

## Select the Thorium revision

From the Thorium checkout:

```shell
python3 version.py
python3 setup.py
```

`version.py` force-checks out the Chromium tag pinned by Thorium, removes
untracked files from Chromium, synchronizes dependencies, and runs hooks.
Before synchronization, both `version.py` and `trunk.py` quit unfinished Git
rebases and detach dependency checkouts so switching between release and trunk
revisions does not rebase local branches. Local branch refs are retained;
unfinished rebase state and tracked edits are discarded.

Git skips uninitialized Widevine submodules during cleanup. Both scripts
remove files there only when their contents match Thorium's `src` or `arm`
overlays. This works even after `out/thorium` has been removed. Extra files
and locally modified copies inside those directories are preserved.

`setup.py` then copies Thorium overlays, applies the ordered patch series, and
merges GRD/XTB translations. Do not run either command over Chromium work you
need to preserve.

Use the default setup for desktop, Android, macOS, Windows ARM64 and ChromeOS.
Only source changes specific to Raspberry Pi, SSE2 or legacy Windows need flags.
Choose one command:

```shell
python3 setup.py
python3 setup.py --raspi
python3 setup.py --sse2
python3 setup.py --windows-legacy
python3 setup.py --windows-legacy --sse2
```

`--raspi` (also `--arm64`) and `--sse2` are mutually exclusive;
`--windows-legacy` can be used alone or with `--sse2`. Use `--chromium-src PATH`
and `--thorium-root PATH` to override the checkout locations.
The former `--avx512`, `--avx2`, `--sse4`, `--sse3`, `--mac`/`--macos`, `--woa`,
`--android` and `--cros` options have been removed. Choose the platform, CPU and
SIMD profile in `args.gn`; setup does not install that file.
SIMD compatibility is documented in [the release guide](ABOUT_RELEASES.md).
All Linux setup profiles use the shared launcher maintained by
[`thorium-linux-installer-packaging.patch`](../other/thorium-linux-installer-packaging.patch).
Linux package filenames and launcher SIMD labels follow the actual
`thorium_x86_profile` GN setting. ARM64 builds receive an `arm64` launcher label
from the target architecture.

Repeating `setup.py` with the same profile is supported. Before switching to a
different profile, run `version.py` to restore the pinned clean Chromium tree;
this is required in particular for profiles that select conditional patches,
such as `--raspi`, `--sse2`, and `--windows-legacy`. The setup ownership manifest
can clean files copied by an earlier run, but it intentionally does not attempt
to reverse an already applied conditional patch series.

## Configure GN

Change to Chromium and create the output directory:

```shell
cd "$CR_DIR"
gn args out/thorium
```

Start with [`args.gn`](../args.gn), or use the matching platform/variant file
under `other/`, `arm/`, or `infra/DEBUG/`. Do not combine unrelated profiles.
Inspect the effective configuration with:

```shell
gn args out/thorium --list
gn ls out/thorium
```

See [Thorium GN arguments](ABOUT_GN_ARGS.md) for project-specific policy.

## Build

Run the unified build entry point from Thorium:

```shell
cd "$THOR_DIR"
python3 build.py --expect-os linux --expect-cpu x64
```

Linux builds run separate phases for `thorium`, the DEB package, and the
RPM package. Separate phases intentionally reduce the chance that one packaging
failure hides another target's result. Useful alternatives include:

```shell
python3 build.py --dry-run --expect-os linux --expect-cpu x64
python3 build.py --no-installer --expect-os linux --expect-cpu x64
python3 build.py --target thorium_all
python3 build.py --target thorium_tools
python3 build.py -j 16
```

The packages and build products are written under `out/thorium`.

The default desktop build and `--no-installer` build only the browser.
`thorium_all` also builds optional tools; `thorium_tools` builds those tools
without requesting the browser. DEB, RPM, portable ZIP and AppImage payloads
exclude Shell, ChromeDriver, the PAK utility and the external test ClearKey CDM.
Browser DevTools, policy support, normal PAK resources and Widevine are retained.

After building `thorium_tools`, create independent Tools and Shell ZIPs with:

```shell
python3 infra/tools/package_tools.py --out-dir "$CR_DIR/out/thorium"
```

See [Tools packaging](../infra/tools/README.md) for supported architectures,
runtime dependencies and output names. Android keeps its existing separate
browser, Shell and WebView APKs; ChromeOS keeps its existing build targets.

## Maintenance and cleanup

Without `--download`, `trunk.py` resets an existing Chromium checkout to
upstream tip-of-tree, deletes untracked files, synchronizes dependencies, and
runs hooks. It is a destructive maintenance tool, not a required step before
every release build:

```shell
python3 trunk.py
python3 trunk.py --revision 156.0.8078.80   # or any tag, branch, or commit
```

`version.py` should be run afterward to return to Thorium's pinned Chromium
revision.

Both `trunk.py` and `version.py` detect a checkout that was created without
full Git history. In that case they fetch only the revision they need, and
`gclient sync` runs with `--no-history` rather than the `--with_branch_heads`
and `--with_tags` refspecs that would download the history such a checkout
exists to avoid. `git rebase-update` is also skipped, as it has no history to
rebase onto. Checkouts with full history keep their previous behaviour.

To preview or perform cleanup of `out/thorium` and downloaded PGO
profiles:

```shell
python3 clean.py --dry-run
python3 clean.py
```

Both operations can destroy local work or build output. Commit or back up
anything important first.

For an individual Ninja target, use `build.py --target LABEL`; direct
`autoninja -C out/thorium LABEL` remains available for advanced development.

<img src="https://github.com/Alex313031/thorium/blob/main/logos/STAGING/Thorium90_504.jpg" alt="Thorium 90" width="200">
