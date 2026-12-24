#!/bin/sh
# Build the RetroArch 1.3.6.3-ES2 BB10 frontend from an explicit source tree
# into an explicit output root.
#
# This helper is used when the root build is invoked with an explicit
# --output-dir / --retroarch-source / --retroarch-variant selection.  It uses
# the same verified single-TU griffin compile/link flags as
# projects/retroarch/bb10-adapt/scripts/build-retroarch-136.sh, but writes
# build intermediates under OUT_ROOT/tmp and the final artifact/evidence under
# OUT_ROOT/cores without touching the formal source checkout.
#
# Usage:
#   build-retroarch-qnx.sh <release|release-lfs64|off64|off32> --src DIR --out-root DIR
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PROJECT_ROOT=$(CDPATH= cd -- "$HERE/../.." && pwd)
export PROJECT_ROOT

REQUESTED_VARIANT=""
VARIANT=""
SRC=""
OUT_ROOT=""
while [ $# -gt 0 ]; do
    case "$1" in
        release|release-lfs64|off64|off32)
            REQUESTED_VARIANT="$1"; shift ;;
        --src)
            [ $# -ge 2 ] || { echo "usage: $0 <release|release-lfs64|off64|off32> --src DIR --out-root DIR" >&2; exit 2; }
            SRC="$2"; shift 2 ;;
        --out-root)
            [ $# -ge 2 ] || { echo "usage: $0 <release|release-lfs64|off64|off32> --src DIR --out-root DIR" >&2; exit 2; }
            OUT_ROOT="$2"; shift 2 ;;
        *)
            echo "usage: $0 <release|release-lfs64|off64|off32> --src DIR --out-root DIR" >&2; exit 2 ;;
    esac
done
[ -n "$REQUESTED_VARIANT" ] && [ -n "$SRC" ] && [ -n "$OUT_ROOT" ] || {
    echo "usage: $0 <release|release-lfs64|off64|off32> --src DIR --out-root DIR" >&2
    exit 2
}
SRC=$(CDPATH= cd -- "$SRC" && pwd)
mkdir -p "$OUT_ROOT"
OUT_ROOT=$(CDPATH= cd -- "$OUT_ROOT" && pwd)
[ -f "$SRC/griffin/griffin.c" ] || { echo "!! RetroArch source missing griffin/griffin.c at $SRC" >&2; exit 1; }

. "$PROJECT_ROOT/tools/build/env/qnx.sh"
command -v qcc >/dev/null 2>&1 || { echo "!! qcc not found after loading QNX environment" >&2; exit 1; }

case "$REQUESTED_VARIANT" in
    release|release-lfs64)
        VARIANT="release"
        EXTRA_CFLAGS="-D_FILE_OFFSET_BITS=64"
        LFS64_ENABLED="yes"
        LFS64_CONFIG="default-on"
        RELEASE_ELIGIBLE="yes"
        ;;
    off64)
        VARIANT="off64"
        EXTRA_CFLAGS="-D_FILE_OFFSET_BITS=64"
        LFS64_ENABLED="yes"
        LFS64_CONFIG="legacy-lfs64-alias"
        RELEASE_ELIGIBLE="yes"
        ;;
    off32)
        VARIANT="off32"
        EXTRA_CFLAGS=""
        LFS64_ENABLED="no"
        LFS64_CONFIG="diagnostic-off"
        RELEASE_ELIGIBLE="no"
        ;;
    *) echo "!! unknown variant: $REQUESTED_VARIANT" >&2; exit 2 ;;
esac

