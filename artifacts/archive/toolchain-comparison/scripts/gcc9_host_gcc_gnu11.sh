#!/bin/sh
# Diagnostic workaround wrapper: same as gcc9_host_gcc.sh but rewrites
# -std=c99 / -std=gnu99 to gnu11 because the image's patched QNX stdint.h
# hides the C99 *_C/limits macros in pre-C11 mode.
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
args=()
for a in "$@"; do
  case "$a" in
    -std=c99|-std=gnu99) args+=("-std=gnu11") ;;
    *) args+=("$a") ;;
  esac
done
exec "$QNX_TARGET/bin/arm-blackberry-qnx8eabi-gcc" "${args[@]}"
