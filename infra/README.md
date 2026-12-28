# Thorium infrastructure <img src="https://github.com/Alex313031/thorium/blob/main/logos/NEW/build_light.svg#gh-dark-mode-only" alt="Build Thorium" width="48"> <img src="https://github.com/Alex313031/thorium/blob/main/logos/NEW/build_dark.svg#gh-light-mode-only" alt="Build Thorium" width="48">

This directory contains Thorium development tools, diagnostic configurations,
standalone packaging resources, and supporting metadata. Platform build
instructions are maintained in the
[`docs`](../docs/README.md) directory rather than duplicated here.

## Primary tools

- [`APPIMAGE`](APPIMAGE/README.md) builds and extracts Linux AppImages from a
  Thorium DEB.
- [`DEBUG`](DEBUG/README.md) contains true Debug and Release diagnostic GN
  configurations, `build_debug.py`, and the Thorium UI Debug Shell resources.
- [`portable`](portable/README.md) creates Linux and Windows portable ZIP
  archives from existing release packages.
- [`tools`](tools/README.md) creates independent desktop Tools and Shell ZIPs
  from an existing Windows/Linux/macOS `thorium_tools` build and available,
  verified native PAK prebuilts.
- [`macos/package_dmg.py`](macos/package_dmg.py) safely extracts macOS
  application archives and validates complete Mach-O and mounted-DMG payloads
  for the online packaging workflow.
- [`woa`](woa/README.md) validates a Windows ARM64 mini installer on a native
  GitHub-hosted ARM64 runner, independently of the build host.
- [`build_llvm.py`](build_llvm.py) builds LLVM/Clang, LLD, and Polly on x86-64
  Linux using the supplied RobRich999 script with Thorium checkout selection.

The Python tools require Python 3.11 or newer. Their `--help` output is the
authoritative command-line reference.

Shared Python helpers live in [`paths.py`](paths.py) for checkout and
depot_tools paths, and [`build_tools.py`](build_tools.py) for GN queries,
command invocation and Ninja environment settings. Import these modules
directly when adding a build or maintenance entry point.

## Optimized LLVM build

After syncing Chromium, preview the build settings:

```shell
python3 infra/build_llvm.py --chromium-src /path/to/chromium/src --dry-run
```

