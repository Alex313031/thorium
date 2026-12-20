# Thorium Shell <img src="https://raw.githubusercontent.com/Alex313031/Thorium/main/logos/STAGING/content_shell_app_icon_192.png" width="64" alt="Thorium Shell icon">

Thorium Shell is Thorium's branded build of Chromium `content_shell`. It is a
minimal harness around Chromium's Content and Blink layers, intended primarily
for web-platform tests, renderer debugging, and focused development work. It
is not a replacement for the full Thorium browser or Android WebView and does
not provide Thorium's complete browser UI, profile features, or product
integration.

See Chromium's documentation for
[running web tests in Content Shell](https://chromium.googlesource.com/chromium/src/+/main/docs/testing/web_tests_in_content_shell.md)
and the broader
[web-test infrastructure](https://chromium.googlesource.com/chromium/src/+/main/docs/testing/web_tests.md).

## Repository integration

The root-level [`setup.py`](../setup.py) copies this directory into Chromium's
`out/thorium` staging directory. The
[`thorium-content-shell-branding.patch`](../other/thorium-content-shell-branding.patch)
owns the Chromium GN target rename, product name, executable or app-bundle
branding, platform icons, logging name, and Android package output name.

Platform packaging is owned separately:

- [`infra/tools`](../infra/tools/README.md) creates independent Windows, Linux
  and macOS Shell ZIPs with runtime dependencies and launchers;
- Linux browser DEB/RPM, portable and AppImage packages no longer contain Shell
  or install its desktop action;
- Android retains its separate Shell APK.

This directory retains branding and legacy launcher resources. Current desktop
ZIP launchers live under `infra/tools/launchers/`.

## Build

After configuring `out/thorium`, build only the branded shell with Thorium's
cross-platform build entry point:

```shell
python3 build.py --target thorium_shell
```

On Windows PowerShell, use the repository's Python 3.11 baseline explicitly:

```powershell
py -3.11 build.py --target thorium_shell
```

Run these commands from the Thorium repository root. You may pass
`--chromium-src`, `--out-dir`, and the other options documented by
`python3 build.py --help` when using non-default paths.

On Android, Thorium's normal build flow directly builds the upstream
`content_shell_apk` target; the branding patch changes its produced APK name to
`Thorium_Shell_<architecture>.apk`. The `thorium_shell` GN group also depends
on that APK. The suffix is `arm32`, `arm64`, `x86`, or `x64`, matching the
selected Android output configuration.

Expected branded products are:

| Platform | Product |
|---|---|
| Linux | `thorium_shell`, with the independent ZIP's `THORIUM-SHELL` launcher |
| Windows | `thorium_shell.exe` |
| macOS | `Thorium Shell.app` |
| Android | `Thorium_Shell_arm32.apk`, `Thorium_Shell_arm64.apk`, `Thorium_Shell_x86.apk`, or `Thorium_Shell_x64.apk` |

## Run

After extracting a Linux Shell ZIP, run:

```shell
./THORIUM-SHELL [arguments]
```

The browser's Linux desktop entry no longer includes an **Open Thorium Shell**
action. The Shell ZIP is independent of the browser installation.

For an unpackaged build, launch the product directly from the generated output
directory. Windows Shell ZIPs use `THORIUM_SHELL.BAT`; Linux uses `THORIUM-SHELL`.
Their runtime files are under `BIN` and launcher profiles under `USER_DATA`.
On macOS, the ZIP keeps the complete `Thorium Shell.app` and provides
`THORIUM-SHELL.command` with its own `USER_DATA` profile.
To build the desktop release inputs, including licenses and runtime metadata,
use `python3 build.py --target thorium_tools`, then follow the
[tools packaging instructions](../infra/tools/README.md).

Thorium does not make a compatibility guarantee for driving Thorium Shell with
ChromeDriver, Puppeteer, or other browser-automation front ends. Use Chromium's
current Content Shell and web-test tooling when automation behavior matters.

## Screenshot

<img src="https://raw.githubusercontent.com/Alex313031/thorium/main/logos/STAGING/thorium_shell_screenshot.png" width="500" alt="Thorium Shell window">
