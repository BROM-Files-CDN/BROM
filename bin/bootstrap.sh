#!/bin/sh
# Recreates the local Python environment (venvs are NOT portable between
# machines/Python builds, so this is created on first use).
set -e
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
if [ ! -x "$HERE/venv/bin/python" ]; then
  python3 -m venv --without-pip "$HERE/venv"
  echo "created $HERE/venv"
fi
