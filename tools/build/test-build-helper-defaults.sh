#!/bin/sh
# Host-only regression for tools/build/build-retroarch-qnx.sh LFS64 defaults,
# diagnostic no-LFS64 non-install behavior, and alias equivalence.
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
mkdir -p /tmp/opencode
WORK=$(mktemp -d /tmp/opencode/bb10-helper-lfs64-test-XXXXXX)
trap 'rm -rf "$WORK"' EXIT HUP INT TERM
WS="$WORK/ws"
SRC="$WORK/src"
mkdir -p "$WS/tools/build/env" "$WS/fakebin" "$WS/fake-host" \
         "$WS/fake-target/usr/include/freetype2" "$WS/fake-target/usr/include" \
         "$WS/fake-target/usr/lib" "$WS/fake-target/usr/bin" \
         "$SRC/griffin" "$SRC/libretro-common/include" \
         "$SRC/libretro-common/audio/conversion" \
         "$SRC/libretro-common/audio/resampler/drivers"
cp "$HERE/build-retroarch-qnx.sh" "$WS/tools/build/build-retroarch-qnx.sh"
chmod +x "$WS/tools/build/build-retroarch-qnx.sh"
: > "$SRC/griffin/griffin.c"
: > "$SRC/libretro-common/audio/conversion/float_to_s16_neon.S"
: > "$SRC/libretro-common/audio/conversion/s16_to_float_neon.S"
: > "$SRC/libretro-common/audio/resampler/drivers/sinc_resampler_neon.S"

cat > "$WS/tools/build/env/qnx.sh" <<EOF
export QNX_HOST="$WS/fake-host"
export QNX_TARGET="$WS/fake-target"
export PATH="$WS/fakebin:\$PATH"
export QCC_LOG="$WORK/qcc.log"
EOF
cat > "$WS/fakebin/qcc" <<'EOF'
#!/bin/sh
printf '%s\n' "$*" >> "$QCC_LOG"
for a in "$@"; do
    if [ "$a" = "-V" ]; then
        echo "qcc (QCC) 4.6.3 mock"
        exit 0
    fi
done
out=
prev=
for a in "$@"; do
    [ "$prev" = "-o" ] && out=$a
    prev=$a
done
if [ -n "$out" ]; then
    mkdir -p "$(dirname "$out")"
    printf 'mock-object-or-binary\n' > "$out"
fi
exit 0
EOF
chmod +x "$WS/fakebin/qcc"

PASS=0
FAIL=0
pass() { PASS=$((PASS + 1)); printf 'PASS %s\n' "$*"; }
fail() { FAIL=$((FAIL + 1)); printf 'FAIL %s\n' "$*" >&2; }
grep_file() { if grep -q "$2" "$1"; then pass "$3"; else fail "$3 (missing $2 in $1)"; fi; }
helper="$WS/tools/build/build-retroarch-qnx.sh"

run_helper() {
    _tag=$1; _variant=$2; _out=$3
    rm -f "$WORK/qcc.log"
    if ! sh "$helper" "$_variant" --src "$SRC" --out-root "$_out" > "$WORK/$_tag.log" 2>&1; then
        fail "$_tag helper failed"; tail -30 "$WORK/$_tag.log" >&2; return 1
    fi
    _info=$(sed -n 's/^build-info: //p' "$WORK/$_tag.log" | tail -1)
    _builddir=$(dirname "$_info")
    export LAST_INFO="$_info"
    export LAST_DIR="$_builddir"
    export LAST_LOG="$WORK/$_tag.log"
    export LAST_QCC="$WORK/qcc.log"
    return 0
}

# Canonical release: LFS64 ON and installed.
if run_helper release release "$WORK/out-release"; then
    grep_file "$LAST_INFO" '^requested_variant=release$' "release helper records requested_variant"
    grep_file "$LAST_INFO" '^variant=release$' "release helper canonical variant"
    grep_file "$LAST_INFO" '^lfs64_enabled=yes$' "release helper enables LFS64"
    grep_file "$LAST_INFO" '^lfs64_config=default-on$' "release helper default-on config"
    grep_file "$LAST_INFO" '^release_eligible=yes$' "release helper eligibility"
    grep_file "$LAST_INFO" '^extra_cflags=-D_FILE_OFFSET_BITS=64$' "release helper cflag"
    grep_file "$LAST_INFO" '^lfs64_abi_check=PASS' "release helper ABI check"
    if grep 'griffin.c' "$LAST_QCC" | grep -q -- '-D_FILE_OFFSET_BITS=64'; then
        pass "release helper griffin compile has LFS64 flag"
    else
        fail "release helper griffin compile lacks LFS64 flag"
    fi
    [ -f "$WORK/out-release/cores/RetroArch" ] && pass "release helper installs cores/RetroArch" || fail "release helper missing installed core"
fi

# Compatibility alias: identical config/output path, installed.
if run_helper release_lfs64 release-lfs64 "$WORK/out-alias"; then
    grep_file "$LAST_INFO" '^requested_variant=release-lfs64$' "alias helper records requested_variant"
    grep_file "$LAST_INFO" '^variant=release$' "alias helper normalizes to release"
    grep_file "$LAST_INFO" '^lfs64_config=default-on$' "alias helper default-on"
    grep_file "$LAST_INFO" '^lfs64_enabled=yes$' "alias helper enables LFS64"
    grep_file "$LAST_INFO" '^extra_cflags=-D_FILE_OFFSET_BITS=64$' "alias helper cflag"
    [ -f "$WORK/out-alias/cores/RetroArch" ] && pass "alias helper installs cores/RetroArch" || fail "alias helper missing installed core"
fi

# Diagnostic off32: LFS64 OFF, no compiler flag, and must not install production core.
if run_helper off32 off32 "$WORK/out-diag"; then
    grep_file "$LAST_INFO" '^lfs64_enabled=no$' "diagnostic helper LFS64 OFF"
    grep_file "$LAST_INFO" '^lfs64_config=diagnostic-off$' "diagnostic helper config"
    grep_file "$LAST_INFO" '^release_eligible=no$' "diagnostic helper not release eligible"
    grep_file "$LAST_INFO" '^lfs64_abi_check=not_applicable$' "diagnostic helper skips ABI check"
    if grep 'griffin.c' "$LAST_QCC" | grep -q -- '-D_FILE_OFFSET_BITS=64'; then
        fail "diagnostic helper griffin compile still has LFS64 flag"
    else
        pass "diagnostic helper griffin compile omits LFS64 flag"
    fi
    if [ -e "$WORK/out-diag/cores/RetroArch" ] || [ -e "$WORK/out-diag/cores/RetroArch.BUILD-INFO.txt" ]; then
        fail "diagnostic helper installed production core"
    else
        pass "diagnostic helper does not install production core"
    fi
fi

printf 'HELPER_LFS64_TEST: %d passed, %d failed\n' "$PASS" "$FAIL"
if [ "$FAIL" -eq 0 ]; then echo "HELPER_LFS64_PASS"; exit 0; fi
echo "HELPER_LFS64_FAIL"
exit 1
