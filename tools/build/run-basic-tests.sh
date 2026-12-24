#!/bin/sh
# Fast basic build/artifact tests for the BB10 build outputs.
# No Q10 access, no M8-M11 full validation, no fixed-commit or clean-tree gate.
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PROJECT_ROOT=$(CDPATH= cd -- "$HERE/../.." && pwd)
export PROJECT_ROOT
OUT="${BB10_TEST_OUTPUT_DIR:-$PROJECT_ROOT/out}"
. "$HERE/env/qnx.sh"
TS=$(date +%Y%m%d-%H%M%S)-$$
WORK="$OUT/tmp/basic-tests-$TS"
mkdir -p "$WORK/tmp"
export TMPDIR="$WORK/tmp"
export JAVA_TOOL_OPTIONS="-Djava.io.tmpdir=$TMPDIR"
PASS=0
FAIL=0
pass() { PASS=$((PASS + 1)); printf 'PASS %s\n' "$*"; }
fail() { FAIL=$((FAIL + 1)); printf 'FAIL %s\n' "$*" >&2; }
info() { printf 'INFO %s\n' "$*"; }

# Mandatory host gates.  Never trust an external environment marker to skip
# them: standalone ./build.sh test must also enforce the same fail-closed gate
# (the short host suite is intentionally re-run in build-all --release after
# check-env, which takes only seconds and guarantees no bypass).
if env -u LD_LIBRARY_PATH -u QNX_HOST -u QNX_TARGET -u QNX_SDP_ROOT \
    PATH="/usr/local/bin:/usr/bin:/bin" \
    BB10_RETROARCH_SOURCE="${BB10_TEST_RETROARCH_SOURCE:-${BB10_RETROARCH_SOURCE:-$PROJECT_ROOT/projects/retroarch}}" \
    sh "$HERE/run-host-gates.sh"; then
    pass "host-gates: LFS64 defaults + source selection + QNX lifecycle PASS"
else
    fail "host-gates: mandatory host regression/default gate FAIL"
fi

PARTICIPATING="${BB10_TEST_PARTICIPATING:-${BB10_PARTICIPATING_PROJECTS:-}}"
project_participating() {
    case ",$PARTICIPATING," in
        *",$1,"*) return 0 ;;
        *) return 1 ;;
    esac
}

READELF="$QNX_HOST/usr/bin/ntoarm-readelf"
check_elf_common() {
    _name=$1
    _path=$2
    if [ ! -s "$_path" ]; then
        fail "elf-$_name: missing or empty: $_path"
        return
    fi
    _hdr=$("$READELF" -h "$_path" 2>&1 || true)
    if printf '%s\n' "$_hdr" | grep -q 'Class:.*ELF32' &&
       printf '%s\n' "$_hdr" | grep -q 'Machine:.*ARM' &&
       printf '%s\n' "$_hdr" | grep -q 'Type:.*DYN'; then
        pass "elf-$_name: ELF32 ARM DYN ($(wc -c <"$_path") bytes)"
    else
        fail "elf-$_name: unexpected ELF header"
    fi
}

check_needed() {
    _name=$1
    _path=$2
    shift 2
    _dyn=$("$READELF" -d "$_path" 2>&1 || true)
    _missing=""
    for _lib in "$@"; do
        printf '%s\n' "$_dyn" | grep -q "\[$_lib" || _missing="$_missing $_lib"
    done
    if [ -z "$_missing" ]; then
        pass "deps-$_name: required libs present"
    else
        fail "deps-$_name: missing libs:$_missing"
    fi
}

check_retro_exports() {
    _name=$1
    _path=$2
    _syms=$("$READELF" --dyn-syms "$_path" 2>/dev/null || true)
    _missing=""
    for _sym in retro_run retro_init retro_api_version retro_set_environment retro_set_video_refresh; do
        printf '%s\n' "$_syms" | awk '{print $NF}' | grep -qx "$_sym" || _missing="$_missing $_sym"
    done
    if [ -z "$_missing" ]; then
        pass "exports-$_name: libretro entry points present"
    else
        fail "exports-$_name: missing:$_missing"
    fi
}

