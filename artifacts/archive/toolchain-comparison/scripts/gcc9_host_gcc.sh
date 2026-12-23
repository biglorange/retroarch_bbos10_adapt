#!/bin/sh
# Host-side wrapper around the GCC 9.3.0 toolchain extracted from
# sw7ft/bb10-gcc9. Mirrors env.sh paths relative to the extraction root.
ROOT=/home/orange/Work/00_Code/01_BB10/ra136-adapt/work/toolchain-compare-20261217/docker/sw7ft/root
export GCC_VER=9.3.0
export BBNDK_ROOT="$ROOT/bbndk"
export BBNDK_TARGET="$ROOT/bbndk/target_10_3_1_995/qnx6"
export BBNDK_HOST="$ROOT/bbndk/host_10_3_1_12/linux/x86"
export BBNDK_ABI=arm-unknown-nto-qnx8.0.0eabi
export QNX_VERSION=qnx800
export QNX_TARGET="$ROOT/qnx800"
export QNX_HOST="$QNX_TARGET/x86_64-linux"
export QNX_INC="$QNX_TARGET/include"
export QNX_ARCH=armle-v7
export QNX_ABI=arm-blackberry-qnx8eabi
export QNX_BIN="$QNX_TARGET/bin"
export QNX_PREBUILT="$QNX_TARGET/$QNX_ABI"
export QNX_PREBUILT_BIN="$QNX_HOST/$QNX_ABI/bin"
export QNX_PREBUILT_LIBEXEC="$QNX_HOST/$QNX_ABI/lib64"
export QNX_PREBUILT_GCCLIB="$QNX_PREBUILT_LIBEXEC/gcc/$QNX_ABI/$GCC_VER"
export PATH="$QNX_TARGET/bin:$QNX_HOST/usr/python32/bin:$QNX_BIN:$QNX_PREBUILT_BIN:$PATH"
export LD_LIBRARY_PATH="$QNX_PREBUILT_LIBEXEC:${LD_LIBRARY_PATH:-}"
exec "$QNX_TARGET/bin/arm-blackberry-qnx8eabi-gcc" "$@"
