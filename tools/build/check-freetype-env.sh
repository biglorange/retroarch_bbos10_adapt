#!/bin/sh
# Verify the pinned .venv/freetype environment against the lock and historical baseline.
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PROJECT_ROOT=$(CDPATH= cd -- "$HERE/../.." && pwd)
PY="$PROJECT_ROOT/.venv/freetype/bin/python"
EXPECT_PY="3.14.10"
EXPECT_PILLOW="13.0.0"
EXPECT_FT="2.14.3"
fail=0
if [ ! -x "$PY" ]; then
    echo "FAIL freetype-venv: missing $PY (expected Python $EXPECT_PY, Pillow $EXPECT_PILLOW, FreeType $EXPECT_FT)"
    echo "     recovery: ./build.sh setup  (or tools/build/setup-freetype-env.sh)"
    exit 1
fi
actual=$("$PY" - <<'PY' 2>/dev/null || true
import sys, platform
print(sys.version.split()[0])
PY
)
if [ "$actual" = "$EXPECT_PY" ]; then echo "PASS freetype-python: $actual"; else echo "FAIL freetype-python: expected $EXPECT_PY, actual ${actual:-unavailable}"; fail=1; fi
arch=$("$PY" -c 'import platform; print(platform.machine()+" "+platform.system())' 2>/dev/null || true)
if [ "$arch" = "x86_64 Linux" ]; then echo "PASS freetype-platform: $arch"; else echo "FAIL freetype-platform: expected x86_64 Linux, actual ${arch:-unavailable}"; fail=1; fi
pillow=$("$PY" -c 'import PIL; print(PIL.__version__)' 2>/dev/null || true)
if [ "$pillow" = "$EXPECT_PILLOW" ]; then echo "PASS pillow: $pillow"; else echo "FAIL pillow: expected $EXPECT_PILLOW, actual ${pillow:-unavailable}"; fail=1; fi
ft=$("$PY" -c 'import PIL.features as f; print(f.version("freetype2"))' 2>/dev/null || true)
if [ "$ft" = "$EXPECT_FT" ]; then echo "PASS freetype-native: $ft"; else echo "FAIL freetype-native: expected $EXPECT_FT, actual ${ft:-unavailable}"; fail=1; fi
exit $fail