# --- RetroArch binary and BAR ---
check_elf_common retroarch "$OUT/cores/RetroArch"
check_needed retroarch "$OUT/cores/RetroArch" \
    libEGL.so libGLESv2.so libfreetype.so libscreen.so libasound.so libOpenAL.so libsocket.so libc.so libm.so

BAR="${BB10_TEST_BAR:-}"
EXPECTED_BAR_VERSION="${BB10_TEST_BAR_VERSION:-}"
MANIFEST_LFS64_ENABLED=""
MANIFEST_LFS64_GATE=""
if [ -n "$BAR" ]; then
    pass "bar: using current build BAR ($BAR)"
    if [ "${BB10_TEST_LFS64_ENABLED:-}" = "1" ]; then
        pass "bar-lfs64: provided BAR build is release-eligible LFS64"
    else
        fail "bar-lfs64: provided BAR requires BB10_TEST_LFS64_ENABLED=1 (or omit BB10_TEST_BAR to validate manifest)"
    fi
else
    MANIFEST="$OUT/manifests/build-latest.json"
    if [ ! -f "$MANIFEST" ]; then
        fail "manifest: missing $MANIFEST (run ./build.sh build first)"
    else
        pass "manifest: found build-latest.json"
        eval "$(python3 - "$MANIFEST" "$PROJECT_ROOT" <<'PY'
import json, os, sys, shlex
d=json.load(open(sys.argv[1]))
p=d.get('outputs',{}).get('bar',{}).get('path')
v=d.get('bar_application_version') or d.get('outputs',{}).get('bar',{}).get('bar_application_version') or ''
parts=d.get('aggregate_source_state',{}).get('participating_projects') or []
enabled=d.get('build_configuration',{}).get('lfs64_enabled')
gate=d.get('validation',{}).get('lfs64_release_gate')
if p: print('BAR=' + shlex.quote(os.path.join(sys.argv[2], p)))
if v: print('EXPECTED_BAR_VERSION=' + shlex.quote(str(v)))
if parts: print('PARTICIPATING=' + shlex.quote(','.join(parts)))
if enabled is not None: print('MANIFEST_LFS64_ENABLED=' + ('1' if enabled else '0'))
if gate is not None: print('MANIFEST_LFS64_GATE=' + shlex.quote(str(gate)))
PY
)"
        if [ "$MANIFEST_LFS64_ENABLED" = "1" ] && [ "$MANIFEST_LFS64_GATE" = "PASS" ]; then
            pass "manifest-lfs64: default ON and release gate PASS"
        else
            fail "manifest-lfs64: manifest is not an eligible LFS64 release build"
        fi
    fi
fi
if [ -z "$PARTICIPATING" ]; then
    PARTICIPATING="retroarch,java,mrp,nanocoat"
fi
if [ -z "$BAR" ] || [ ! -s "$BAR" ]; then
    fail "bar: missing BAR artifact"
else
    pass "bar: present ($(wc -c <"$BAR") bytes)"
    BAR_VALIDATE_ARGS=""
    if [ -n "$EXPECTED_BAR_VERSION" ]; then
        BAR_VALIDATE_ARGS="--expected-application-version $EXPECTED_BAR_VERSION"
    fi
    # shellcheck disable=SC2086
    if python3 "$HERE/validate-bar.py" "$BAR" $BAR_VALIDATE_ARGS \
        --payload "native/RetroArch=$OUT/cores/RetroArch" \
        --payload "native/assets/cores/vmrp_libretro_qnx.so=$OUT/cores/vmrp_libretro_qnx.so" \
        --payload "native/assets/cores/nano_j2me_libretro_qnx.so=$OUT/cores/nano_j2me_libretro_qnx.so" \
        > "$WORK/bar-validate.log" 2>&1; then
        pass "bar-metadata-payload: validate-bar.py PASS"
    else
        fail "bar-metadata-payload: validate-bar.py FAIL"; cat "$WORK/bar-validate.log" >&2
    fi
    if "$QNX_HOST/usr/bin/blackberry-barchecker" "$BAR" > "$WORK/barchecker.log" 2>&1; then
        pass "barchecker: PASS"
    else
        fail "barchecker: FAIL"; cat "$WORK/barchecker.log" >&2
    fi
