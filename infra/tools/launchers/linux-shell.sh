#!/usr/bin/env bash
# Copyright (c) 2026 Alex313031 and gz83.

set -euo pipefail
HERE="$(dirname -- "$(readlink -f -- "${BASH_SOURCE[0]}")")"
mkdir -p -- "$HERE/USER_DATA"
export LD_LIBRARY_PATH="$HERE/BIN:$HERE/BIN/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export CHROME_DEVEL_SANDBOX="${CHROME_DEVEL_SANDBOX:-$HERE/BIN/chrome_sandbox}"
cd -- "$HERE/BIN"

# Keep child processes from inheriting the invoking terminal directly.
exec < /dev/null
exec > >(exec cat)
exec 2> >(exec cat >&2)
exec "$HERE/BIN/thorium_shell" \
  "--user-data-dir=$HERE/USER_DATA" \
  --enable-experimental-web-platform-features \
  --enable-clear-hevc-for-testing "$@"
