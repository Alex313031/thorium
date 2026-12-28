# macOS application icon generation <img src="https://github.com/Alex313031/thorium/blob/main/logos/NEW/mac/icon_2048px.png" alt="Thorium for macOS" width="48">

Thorium uses Apple's macOS 26 layered icon format. The authoritative layered
application-icon sources are checked in under
[`AppIcon.icon`](../../../../src/chrome/app/theme/chromium/mac/AppIcon.icon/).
The compatibility `app.icns` is generated from the same layers and is not a
separately maintained design.

## Requirements

Generation must run on macOS with:

- Python 3.11 or newer;
- Xcode 26 or newer, including `xcrun`, `actool`, and `iconutil`;
- ImageMagick;
- `rsvg-convert` from librsvg.

Install the Homebrew dependencies with:

```shell
brew install imagemagick librsvg
```

## Generate locally

By default, the script reads `mac_deployment_target` from
`build/config/mac/mac_sdk.gni` in the Chromium checkout selected by the shared
[path rules](../../../../docs/BUILDING.md#paths-and-environment): `CR_DIR`,
`CR_SRC_DIR`, `CHROMIUM_SRC`, `CHROMIUM_SRC_DIR`, then `~/chromium/src`.
`--chromium-src` overrides these defaults. `--repo-root` selects Thorium;
otherwise the script uses `THOR_DIR` or its own repository.

```shell
CR_DIR=/path/to/chromium/src \
  python3 logos/NEW/mac/gen/build_app_icon.py
```

The Chromium checkout can also be passed explicitly:

```shell
python3 logos/NEW/mac/gen/build_app_icon.py \
  --chromium-src /path/to/chromium/src
```

When no Chromium checkout is available, provide the deployment target
explicitly. The value must match the Chromium branch being packaged:

```shell
python3 logos/NEW/mac/gen/build_app_icon.py \
  --minimum-deployment-target 12.0
```

Run `python3 logos/NEW/mac/gen/build_app_icon.py --help` for the complete
interface.

## Inputs and outputs

Authoritative inputs:

```text
src/chrome/app/theme/chromium/mac/AppIcon.icon/
src/chrome/app/theme/chromium/mac/Assets.xcassets/
src/chrome/app/theme/chromium/product_logo_256.png
infra/resource_aliases.json
```

The 256px document badge shares the canonical `src/.../product_logo_256.png`
through [`resource_aliases.json`](../../../../infra/resource_aliases.json).
The 512px badge remains in `Assets.xcassets/Icon.iconset`. The generator stages
the catalog and layered icon in a temporary directory, expands the shared
resource aliases, then runs `actool` on that complete input tree. Do not restore
a duplicate 256px PNG in the overlay catalog.

Each badge has one canonical PNG under `src/`. The `DOCUMENT_BADGES` entries in
[`build_app_icon.py`](build_app_icon.py) record the source path, staged catalog
path, and fixed SHA-256 digest of each reviewed Thorium image. The generator
checks both the source and the staged file against that digest. Replacing both
with the same incorrect image still fails validation.

For an intentional PNG change, review the canonical image and update its
`DOCUMENT_BADGES` digest in the same change. The digest covers the complete PNG,
including metadata. Regenerate and review `Assets.car` and `app.icns` using the
workflow below. The CI workflow runs the same generator and uses the same alias
expansion when exporting `DocumentBadge.iconset`.

Generated build resources, which must be reviewed and committed together:

```text
src/chrome/app/theme/chromium/mac/Assets.car
src/chrome/app/theme/chromium/mac/app.icns
```

`Assets.car` provides the layered application icon on macOS 26 and later. Its
`Icon` asset is the Thorium document badge used for associated file types.
`app.icns` remains required by macOS 12–25 and Chromium components that still
consume ICNS resources.

Compatibility PNGs, layer renders, `.new` and `.previous` files, and the lock
and transaction journal are temporary implementation details and must not be
committed. The script publishes `Assets.car` and `app.icns` as one transaction,
rejects concurrent generation, and recovers an interrupted transaction on the
next run.

## Generate with GitHub Actions

Without a Mac, run the
[`Generate macOS app icon`](../../../../.github/workflows/generate-macos-app-icon.yml)
workflow manually. GitHub normally lists a manually dispatched workflow only
after its workflow file exists on the repository's default branch. In the
Actions page, choose the branch containing the icon sources from the **Run
workflow** branch selector.

The workflow uses a fixed `MACOSX_DEPLOYMENT_TARGET` because it does not check
out Chromium. Synchronize that value with
`build/config/mac/mac_sdk.gni` whenever the Chromium branch changes.

Download the `thorium-macos-app-icon` artifact. It contains:

```text
Assets.car
app.icns
Thorium.iconset/
DocumentBadge.iconset/
Assets.car.info.json
SHA256SUMS
file-info.txt
tool-versions.txt
```

## Review the artifact

Before publishing the generated resources:

- inspect every size in `Thorium.iconset` for clipping, blur, incorrect
  padding, or layer-composition errors;
- confirm `DocumentBadge.iconset` contains only the transparent Thorium
  roundel, not a complete paper-shaped document icon;
- inspect `Assets.car.info.json` for the expected application-icon and `Icon`
  assets;
- compare `SHA256SUMS`, `file-info.txt`, and `tool-versions.txt` with the
  workflow run;
- copy only `Assets.car` and `app.icns` into
  `src/chrome/app/theme/chromium/mac/` and commit them together with any changed
  source assets.

The diagnostic files and extracted iconsets are review artifacts and are not
Chromium build inputs.

<img src="https://github.com/Alex313031/thorium/blob/main/logos/STAGING/apple.png" alt="Apple" width="200">