fi

# --- MRP MIDI / no-MIDI cores ---
for pair in \
    "mrp-midi:$OUT/cores/vmrp_libretro_qnx.so" \
    "mrp-nomidi:$OUT/cores/vmrp_libretro_qnx-nomidi.so"; do
    _name=${pair%%:*}
    _path=${pair#*:}
    check_elf_common "$_name" "$_path"
    if [ -s "$_path" ]; then
        check_needed "$_name" "$_path" libsocket.so libm.so libc.so
        check_retro_exports "$_name" "$_path"
    fi
done

# --- Java core ---
JAVA_SO="$OUT/cores/nano_j2me_libretro_qnx.so"
check_elf_common java "$JAVA_SO"
if [ -s "$JAVA_SO" ]; then
    check_needed java "$JAVA_SO" libsocket.so libm.so libc.so
    check_retro_exports java "$JAVA_SO"
fi

# --- NanoCoat core (optional; must match actual build participation) ---
NANO_SO="$OUT/cores/squirreljme_libretro_qnx.so"
if project_participating nanocoat; then
    check_elf_common nanocoat "$NANO_SO"
    if [ -s "$NANO_SO" ]; then
        check_needed nanocoat "$NANO_SO" libsocket.so libm.so libc.so
        check_retro_exports nanocoat "$NANO_SO"
    fi
else
    info "elf-nanocoat: skipped (nanocoat not participating in this build)"
fi

# --- Fast Mini Host smoke tests (no Q10) ---
if command -v cc >/dev/null 2>&1; then
    # Run the host compiler/test with the host library path, not the QNX host-tool LD_LIBRARY_PATH.
    if env -u LD_LIBRARY_PATH -u QNX_HOST -u QNX_TARGET \
        PATH="/usr/local/bin:/usr/bin:/bin" TMPDIR="$WORK/tmp" \
        sh "$PROJECT_ROOT/projects/mrp/tests/run_bridge_lifecycle_test.sh" "$WORK/mrp-bridge" \
        > "$WORK/mrp-bridge.log" 2>&1 &&
       grep -q 'BRIDGE_LIFECYCLE_RUNNER_PASS' "$WORK/mrp-bridge.log"; then
        pass "host-mrp-bridge-lifecycle: PASS"
    else
        fail "host-mrp-bridge-lifecycle: FAIL"; tail -20 "$WORK/mrp-bridge.log" >&2 || true
    fi
else
    info "host-mrp-bridge-lifecycle: cc unavailable, skipped"
fi
if command -v cc >/dev/null 2>&1; then
    if env -u LD_LIBRARY_PATH -u QNX_HOST -u QNX_TARGET \
        PATH="/usr/local/bin:/usr/bin:/bin" TMPDIR="$WORK/tmp" \
        sh "$PROJECT_ROOT/projects/mrp/tests/run_libretro_log_test.sh" "$WORK/mrp-log" \
        > "$WORK/mrp-log.log" 2>&1 &&
       grep -q 'MRP_LIBRETRO_LOG_RUNNER_PASS' "$WORK/mrp-log.log"; then
        pass "host-mrp-libretro-log: PASS"
    else
        fail "host-mrp-libretro-log: FAIL"; tail -20 "$WORK/mrp-log.log" >&2 || true
    fi
else
    info "host-mrp-libretro-log: cc unavailable, skipped"
fi
info "host-java: full CTest suite not run (not part of fast basic tests)"
info "host-nanocoat: no fast host smoke selected (not part of fast basic tests)"

rm -rf "$WORK"
printf 'BASIC_TESTS: %d passed, %d failed\n' "$PASS" "$FAIL"
if [ "$FAIL" -eq 0 ]; then
    echo "BASIC_TESTS=PASS"
    exit 0
fi
echo "BASIC_TESTS=FAIL"
exit 1
