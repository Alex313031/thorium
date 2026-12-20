Thorium developer and administrator tools

Extract this entire archive to its own directory. Do not copy it into a
Thorium installation or mix binaries from different releases.

driver/ contains ChromeDriver and its runtime files, license and notices.
Use it with the matching Thorium browser release. Configure your automation
client to use the matching installed or portable Thorium browser binary.
The browser is distributed separately. ChromeDriver compatibility with
Thorium Content Shell is not guaranteed.

policies/ contains administrator deployment templates: a ZIP on Windows,
JSON examples and HTML documentation on Linux, or macOS plist, localized
strings, Jamf JSON and HTML documentation on macOS.
The browser's policy support does not require this archive to be installed.

pak/ contains the PAK utility and its MIT license when a native prebuilt
exists: Windows x86/x64 and Linux x64/ARM64. Windows also includes wrappers.
Other platforms omit it; package.json records the reason. Read pak/README.txt.

clearkey/ contains the external ClearKey CDM when enabled in the build. Normal
browsing, built-in standard Clear Key and Widevine do not require it.

package.json records the browser build configuration and each packaged file.
SHA256SUMS covers the files in this archive. The adjacent .zip.sha256 file
covers the archive itself. PDB, dSYM and Linux .debug symbols are not included.
Linux ships the stripped chromedriver with its runtime files, omitting the
unstripped build intermediate. Policy documentation includes both the policy
list and atomic policy-group pages for every generated documentation language.
Symbolic link targets are recorded in package.json; use an extractor that
preserves Unix links and executable modes on Linux/macOS. Linux tools still
need the system libraries required by the selected Chromium build.

Legacy labels identify the REWORK build selected by the release maintainer.
The separately built PAK utility has its own system requirements; a Legacy
browser label does not guarantee that PAK runs on XP or Vista.
