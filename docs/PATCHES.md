<img src="https://github.com/Alex313031/thorium/blob/main/logos/STAGING/Thorium90_504.jpg" width="200">

## List of patches/changes/features included in Thorium <img src="https://raw.githubusercontent.com/Alex313031/thorium/main/logos/NEW/patches.png" width="32">

# Thorium Patch Inventory

This document tracks the current patch files under `other/`. The authoritative
application order is `patch_scripts/series/series`; this page mirrors that
series so reviewers can audit which patches are active and which subsystem
owns a change.

All active `other/**/*.patch` files must be represented in the series.
Conditional entries are applied only when the matching setup variant is
selected. Update this inventory whenever a patch is added, removed, renamed,
reordered, split, or assigned a new condition; do not infer application order
from this page.

## Known Origins

This table intentionally lists only patches with clear upstream, reference, or
compliance-significant origins. Patches not listed here are Thorium-maintained,
overlay-derived, or still need separate provenance review.

| Patch | Origin / reference |
| --- | --- |
| [`add-hevc-ffmpeg-decoder-parser.patch`](../other/add-hevc-ffmpeg-decoder-parser.patch) | [StaZhu/enable-chromium-hevc-hardware-decoding](https://github.com/StaZhu/enable-chromium-hevc-hardware-decoding) HEVC FFmpeg decoder/parser patch |
| [`add-ac3-eac3-ffmpeg-decoders.patch`](../other/add-ac3-eac3-ffmpeg-decoders.patch) | Thorium-maintained AC3/EAC3 FFmpeg decoder/parser/demuxer generated config overlay; applies after the HEVC FFmpeg decoder/parser patch and is relevant to bundled codec/license review |
| [`enable-hevc-ffmpeg-decoding.patch`](../other/enable-hevc-ffmpeg-decoding.patch) | [StaZhu/enable-chromium-hevc-hardware-decoding](https://github.com/StaZhu/enable-chromium-hevc-hardware-decoding) Chromium-side HEVC enablement |
| [`enable-mpeg2-ac3-eac3-decoding.patch`](../other/enable-mpeg2-ac3-eac3-decoding.patch) | MPEG2/AC3/EAC3 codec enablement derived from Chromium/Electron codec patch references, including [Muril-o/electron-chromium-codecs](https://github.com/Muril-o/electron-chromium-codecs); keep license review with FFmpeg changes |
| [`ffmpeg-branding.patch`](../other/ffmpeg-branding.patch) | Thorium FFmpeg branding/config patch; relevant to bundled codec/license review |
| [`widevine-cdm-support.patch`](../other/widevine-cdm-support.patch) | Widevine CDM integration and bundled-payload metadata; desktop payloads are synchronized from [StaZhu/enable-chromium-hevc-hardware-decoding](https://github.com/StaZhu/enable-chromium-hevc-hardware-decoding), ChromeOS payload provenance is tracked separately in the overlay, and redistribution requires separate Widevine license review |
| [`widevine-cdm-prebuilt-signatures.patch`](../other/widevine-cdm-prebuilt-signatures.patch) | Packages prebuilt Windows/macOS CDM signature payloads independently of genuine Widevine host verification |
| [`linux-widevine-cdm-locations.patch`](../other/linux-widevine-cdm-locations.patch) | Raspberry Pi / Linux Widevine location compatibility |
| [`raspi-netflix-chromeos-ua.patch`](../other/raspi-netflix-chromeos-ua.patch) | Raspberry Pi Netflix ChromeOS UA compatibility |
| [`disable-vulkan-gpu-log-warnings.patch`](../other/disable-vulkan-gpu-log-warnings.patch) | [RobRich999/Chromium_Clang](https://github.com/RobRich999/Chromium_Clang) Linux patch reference |
| [`v8-remove-local-sse2-override.patch`](../other/v8-remove-local-sse2-override.patch) | Removes V8's local Win32 `/arch:SSE2` override so target objects inherit Thorium's canonical x86 profile |
| [`v8-linux-snapshot-toolchain.patch`](../other/v8-linux-snapshot-toolchain.patch) | Generates Windows and macOS ARM64 snapshots with the Linux x64 ARM64 simulator toolchain, aligns snapshot/runtime V8 control-flow integrity, and keeps native Linux AVX-512 snapshot generators on Thorium's baseline host toolchain |
| [`linux-disable-custom-titlebar-default.patch`](../other/linux-disable-custom-titlebar-default.patch) | [saiarcot895/chromium-ubuntu-build](https://github.com/saiarcot895/chromium-ubuntu-build) title-bar default system patch reference |
| [`content-gpu-vaapi-libva-config.patch`](../other/content-gpu-vaapi-libva-config.patch) | Linux VAAPI/libva behavior adapted from Linux Chromium packaging patch references |
| [`thorium-sandbox-compat.patch`](../other/thorium-sandbox-compat.patch) | Chromium sandbox compatibility; related to ungoogled/inox sandbox PIE patch family |
| [`omnibox-search-engine-icon-branding.patch`](../other/omnibox-search-engine-icon-branding.patch) | [ungoogled-software/contrib](https://github.com/ungoogled-software/contrib) default search icon tweak |
| [`fix-webui-bubble-focus-after-show.patch`](../other/fix-webui-bubble-focus-after-show.patch) | Production fix from [Chromium CL 9049305, patch set 5](https://chromium-review.googlesource.com/c/chromium/src/+/9049305/5), adapted to M160's existing `Show()` path; guards focus updates after synchronous bubble closure or destruction. Related: [Thorium #1278](https://github.com/Alex313031/thorium/issues/1278). |
| [`keep-doh-enabled-on-managed-devices.patch`](../other/keep-doh-enabled-on-managed-devices.patch) | [uazo/Cromite](https://github.com/uazo/cromite) keeps DoH available unless explicitly disabled by policy, including on managed devices and systems with parental controls |
| [`reduce-doh-request-headers.patch`](../other/reduce-doh-request-headers.patch) | [uazo/Cromite](https://github.com/uazo/cromite) reduce DoH request headers patch |
| [`disable-privacy-sandbox.patch`](../other/disable-privacy-sandbox.patch) | M154 residual advertising feature defaults and attestation preload/update removal |
| [`disable-fetching-field-trials.patch`](../other/disable-fetching-field-trials.patch) | [ungoogled-chromium](https://github.com/ungoogled-software/ungoogled-chromium) / Bromite disable field-trials fetching patch |
| [`disable-encryption.patch`](../other/disable-encryption.patch) | [ungoogled-chromium-windows](https://github.com/ungoogled-software/ungoogled-chromium-windows) portable encryption/machine-id patches plus Supermium portable-profile reversion commits |
| [`enable-saving-pages-from-all-schemes.patch`](../other/enable-saving-pages-from-all-schemes.patch) | [ungoogled-chromium](https://github.com/ungoogled-software/ungoogled-chromium) enable page saving on more schemes patch |
| [`add-flag-for-close-confirmation.patch`](../other/add-flag-for-close-confirmation.patch) | [ungoogled-chromium](https://github.com/ungoogled-software/ungoogled-chromium) close confirmation flag patch |
| [`disable-qr-code-generator.patch`](../other/disable-qr-code-generator.patch) | [ungoogled-chromium](https://github.com/ungoogled-software/ungoogled-chromium) QR generator flag, adapted to preserve Chromium's `QRCodeGeneratorEnabled` enterprise-policy authority |
| [`add-flag-to-close-window-with-last-tab.patch`](../other/add-flag-to-close-window-with-last-tab.patch) | [ungoogled-chromium](https://github.com/ungoogled-software/ungoogled-chromium) close-window-with-last-tab flag patch, adapted to Thorium behavior |
| [`add-flag-to-scroll-tabs.patch`](../other/add-flag-to-scroll-tabs.patch) | [ungoogled-chromium](https://github.com/ungoogled-software/ungoogled-chromium) scroll-tabs flag patch |
| [`add-flag-for-double-click-close-tab.patch`](../other/add-flag-for-double-click-close-tab.patch) | Ported from Thorium 2024 UI patch; double-click closes tabs |
| [`add-flag-for-right-click-close-tab.patch`](../other/add-flag-for-right-click-close-tab.patch) | Ported from local `chromium-unstable` history; right-click closes tabs while Shift+right-click keeps the context menu |
| [`add-flag-for-hover-activate-tab.patch`](../other/add-flag-for-hover-activate-tab.patch) | Ported from local `chromium-unstable` history; hover-to-activate tab behavior |
| [`add-flag-for-open-bookmarks-in-new-tab.patch`](../other/add-flag-for-open-bookmarks-in-new-tab.patch) | Ported from local `chromium-unstable` history; bookmark foreground/background new-tab behavior |
| [`add-flag-for-open-omnibox-url-in-new-tab.patch`](../other/add-flag-for-open-omnibox-url-in-new-tab.patch) | Ported from local `chromium-unstable` history; omnibox foreground/background new-tab behavior |
| [`add-flag-for-incognito-themes.patch`](../other/add-flag-for-incognito-themes.patch) | Allow Incognito windows and web content to follow the browser theme color mode |
| [`add-flag-to-hide-extensions-menu.patch`](../other/add-flag-to-hide-extensions-menu.patch) | [ungoogled-chromium](https://github.com/ungoogled-software/ungoogled-chromium) hide extensions menu flag patch, adapted to Thorium flags |
| [`add-flag-to-hide-tab-close-buttons.patch`](../other/add-flag-to-hide-tab-close-buttons.patch) | [ungoogled-chromium](https://github.com/ungoogled-software/ungoogled-chromium) hide tab close buttons flag patch, adapted to Thorium flags |
| [`add-flag-for-custom-ntp.patch`](../other/add-flag-for-custom-ntp.patch) | [ungoogled-chromium](https://github.com/ungoogled-software/ungoogled-chromium) custom NTP flag patch |
| [`add-flag-for-tab-hover-cards.patch`](../other/add-flag-for-tab-hover-cards.patch) | [ungoogled-chromium](https://github.com/ungoogled-software/ungoogled-chromium) tab hover cards flag patch |
| [`add-flag-to-keep-all-history.patch`](../other/add-flag-to-keep-all-history.patch) | [ungoogled-chromium](https://github.com/ungoogled-software/ungoogled-chromium) disable local history expiration flag patch |
| [`add-flag-to-clear-data-on-exit.patch`](../other/add-flag-to-clear-data-on-exit.patch) | [ungoogled-chromium](https://github.com/ungoogled-software/ungoogled-chromium) clear-data-on-exit flag patch |
| [`disable-download-quarantine.patch`](../other/disable-download-quarantine.patch) | [ungoogled-chromium](https://github.com/ungoogled-software/ungoogled-chromium) disable download quarantine patch |
| [`notify-shell-after-download-complete.patch`](../other/notify-shell-after-download-complete.patch) | Windows shell refresh notification after completed downloads |
| [`keep-expired-flags.patch`](../other/keep-expired-flags.patch) | [ungoogled-chromium](https://github.com/ungoogled-software/ungoogled-chromium) keep expired flags patch |
| [`allow_manifest_v2_extensions.patch`](../other/allow_manifest_v2_extensions.patch) | [ungoogled-chromium](https://github.com/ungoogled-software/ungoogled-chromium) Manifest V2 extension support patch |
| [`android-extensions-support.patch`](../other/android-extensions-support.patch) | [uazo/Cromite](https://github.com/uazo/cromite) experimental Android extensions support patch |
| [`android-extensions-opt-in-ui.patch`](../other/android-extensions-opt-in-ui.patch) | Thorium Android extension opt-in instructions and disabled-state UI |
| [`enable-extension-in-incognito.patch`](../other/enable-extension-in-incognito.patch) | [uazo/Cromite](https://github.com/uazo/cromite) enable extension in incognito patch |
| [`GPC.patch`](../other/GPC.patch) | Global Privacy Control behavior adapted from privacy-focused Chromium patch references |
| [`disable-middle-click-paste-with-autoscroll.patch`](../other/disable-middle-click-paste-with-autoscroll.patch) | Thorium-maintained Linux behavior fix for disabling selection clipboard paste paths when Blink MiddleClickAutoscroll is enabled |
| [`mini_installer.patch`](../other/mini_installer.patch) | Thorium Windows mini_installer GUI, SIMD-aware naming and packaging manifest; baseline installer targets disable shared C++ modules to avoid ISA mismatches |

## Series Patches


### 05 - Child repositories and generated third_party data.

- [`add-hevc-ffmpeg-decoder-parser.patch`](../other/add-hevc-ffmpeg-decoder-parser.patch) (apply root: `third_party/ffmpeg`)
- [`add-ac3-eac3-ffmpeg-decoders.patch`](../other/add-ac3-eac3-ffmpeg-decoders.patch) (apply root: `third_party/ffmpeg`)
- [`fix-ffmpeg-android-x86-disable-hevc-nasm.patch`](../other/fix-ffmpeg-android-x86-disable-hevc-nasm.patch) (apply root: `third_party/ffmpeg`)
- [`ffmpeg-branding.patch`](../other/ffmpeg-branding.patch) (apply root: `third_party/ffmpeg`)
- [`widevine-cdm-support.patch`](../other/widevine-cdm-support.patch) (apply root: `third_party/widevine`)
- [`thorium-search-engines-data.patch`](../other/thorium-search-engines-data.patch) (apply root: `third_party/search_engines_data/resources`)
- [`zstd-clang-cl-bmi2-detection.patch`](../other/zstd-clang-cl-bmi2-detection.patch) (apply root: `third_party/zstd/src`) - Keeps clang-cl AVX2 builds on zstd's runtime BMI2 dispatch unless `-mbmi2` is explicitly enabled.
- [`v8-remove-local-sse2-override.patch`](../other/v8-remove-local-sse2-override.patch) (apply root: `v8`)
- [`v8-linux-snapshot-toolchain.patch`](../other/v8-linux-snapshot-toolchain.patch) (apply root: `v8`)
- [`angle-fallbacks-angle.patch`](../other/angle-fallbacks-angle.patch) (apply root: `third_party/angle`) — Restores ANGLE's Direct3D 9 renderer, HLSL 3.0 shader output and build wiring for Chromium `159.0.8154.36`. Reports the reason each D3D renderer failed to initialise. Preserves staging pixels when recreating D3D9Ex textures without render-target storage, avoiding a null render-target readback in regular and legacy Windows builds. On Linux, allows the OpenGL ES fallback on Intel and NVIDIA GLX drivers when desktop OpenGL is unavailable.
- [`angle-lockfree.patch`](../other/SSE2/angle-lockfree.patch) (apply root: `third_party/angle/src`; condition: `sse2`) - Fails the build if `std::atomic<uint64_t>` is not lock-free, which on 32-bit x86 needs an i586 or newer baseline for `cmpxchg8b`.

### 10 - Media, codecs, and third_party-facing browser glue.

- [`enable-hevc-ffmpeg-decoding.patch`](../other/enable-hevc-ffmpeg-decoding.patch)
- [`enable-webrtc-h265-l1t2-l1t3-by-default.patch`](../other/enable-webrtc-h265-l1t2-l1t3-by-default.patch)
- [`enable-mpeg2-ac3-eac3-decoding.patch`](../other/enable-mpeg2-ac3-eac3-decoding.patch)
- [`thorium-media-switches.patch`](../other/thorium-media-switches.patch)
- [`widevine-cdm-prebuilt-signatures.patch`](../other/widevine-cdm-prebuilt-signatures.patch)

### 20 - Product defaults, identity, resources, branding, and browser preferences.

- [`thorium-default-api-keys.patch`](../other/thorium-default-api-keys.patch)
- [`disable-fetching-field-trials.patch`](../other/disable-fetching-field-trials.patch)
- [`thorium-blink-feature-defaults.patch`](../other/thorium-blink-feature-defaults.patch)
- [`allow-webaudio-autoplay.patch`](../other/allow-webaudio-autoplay.patch)
- [`enable-saving-pages-from-all-schemes.patch`](../other/enable-saving-pages-from-all-schemes.patch)
- [`content-gpu-vaapi-libva-config.patch`](../other/content-gpu-vaapi-libva-config.patch)
- [`angle-fallbacks.patch`](../other/angle-fallbacks.patch) — Chromium side of the above: `--use-angle=d3d9`, its `chrome://flags/#use-angle` choice, and D3D9 tried automatically after D3D11 on Windows. Also lets the GPU process keep an OpenGL ES 2.0 context when ES 3.0 is unavailable (OpenGL 2.1 drivers on Linux, D3D9 on Windows) instead of falling back to software rendering.
- [`thorium-content-shell-branding.patch`](../other/thorium-content-shell-branding.patch)
- [`thorium-common-branding-paths.patch`](../other/thorium-common-branding-paths.patch)
- [`android-thorium-branding.patch`](../other/android-thorium-branding.patch) — Includes an Android themed monochrome roundel with the same bounds and center separator as the current adaptive-icon artwork, and labels System WebView as Thorium WebView. WebView application and DevTools icons reuse the Android browser artwork through [`resource_aliases.json`](../infra/resource_aliases.json); see [WebView installation requirements](../arm/android/README.md#system-webview). Switchable interface artwork and payment-warning tint are owned by `disable-thorium-icons.patch`.
- [`thorium-startup-logging.patch`](../other/thorium-startup-logging.patch)
- [`thorium-app-metadata-branding.patch`](../other/thorium-app-metadata-branding.patch)
- [`thorium-theme-resources.patch`](../other/thorium-theme-resources.patch) — Registers all eight Thorium WebUI images in M154’s theme resource map, retaining Android’s direct resource-ID access to the version-page mascot.
- [`thorium-app-vector-icons.patch`](../other/thorium-app-vector-icons.patch)
- [`preinstall-ublock-origin.patch`](../other/preinstall-ublock-origin.patch) — Bundles verified uBlock Origin 1.78.2 for offline installation in new profiles, retaining upstream's update URL. The bundled copy is exempt from the extensions page's "can't verify where this extension comes from" review, and only that copy: uBlock Origin's extension ID, installed by Thorium's preinstall provider. The malware, policy and unwanted-software checks still apply to it.
- [`bookmark-default-prefs.patch`](../other/bookmark-default-prefs.patch) — Shows the bookmarks bar always by default, through `bookmarks.bookmark_bar_visibility_state`, the setting M159 decides by. "Only show on the New Tab Page" shows the bar there also when it is empty, and the setting is never changed on the user's behalf: not to "never show" after a while, and not to "only on the New Tab Page" when the bar is used.
- [`bookmark-dialog-default-folder.patch`](../other/bookmark-dialog-default-folder.patch)
- [`increase-bookmark-open-prompt-threshold.patch`](../other/increase-bookmark-open-prompt-threshold.patch)
- [`thorium-browser-ui-default-prefs.patch`](../other/thorium-browser-ui-default-prefs.patch)
- [`tab-strip-combo-button-position.patch`](../other/tab-strip-combo-button-position.patch) — Keeps Chromium's unified horizontal tab-strip combo button on the physical right by default and provides a Thorium flag for physical-left alignment, including in RTL layouts.
- [`dom-distiller-reader-mode.patch`](../other/dom-distiller-reader-mode.patch)

### 30 - Build graph, toolchain, and platform build behavior.

- [`thorium-root-build-targets.patch`](../other/thorium-root-build-targets.patch)
- [`thorium-chrome-build-targets.patch`](../other/thorium-chrome-build-targets.patch)
- [`thorium-build-config-and-simd.patch`](../other/thorium-build-config-and-simd.patch) — Owns the shared SIMD label mapping and `//build/thorium:metadata`, which generates version-page text and Windows `thor_ver` from the active GN configuration and Chromium version.
- [`enable-xnnpack-arm-fp16-vector.patch`](../other/enable-xnnpack-arm-fp16-vector.patch)
- [`thorium-build-platform-tools.patch`](../other/thorium-build-platform-tools.patch) — Adds Linux build dependencies and adapts Windows import reordering to `thorium.exe`; uses upstream Windows toolchain selection and Apple linker argument handling. For macOS Universal apps, merges the generated Thorium metadata entry while requiring all other resource contents to match.
- [`depot-tools-package-vs2022.patch`](../other/depot-tools-package-vs2022.patch) — Applied in `third_party/depot_tools`. Lets `win_toolchain/package_from_installed.py` package Visual Studio 2022 as well as 2026 (`package_from_installed.py 2022 -w 10.0.26100.0`), picking the requested install when both are present.

### 40 - Linux/platform integration, UI debug tools, and shared resource branding.

- [`linux-disable-custom-titlebar-default.patch`](../other/linux-disable-custom-titlebar-default.patch)
- [`linux-obsolete-system-policy.patch`](../other/linux-obsolete-system-policy.patch)
- [`linux-memory-details-branding.patch`](../other/linux-memory-details-branding.patch)
- [`linux-shell-integration-branding.patch`](../other/linux-shell-integration-branding.patch)
- [`thorium-linux-installer-packaging.patch`](../other/thorium-linux-installer-packaging.patch)
  Preserves Thorium's stable DEB/RPM packaging, GN-selected libraries, resources and V8 snapshots, and M160 AppStream metainfo paths with explicit desktop launch metadata. Includes gendered locale resources, respects ICU/HiDPI/pseudolocale settings, strips shared libc++ with the target LLVM tools, scans its dependencies, excludes bundled libraries from RPM requirements and adjusts additional RPM dependencies for 32-bit targets. All Linux profiles share this patch's launcher template; GN supplies the SIMD or ARM64 label without setup overrides. Native packages share Portable's temporary-session supervisor, copied by setup, and require Python 3.8 or newer. Flatpak and Snap are unsupported and disabled by default.
- [`thorium-ui-debug-shell.patch`](../other/thorium-ui-debug-shell.patch)
- [`thorium-webui-image-resources.patch`](../other/thorium-webui-image-resources.patch)
  Legacy WebUI icon overlays use `_old.svg`; corresponding unsuffixed icons retain Chromium's rounded designs.
- [`thorium-browser-resource-branding.patch`](../other/thorium-browser-resource-branding.patch)

### 50 - UI defaults, flags, WebUI, policy, FTP, and broad UI restoration.

- [`omnibox-search-engine-icon-branding.patch`](../other/omnibox-search-engine-icon-branding.patch)
- [`relax-bad-flags-warning.patch`](../other/relax-bad-flags-warning.patch)
- [`disable-startup-warning-infobars.patch`](../other/disable-startup-warning-infobars.patch) — Removes the startup infobars for missing Google API keys, obsolete OS, "Continue where you left off" (session restore), default browser, pin to taskbar, and default PDF viewer. Security and functional infobars (bad flags, automation, unavailable encryption) stay.
- [`disable-default-browser-prompt.patch`](../other/disable-default-browser-prompt.patch)
- [`thorium-chrome-urls-page.patch`](../other/thorium-chrome-urls-page.patch)
- [`thorium-flags-registration.patch`](../other/thorium-flags-registration.patch) — Owns both `thorium_flag_*.h` source files, their GN registration and their inclusion in `about_flags.cc`; setup no longer copies these headers.
- [`thorium-internal-url-scheme-alias.patch`](../other/thorium-internal-url-scheme-alias.patch) — Resolves `thorium://` to canonical internal URLs before Chromium's normal handlers, without granting the alias additional scheme privileges.
- [`thorium-internal-url-scheme-branding.patch`](../other/thorium-internal-url-scheme-branding.patch) — Displays `thorium://` in desktop and Android UI while retaining canonical internal URLs. Enabled by default and controlled by a flag.
- [`thorium-flags-page-branding.patch`](../other/thorium-flags-page-branding.patch)
- [`thorium-version-page-branding.patch`](../other/thorium-version-page-branding.patch)
- [`thorium-vector-icons.patch`](../other/thorium-vector-icons.patch)
- [`thorium-views-vector-icons.patch`](../other/thorium-views-vector-icons.patch) — Registers Thorium-specific Views icons; runtime fallback is owned by `disable-thorium-icons.patch`.
- [`thorium-app-menu-icons.patch`](../other/thorium-app-menu-icons.patch)
- [`prevent-url-elisions-by-default.patch`](../other/prevent-url-elisions-by-default.patch)
- [`disable-ai-entrypoints-by-default.patch`](../other/disable-ai-entrypoints-by-default.patch) — Unpins Gemini, hides the AI Mode omnibox button, and turns these features off by default: `Glic`, `SkillsEnabled`, `ComposeEligible`, `OptimizationGuideModelExecution`, `NtpComposebox`, `CustomizeChromeWallpaperSearch`, `GoogleSearchAiModeWorkspace`, `LensOverlay`, and the DevTools AI features (`DevToolsConsoleInsights`, `DevToolsFreestyler`, `DevToolsAiCodeCompletion`, `DevToolsAiCodeGeneration`, `DevToolsAiGeneratedTimelineLabels`, `DevToolsGlobalAiButton`). M160 removed the old `Compose` feature; `ComposeEligible` gates Compose availability. Each feature's default can be overridden with `--enable-features`; normal eligibility requirements still apply.
- [`enable-chrome-labs-by-default.patch`](../other/enable-chrome-labs-by-default.patch)
- [`enable-whats-new-by-default.patch`](../other/enable-whats-new-by-default.patch)
- [`fix-policy-templates.patch`](../other/fix-policy-templates.patch)
  Linux Thorium reads system policies from `/etc/thorium/policies/`. Before upgrading from M158, deploy Thorium's mandatory policies in `managed/` and recommended policies in `recommended/` under that directory. If you use enterprise enrollment, deploy Thorium's enrollment settings in `enrollment/`. Device trust also uses that directory for its signing key.
- [`ftp-support-thorium.patch`](../other/ftp-support-thorium.patch)
- [`GPC.patch`](../other/GPC.patch)
  Keeps Thorium's default-enabled `enable_gpc` preference and settings UI, using M154's shared GPC predicate for headers and Navigator APIs, including workers. The API remains exposed when disabled and reports the effective signal state.
- [`add-flag-for-close-confirmation.patch`](../other/add-flag-for-close-confirmation.patch)
- [`thorium-debug-mode.patch`](../other/thorium-debug-mode.patch)
- [`thorium-first-run-welcome.patch`](../other/thorium-first-run-welcome.patch)
- [`thorium-first-run-branding.patch`](../other/thorium-first-run-branding.patch) — Reuses the Thorium product SVG over the embedded Chromium logo in the refreshed first-run illustration shared by Windows, macOS, and Linux.

  Android's first-run sign-in animation uses the matching black inner ring via
  the [`signin_spin.json` resource overlay](../src/components/browser_ui/styles/android/java/res_chromium/raw/signin_spin.json).
- [`disable-middle-click-paste-with-autoscroll.patch`](../other/disable-middle-click-paste-with-autoscroll.patch) - Disables Linux middle-click selection paste and paste-and-navigate paths when Blink MiddleClickAutoscroll is enabled.
- [`views-menu-delay.patch`](../other/views-menu-delay.patch) - Adds `chrome://flags/#instant-menu-show` (disabled by default).
  Sets submenu delay to 1 ms; on Windows also fixes bookmark drag-hover at 400 ms.
  Default uses Chromium/platform timing. Independent of Th24; restart required.
  See [#1303](https://github.com/Alex313031/thorium/issues/1303).
- [`new-tab-to-left-context-menu.patch`](../other/new-tab-to-left-context-menu.patch)
- [`status-bubble-instant-expand.patch`](../other/status-bubble-instant-expand.patch)
- [`fix-webui-bubble-focus-after-show.patch`](../other/fix-webui-bubble-focus-after-show.patch) - Rechecks the WebUI bubble's lifetime, widget state and WebContents after `Show()` before updating focus. Backports the production fix from Chromium CL 9049305 to M160.
- [`enable-sharing-hub-page-action.patch`](../other/enable-sharing-hub-page-action.patch) - Makes the Sharing Hub address-bar action visible by default in eligible normal windows using Chromium's current Page Action framework, while preserving policy, profile, window-mode, platform-icon, metrics, and bubble-anchor behavior.
- [`thorium-2024-ui-core.patch`](../other/thorium-2024-ui-core.patch) - Defines the optional Thorium 2024 feature and its native UI dimensions, colors, shapes, and flag-gated Settings WebUI styling. While enabled, it suppresses `TabStripDeclutter`, `ToolbarGlowUp`, `MenuSimplification`, and `WebuiRefresh2026`, including M160's independently enabled defaults; Settings and History refreshes follow the same WebUI gate. Sharing Hub enablement, menu interactions, and standalone command-line styles remain in dedicated patches.
- [`thorium-2024-menu-interactions.patch`](../other/thorium-2024-menu-interactions.patch) - Preserves the Th24-gated macOS menu navigation/accelerator behavior and Windows mnemonic visibility outside the core styling patch.
- [`custom-tab-width.patch`](../other/custom-tab-width.patch)
- [`expand-chrome-color-choices.patch`](../other/expand-chrome-color-choices.patch)
- [`classic-omnibox.patch`](../other/classic-omnibox.patch)
- [`rectangular-tabs.patch`](../other/rectangular-tabs.patch) — Uses M160's shared highlight and ink-drop update path, preserving button insets and initialization guards.
- [`prominent-active-tab-titles.patch`](../other/prominent-active-tab-titles.patch)
- [`toolbar-avatar-button-visibility.patch`](../other/toolbar-avatar-button-visibility.patch)
- [`restore-tab-button.patch`](../other/restore-tab-button.patch)
- [`thorium-chrome-labs-experiments.patch`](../other/thorium-chrome-labs-experiments.patch)
- [`add-flag-for-system-linux-theme.patch`](../other/add-flag-for-system-linux-theme.patch)
- [`restore_download_shelf.patch`](../other/restore_download_shelf.patch) — Restores the desktop download shelf, including the scanning messages it still needs after M160's resource cleanup; ChromeOS retains system download notifications and does not instantiate the shelf.
- [`downloads-page-enhancements.patch`](../other/downloads-page-enhancements.patch) — Shows full download URLs by default, controlled by `#downloads-show-full-url` on desktop. Retains Thorium's button layout and visible more-actions menu. Addresses [#1309](https://github.com/Alex313031/thorium/issues/1309).

### 60 - Installer, shell integration, and context-menu behavior.

- [`mini_installer.patch`](../other/mini_installer.patch) - Keeps the Thorium installer UI and packaging. The window title reads "Thorium <version> Installer" and the first page offers Install and Cancel. Interactive installs never start the browser on their own: the success page offers Launch and Exit, or only Exit with `--do-not-launch-chrome` or when a system-level install runs from an elevated process. Setup always replaces the version directory, including when the same version is already installed. Interactive mini installer upgrades, system-level installs, and same-version repairs close the browser from the target installation before replacing files. Silent per-user upgrades keep Chromium's in-use update handling. Windows Restart Manager lets parent browsers save their session state. After bounded retries, setup checks the PID and creation time before forcing remaining processes to exit. Forced shutdown can require session recovery. Inspection or termination failures remain installation errors.
- [`open_in_same_tab.patch`](../other/open_in_same_tab.patch)
- [`context-menu-other-search-engines.patch`](../other/context-menu-other-search-engines.patch) - Adds a submenu below the default text-search command for other configured engines and active site searches. Covers all 81 translation targets.
- [`windows-thorium-flags-conf.patch`](../other/windows-thorium-flags-conf.patch) - reads `thorium-flags.conf` from the install directory and `%AppData%\Thorium`, avoiding the removable `%LocalAppData%\Thorium` profile root during uninstall.

### 70 - User-facing flags, defaults, download/security behavior, and ThoriumOS.

- [`add-flag-to-close-window-with-last-tab.patch`](../other/add-flag-to-close-window-with-last-tab.patch)
- [`add-flag-to-scroll-tabs.patch`](../other/add-flag-to-scroll-tabs.patch)
- [`add-flag-for-double-click-close-tab.patch`](../other/add-flag-for-double-click-close-tab.patch)
- [`add-flag-for-right-click-close-tab.patch`](../other/add-flag-for-right-click-close-tab.patch)
- [`add-flag-for-hover-activate-tab.patch`](../other/add-flag-for-hover-activate-tab.patch)
- [`add-flag-for-open-bookmarks-in-new-tab.patch`](../other/add-flag-for-open-bookmarks-in-new-tab.patch)
- [`multi-column-bookmarks.patch`](../other/multi-column-bookmarks.patch) - Adds
  `chrome://flags/#multi-column-bookmarks` (default off; restart required) for
  Views bookmark menus. Columns fit the display work area, with vertical
  scrolling, keyboard navigation, drag-and-drop and live updates. Wayland uses
  the owning window's display size and compositor positioning, with reflow and
  scrolling if the compositor reduces the popup size. Native macOS menus and
  specialized menus keep their existing layout. M160's vertical hit-test cache
  remains available for single-column menus; multiple columns use full-coordinate
  hit testing for pointer events and tooltips.
- [`add-flag-for-open-omnibox-url-in-new-tab.patch`](../other/add-flag-for-open-omnibox-url-in-new-tab.patch)
- [`disable-qr-code-generator.patch`](../other/disable-qr-code-generator.patch) — Adds a user-facing flag that disables QR-code sharing entry points while preserving Chromium's enterprise policy as an independent upper bound.
- [`hide-cast-context-menu.patch`](../other/hide-cast-context-menu.patch) — Adds a user-facing flag that hides Cast from rendered-page context menus without disabling Media Router or other Cast entry points.
- [`add-flag-for-incognito-themes.patch`](../other/add-flag-for-incognito-themes.patch)
- [`add-flag-to-hide-extensions-menu.patch`](../other/add-flag-to-hide-extensions-menu.patch)
- [`add-flag-to-hide-tab-close-buttons.patch`](../other/add-flag-to-hide-tab-close-buttons.patch)
- [`add-flag-for-custom-ntp.patch`](../other/add-flag-for-custom-ntp.patch)
- [`add-flag-for-tab-hover-cards.patch`](../other/add-flag-for-tab-hover-cards.patch)
- [`force-disable-tab-outlines.patch`](../other/force-disable-tab-outlines.patch)
- [`quiet-notification-defaults.patch`](../other/quiet-notification-defaults.patch)
- [`secure-doh-without-system-dns-config.patch`](../other/secure-doh-without-system-dns-config.patch) — Keeps explicitly configured Secure DoH available without system DNS configuration, with a `#disable-thorium-dns-config` opt-out. Other DNS modes and configuration merging retain upstream behavior.
- [`keep-doh-enabled-on-managed-devices.patch`](../other/keep-doh-enabled-on-managed-devices.patch) — Prevents device-management and parental-control detection from implicitly disabling DoH; an explicit managed `DnsOverHttpsMode` policy remains authoritative.
- [`add-flag-for-encrypted-client-hello.patch`](../other/add-flag-for-encrypted-client-hello.patch)
- [`add-flag-for-chrome-brand-compatibility.patch`](../other/add-flag-for-chrome-brand-compatibility.patch) — Adds the opt-in `ChromeBrandCompatibility` feature. Reports `Google Chrome` alongside `Chromium` and GREASE in default UA Client Hints, using the actual Chromium versions and upstream ordering. Preserves explicit UA overrides. The flag entry is owned by `thorium-flags-registration.patch`; see [usage](CMDLINE_FLAGS_LIST.md#chrome-brand-compatibility).
- [`reduce-doh-request-headers.patch`](../other/reduce-doh-request-headers.patch)
- [`disable-alternate-error-pages-by-default.patch`](../other/disable-alternate-error-pages-by-default.patch)
- [`add-flag-to-keep-all-history.patch`](../other/add-flag-to-keep-all-history.patch)
- [`add-flag-to-clear-data-on-exit.patch`](../other/add-flag-to-clear-data-on-exit.patch)
- [`enable-parallel-downloading-by-default.patch`](../other/enable-parallel-downloading-by-default.patch)
- [`disable-background-mode-by-default.patch`](../other/disable-background-mode-by-default.patch)
- [`thorium-dino-game.patch`](../other/thorium-dino-game.patch) — Uses the maintained [network-error resource overlay](NETERROR.md).
- [`allow-insecure-downloads.patch`](../other/allow-insecure-downloads.patch)
- [`disable-download-quarantine.patch`](../other/disable-download-quarantine.patch)
- [`notify-shell-after-download-complete.patch`](../other/notify-shell-after-download-complete.patch)
- [`disable-vulkan-gpu-log-warnings.patch`](../other/disable-vulkan-gpu-log-warnings.patch)
- [`thorium-sandbox-compat.patch`](../other/thorium-sandbox-compat.patch)
- [`thoriumos-ash-vector-icons.patch`](../other/thoriumos-ash-vector-icons.patch)
- [`thoriumos-help-app-discovery.patch`](../other/thoriumos-help-app-discovery.patch)
- [`thoriumos-sample-system-web-app.patch`](../other/thoriumos-sample-system-web-app.patch) — Enables the sample system web app in official builds using M154’s `is_chromeos` guard, preserving trusted/untrusted TypeScript resource mappings.
- [`thoriumos-disable-stats-reporting.patch`](../other/thoriumos-disable-stats-reporting.patch)
- [`add-flag-for-auto-dark-mode.patch`](../other/add-flag-for-auto-dark-mode.patch)
- [`disable-thorium-icons.patch`](../other/disable-thorium-icons.patch) — Uses Thorium browser icons by default; `--disable-thorium-icons` is available on desktop and Android browsers and restores Chromium choices across native UI, including About menus, Th24 bookmark folders, incognito media-session thumbnails and clear-browsing-data dialog artwork, shared WebUI resources, the Incognito new-tab page and `chrome://crashes` ([#1307](https://github.com/Alex313031/thorium/issues/1307)). Android incognito artwork is packaged separately at all five densities, with its original colors preserved by default; payment-warning icons receive Thorium's yellow tint at the caller. Passing the switch restores both Chromium artwork and semantic tint colors. Original and Thorium crash-page SVGs, incognito PNGs, crashed-tab and flags favicons, crashed WebView bitmaps and generic network-error icons are packaged separately. The switch reaches renderer processes and applies to both initial error pages and DNS-probe updates. It requires a restart and preserves the selected UI layout, product logos, ChromeOS system branding and offline/Dino artwork.
- [`always-enable-reload-menu.patch`](../other/always-enable-reload-menu.patch)

### 80 - Extensions, privacy, install branding, and late platform overlays.

- [`allow_manifest_v2_extensions.patch`](../other/allow_manifest_v2_extensions.patch)
- [`increase-dnr-limits.patch`](../other/increase-dnr-limits.patch)
- [`show-hosted-apps-in-extensions.patch`](../other/show-hosted-apps-in-extensions.patch)
- [`thorium_webui.patch`](../other/thorium_webui.patch) — Includes the generated build metadata in WebUI resources at `chrome://resources/text/thorium_version.txt`; source-tree profile templates are no longer used.
- [`keyboard_shortcuts.patch`](../other/keyboard_shortcuts.patch) — All of this is behind the `ThoriumKeyboardShortcuts` feature (`thorium://flags/#thorium-keyboard-shortcuts`), on by default; turning it off restores Chromium's shortcuts on every platform. Ctrl/Cmd+Shift+D duplicates the tab (replacing "Bookmark all tabs", which stays in the menus), Ctrl/Cmd+Shift+P moves the tab to a new window, and Ctrl/Cmd+Shift+K opens a new tab to the right. On Windows and Linux, Ctrl+Shift+Q exits and the system print dialog moves from Ctrl+Shift+P to Ctrl+Alt+P, in the browser and in print preview. Android (desktop mode or a hardware keyboard) gets the same three tab shortcuts and Ctrl+Shift+Q through its own shortcut table; "move to a new window" there opens a new window or asks which one. ChromeOS adds Search+Left/Right to snap, Search+Down to minimize, Search+Up to maximize, and Alt+Search+minus to float, alongside the upstream bindings.
- [`keep-expired-flags.patch`](../other/keep-expired-flags.patch)
- [`disable-privacy-sandbox.patch`](../other/disable-privacy-sandbox.patch) — Disables iframe URNs and the M1 advertising API override, removes attestation preload/update support and defaults Android APK fallback loading to off. Preserves attestation enforcement and upstream Fenced Frames, RWS, CHIPS, FedCM and Storage Access compatibility. Feature overrides remain available; existing user data is retained.
- [`disable-encryption.patch`](../other/disable-encryption.patch)
- [`disable-feature-promos.patch`](../other/disable-feature-promos.patch)
- [`thorium-install-static-branding.patch`](../other/thorium-install-static-branding.patch)
- [`windows-chrome-proxy-branding.patch`](../other/windows-chrome-proxy-branding.patch)
- [`windows-profile-shortcut-icon-version.patch`](../other/windows-profile-shortcut-icon-version.patch)
- [`disable-aero.patch`](../other/disable-aero.patch)
- [`android-disable-signin-without-account-manager.patch`](../other/android-disable-signin-without-account-manager.patch) — Checks account-manager availability in both M160 fullscreen sign-in implementations, including their initial UI state.
- [`android-extensions-support.patch`](../other/android-extensions-support.patch) — Adapts experimental Android extensions to M160, retaining the extension toggle and mobile UI defaults. Tracks the relocated tab archive settings, updated context-menu API and shared Mojo dependency list. Depends on `enable-extension-in-incognito.patch` for shared toolbar bridges. Sizes the phone extension toolbar independently of buttons moved to the bottom toolbar.
- [`enable-extension-in-incognito.patch`](../other/enable-extension-in-incognito.patch) — Adds Cromite-derived Android incognito extension support while preserving regular-tab management and navigation.
  Includes Cromite's [fold/unfold guards](https://github.com/uazo/cromite/commit/010ed3a42e57f049f9b1a3525edb5d44c5e48353), [lifecycle fixes](https://github.com/uazo/cromite/commit/69c411bff972cd6cd6a807c144dbfbc84698e3d5) and [toolbar recreation](https://github.com/uazo/cromite/commit/297bf3438d35a6bd3a024a29b3a82913da718fab), plus [Thorium shutdown guards](https://github.com/gz83/thorium/pull/1) and an [Android menu fallback](https://github.com/ungoogled-software/ungoogled-chromium-android/blob/9dd576cd7536589f58ee96965599bc8e9af10809/patches/Extensions/misc/extensions-menu-null-guard.patch). Preserves background hosts shared by incognito windows; excludes Cromite's always-incognito routing and policy overrides.
- [`add-quick-extension-toggle-menu.patch`](../other/add-quick-extension-toggle-menu.patch) - Adds a default-off, `chrome://flags`-controlled quick enable/disable section to the extensions menu. Keeps the menu open when disabling the last extension so it can be re-enabled.
- [`fix-extensions-menu-scrollbar.patch`](../other/fix-extensions-menu-scrollbar.patch) - Uses Windows overlay scrollbars in both extensions menus when OS settings allow auto-hiding, with correct rounded-corner clipping. Follows accessibility and theme changes; other platforms retain their existing scrollbars.

- [`enable-android-devtools-frontend.patch`](../other/enable-android-devtools-frontend.patch) — Ports [Cromite's Android DevTools frontend](https://github.com/uazo/cromite/blob/master/build/patches/Enable-Android-DevTools-Frontend.patch), adding DevTools, Task Manager, More tools and touch submenus on phones. Follows the Android extension patches.
- [`android-extensions-opt-in-ui.patch`](../other/android-extensions-opt-in-ui.patch) — Keeps Android extensions opt-in, showing localized enabling instructions and a disabled load button until enabled. Routes menu and toolbar entry points to that page; follows the extension and Incognito bridge patches.
- [`fix-android-ntp-startup-hang.patch`](../other/fix-android-ntp-startup-hang.patch) — Fixes Android startup remaining on the splash screen when restoring an extension-overridden new tab ([#1369](https://github.com/Alex313031/thorium/issues/1369)). Shares native-NTP eligibility between page creation and startup draw blocking, covering extension, policy and WebUI overrides while preserving explicit `chrome-native://newtab/` handling. Removes pending tab observers on completion or Activity destruction. Persists overridden NTP state and preserves URL overrides during session restoration. Restores internal NTP fallbacks and browser-created lazy NTPs with a browser initiator, avoiding `ERR_BLOCKED_BY_CLIENT` without relaxing checks on direct extension URLs or other pages.
- [`developer-crx-installation.patch`](../other/developer-crx-installation.patch) — Adds opt-in CRX download installation requiring extension developer mode, plus a file picker and Android document-URI support. Preserves Web Store proof, signatures, permission prompts and policy checks. Follows the Android opt-in UI patch; addresses [#1281](https://github.com/Alex313031/thorium/issues/1281).

### 90 - Windows GDI text rendering and native font fallbacks (default off).

- [`windows-gdi-font-rendering-skia.patch`](../other/windows-gdi-font-rendering-skia.patch) (apply root: `third_party/skia`) — Ports bart-oski's Skia GDI support to Chromium `158.0.8127.41`, preserving font metrics, variable fonts, TTC face selection and PDF subsetting. Validates font data and retains native fallbacks for unsupported fonts.
- [`windows-gdi-font-rendering.patch`](../other/windows-gdi-font-rendering.patch) — Adds default-off `chrome://flags/#force-gdi` / `--disable-direct-write` for Windows page and browser UI text, excluding PDF renderers. Retains native font fallbacks and corrects UI spacing across display scales.

Both patches derive from [bart-oski's pinned Chromium 157 patch](https://gist.githubusercontent.com/bart-oski/8ada98da488e2fdd64e9e7b79764668c/raw/74f698750e50c3c9585a87e70192d77e3f8346aa/barts-gdi-chrome-157.0.8103.15.patch), retaining its license notices. MacType must load into the drawing process; native fallbacks may still render some fonts. Enabling GDI removes win32k lockdown and the non-system-font restriction for non-PDF GDI renderers, relaxes their startup DLL signing, and disables browser dynamic-code blocking unless managed policy requires it. Delayed mitigations and token lowering remain.

### 91 - New Tab Page search visibility.

- [`ntp-search-visibility.patch`](../other/ntp-search-visibility.patch) — Adds a default-on logo and search box toggle to the built-in NTP's customization panel. Persists per profile, updates open tabs and panels, and preserves the background and shortcuts. Includes translations for all 81 mapped locales.

### 95 - Conditional / platform-specific overlays that are still active.

- [`linux-widevine-cdm-locations.patch`](../other/linux-widevine-cdm-locations.patch) (condition: `raspi`)
- [`raspi-netflix-chromeos-ua.patch`](../other/raspi-netflix-chromeos-ua.patch) (condition: `raspi`)

## Maintenance Notes

- Add, remove, and reorder active patches in `patch_scripts/series/series` first.
- Keep patch files under `other/`; use an apply root in the series for child repositories such as `third_party/ffmpeg`, `third_party/widevine`, `third_party/abseil-cpp`, `third_party/search_engines_data/resources`, and `v8`.
- Use one `--condition` per run for mutually exclusive build variants such as `sse2` or `raspi`.
- After changing patch inventory, run `py -3 patch_scripts\series\apply_series.py --source-tree C:\src\chromium\src` to validate the ordered series without modifying the Chromium checkout.
