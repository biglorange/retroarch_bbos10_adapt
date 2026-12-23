#!/bin/sh
# Makefile driver for GCC9 host experiment: strip qcc -V and rewrite C99 std
# flag to gnu11 (workaround for image's patched QNX stdint.h).
EXP=/home/orange/Work/00_Code/01_BB10/ra136-adapt/work/toolchain-compare-20261217
args=""
for a in "$@"; do
  case "$a" in
    -Vgcc_ntoarmv7le) ;;
    -std=gnu99|-std=c99) args="$args -std=gnu11" ;;
    *) args="$args '$a'" ;;
  esac
done
eval exec "$EXP/scripts/gcc9_host_gcc_gnu11.sh" $args
