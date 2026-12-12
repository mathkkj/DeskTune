#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
if ! command -v python3 >/dev/null 2>&1; then
    printf 'DeskTune precisa do Python 3, que normalmente já vem no Fedora.\n' >&2
    exit 1
fi
exec python3 "$script_dir/desktune-player.py"