CC="qcc"
TARGET="-Vgcc_ntoarmv7le"
DEFINES="-DHAVE_RPNG -DHAVE_LIBRETRODB -DHAVE_CHEEVOS -DHAVE_FREETYPE -DHAVE_NEON \
-DHAVE_NULLINPUT -DWANT_MINIZ -DHAVE_OPENGL -DUSING_GL20 -D__STDC_CONSTANT_MACROS \
-DHAVE_BB10 -DHAVE_EGL -DHAVE_RJPEG -DHAVE_RBMP -DHAVE_RTGA -DHAVE_DYLIB \
-DHAVE_ALSA -DRARCH_INTERNAL -DHAVE_XMB -DHAVE_SHADERPIPELINE -DHAVE_MATERIALUI \
-DHAVE_RGUI -DHAVE_MENU -DRARCH_MOBILE -DSINC_LOWER_QUALITY -DHAVE_FBO \
-DHAVE_GRIFFIN -DHAVE_LANGEXTRA -D__LIBRETRO__ -DHAVE_DYNAMIC -DHAVE_ZLIB \
-DHAVE_OPENGLES -DHAVE_OPENGLES2 -DHAVE_AL -DHAVE_THREADS -DHAVE_OVERLAY \
-DHAVE_GLSL -DHAVE_NETWORKING -D_FORTIFY_SOURCE=2"
WARN="-Wall -Wno-switch -Wno-parentheses -Wno-unused"
CODEGEN="-O2 -fstack-protector-strong -mfloat-abi=softfp -mfpu=vfpv3-d16 \
-mthumb -mlittle-endian -fPIE -frecord-gcc-switches -marm \
-mcpu=cortex-a9 -mfpu=neon -std=gnu99"
INCLUDES="-I$QNX_TARGET/usr/include/freetype2 \
-I$QNX_TARGET/../target-override/usr/include \
-I$SRC/libretro-common/include"
LIBS="-lbps -lpackageinfo -lsocket -lasound -lOpenAL -lpng -lc -lz -lscreen \
-lEGL -lGLESv2 -lfreetype -lm"
ASM_SRCS="$SRC/libretro-common/audio/conversion/float_to_s16_neon.S \
$SRC/libretro-common/audio/conversion/s16_to_float_neon.S \
$SRC/libretro-common/audio/resampler/drivers/sinc_resampler_neon.S"
ASM_FLAGS="-mcpu=cortex-a9 -marm -mfpu=neon -mfloat-abi=softfp"

TS=$(date +%Y%m%d-%H%M%S)-$$
OUT="$OUT_ROOT/tmp/retroarch-$VARIANT-$TS"
mkdir -p "$OUT_ROOT/cores" "$OUT"
LOG="$OUT/build.log"

LFS64_ABI_CHECK="not_applicable"
if [ "$LFS64_ENABLED" = "yes" ]; then
    cat > "$OUT/lfs64_abi_check.c" <<'EOF'
#include <sys/platform.h>
#include <sys/types.h>
typedef char bb10_lfs64_off_bits_must_be_64[(__OFF_BITS__ == 64) ? 1 : -1];
typedef char bb10_lfs64_off_t_must_be_8[(sizeof(off_t) == 8) ? 1 : -1];
EOF
    if ! $CC $TARGET -std=gnu99 $EXTRA_CFLAGS -c "$OUT/lfs64_abi_check.c" \
        -o "$OUT/lfs64_abi_check.o" >>"$LOG" 2>&1; then
        echo "LFS64 ABI check FAILED ($VARIANT); last errors:"
        grep -nE 'error|Error 1' "$LOG" | head -20 || true
        tail -n 15 "$LOG"
        exit 1
    fi
    LFS64_ABI_CHECK="PASS (__OFF_BITS__=64, sizeof(off_t)=8)"
fi

echo "== building $REQUESTED_VARIANT (config=$VARIANT) source=$SRC -> $OUT"
if ! $CC $TARGET $WARN $INCLUDES $DEFINES $CODEGEN $EXTRA_CFLAGS \
    -c "$SRC/griffin/griffin.c" -o "$OUT/griffin.o" >"$LOG" 2>&1; then
    echo "compile FAILED ($VARIANT); last errors:"
    grep -nE 'error|Error 1' "$LOG" | head -20 || true
    tail -n 15 "$LOG"
    exit 1
fi

OBJS="$OUT/griffin.o"
for s in $ASM_SRCS; do
    o="$OUT/$(basename "$s" .S).o"
    if ! $CC $TARGET $ASM_FLAGS -c "$s" -o "$o" >>"$LOG" 2>&1; then
        echo "asm compile FAILED ($s); last errors:"
        grep -nE 'error|Error 1' "$LOG" | head -20 || true
        tail -n 15 "$LOG"
        exit 1
    fi
    OBJS="$OBJS $o"
