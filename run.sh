#!/bin/sh
# BROM build launcher: uses bin/venv if present, otherwise system python3.
set -e
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PY="$HERE/bin/venv/bin/python"
[ -x "$PY" ] || PY=$(command -v python3)
exec "$PY" "$HERE/build.py" "$@"
