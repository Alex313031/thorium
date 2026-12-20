# Thorium portable packaging

`portable.py` creates portable ZIP archives from a Thorium Linux `.deb` package
or Windows mini installer. It requires Python 3.11 or newer.

## Linux

Install `dpkg-deb`, then run from the Thorium repository root:

```shell
python3 infra/portable/portable.py \
  --platform linux \
  --input /path/to/thorium-browser.deb
```

The input must be a `thorium-browser` Debian package containing the expected
`opt/chromium.org/thorium` payload, executable `thorium` and sandbox helper.
The packager rejects old DEBs that still bundle optional tools, broken links,
links that escape the payload, and unsupported special files.

The generated archive contains a portable Bash launcher whose executable
bits and package-relative symbolic links are stored in the ZIP. Linux packaging
requires `dpkg-deb`. Extract the result with a tool that preserves Unix symbolic
links, such as:

```shell
unzip thorium-browser_VERSION_VARIANT.zip
```

`THORIUM-PORTABLE` supports `--temp-profile` and `--safe-mode`, and reads
additional browser flags from `.config/thorium-flags.conf`. It also removes
pending crash files older than 30 days when the normal portable profile starts.
The generated archive includes these details in `README.txt`. Shell is now
distributed in its own ZIP with its own launcher and profile.

## Windows

Install [7-Zip](https://www.7-zip.org/). The packager searches `PATH` and the
standard 64-bit and 32-bit Windows installation directories. If it cannot find
7-Zip automatically, pass its location explicitly:

```powershell
py -3.11 infra/portable/portable.py `
  --platform windows `
  --input C:\path\to\thorium_AVX2_mini_installer.exe `
  --seven-zip "C:\Program Files\7-Zip\7z.exe"
```

The input must be a browser-only Thorium mini installer containing one
`chrome.7z`, one version directory and `thorium.exe`. The packager rejects older
installers that still bundle Shell, Driver, PAK tools or external ClearKey.
The resulting ZIP includes `THORIUM.BAT` and a platform-specific `README.txt`.
Shell and developer tools for both platforms are distributed in
[separate ZIPs](../tools/README.md).

## Output and validation

The platform can normally be inferred from `.deb` or `.exe`, so `--platform`
is optional. Use `--output PATH` to choose the archive name and `--force` to
replace an existing archive. If a renamed x64 package no longer contains its
SIMD profile in the filename, pass `--profile NAME` to retain that profile in
the output archive name. Use `--expected-version VERSION` in release automation
to reject an unexpected package version.

Default output names are:

```text
thorium-browser_VERSION_VARIANT.zip  # Linux
Thorium_[LEGACY_][WIN32_]PROFILE_VERSION.zip  # Windows
```

Linux x64 variants use their SIMD profile, while Linux ARM64 and 32-bit x86
archives use `arm64` and `i386`. The packager preserves profile labels such as
`SSE4.2`, `AVX-FMA` and `AVX2-min`. If it cannot infer a required profile, supply
`--profile` with the release label.

Windows archives get `WIN32_` for an x86 payload, based on the PE machine
field of `thorium.exe`. Keep the `thorium_LEGACY_` installer prefix when
packaging a [Windows Legacy release](../../docs/ABOUT_RELEASES.md#windows-legacy-releases).
If the installer has been renamed without that prefix, use `--output` to
specify the full Legacy ZIP filename.

Packaging takes place in an isolated temporary directory. The input package is
never modified, and the final ZIP replaces its destination only after it has
been written successfully. A same-directory lock prevents concurrent packaging
processes from writing the same output. Locks left by a process that no longer
exists are recovered automatically.

## Security and portability

Portable packaging makes the profile and package directory movable; it does
not change binary compatibility. The archive must still run on its target
operating system, CPU architecture, and Thorium SIMD profile, and may retain
platform runtime requirements.

The browser launchers pass `--disable-encryption` and `--disable-machine-id` so
the profile can move between machines. This weakens protection for cookies,
passwords, and other profile data. Treat the extracted directory as sensitive
and do not use this mode when OS-bound credential protection is preferred.

Linux `.desktop` files are included as `.desktop.example` templates. Replace
every `@PORTABLE_ROOT@` placeholder with the absolute extracted directory
before installing them into `~/.local/share/applications`. Install the browser
template as `thorium-portable.desktop` so its desktop identity matches the
launcher. Executable paths are quoted so ordinary spaces are supported; paths
containing desktop-entry escape characters such as `"`, `` ` ``, `$`, or `\\`
require specification-compliant escaping.