done

if ! $CC $TARGET -fPIE -pie -o "$OUT/RetroArch" $OBJS $LIBS >>"$LOG" 2>&1; then
    echo "link FAILED ($VARIANT); last errors:"
    grep -nE 'error|undefined reference' "$LOG" | head -20 || true
    tail -n 15 "$LOG"
    exit 1
fi

git_info() {
    _repo=$1; shift
    _out=$(git -C "$_repo" "$@" 2>/dev/null || true)
    if [ -z "$_out" ]; then echo "unknown"; else printf '%s' "$_out" | tr '\n' ',' | sed 's/,*$//'; fi
}
SRC_HEAD=$(git_info "$SRC" rev-parse HEAD)
SRC_BRANCH=$(git_info "$SRC" rev-parse --abbrev-ref HEAD)
SRC_TAGS=$(git_info "$SRC" tag --points-at HEAD)
RAW_STATUS=$(git -C "$SRC" status --porcelain 2>/dev/null || true)
if [ -n "$RAW_STATUS" ]; then SRC_DIRTY="yes"; SRC_STATUS_COUNT=$(printf '%s\n' "$RAW_STATUS" | wc -l | tr -d ' '); else SRC_DIRTY="no"; SRC_STATUS_COUNT="0"; fi

{
    echo "requested_variant=$REQUESTED_VARIANT"
    echo "variant=$VARIANT"
    echo "build_type=Release"
    echo "lfs64_default=yes"
    echo "lfs64_config=$LFS64_CONFIG"
    echo "lfs64_enabled=$LFS64_ENABLED"
    echo "lfs64_abi_check=$LFS64_ABI_CHECK"
    echo "release_eligible=$RELEASE_ELIGIBLE"
    echo "bb10_version=${BB10_VERSION:-unknown}"
    if [ "$LFS64_ENABLED" = "yes" ]; then
        echo "version_label=1.3.6.3-LFS64"
        echo "build_status=LOCAL-BUILD-PASS"
    fi
    echo "source=$SRC"
    echo "source_head=$SRC_HEAD"
    echo "source_branch=$SRC_BRANCH"
    echo "source_tags_at_head=$SRC_TAGS"
    echo "source_dirty=$SRC_DIRTY"
    echo "source_status_count=$SRC_STATUS_COUNT"
    echo "extra_cflags=$EXTRA_CFLAGS"
    echo "defines=$DEFINES"
    echo "codegen=$CODEGEN"
    echo "libs=$LIBS"
    echo "qnx_target=$QNX_TARGET"
    echo "qcc=$($CC -V 2>&1 | grep -m1 4.6.3 || true)"
    echo "compile_command=$CC $TARGET $WARN $INCLUDES $DEFINES $CODEGEN $EXTRA_CFLAGS -c $SRC/griffin/griffin.c -o $OUT/griffin.o"
    echo "link_command=$CC $TARGET -fPIE -pie -o $OUT/RetroArch <objects> $LIBS"
} > "$OUT/BUILD-INFO.txt"

ARTIFACT="$OUT/RetroArch"
if [ "$RELEASE_ELIGIBLE" = "yes" ]; then
    cp -f "$OUT/RetroArch" "$OUT_ROOT/cores/RetroArch"
    cp -f "$OUT/BUILD-INFO.txt" "$OUT_ROOT/cores/RetroArch.BUILD-INFO.txt"
    ARTIFACT="$OUT_ROOT/cores/RetroArch"
    if [ -f "$PROJECT_ROOT/tools/build/source-state.py" ] && command -v python3 >/dev/null 2>&1; then
        python3 "$PROJECT_ROOT/tools/build/source-state.py" repo \
            --name retroarch --path "$SRC" --rel-path projects/retroarch --pretty \
            > "$OUT_ROOT/cores/RetroArch.build-info.json" || true
    fi
else
    echo "== diagnostic build not installed to production cores: $OUT/RetroArch"
fi
echo "PASS retroarch-build $ARTIFACT $(wc -c <"$ARTIFACT") bytes sha256=$(sha256sum "$ARTIFACT" | awk '{print $1}')"
echo "build-info: $OUT/BUILD-INFO.txt"
