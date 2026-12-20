Thorium desktop Tools and Shell packaging

`package_tools.py` creates independent ZIP archives from an existing desktop
`thorium_tools` build. It requires Python 3.11 or newer and runs on Windows,
Linux/WSL and macOS. It neither compiles code nor executes the packaged programs.
Supported inputs are non-component Release builds: Windows/Linux x86, x64 and
ARM64, and macOS x64/ARM64. Package Linux and macOS outputs on Linux/WSL or macOS
to preserve Unix executable modes and links. Windows outputs can be packaged on
any of these hosts. These ZIPs do not package Android or ChromeOS products.

Prepare the patched Chromium checkout and GN configuration as usual. From the
Thorium checkout, the build and post-build packaging commands are:

```shell
python3 build.py --target thorium_tools
python3 infra/tools/package_tools.py --out-dir /path/to/chromium/src/out/thorium
```

On native Windows, use `py -3.11` instead of `python3`. For a Windows Legacy
REWORK build, pass `--legacy` to the packaging command. This option labels the
maintainer-selected build; it does not convert binaries or verify old-Windows
runtime compatibility. It is rejected for ARM64.

Use `--kind tools` or `--kind shell` to create only one ZIP, `--output-dir` to
choose the destination, `--expected-version` to check the browser version and
`--force` to replace existing ZIPs and checksum sidecars. The default destination
is `OUT_DIR/packages`. Examples of the generated names are:

```text
Thorium_Tools_AVX2_159.0.8154.74.zip
Thorium_Shell_AVX2_159.0.8154.74.zip
Thorium_Tools_LEGACY_WIN32_SSE2_159.0.8154.74.zip
Thorium_Shell_ARM64_159.0.8154.74.zip
Thorium_Tools_Linux_x64_AVX2_159.0.8154.74.zip
Thorium_Shell_MacOS_arm64_ARM64_159.0.8154.74.zip
```

Each ZIP has an adjacent `.zip.sha256` checksum. Inside, `package.json` records
the build configuration, component architectures and file hashes; `SHA256SUMS`
covers regular files, including that metadata. Symbolic link targets are
recorded in `package.json`. ZIPs are assembled in temporary
directories and published under an output lock after input validation. Both
payloads are validated before either is published when `--kind all` is used.

| ZIP | Contents |
| --- | --- |
| Tools | `driver/`, `policies/`, `clearkey/` when `enable_library_cdms` is enabled, and `pak/` where a native prebuilt exists |
| Windows Shell | `BIN/` with executable and runtime files, `THORIUM_SHELL.BAT`, `USER_DATA/` |
| Linux Shell | `BIN/` with executable and runtime files, `THORIUM-SHELL`, `USER_DATA/` |
| macOS Shell | Complete `Thorium Shell.app`, `THORIUM-SHELL.command`, `USER_DATA/` |

Windows policies retain `policy_templates.zip`. Linux and macOS collect the
exact common and platform outputs listed in GN metadata, preserving their
paths below `policies/`: HTML documentation plus Linux JSON examples, or macOS
plist, localized strings and Jamf JSON. They are deployment templates, separate
from the browser's runtime policy support.

Both the policy list and atomic policy-group HTML documentation are declared
outputs for every common documentation language. Missing generated pages
therefore invalidate the policy generation action, and both sets enter the ZIP.

The tools group retains the existing platform-specific diagnostic targets.
These ZIPs package the Release components listed above; optional Debug UI
Shell and crash analysis utilities are not automatically added to them.

The packager requires `thorium_tools_metadata.json`, generated from the active
GN configuration, and the `thorium_shell.runtime_deps`,
`thorium_driver.runtime_deps` or `thorium_clearkey.runtime_deps` manifests needed
by the selected ZIP. macOS Shell uses its complete app bundle as the runtime
root instead of collecting standalone framework intermediates. The packager
preserves paths relative to the build output and inspects PE, ELF and Mach-O
headers without executing binaries. Missing runtime files, wrong architectures,
conflicting files and escaping or broken links are rejected. Windows payloads
reject links; Unix payloads preserve relative links and executable modes. PDB
and dSYM files, and Linux `.debug` files, are omitted. The six source-tree fixture directories declared by Chromium's
`net:test_support` target are excluded explicitly and recorded in
`package.json`; these ZIPs do not include Chromium's test corpus. Other runtime
paths outside the output directory are rejected for review.

