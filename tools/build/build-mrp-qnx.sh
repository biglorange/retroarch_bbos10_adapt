#!/bin/sh
# Build the VMRP libretro core for BB10/QNX from an explicit source tree into
# an explicit output root, reading shared MIDI sources read-only from the root
# repository's modules/midi-synth.
#
# Used for explicit source-path/output-dir builds; the default build keeps
# calling projects/mrp/tools/build_qnx.sh unchanged.
#
# Usage:
#   build-mrp-qnx.sh --src DIR --out-root DIR --midi 1|0 [--midi-dir DIR]
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PROJECT_ROOT=$(CDPATH= cd -- "$HERE/../.." && pwd)
export PROJECT_ROOT

SRC=""
OUT_ROOT=""
MIDI="1"
MIDI_DIR="$PROJECT_ROOT/modules/midi-synth"
while [ $# -gt 0 ]; do
    case "$1" in
        --src) [ $# -ge 2 ] || exit 2; SRC="$2"; shift 2 ;;
        --out-root) [ $# -ge 2 ] || exit 2; OUT_ROOT="$2"; shift 2 ;;
        --midi) [ $# -ge 2 ] || exit 2; MIDI="$2"; shift 2 ;;
        --midi-dir) [ $# -ge 2 ] || exit 2; MIDI_DIR="$2"; shift 2 ;;
        *) echo "usage: $0 --src DIR --out-root DIR --midi 1|0 [--midi-dir DIR]" >&2; exit 2 ;;
    esac
done
[ -n "$SRC" ] && [ -n "$OUT_ROOT" ] || { echo "usage: $0 --src DIR --out-root DIR --midi 1|0 [--midi-dir DIR]" >&2; exit 2; }
case "$MIDI" in 1|0) ;; *) echo "!! --midi must be 1 or 0" >&2; exit 2 ;; esac
SRC=$(CDPATH= cd -- "$SRC" && pwd)
OUT_ROOT=$(CDPATH= cd -- "$OUT_ROOT" && pwd)
[ -f "$SRC/Makefile.qnx.native" ] || { echo "!! missing MRP Makefile.qnx.native at $SRC" >&2; exit 1; }
[ -d "$MIDI_DIR/include" ] || { echo "!! missing shared MIDI_DIR at $MIDI_DIR" >&2; exit 1; }
. "$PROJECT_ROOT/tools/build/env/qnx.sh"
command -v make >/dev/null 2>&1 || { echo "make not found" >&2; exit 1; }
command -v qcc >/dev/null 2>&1 || { echo "qcc not found in QNX environment" >&2; exit 1; }

if [ "$MIDI" = "1" ]; then TAG=midi; OUT_NAME=vmrp_libretro_qnx.so; else TAG=nomidi; OUT_NAME=vmrp_libretro_qnx-nomidi.so; fi
TS=$(date +%Y%m%d-%H%M%S)-$$
BUILD_DIR="$OUT_ROOT/tmp/mrp-$TAG-$TS"
JOBS=${JOBS:-$(nproc 2>/dev/null || echo 4)}
mkdir -p "$BUILD_DIR" "$OUT_ROOT/cores"
make -C "$SRC" -f Makefile.qnx.native \
    CC=qcc BUILD_DIR="$BUILD_DIR" \
    VMRP_ENABLE_MIDI="$MIDI" \
    MIDI_DIR="$MIDI_DIR" \
    -j"$JOBS"
[ -s "$BUILD_DIR/vmrp_libretro_qnx.so" ] || { echo "build produced no core library in $BUILD_DIR" >&2; exit 1; }
OUT_SO="$OUT_ROOT/cores/$OUT_NAME"
cp -f "$BUILD_DIR/vmrp_libretro_qnx.so" "$OUT_SO"
if [ -f "$PROJECT_ROOT/tools/build/source-state.py" ] && command -v python3 >/dev/null 2>&1; then
    python3 "$PROJECT_ROOT/tools/build/source-state.py" repo \
        --name mrp --path "$SRC" --rel-path projects/mrp --pretty \
        > "$OUT_SO.build-info.json" || true
fi
echo "bb10_version: ${BB10_VERSION:-unknown}"
echo "PASS mrp-build $OUT_SO MIDI=$MIDI source=$SRC $(wc -c <"$OUT_SO") bytes sha256=$(sha256sum "$OUT_SO" | awk '{print $1}')"
