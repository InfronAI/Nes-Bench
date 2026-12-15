#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ -e .venv ] || [ -L .venv ]; then
    echo "Existing .venv left untouched. Run this script in a fresh checkout." >&2
    exit 1
fi
python3.13 -c 'import platform,sys
if (sys.platform, platform.machine(), sys.version_info[:2]) != ("darwin","arm64",(3,13)):
    sys.exit("Use Python 3.13 on macOS arm64.")'
python3.13 -m venv .venv
.venv/bin/python -m pip install -r requirements-macos-arm64.lock
.venv/bin/python -m pip check
