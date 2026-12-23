#!/bin/bash
# Experimental GCC9 driver wrapper: strip qcc-only -V<target> for existing
# project Makefiles, then run the container's arm-blackberry-qnx8eabi-gcc.
args=()
for a in "$@"; do
  case "$a" in
    -Vgcc_ntoarmv7le) ;;
    *) args+=("$a") ;;
  esac
done
exec arm-blackberry-qnx8eabi-gcc "${args[@]}"