Omit `--dry-run` to build. The script accepts `--compiler clang` (default)
or `--compiler gcc`, `--ccache`, `--skip-checkout`, and `--archive-out DIR`.
Relative archive directories are resolved from the caller's working directory.
`--chromium-src` selects the checkout using the shared
[path rules](../docs/BUILDING.md#paths-and-environment). Use `--help` to see all
options.

This script is based on RobRich999's supplied `LLVM_Optimized_AVX2/build.py`,
with path selection and dry-run support added for use from the Thorium repository.
It uses the system compiler in `/usr/bin`, CMake, Ninja, `numactl`, and the
gclient-managed amd64 Debian sysroot. Enabling
`--ccache` also requires ccache. It synchronizes Chromium's baseline toolchain
into a temporary directory,
checks out the LLVM revision selected by `tools/clang/scripts/update.py`, and
builds its own zlib, zstd, and libxml2 dependencies. `--skip-checkout` preserves
only the LLVM source checkout; baseline toolchain synchronization still runs.

This builder enables only LLVM's X86 backend and uses `-march=native`, so the
resulting tools target the build host's CPU capabilities. Clang builds enable
ThinLTO. The former bootstrap, PGO, BOLT, and force-head command-line options
are no longer supported. Installation uses `DESTDIR` staging while retaining
the final install prefix. Windows compiler-rt files and the CFI ignorelist are
copied from the synchronized baseline, falling back to the installed toolchain
when absent only if its Clang package revision matches the baseline, including
the package subrevision. Target OS entries in the revision marker do not affect
that comparison. Missing or unreadable markers are not eligible for fallback.
Revision metadata comes from the new baseline. Legacy loose recovery files are
left intact and are not used automatically because their version provenance
cannot be established.

The existing toolchain remains available during compilation. After the new
installation passes validation, the script swaps directories and removes the
previous installation. A failed swap restores the previous directory; if
restoration fails, it remains at `Release+Asserts.thorium-previous` for recovery
on the next run. Concurrent runs against the same checkout are rejected.
Staging needs additional disk space for the baseline package and new installation.
After successful toolchain replacement, `third_party/llvm-deps-src` is removed
before optional archiving. Build or replacement failures retain these dependency
sources for diagnosis.

Archives are written to a temporary location and published only after `tar`
succeeds. An archive failure returns a nonzero status and preserves any existing
archive; the newly installed toolchain remains installed. Archive output must
be outside the toolchain directory.

Chromium's original `tools/clang/scripts/build.py` remains available to its
Rust builders and other tools that import its Python helper API. The custom
builder runs directly from `infra/build_llvm.py`.

## Packaging resources

[`APPIMAGE`](APPIMAGE/README.md) and [`portable`](portable/README.md) provide
separate post-build packaging workflows.

These resources are not all invoked by the repository's main `build.py`
workflow. Review the documentation and current state of the selected packaging
target before using it for a release.

## Build configurations

Maintained release GN configurations are organized by target:

- [`args.gn`](../args.gn): Linux x64;
- [`win_args.gn`](../win_args.gn): Windows x64;
- [`other/Mac`](../other/Mac/): macOS x64 and ARM64;
- [`other/CrOS/cros_args.gn`](../other/CrOS/cros_args.gn):
  ThoriumOS/ChromiumOS;
- [`arm/android`](../arm/android/): Android x86, x64, ARM32, and ARM64;
- [`arm/raspi/raspi_args.gn`](../arm/raspi/raspi_args.gn): Raspberry Pi Linux
  ARM64;
- [`arm/win_ARM_args.gn`](../arm/win_ARM_args.gn): Windows on ARM64;
- [`DEBUG`](DEBUG/README.md): Debug, Release-with-DCHECK, and
  Release-with-symbols configurations.

See [`docs/ABOUT_GN_ARGS.md`](../docs/ABOUT_GN_ARGS.md) for current usage and
policy. Do not combine unrelated platform or SIMD profiles.

The available GN arguments, defaults, and source locations change with
Chromium. Query the configured output directory for the revision being built:

```shell
gn args out/thorium --list
```

Inspect one argument with:

```shell
gn args out/thorium --list=ARGUMENT_NAME
```

## Supporting files

- [`resource_aliases.json`](resource_aliases.json) maps shared `src/` artwork to
  additional Chromium paths. [`resource_aliases.py`](resource_aliases.py) expands
  those aliases for setup and macOS icon generation. Edit the canonical source,
  then rerun setup; see [resource ownership](../docs/REBASING.md#sources-of-truth).
- Windows `thor_ver` and version-page text are generated from the active GN
  configuration. See [product metadata](../docs/ABOUT_GN_ARGS.md#generated-product-metadata)
  for their formats and build dependencies.
- [`CHROMIUM_LICENSE`](CHROMIUM_LICENSE) records the Chromium BSD-style license
  used by Chromium-derived branding resources.
- [`DEV_CMDLINE_FLAGS.txt`](DEV_CMDLINE_FLAGS.txt) contains development and
  debugging switches. Some deliberately weaken browser security and must not
  be used for normal browsing. See
  [`docs/CMDLINE_FLAGS_LIST.md`](../docs/CMDLINE_FLAGS_LIST.md).
- [`cgpt`](cgpt) is a prebuilt x86-64 Linux ChromeOS GPT utility. Treat it as a
  platform-specific binary and verify its provenance and suitability before
  placing it in `PATH`.

## Standalone component

[`upgrader`](upgrader/) is a nested, standalone Windows upgrader source tree.
It is not currently connected to Thorium's main build or browser updater code
and should not be treated as an enabled product component.

## Related documentation

- [Documentation index](../docs/README.md)
- [Linux build guide](../docs/BUILDING.md)
- [GN argument guide](../docs/ABOUT_GN_ARGS.md)
- [Debugging infrastructure](DEBUG/README.md)
- [Windows on ARM64 smoke testing](woa/README.md)

<img src="https://github.com/Alex313031/thorium/blob/main/src/ui/webui/resources/images/infra.png" alt="Thorium infrastructure" width="200">
