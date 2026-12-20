Thorium Content Shell

Extract the entire archive and run the launcher for your platform:
  Windows: THORIUM_SHELL.BAT
  Linux:   ./THORIUM-SHELL
  macOS:   ./THORIUM-SHELL.command

BIN/ contains the Windows/Linux program and its runtime files. On macOS the
complete application is Thorium Shell.app. USER_DATA/ is used by the supplied
launcher for this Shell package. A browser installation is not required.
The launcher retains the experimental web-platform and clear-HEVC testing
switches used by the previous bundled Shell launcher.

You may pass additional Shell arguments after the launcher name, for example:
  THORIUM_SHELL.BAT https://example.com/

Content Shell is a minimal Content/Blink development application. It does
not provide all browser features, and ChromeDriver compatibility is not
guaranteed. Chromium's source-tree test fixtures and test runner are not
included; running its full web-test suite still requires the corresponding
source checkout and test infrastructure. Use the separate browser package
for normal browsing.

Keep the runtime files together and do not mix them with another release.
package.json records the browser build version, CPU architecture and SIMD
profile. The Shell executable's own version resource is not used to choose
the matching runtime resources. PDB, dSYM and Linux .debug symbols are not included.

On Linux/macOS, extract with a tool that preserves Unix links and executable
modes (for example unzip). Linux still needs the system libraries required by
this Chromium build. The archive does not install a privileged sandbox helper;
use a system that supports the Chromium user-namespace sandbox or have an
administrator configure its supported sandbox helper. The launcher keeps the
sandbox enabled and respects an existing CHROME_DEVEL_SANDBOX setting.

The macOS archive preserves the built app and does not add a release signature
or notarization. The browser DMG signing workflow does not sign this Shell app.

SHA256SUMS covers regular files; package.json also records symbolic link targets.
The adjacent .zip.sha256 file
covers the archive itself. A Legacy label identifies a REWORK build and does
not remove the architecture, operating system or CPU feature requirements.
