# Rebasing Thorium

Thorium is maintained as ordered patches plus a small source overlay. The
Chromium worktree is a disposable application target; patch ownership remains
in this repository.

## Sources of truth

- `patch_scripts/series/series`: authoritative patch order and conditions.
- `other/**/*.patch`: feature and platform patches.
- `src/`: artwork, bundled binary resources and maintained data such as
  `AUTHORS.txt`. Source-code additions belong in the owning feature patch.
- [`infra/resource_aliases.json`](../infra/resource_aliases.json): shared artwork
  sources and their additional Chromium resource paths, all relative to `src/`.
- `patch_scripts/grd_rebase/config/`: string ownership and translation data.
- [`PATCHES.md`](PATCHES.md): reviewer-facing mirror of the active series.

Do not fix a patch conflict only in the Chromium worktree. Refresh the owning
patch so the change survives the next setup.

The two `chrome/browser/thorium_flag_*.h` files are owned by
[`thorium-flags-registration.patch`](../other/thorium-flags-registration.patch),
including their GN entries and includes. They are no longer setup overlays.
Keep overlay documentation in `docs/`, as with [network-error resources](NETERROR.md),
so it does not replace Chromium's component documentation.

For switchable icons, keep Chromium's original asset and register a separate
Thorium variant. Choose between them at runtime; replacing the original file
would prevent the disable switch from restoring it. Product logos and platform
branding remain overlays. macOS icon-generation inputs remain in `src/` even
when a small supporting JSON file matches upstream.

The media-session incognito thumbnail and clear-browsing-data dialog artwork
use separate `*_thorium.png` files and GRIT IDs. Their callers select Chromium's
original images when `--disable-thorium-icons` is present; the enterprise
isolated-mode illustration is unchanged. Setup restores the four former PNG
overlay paths from Chromium before applying the patches.

The same flag is available in the Android browser. Its incognito page selects
between Chromium's original `incognito_splash.png` and the five density variants
of `incognito_splash_thorium.png`. The Thorium variant keeps its artwork colors;
the Chromium variant retains the upstream incognito tint. Setup restores all
five former overlay paths before applying patches.

Android payment warnings keep Chromium's vector shape. Their Thorium yellow
(`#FBBC04`) is selected at the caller's tint step, where it actually takes
effect; disabling Thorium icons restores Chromium's semantic error color.
This behavior belongs to `disable-thorium-icons.patch`. Do not reintroduce the
old fill-color override in `android-thorium-branding.patch`, since the caller
would overwrite it when tinting the drawable.

The crashed-tab and flags-page favicons, crashed WebView bitmap, and generic
network-error icon also use separate `*_thorium.png` files. Browser and renderer
callers honor `--disable-thorium-icons`; the renderer launch allowlist propagates
the switch. The network-error HTML embeds both image variants and selects the
matching CSS class on initial load and DNS-probe updates. Setup restores their
ten former overlay paths from Chromium.

The two `components/resources/default_*_percent/crash/legacy/sadtab.png`
overlays are retired: M160 only consumes them on iOS, which Thorium does not
build. Setup restores Chromium's files; its iOS resource declaration remains.

`os_system_app_icon.svg` no longer has a Thorium overlay: M160 only registers
it for ChromeOS and has no page or system-app consumer. Its upstream resource
and ChromeOS GN registration remain available. `os_flags_app_icon.svg` is still
used by the ChromeOS flags page and remains a Thorium overlay.

Identical artwork has one physical source in `src/`. Each key in the resource
alias manifest names that source; its list contains the additional destination
paths. `setup.py` copies these aliases during build preparation and includes
them in its ownership manifest. Edit the canonical source and rerun setup before
building; do not add physical overlay files at alias paths. Chromium still sees
the same platform, DPI and namespace-specific resource names and bytes, including
the paths used by `--disable-thorium-icons`.

Linux 200% `product_logo_16.png` and `product_logo_32.png` aliases use the
existing 32px and 64px sources, avoiding GRIT's 100% image fallback.

The macOS icon generator and its CI artifact export expand the same aliases into
temporary resource trees. Do not invoke `actool` directly on the incomplete
overlay catalog; follow the [icon generation guide](../logos/NEW/mac/gen/README.md).

