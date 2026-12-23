#!/bin/sh
# Isolated QNX toolchain build/optimization matrix for TOOLCHAIN-COMPARISON.
# Does not touch production build dirs, source trees, or dist.
set -u
EXP=/home/orange/Work/00_Code/01_BB10/ra136-adapt/work/toolchain-compare-20261217
WS=/home/orange/Work/00_Code/01_BB10
RA_SRC=$WS/ra136-adapt/work/src/retroarch-136-es2-79bfcb19
NANO_SRC=$WS/ra136-adapt/work/src/nano-j2me-src
MRP_SRC=$WS/bb10-mrp/vmrp-miyooflip
TOOLCHAIN=$WS/bb10-nanocoat/toolchain/bb10-qnx.cmake
RESULTS=$EXP/results.tsv
mkdir -p "$EXP/build" "$EXP/logs" "$EXP/artifacts"
[ -f "$RESULTS" ] || printf 'component\topt\tstatus\twall_s\tbytes\tsha256\ttarget\n' > "$RESULTS"
. "$WS/bb10-nanocoat/toolchain/bb10-env.sh" >/dev/null

now() { date +%s.%N; }
elapsed() { python3 -c "print('%.1f' % (float('$2')-float('$1')))"; }
record() { printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$1" "$2" "$3" "$4" "$5" "$6" "$7" >> "$RESULTS"; }

build_ra() {
    opt=$1
    dir="$EXP/build/ra-$opt"
    log="$EXP/logs/ra-$opt.log"
    obj="$dir/griffin.o"; out="$dir/RetroArch"
    mkdir -p "$dir"; : > "$log"
    if [ "$opt" = flto ]; then OFLAG="-O2 -flto"; else OFLAG="-$opt"; fi
    DEF="-DHAVE_RPNG -DHAVE_LIBRETRODB -DHAVE_CHEEVOS -DHAVE_FREETYPE -DHAVE_NEON -DHAVE_NULLINPUT -DWANT_MINIZ -DHAVE_OPENGL -DUSING_GL20 -D__STDC_CONSTANT_MACROS -DHAVE_BB10 -DHAVE_EGL -DHAVE_RJPEG -DHAVE_RBMP -DHAVE_RTGA -DHAVE_DYLIB -DHAVE_ALSA -DRARCH_INTERNAL -DHAVE_XMB -DHAVE_SHADERPIPELINE -DHAVE_MATERIALUI -DHAVE_RGUI -DHAVE_MENU -DRARCH_MOBILE -DSINC_LOWER_QUALITY -DHAVE_FBO -DHAVE_GRIFFIN -DHAVE_LANGEXTRA -D__LIBRETRO__ -DHAVE_DYNAMIC -DHAVE_ZLIB -DHAVE_OPENGLES -DHAVE_OPENGLES2 -DHAVE_AL -DHAVE_THREADS -DHAVE_OVERLAY -DHAVE_GLSL -DHAVE_NETWORKING -D_FORTIFY_SOURCE=2 -D_FILE_OFFSET_BITS=64"
    CODEGEN="$OFLAG -fstack-protector-strong -mfloat-abi=softfp -mfpu=vfpv3-d16 -mthumb -mlittle-endian -fPIE -frecord-gcc-switches -marm -mcpu=cortex-a9 -mfpu=neon -std=gnu99"
    t0=$(now)
    qcc -Vgcc_ntoarmv7le -Wall -Wno-switch -Wno-parentheses -Wno-unused \
        -I"$QNX_TARGET/usr/include/freetype2" -I"$QNX_TARGET/../target-override/usr/include" -I"$RA_SRC/libretro-common/include" \
        $DEF $CODEGEN -c "$RA_SRC/griffin/griffin.c" -o "$obj" >>"$log" 2>&1
    rc=$?
    if [ $rc -ne 0 ]; then
        t1=$(now); record retroarch "$opt" "COMPILE_FAIL" "$(elapsed $t0 $t1)" 0 - -; return 1
    fi
    asm_ok=1
    for s in "$RA_SRC/libretro-common/audio/conversion/float_to_s16_neon.S" "$RA_SRC/libretro-common/audio/conversion/s16_to_float_neon.S" "$RA_SRC/libretro-common/audio/resampler/drivers/sinc_resampler_neon.S"; do
        qcc -Vgcc_ntoarmv7le -mcpu=cortex-a9 -marm -mfpu=neon -mfloat-abi=softfp -c "$s" -o "$dir/$(basename "$s" .S).o" >>"$log" 2>&1 || asm_ok=0
    done
    if [ $asm_ok -ne 1 ]; then
        t1=$(now); record retroarch "$opt" "ASM_FAIL" "$(elapsed $t0 $t1)" 0 - -; return 1
    fi
    # FLTO requires flag at link too
    if [ "$opt" = flto ]; then LINKOPT="-flto"; else LINKOPT=""; fi
    qcc -Vgcc_ntoarmv7le -fPIE -pie $LINKOPT -o "$out" "$obj" "$dir/float_to_s16_neon.o" "$dir/s16_to_float_neon.o" "$dir/sinc_resampler_neon.o" \
        -lbps -lpackageinfo -lsocket -lasound -lOpenAL -lpng -lc -lz -lscreen -lEGL -lGLESv2 -lfreetype -lm >>"$log" 2>&1
    rc=$?; t1=$(now)
    if [ $rc -ne 0 ]; then record retroarch "$opt" "LINK_FAIL" "$(elapsed $t0 $t1)" 0 - -; return 1; fi
    sz=$(stat -c%s "$out"); sha=$(sha256sum "$out" | cut -d' ' -f1)
    record retroarch "$opt" OK "$(elapsed $t0 $t1)" "$sz" "$sha" "arm-unknown-nto-qnx8.0.0eabi ELF32 DYN"
}

build_nano() {
    opt=$1
    dir="$EXP/build/nano-$opt"
    log="$EXP/logs/nano-$opt.log"
    rm -rf -- "$dir"
    mkdir -p "$dir"; : > "$log"
    if [ "$opt" = flto ]; then OPTFLAGS="-O2 -DNDEBUG -flto"; LINKFLAGS="-flto"; else OPTFLAGS="-$opt -DNDEBUG"; LINKFLAGS=""; fi
    t0=$(now)
    cmake -S "$NANO_SRC" -B "$dir" -G Ninja \
        -DCMAKE_TOOLCHAIN_FILE="$TOOLCHAIN" \
        -DCMAKE_BUILD_TYPE=Release \
        -DCMAKE_C_FLAGS_RELEASE="$OPTFLAGS" \
        -DCMAKE_SHARED_LINKER_FLAGS_RELEASE="$LINKFLAGS" \
        -DNJ_BUILD_TESTS=OFF -DNJ_BUILD_SDL2=OFF -DNJ_BUILD_CLI=OFF \
        -DNJ_BUILD_LIBRETRO=ON -DNJ_LIBRETRO_NO_SHUTDOWN=OFF \
        -DNJ_BUILD_POSIX_NETWORK=OFF -DNJ_BUILD_WEB=OFF -DNJ_BUILD_EMBEDDED_PORTS=OFF \
        -DNJ_LIBRETRO_LETTERBOX=enabled >>"$log" 2>&1
    if [ $? -ne 0 ]; then t1=$(now); record nano_j2me "$opt" CONFIGURE_FAIL "$(elapsed $t0 $t1)" 0 - -; return 1; fi
    cmake --build "$dir" --target nano_j2me_libretro --parallel 8 >>"$log" 2>&1
    rc=$?; t1=$(now)
    if [ $rc -ne 0 ]; then record nano_j2me "$opt" BUILD_FAIL "$(elapsed $t0 $t1)" 0 - -; return 1; fi
    out="$dir/libretro/nano_j2me_libretro.so"
    sz=$(stat -c%s "$out"); sha=$(sha256sum "$out" | cut -d' ' -f1)
    record nano_j2me "$opt" OK "$(elapsed $t0 $t1)" "$sz" "$sha" "arm-unknown-nto-qnx8.0.0eabi ELF32"
}

build_vmrp() {
    opt=$1
    dir="$EXP/build/vmrp-$opt"
    log="$EXP/logs/vmrp-$opt.log"
    rm -rf -- "$dir"
    mkdir -p "$dir"; : > "$log"
    t0=$(now)
    EXP_OPT="$opt" make -C "$MRP_SRC" -f Makefile.qnx.native BUILD_DIR="$dir" \
        CC="python3 $EXP/scripts/qcc_opt.py" -j8 >>"$log" 2>&1
    rc=$?; t1=$(now)
    if [ $rc -ne 0 ]; then record vmrp "$opt" BUILD_FAIL "$(elapsed $t0 $t1)" 0 - -; return 1; fi
    out="$dir/vmrp_libretro_qnx.so"
    sz=$(stat -c%s "$out"); sha=$(sha256sum "$out" | cut -d' ' -f1)
    record vmrp "$opt" OK "$(elapsed $t0 $t1)" "$sz" "$sha" "arm-unknown-nto-qnx8.0.0eabi ELF32"
}

for comp in ${1:-retroarch nano_j2me vmrp}; do
  for opt in ${2:-O0 O2 O3 Os flto}; do
    case "$comp" in
      retroarch) build_ra "$opt" ;;
      nano_j2me) build_nano "$opt" ;;
      vmrp) build_vmrp "$opt" ;;
    esac
    echo "done $comp $opt"
  done
done
