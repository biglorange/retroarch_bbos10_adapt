#!/usr/bin/env bash
# Reproduce the offline input captures used by simulate.py.
# Does NOT touch the device, formal sources, formal builds, or archives.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
E="$ROOT/ra136-adapt/experiments/java-font"
SRC="$ROOT/ra136-adapt/work/src/nano-j2me-src"
FONT="$ROOT/ra136-adapt/baseline-20261207/MHeiM.ttf"
CLI="$ROOT/bb10-mrp/build/linux-nano-j2me/nj2me"

# 1. Host libretro core, same source and feature macros as the Q10 core
#    (AA builtin CJK/Latin, TTF, letterbox enabled).
if [ ! -x "$E/build/nano-linux/libretro/nano_j2me_libretro.so" ]; then
  cmake -S "$SRC" -B "$E/build/nano-linux" -G Ninja \
    -DCMAKE_BUILD_TYPE=Release -DNJ_BUILD_TESTS=OFF -DNJ_BUILD_SDL2=OFF \
    -DNJ_BUILD_CLI=OFF -DNJ_BUILD_LIBRETRO=ON \
    -DNJ_LIBRETRO_LETTERBOX=enabled -DNJ_LIBRETRO_NO_SHUTDOWN=OFF \
    -DNJ_BUILD_POSIX_NETWORK=OFF -DNJ_BUILD_WEB=OFF \
    -DNJ_BUILD_EMBEDDED_PORTS=OFF
  cmake --build "$E/build/nano-linux" --target nano_j2me_libretro --parallel 8
fi
# Mono builtin reference core (only NJ_ENABLE_FONT_CJK_AA differs).
if [ ! -x "$E/build/nano-linux-mono/libretro/nano_j2me_libretro.so" ]; then
  cmake -S "$SRC" -B "$E/build/nano-linux-mono" -G Ninja \
    -DCMAKE_BUILD_TYPE=Release -DNJ_BUILD_TESTS=OFF -DNJ_BUILD_SDL2=OFF \
    -DNJ_BUILD_CLI=OFF -DNJ_BUILD_LIBRETRO=ON \
    -DNJ_LIBRETRO_LETTERBOX=enabled -DNJ_ENABLE_FONT_CJK_AA=0 \
    -DNJ_BUILD_POSIX_NETWORK=OFF -DNJ_BUILD_WEB=OFF \
    -DNJ_BUILD_EMBEDDED_PORTS=OFF
  cmake --build "$E/build/nano-linux-mono" --target nano_j2me_libretro --parallel 8
fi

if [ ! -x "$E/tools/libretro_harness" ]; then
  gcc -O2 -I "$SRC/src/port/libretro" \
    "$E/tools/libretro_harness.c" -ldl -o "$E/tools/libretro_harness"
fi

mkdir -p "$E/fixtures/system/nano_j2me" "$E/fixtures/system_builtin"
cp -f "$FONT" "$E/fixtures/system/nano_j2me/font.ttf"

# Fixtures are built from source in fixtures/; see build_fixtures.sh.

capture() { # name core system fontmode jar frames
  local name="$1" core="$2" sys="$3" mode="$4" jar="$5" frames="$6"
  local save
  save="$(mktemp -d /tmp/opencode/nj-font-save.XXXXXX)"
  env nano_j2me_font="$mode" nano_j2me_deterministic=enabled \
    nano_j2me_device=nokia6230 \
    "$E/tools/libretro_harness" "$core" "$sys" "$save" "$jar" "$frames" \
    "$E/outputs/base320/${name}_320.ppm" \
    > "$E/outputs/base320/${name}.log" 2>&1
  rm -rf "$save"
}

# Actual Q10 path: auto font => system/nano_j2me/font.ttf (MHeiM bytes), 320x320 output.
capture fontmatrix_ttf   "$E/build/nano-linux/libretro/nano_j2me_libretro.so" "$E/fixtures/system" auto "$E/fixtures/fontmatrix.jar" 30
capture textdemo_ttf     "$E/build/nano-linux/libretro/nano_j2me_libretro.so" "$E/fixtures/system" auto "$E/fixtures/textdemo.jar" 20
capture star600_ttf      "$E/build/nano-linux/libretro/nano_j2me_libretro.so" "$E/fixtures/system" auto "$ROOT/Games/Java/角色扮演/星辰变-四九天劫.jar" 600
# Builtin AA and builtin 1bpp references.
capture fontmatrix_builtin "$E/build/nano-linux/libretro/nano_j2me_libretro.so" "$E/fixtures/system_builtin" builtin "$E/fixtures/fontmatrix.jar" 30
capture textdemo_builtin "$E/build/nano-linux/libretro/nano_j2me_libretro.so" "$E/fixtures/system_builtin" builtin "$E/fixtures/textdemo.jar" 20
capture star600_builtin  "$E/build/nano-linux/libretro/nano_j2me_libretro.so" "$E/fixtures/system_builtin" builtin "$ROOT/Games/Java/角色扮演/星辰变-四九天劫.jar" 600
capture fontmatrix_mono  "$E/build/nano-linux-mono/libretro/nano_j2me_libretro.so" "$E/fixtures/system_builtin" builtin "$E/fixtures/fontmatrix.jar" 30

# CLI HD rasterization references: logical 240x320 rendered at 1x/2x/3x with
# physical-size TTF outlines (--font) or builtin bitmap HD glyph path (no --font).
for rs in 1 2 3; do
  for font in ttf builtin; do
    d="$(mktemp -d /tmp/opencode/nj-font-hd.XXXXXX)"
    rms="$(mktemp -d /tmp/opencode/nj-font-hd-rms.XXXXXX)"
    if [ "$font" = ttf ]; then extra=(--font "$FONT"); else extra=(); fi
    "$CLI" --port headless --heap 16 --fps 60 --run-frames 5 --deterministic \
      "${extra[@]}" --render-scale "$rs" --dump-every 1 --dump-frames "$d/" \
      --rms-dir "$rms" "$E/fixtures/fontmatrix.jar" >/dev/null 2>&1
    cp "$d/00005.ppm" "$E/outputs/hd/fontmatrix_${font}_${rs}.ppm"
    rm -rf "$d" "$rms"
  done
done
echo "captures complete"
