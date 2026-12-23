#!/usr/bin/env bash
# Rebuild the isolated host HD prototype and re-run key validation captures.
# Never modifies formal source/build/dist/archives; never touches a device.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../../../.." && pwd)"
E="$ROOT/ra136-adapt/experiments/java-font"
P="$E/proto"
SRC="$ROOT/ra136-adapt/work/src/nano-j2me-src"

rm -rf "$P/src" "$P/build"
cp -a "$SRC" "$P/src"
rm -rf "$P/src/build" "$P/src/.git"
( cd "$P/src" && patch -p1 < "$P/hd-prototype.patch" )

cmake -S "$P/src" -B "$P/build" -G Ninja \
  -DCMAKE_BUILD_TYPE=Release -DNJ_BUILD_TESTS=OFF -DNJ_BUILD_SDL2=OFF \
  -DNJ_BUILD_CLI=OFF -DNJ_BUILD_LIBRETRO=ON \
  -DNJ_LIBRETRO_LETTERBOX=enabled -DNJ_LIBRETRO_NO_SHUTDOWN=OFF \
  -DNJ_BUILD_POSIX_NETWORK=OFF -DNJ_BUILD_WEB=OFF \
  -DNJ_BUILD_EMBEDDED_PORTS=OFF > "$P/configure.log" 2>&1
cmake --build "$P/build" --target nano_j2me_libretro --parallel 8 > "$P/build.log" 2>&1

mkdir -p "$P/outputs"
run_one() { # name jar frames
  local name="$1" jar="$2" frames="$3"
  local save="/tmp/opencode/nj-proto-$name-$$"
  rm -rf "$save"; mkdir -p "$save"
  env nano_j2me_font=auto nano_j2me_deterministic=enabled nano_j2me_device=nokia6230 \
    NJ_HD_PROTO_LOGICAL_PPM="$P/outputs/${name}_logical.ppm" \
    "$E/tools/libretro_harness" "$P/build/libretro/nano_j2me_libretro.so" \
    "$E/fixtures/system" "$save" "$jar" "$frames" "$P/outputs/${name}_hd640.ppm" \
    > "$P/outputs/${name}.log" 2>&1
  rm -rf "$save"
}
run_one fontmatrix "$E/fixtures/fontmatrix.jar" 30
run_one textdemo "$E/fixtures/textdemo.jar" 20
run_one star600 "$ROOT/Games/Java/角色扮演/星辰变-四九天劫.jar" 600
run_one m3gstill "$E/fixtures/m3gstilldemo.jar" 20

echo "prototype rebuilt; outputs in $P/outputs"
