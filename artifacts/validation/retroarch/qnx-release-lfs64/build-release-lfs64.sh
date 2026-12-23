#!/bin/sh
set -eu
ROOT=$PROJECT_ROOT
VAL=/tmp/bb10-retroarch-validation
SRC="$VAL/src"
OUT="$VAL/build-release-lfs64"
. "$ROOT/bb10-nanocoat/toolchain/bb10-env.sh" >/dev/null
CC="qcc"
TARGET="-Vgcc_ntoarmv7le"
DEFINES="-DHAVE_RPNG -DHAVE_LIBRETRODB -DHAVE_CHEEVOS -DHAVE_FREETYPE -DHAVE_NEON -DHAVE_NULLINPUT -DWANT_MINIZ -DHAVE_OPENGL -DUSING_GL20 -D__STDC_CONSTANT_MACROS -DHAVE_BB10 -DHAVE_EGL -DHAVE_RJPEG -DHAVE_RBMP -DHAVE_RTGA -DHAVE_DYLIB -DHAVE_ALSA -DRARCH_INTERNAL -DHAVE_XMB -DHAVE_SHADERPIPELINE -DHAVE_MATERIALUI -DHAVE_RGUI -DHAVE_MENU -DRARCH_MOBILE -DSINC_LOWER_QUALITY -DHAVE_FBO -DHAVE_GRIFFIN -DHAVE_LANGEXTRA -D__LIBRETRO__ -DHAVE_DYNAMIC -DHAVE_ZLIB -DHAVE_OPENGLES -DHAVE_OPENGLES2 -DHAVE_AL -DHAVE_THREADS -DHAVE_OVERLAY -DHAVE_GLSL -DHAVE_NETWORKING -D_FORTIFY_SOURCE=2"
WARN="-Wall -Wno-switch -Wno-parentheses -Wno-unused"
CODEGEN="-O2 -fstack-protector-strong -mfloat-abi=softfp -mfpu=vfpv3-d16 -mthumb -mlittle-endian -fPIE -frecord-gcc-switches -marm -mcpu=cortex-a9 -mfpu=neon -std=gnu99"
EXTRA="-D_FILE_OFFSET_BITS=64"
INCLUDES="-I$QNX_TARGET/usr/include/freetype2 -I$QNX_TARGET/../target-override/usr/include -I$SRC/libretro-common/include"
LIBS="-lbps -lpackageinfo -lsocket -lasound -lOpenAL -lpng -lc -lz -lscreen -lEGL -lGLESv2 -lfreetype -lm"
ASM_SRCS="$SRC/libretro-common/audio/conversion/float_to_s16_neon.S $SRC/libretro-common/audio/conversion/s16_to_float_neon.S $SRC/libretro-common/audio/resampler/drivers/sinc_resampler_neon.S"
ASM_FLAGS="-mcpu=cortex-a9 -marm -mfpu=neon -mfloat-abi=softfp"
rm -rf "$OUT"; mkdir -p "$OUT"
LOG="$OUT/build.log"
: > "$LOG"
echo "== compile griffin.c =="
$CC $TARGET $WARN $INCLUDES $DEFINES $CODEGEN $EXTRA -c "$SRC/griffin/griffin.c" -o "$OUT/griffin.o" >>"$LOG" 2>&1
OBJS="$OUT/griffin.o"
for s in $ASM_SRCS; do
  o="$OUT/$(basename "$s" .S).o"
  $CC $TARGET $ASM_FLAGS -c "$s" -o "$o" >>"$LOG" 2>&1
  OBJS="$OBJS $o"
done
echo "== link =="
$CC $TARGET -fPIE -pie -o "$OUT/RetroArch" $OBJS $LIBS >>"$LOG" 2>&1
echo "BUILD_RC=0"
stat -c '%n %s' "$OUT/RetroArch" "$OUT/griffin.o"
