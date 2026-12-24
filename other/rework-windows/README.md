# REWORK for Thorium M159 on Windows

This optional patch series adds legacy Windows compatibility code to Thorium
on Chromium `159.0.8154.74` for x86 and x64. It uses the
[REWORK patches for Chromium 159.0.8146.0](https://github.com/e3kskoy7wqk/Chromium-for-windows-7-REWORK/tree/a76fca71dd5dd7f33eb80e4dbbee9e58de124d93/chromium-159.0.8146.0).

## Release presets for Windows XP through 8.1

Choose one preset per architecture. Use the listed flags with `setup.py` and
copy the matching GN file to the Chromium build directory as `args.gn`.

| Target Windows versions | GN preset | `setup.py` flags |
| --- | --- | --- |
| XP SP3, Vista, 7, 8, 8.1 (x86) | [x86 SSE2](../SSE2/win32_SSE2_args.gn) | `--windows-legacy --sse2` |
| XP Professional x64 SP2, Vista, 7, 8, 8.1 (x64) | [x64 SSE3](../SSE3/win64_SSE3_args.gn) | `--windows-legacy --sse3` |

SSE3 is the lowest native x64 preset. On an SSE2-only AMD64 processor, use the
x86 SSE2 build under WOW64. On CPUs with SSE4.1 or SSE4.2, the matching
SSE preset is also an option. The mini installer checks SSE support with CPUID.
For an optional x64 AVX or AVX2 build, the installer also checks that Windows
has enabled AVX register state. This requires Windows 7 SP1 or later. The
default `win_args.gn` selects AVX, and the AVX2 preset also requires FMA and F16C.
[Thorium CPU profiles](../../docs/ABOUT_RELEASES.md#x86-simd-profiles) ·
[Microsoft XState documentation](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-getenabledxstatefeatures)

## WSL toolchain for x86 and x64 release builds

Use the stock M159 depot_tools archive `8254f4cd2f.zip` and the Release
static `/MT` builds of [winwrap `45c855e`](https://github.com/Alex313031/winwrap/tree/45c855ee3ad3c67ba14defc0d62ec60ecb429da0).
Place `x86/winwrap.lib` and `x64/winwrap.lib` under
`$CR_DIR/../win/winwrap/45c855e/8254f4cd2f/`, or set `THORIUM_WINWRAP_DIR`
to the directory containing both architecture folders. To build the archives,
run the toolchain's `Windows Kits\10\bin\SetEnv.cmd` with `/x86` or `/x64`,
set `VSCMD_ARG_TGT_ARCH` to the matching `x86` or `x64`, and run
`nmake static` in the winwrap checkout.
[winwrap build instructions](https://github.com/Alex313031/winwrap/blob/45c855ee3ad3c67ba14defc0d62ec60ecb429da0/docs/BUILDING.md)

`setup.py --windows-legacy` stages both libraries under `third_party/winwrap`.
GN selects the archive for each Windows target and links its redirects before
the system import libraries. The libraries are build inputs only.

### Activate the archive

Set `CR_DIR` to the Chromium source directory used for REWORK. The update
writes `build/win_toolchain.json` in that checkout. Use separate checkouts
when building regular and REWORK releases in parallel.

```bash
archive="$HOME/chromium/win/8254f4cd2f.zip"
export DEPOT_TOOLS_WIN_TOOLCHAIN=1
export DEPOT_TOOLS_WIN_TOOLCHAIN_BASE_URL="$(dirname "$archive")"
export GYP_MSVS_HASH_3bfcb536c8="$(basename "$archive" .zip)"
cd "$CR_DIR"
python3 build/vs_toolchain.py update --force
```

## Apply

After syncing Chromium and its pinned dependencies, run `setup.py` from the
Thorium checkout with the flags for your preset. For example, for x64 SSE3 run

```cmd
py -3.11 setup.py --thorium-root . --chromium-src D:\src\chromium\src --windows-legacy --sse3
```

Setup applies Thorium's regular patches first, then REWORK, and includes the
[Windows legacy translations](../../patch_scripts/grd_rebase/README.md).
With Chromium's pinned Rust toolchain, setup prepares a private source tree
under `third_party/thorium_legacy_rust/library` for the Windows x86 and x64
`std` and `windows_link` targets. The packaged sources stay unchanged.
If an older REWORK build modified `third_party/rust-toolchain`, restore the
pinned package before running setup. Host tools keep using the original sources.
To return to a regular build, use a clean checkout of the pinned Chromium revision.

The regular Thorium series supplies ANGLE's D3D9 backend and HLSL 3 support,
including the fix that preserves staging pixels when recreating D3D9Ex
textures without render-target storage. REWORK adds its overlay, video-texture
and WGL integration on top. On an existing M159 tree, setup recognizes earlier
patch outputs by their [recorded hashes](previous-outputs.tsv) and reapplies
the current patches to the pinned sources.

## Verify

For each shipped EXE and DLL, run winwrap's `tools/check_imports.py` with
`--min-os 5.01` for x86 or `--min-os 5.02` for x64. It checks the PE subsystem
version and the API redirects covered by winwrap. Full installation and browser
startup on legacy Windows still need runtime testing.

After a Chromium point release, sync the tag in `version.py` and its pinned
dependencies. Refresh the regular Thorium patches first. From the Thorium
checkout, check the Windows file hashes using the same Chromium source path
as `refresh_series.py`. To select a different checkout, pass `--source-tree PATH`.

```cmd
python3 patch_scripts\series\refresh_rework_states.py
```

This replays the SSE3 and SSE2 series from Git objects, the Thorium overlays
and the installed Rust sysroot in temporary directories. It runs the setup
translation checks and reports stale manifests with a nonzero exit code.
Once both profiles replay successfully, add `--write` to refresh
[`file-states.tsv`](file-states.tsv) and [`setup-outputs.tsv`](setup-outputs.tsv).
Run the check again to verify the result.

If a patch fails, review its changes against the new sources. After adapting
a donor patch, record its raw file SHA-256 in `series.tsv` under `patch_sha256`,
mark the row `adapted`, and keep the original donor's `upstream_sha256`.
For a changed repair input, review the preimage reported for that file in
`rework.py`. [`previous-outputs.tsv`](previous-outputs.tsv) records previously
published outputs that setup can recover from the pinned sources.

To check both patch series, use a Chromium tree with the Thorium overlays
already in place. For a SIMD build, add the matching condition, such as
`--condition sse2`.

```cmd
py -3.11 patch_scripts\series\apply_series.py --thorium-root . --source-tree D:\src\chromium\src --condition windows-legacy
```

To compare the local patches with the pinned upstream release, run the audit
against the directory containing `commit_hashes.txt` and the original `.diff` files.

```cmd
py -3.11 patch_scripts\series\audit_rework.py D:\path\to\REWORK\chromium-159.0.8146.0
```

Patch order, hashes and reasons for adaptations or exclusions are recorded in
[series.tsv](series.tsv). The [localization patch](repairs/windows-localization.diff)
updates the Control Panel display name and XP locale fallback after REWORK.
The [Windows language and font patch](repairs/windows-locale-consumers.diff)
shares XP locale lookup across the browser, Blink and accessibility, selects the
localized tooltip font, and supports localized installer dialogs on XP.
The [runtime locale patch](repairs/windows-locale-runtime.diff) handles XP
installer language fallback, speech voice languages, ICU regional formats,
and locale enumeration. The [Windows locale integration patch](repairs/windows-locale-integration.diff)
connects the captions subpage on Windows before 10, preserves localized file
dialog titles, handles unknown XP locales, and samples CPU usage on XP
without relying on localized counter names.