On Linux, `chromedriver_server` is a strip action. The runtime group traverses
`chromedriver_server.unstripped` to collect the executable's libraries and
data, while depending on the strip action and explicitly listing its
`chromedriver` output. The packager ships the stripped executable and its
runtime dependencies, excluding `chromedriver.unstripped` and `chromedriver.debug`.
It rejects a Linux Driver manifest that lacks the unstripped executable entry,
and Linux/macOS policy metadata that omits the atomic policy-group pages.
After updating the patches, regenerate GN before building the packaging inputs;
old manifests and metadata cannot be reused for the corrected Tools ZIPs.

For Shell, GN also records mandatory resources such as `content_shell.pak`,
ICU data and the selected V8 snapshot. These must appear in the runtime manifest
or macOS app bundle. macOS additionally checks the framework, helper apps,
Crashpad handler, ANGLE/Vulkan libraries and Metal shader cache. It supports
the default `Thorium Shell` bundle name and single-architecture builds.
The executable's branded version resource is not used as the browser build
version. Keep all inputs from the same completed build directory; a metadata
file generated by GN alone does not prove that the binaries have been rebuilt.

The group builds a Chromium license copy and dependency notices for Shell and
external ClearKey. Driver retains its existing license and notices targets.
If building only `thorium_shell` directly, these additional packaging inputs
will not all exist; build `thorium_tools` before creating release ZIPs.

On Windows x86/x64, the packager takes `pak_mingw32.exe`, `pak_mingw64.exe`,
`pack.bat` and `unpack.bat` directly from `pak_src/binaries/pak-win`. It verifies
the binaries against `pak_src/binaries/SHA256SUMS`, keeps both executables for
the existing host-architecture selection logic and adds the MIT license and
usage notes. It does not build Rust or copy unrelated Linux binaries into the
ZIP. Linux x64 uses `pak_src/binaries/pak`; Linux ARM64 uses `pak_arm64`,
distributed as `pak/pak`. Their checksums and ELF architectures are verified.
Windows ARM64, Linux x86 and macOS omit PAK because no native prebuilt is
supplied; the reason is recorded in `package.json`. PAK's
system requirements remain separate from a Legacy browser's compatibility.

Desktop browser installers and portable packages exclude these optional products.
The browser retains its built-in developer tools, policy support, standard
Clear Key implementation and existing Widevine support. Unpack the Tools and
Shell ZIPs independently of the browser installation; browser updates do not
update these archives. ChromeDriver should be paired with the matching browser
release, and its compatibility with Content Shell is not guaranteed.

Linux ZIPs contain GN-declared build outputs, not the distribution's system
libraries. They need the system dependencies of the selected Chromium build.
No setuid/setgid bits are copied into the ZIP. The Shell launcher uses the
normal sandbox and respects `CHROME_DEVEL_SANDBOX`; a system requiring a
privileged sandbox helper needs administrator configuration before use.

For macOS, keep the app's framework links and helpers intact. The packager does
not rewrite binaries, sign them or notarize the app. It preserves embedded
signatures and bundle files, but does not archive extended attributes. Apply
release signing before archiving, and use the resulting ZIP for subsequent
verification. The browser's DMG/signing workflow remains separate.

File ownership (Windows names shown; Linux/macOS use their native equivalents):

| Files | Distribution |
| --- | --- |
| Browser EXE/DLLs, `resources.pak`, `chrome_100_percent.pak`, locales and Widevine | Browser installer/portable ZIP |
| `chromedriver.exe`, its runtime files, license and notices | Tools ZIP, `driver/` |
| Policy deployment templates | Tools ZIP, `policies/` |
| External `clearkeycdm.dll` and its runtime dependencies | Tools ZIP, `clearkey/` |
| PAK executables and batch wrappers | Tools ZIP, `pak/`, x86/x64 only |
| `thorium_shell.exe`, `content_shell.pak` and GN-declared runtime files | Shell ZIP, `BIN/` |
| ICU, V8 or graphics runtime files needed by more than one product | Included in each product's runtime directory |
| Standalone `content_resources.pak`, `ui_resources_100_percent.pak`, inspector overlay source files | Removed from the browser's extra entries; required resources remain in its normal repacked PAK files |
