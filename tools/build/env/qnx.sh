#!/bin/sh
# Source-only QNX/BBNDK environment helper. Requires PROJECT_ROOT to be set.
: "${PROJECT_ROOT:?PROJECT_ROOT must be set before sourcing tools/build/env/qnx.sh}"
QNX_SDP_ROOT="${QNX_SDP_ROOT:-$PROJECT_ROOT/toolchain/bbndk}"
BBNDK_ROOT="$QNX_SDP_ROOT"
QNX_HOST="$QNX_SDP_ROOT/host_10_3_1_12/linux/x86"
QNX_TARGET="$QNX_SDP_ROOT/target_10_3_1_995/qnx6"
export PROJECT_ROOT QNX_SDP_ROOT BBNDK_ROOT QNX_HOST QNX_TARGET
export PATH="$QNX_HOST/usr/bin:$PATH"
export LD_LIBRARY_PATH="$QNX_HOST/usr/lib:$QNX_HOST/usr/lib32${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
