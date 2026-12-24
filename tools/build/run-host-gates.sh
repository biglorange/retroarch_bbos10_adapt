#!/bin/sh
# Host-side build gates: LFS64 default configuration, source selection and
# QNX frontend lifecycle/ASan/UBSan regressions.  Fails closed on any error.
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PROJECT_ROOT=$(CDPATH= cd -- "$HERE/../.." && pwd)
HOST_PATH="/usr/local/bin:/usr/bin:/bin"
mkdir -p /tmp/opencode

echo "== build defaults: BB10/QNX LFS64 release/debug/test =="
env -u LD_LIBRARY_PATH -u QNX_HOST -u QNX_TARGET -u QNX_SDP_ROOT \
    PATH="$HOST_PATH" \
    python3 "$HERE/test-build-defaults.py"

echo "== explicit source selection and LFS64 default matrix =="
env -u LD_LIBRARY_PATH -u QNX_HOST -u QNX_TARGET -u QNX_SDP_ROOT \
    PATH="$HOST_PATH" \
    sh "$HERE/test-source-selection.sh"

echo "== root RetroArch helper LFS64 default/diagnostic matrix =="
env -u LD_LIBRARY_PATH -u QNX_HOST -u QNX_TARGET -u QNX_SDP_ROOT \
    PATH="$HOST_PATH" \
    sh "$HERE/test-build-helper-defaults.sh"

echo "== QNX frontend lifecycle + LFS64 build-script host regressions =="
if ! QNX_HOST_TEST_OUT="${QNX_HOST_TEST_OUT:-$PROJECT_ROOT/out/tmp/qnx-host-regressions-$$}" \
    sh "$HERE/run-qnx-host-regressions.sh" \
        "${BB10_RETROARCH_SOURCE:-$PROJECT_ROOT/projects/retroarch}"; then
    echo "QNX_HOST_GATE_FAIL" >&2
    exit 1
fi

echo "HOST_GATES_PASS"
