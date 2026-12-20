#!/bin/bash
# Copyright (c) 2026 Alex313031 and gz83.

set -euo pipefail
HERE="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
mkdir -p -- "$HERE/USER_DATA"
exec "$HERE/Thorium Shell.app/Contents/MacOS/Thorium Shell" \
  "--user-data-dir=$HERE/USER_DATA" \
  --enable-experimental-web-platform-features \
  --enable-clear-hevc-for-testing "$@"
