#!/bin/sh
# Run RetroArch's QNX host/ASan/UBSan regressions for an explicit source tree.
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PROJECT_ROOT=$(CDPATH= cd -- "$HERE/../.." && pwd)
SRC=${1:-${BB10_RETROARCH_SOURCE:-$PROJECT_ROOT/projects/retroarch}}
[ -d "$SRC" ] || { echo "error: RetroArch source not found: $SRC" >&2; exit 1; }
SCRIPT="$SRC/tests/qnx/run_host_regressions.sh"
[ -f "$SCRIPT" ] || {
    echo "error: missing QNX host regression entrypoint: $SCRIPT" >&2
    exit 1
}
TS=$(date +%Y%m%d-%H%M%S)-$$
OUT_ROOT=${QNX_HOST_TEST_OUT:-$PROJECT_ROOT/out/tmp/qnx-host-regressions-$TS}
mkdir -p "$OUT_ROOT"
echo "== QNX frontend host regressions: source=$SRC out=$OUT_ROOT"
# Always run with a clean host environment; never let caller LD_LIBRARY_PATH or
# QNX env leak into host sanitizer binaries.
env -u LD_LIBRARY_PATH -u QNX_HOST -u QNX_TARGET -u QNX_SDP_ROOT \
    PATH="/usr/local/bin:/usr/bin:/bin" \
    QNX_HOST_TEST_OUT="$OUT_ROOT" \
    sh "$SCRIPT"
echo "QNX_HOST_REGRESSIONS_PASS"
