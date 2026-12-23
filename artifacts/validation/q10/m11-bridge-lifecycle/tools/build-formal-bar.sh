#!/bin/sh
# Historical formal BAR recipe for M11 (documentation/reproduction only).
# Inputs are frozen read-only artifacts; output path is a new unique file.
set -eu
ROOT=/home/orange/Work/00_Code/01_BB10
BUILD=${1:?usage: build-formal-bar.sh BUILD_DIR MRP_MIDI_CORE}
MRP_MIDI=${2:?usage: build-formal-bar.sh BUILD_DIR MRP_MIDI_CORE}
mkdir -p "$BUILD/cores" "$BUILD/info"
cp "$MRP_MIDI" "$BUILD/cores/vmrp_libretro_qnx.so"
cp "$ROOT/artifacts/validation/code-fixes/finalized/java/nano_j2me_libretro.so" \
   "$BUILD/cores/nano_j2me_libretro_qnx.so"
cp "$ROOT/ra136-adapt/cores/vmrp_libretro.info" "$BUILD/info/vmrp_libretro.info"
cp "$ROOT/ra136-adapt/cores/nano_j2me_libretro.info" "$BUILD/info/nano_j2me_libretro.info"
python3 "$ROOT/ra136-adapt/scripts/repack-bar-frontend.py" \
  --base "$ROOT/ra136-adapt/dist/RetroArch-1_3_6_3-ES2.bar" \
  --frontend "$ROOT/artifacts/validation/code-fixes/finalized/retroarch/RetroArch" \
  --output "$BUILD/step1-frontend.bar"
python3 "$ROOT/ra136-adapt/scripts/repack-bar-136.py" \
  --cores "$BUILD/cores" --info "$BUILD/info" \
  --extra-info "$ROOT/ra136-adapt/config/info" \
  --font "$ROOT/ra136-adapt/baseline-20261207/MHeiM.ttf" \
  "$BUILD/step1-frontend.bar" "$BUILD/RetroArch-1_3_6_3-ES2-ra136-20261223.bar"
