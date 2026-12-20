@echo off
setlocal
set "ROOT=%~dp0"
set "SHELL_EXE=%ROOT%BIN\thorium_shell.exe"
if exist "%SHELL_EXE%" goto :found
echo thorium_shell.exe was not found in "%ROOT%BIN". 1>&2
exit /b 111

:found
start "" /D "%ROOT%BIN" "%SHELL_EXE%" --user-data-dir="%ROOT%USER_DATA" --enable-experimental-web-platform-features --enable-clear-hevc-for-testing %*