When retiring an overlay, setup's ownership manifest removes its old untracked
copy or restores a tracked Chromium file from `HEAD` before applying patches.
Update Windows REWORK states and accepted previous-output hashes when patch
ownership changes or an old overlay must return to its Chromium input.

## Prepare a clean Chromium baseline

Commit or back up work first. `version.py` force-checks out Thorium's pinned
Chromium tag, deletes untracked Chromium files, synchronizes dependencies, and
runs hooks:

```shell
python3 version.py
```

This works on a checkout created without full Git history: the pinned tag is
fetched on demand, so rebasing patches does not require the full Chromium
history. `version.py --download` creates such a checkout from nothing; see
[the build guide](BUILDING.md#download-only-the-pinned-revision).

Use `trunk.py` without `--download` only when intentionally auditing
tip-of-tree. It is similarly destructive and should normally be followed by
`version.py` before refreshing release patches.

## Check or apply the series

Dry-run the normal series without changing Chromium:

```shell
python3 patch_scripts/series/apply_series.py \
  --source-tree /path/to/chromium/src
```

Apply it only to a disposable clean worktree:

```shell
python3 patch_scripts/series/apply_series.py \
  --source-tree /path/to/chromium/src --apply
```

Conditional entries use `--condition`, for example `--condition raspi` or
`--condition sse2`.

## Refresh patches

`refresh_series.py` uses temporary Git indexes and does not modify Chromium's
real worktree or index. To audit every entry, including every conditional
variant, run:

```shell
python3 patch_scripts/series/refresh_series.py \
  --source-tree /path/to/chromium/src --all-conditions
```

`--all-conditions` is a dry-run-only audit mode and cannot be combined with
`--write`. After reviewing the reported ownership and drift, refresh the
unconditional series separately:

```shell
python3 patch_scripts/series/refresh_series.py \
  --source-tree /path/to/chromium/src --write
```

Then refresh each conditional variant in its own run. The current series uses
the `sse2` and `raspi` conditions. These runs only export and update the selected
variant patches. Earlier base patches in the same Git repositories are applied
in ordered batches as context; unrelated repositories and patches after the
last target in each repository are skipped. Use the unconditional or
`--all-conditions` run above to check the full base series:

```shell
python3 patch_scripts/series/refresh_series.py \
  --source-tree /path/to/chromium/src --condition sse2 --write

python3 patch_scripts/series/refresh_series.py \
  --source-tree /path/to/chromium/src --condition raspi --write
```

Refresh failures usually indicate an obsolete context, an ordering dependency,
or responsibility that has drifted into another patch. Resolve ownership
before weakening context merely to make a patch apply.

## Strings and translations

User-facing strings should enter Chromium's GRIT flow. Feature patches own
their GRD/GRDP message declarations; translation additions and migration
metadata are maintained under `patch_scripts/grd_rebase/config`.

When message declarations change:

1. update `feature_patch_message_ownership.csv`;
2. update the message and file allowlists where required;
3. keep additions grouped by owning patch in the normalized TSV inventory;
4. provide all 81 supported locales for a new user-facing message unless the
   source has a documented narrower platform scope;
5. run the GRD synchronization and XTB merge in dry-run mode;
6. inspect missing/conflict reports before writing anything.

The detailed commands, data format, and current validation totals are in
[`patch_scripts/grd_rebase/README.md`](../patch_scripts/grd_rebase/README.md).
`setup.py` runs the non-dry-run synchronization after applying the series.

## Review checklist

- Every `other/**/*.patch` is represented in `series` or intentionally
  documented as inactive.
- Patch ordering comments and `PATCHES.md` match the series.
- Conditional patches were checked under every applicable condition.
- `git diff --check` reports no whitespace errors.
- New overlay files have real build, GRIT, packaging, or runtime references.
- Desktop, Android, ARM, macOS, Windows, and Linux conditionals do not leak
  unsupported flags or files into another platform.
- New user-visible strings have ownership and locale coverage.
- Copyright and third-party license text is preserved.

Compilation and tests are separate from patch refresh. Choose verification in
proportion to the affected platform and risk.
