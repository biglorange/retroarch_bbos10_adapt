#!/bin/sh
# Create or refresh the pinned FreeType/font Python environment at .venv/freetype.
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PROJECT_ROOT=$(CDPATH= cd -- "$HERE/../.." && pwd)
VENV="$PROJECT_ROOT/.venv/freetype"
LOCK="$PROJECT_ROOT/tools/build/env/requirements-freetype.lock"
if [ -x "$VENV/bin/python" ] && sh "$HERE/check-freetype-env.sh" >/dev/null 2>&1; then
    echo "FreeType venv already satisfies lock: $VENV"
    exit 0
fi
command -v uv >/dev/null 2>&1 || { echo "uv not found; cannot create FreeType venv" >&2; exit 1; }
mkdir -p "$PROJECT_ROOT/.venv"
if [ ! -x "$VENV/bin/python" ]; then
    uv venv --python 3.14.10 "$VENV"
fi
uv pip install --python "$VENV/bin/python" -r "$LOCK"
sh "$HERE/check-freetype-env.sh"
