#!/bin/sh
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PROJECT_ROOT=$(CDPATH= cd -- "$HERE/../.." && pwd)
export PROJECT_ROOT
. "$HERE/env/qnx.sh"
fail=0
[ -x "$QNX_HOST/usr/bin/qcc" ] || { echo "FAIL qnx-qcc: missing $QNX_HOST/usr/bin/qcc"; exit 1; }
QCC_V=$("$QNX_HOST/usr/bin/qcc" -V 2>&1 || true)
if printf '%s\n' "$QCC_V" | grep -q '4\.6\.3,gcc_ntoarmv7le'; then
    echo "PASS qnx-qcc: 4.6.3,gcc_ntoarmv7le"
else
    echo "FAIL qnx-qcc: expected 4.6.3,gcc_ntoarmv7le, actual: $(printf '%s' "$QCC_V" | tr '\n' ' ' | cut -c1-160)"; fail=1
fi
LD_V=$("$QNX_HOST/usr/bin/ntoarmv7-ld" --version 2>&1 | head -1 || true)
case "$LD_V" in *'2.24'*) echo "PASS qnx-ld: $LD_V";; *) echo "FAIL qnx-ld: expected GNU ld 2.24, actual $LD_V"; fail=1;; esac
for d in "$QNX_HOST" "$QNX_TARGET" "$QNX_TARGET/usr/include" "$QNX_TARGET/armle-v7/usr/lib"; do
    [ -d "$d" ] && echo "PASS qnx-dir: ${d#$PROJECT_ROOT/}" || { echo "FAIL qnx-dir: missing ${d#$PROJECT_ROOT/}"; fail=1; }
done
for lib in libc.so libm.so libsocket.so libbps.so libpackageinfo.so libscreen.so libEGL.so libGLESv2.so libfreetype.so libpng.so libz.so libOpenAL.so libasound.so; do
    if [ -e "$QNX_TARGET/armle-v7/usr/lib/$lib" ] || [ -e "$QNX_TARGET/armle-v7/lib/$lib" ] || [ -e "$QNX_TARGET/usr/lib/$lib" ] || [ -e "$QNX_TARGET/armle-v7/usr/lib/$lib.1" ]; then :; else echo "FAIL qnx-sysroot-lib: missing $lib"; fail=1; fi
done
[ "$fail" -eq 0 ] && echo "PASS qnx-sysroot-libs: armle-v7 required libraries present"
if [ -f "$QNX_TARGET/usr/include/freetype2/freetype.h" ]; then echo "PASS qnx-headers: freetype2 present"; else echo "FAIL qnx-headers: missing freetype2"; fail=1; fi
# Compile/link ABI smoke probe under out/tmp (never touches project sources)
TMP="$PROJECT_ROOT/out/tmp/check-qnx-$$"; mkdir -p "$TMP"
printf 'int main(void){return 0;}\n' > "$TMP/probe.c"
if "$QNX_HOST/usr/bin/qcc" -Vgcc_ntoarmv7le -fPIE -pie "$TMP/probe.c" -o "$TMP/probe" >"$TMP/build.log" 2>&1; then
    info=$(file "$TMP/probe" 2>/dev/null || true)
    hdr=$("$QNX_HOST/usr/bin/ntoarm-readelf" -h "$TMP/probe" 2>/dev/null || true)
    if printf '%s\n%s\n' "$info" "$hdr" | grep -q 'ELF 32-bit LSB' && printf '%s\n' "$hdr" | grep -q 'Machine:.*ARM'; then
        echo "PASS qnx-abi-probe: ELF32 little-endian ARM PIE link/run format"
    else
        echo "FAIL qnx-abi-probe: unexpected output: $info"; fail=1
    fi
else
    echo "FAIL qnx-abi-probe: compile/link failed"; tail -5 "$TMP/build.log"; fail=1
fi
rm -rf "$TMP"
exit $fail
