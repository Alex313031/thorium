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

Use `d138ca63b4.zip` for both presets. It includes the MSVC v142 static
release libraries and the SDK 22621 static UCRT for both architectures.
Chromium uses its pinned Clang and SDK 28000 headers. The stock M159 runtime
imports synchronization functions missing from XP, including `AcquireSRWLockExclusive`.
[Upstream toolchain notes](https://github.com/e3kskoy7wqk/Chromium-for-windows-7-REWORK/issues/37)

If you already have the archive, set `archive="$HOME/chromium/win/d138ca63b4.zip"`
and continue to [Activate the archive](#activate-the-archive).

### Generate the archive

Run these commands from the Thorium repository in WSL with Python 3, Info-ZIP
and [xwin 0.10.0](https://github.com/Jake-Shadle/xwin/releases/tag/0.10.0).
Set `base` to the existing M159 depot_tools ZIP and keep the generated ZIP
and its SHA-256 for repeat builds.

```bash
base="$HOME/chromium/win/8254f4cd2f.zip"
cache="${XDG_CACHE_HOME:-$HOME/.cache}/thorium-win-toolchain"
xwin --arch x86,x86_64 --manifest-version 17 --crt-version 14.29.16.11 \
  --sdk-version 10.0.22621 --cache-dir "$cache/packages-17" \
  splat --output "$cache/v142-22621-x86-x64"
archive=$(python3 other/rework-windows/package_x86_toolchain.py \
  --arch both --base "$base" --xwin-splat "$cache/v142-22621-x86-x64" \
  --output-dir "$(dirname "$base")")
sha256sum "$archive"
```

### Activate the archive

Set `CR_DIR` to the Chromium source directory used for REWORK. The update
writes `build/win_toolchain.json` in that checkout. Use separate checkouts
when building regular and REWORK releases in parallel.

```bash
export DEPOT_TOOLS_WIN_TOOLCHAIN=1
export DEPOT_TOOLS_WIN_TOOLCHAIN_BASE_URL="$(dirname "$archive")"
export GYP_MSVS_HASH_3bfcb536c8="$(basename "$archive" .zip)"
cd "$CR_DIR"
python3 build/vs_toolchain.py update --force
```

## Installer verification

The table covers the `159.0.8154.36` REWORK mini installer linked without a browser payload.
The checks include ordinary and delay-loaded imports.

| Target and profile | Reference DLLs | Result with the combined toolchain |
| --- | --- | --- |
| x86 SSE2, PE subsystem 5.01 | Windows XP SP3 x86 | All 131 named imports are present. |
| x64 SSE3, PE subsystem 5.02 | Windows XP Professional x64 SP2, native AMD64 DLLs | All 135 named imports across six DLLs resolve, including forwarded exports. |

Full installation and browser startup on legacy Windows still need runtime
testing.
[Microsoft XP Professional x64 SP2 reference media](https://www.microsoft.com/en-us/download/details.aspx?id=18242)

## Apply

After syncing Chromium and its pinned dependencies, run `setup.py` from the
Thorium checkout with the flags for your preset. For example, for x64 SSE3 run

```cmd
py -3.11 setup.py --thorium-root . --chromium-src D:\src\chromium\src --windows-legacy --sse3
```

Setup applies Thorium's regular patches first, then REWORK, and includes the
[Windows legacy translations](../../patch_scripts/grd_rebase/README.md). Use Chromium's
Rust toolchain or a target sysroot built with the patched Rust standard library.
To return to a regular build, use a clean checkout of the pinned Chromium revision.

The regular Thorium series supplies ANGLE's D3D9 backend and HLSL 3 support.
REWORK adds its overlay, video-texture and WGL integration on top. On an
existing M159 tree, setup recognizes earlier patch outputs
by their [recorded hashes](previous-outputs.tsv) and reapplies the current
patches to the pinned sources.

## Verify

After a Chromium point release, sync the tag in `version.py` and its pinned
dependencies. Refresh the regular Thorium patches first. From the Thorium
checkout, check the Windows file hashes with:

```cmd
python3 patch_scripts\series\refresh_rework_states.py --source-tree D:\src\chromium\src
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
