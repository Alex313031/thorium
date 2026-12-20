Thorium PAK resource utility

On Linux x64/ARM64, this directory contains the matching executable as pak.
Run ./pak -h for command-line options. The files are verified against the
repository's prebuilt checksum manifest; no Rust build is needed.

On Windows, pack.bat accepts a pak_index.ini file and unpack.bat accepts a .pak file.
You can drag the corresponding file onto either wrapper or pass its path
on the command line. Keep both executables beside the wrappers: they choose
the x86 or x64 executable for the host Windows architecture.

The pak_mingw32.exe and pak_mingw64.exe names are retained for compatibility.
The current implementation is Rust, built for the Windows MSVC targets.
No Rust installation or local build is required to use these executables.

For command-line options, run:
  pak_mingw32.exe -h
or, on a supported x64 Windows system:
  pak_mingw64.exe -h

The utility supports Chromium PAK resource formats. Its version is separate
from the browser release; see package.json in the parent directory. Files
modified with this tool are not automatically installed into your browser.

These prebuilts have their own Windows compatibility requirements. They do
not inherit the old-Windows support of a Thorium Legacy browser build.
See LICENSE for the MIT license.
