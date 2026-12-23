#!/bin/sh
# Offline self-check for the D2 output/log layer.
#
# No device, no network, no --apply: everything runs against temp dirs and the
# real functions of the production scripts.  The scripts are sourced through
# BB10_SOURCE_ONLY=1, so no logic is duplicated here.
#
# Usage:
#   tools/selfcheck.sh          # quiet: only failures and the summary
#   tools/selfcheck.sh -v       # also print each PASS line
#
# Exit: 0 only when every non-skipped assertion passed.
set -u

HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
DEPLOY="$HERE/deploy-136.sh"
CYCLE="$HERE/build-cycle.sh"
Q10CTL="$HERE/q10ctl"
VERBOSE=0
[ "${1:-}" = "-v" ] && VERBOSE=1

TMP=$(mktemp -d "${TMPDIR:-/tmp}/selfcheck.XXXXXX") || exit 1
trap 'rm -rf "$TMP"' EXIT INT TERM
export PYTHONPYCACHEPREFIX="$TMP/pyc"

pass=0
fail=0
skip=0

ok() { pass=$((pass + 1)); [ "$VERBOSE" = "1" ] && printf 'PASS %s\n' "$1"; return 0; }
bad() {
    fail=$((fail + 1))
    printf 'FAIL %s\n  expected: %s\n  actual:   %s\n' "$1" "$2" "$3"
}
note_skip() { skip=$((skip + 1)); printf 'SKIP %s (%s)\n' "$1" "$2"; }
group() { printf '\n== %s\n' "$1"; }

expect_match() { # NAME HAYSTACK ERE
    if printf '%s\n' "$2" | grep -qE -- "$3"; then
        ok "$1"
    else
        bad "$1" "match: $3" "$(printf '%s' "$2" | tr '\n' '|' | cut -c1-300)"
    fi
}

expect_eq() { # NAME EXPECTED ACTUAL
    if [ "$2" = "$3" ]; then ok "$1"; else bad "$1" "$2" "$3"; fi
}

# ---------------------------------------------------------------------------
group "syntax"
for f in "$CYCLE" "$DEPLOY"; do
    if sh -n "$f" 2>"$TMP/syntax.err"; then
        ok "sh -n $(basename "$f")"
    else
        bad "sh -n $(basename "$f")" "no syntax error" "$(cat "$TMP/syntax.err")"
    fi
done
if python3 -m py_compile "$Q10CTL" 2>"$TMP/py.err"; then
    ok "py_compile q10ctl"
else
    bad "py_compile q10ctl" "compiles" "$(cat "$TMP/py.err")"
fi

# ---------------------------------------------------------------------------
group "summary accuracy (deploy-136.sh)"
# Missing files: the dump only carries ls errors, which still contain the file
# names.  Counting suffix matches used to report ok here.
MISSING_ROOT="$TMP/device-missing"
mkdir -p "$MISSING_ROOT"
{
    echo "--- current info ---"
    for f in vmrp_libretro.info nano_j2me_libretro.info; do
        echo "ls: $MISSING_ROOT/info/$f: No such file or directory"
    done
    echo "--- per-core configs ---"
    for f in fceumm_libretro_qnx.so.cfg vmrp_libretro_qnx.so.cfg \
             nano_j2me_libretro_qnx.so.cfg; do
        echo "ls: $MISSING_ROOT/conf/$f: No such file or directory"
    done
} >"$TMP/dump-missing.txt"

out=$(
    BB10_SOURCE_ONLY=1 Q10_APP_DATA="$MISSING_ROOT" Q10_CONFIG_DIR="$MISSING_ROOT/conf" \
    sh -c '. "$1"; CHECK_DUMP=$2; report_check_summary' sh "$DEPLOY" "$TMP/dump-missing.txt" 2>&1
)
expect_match "missing info -> MISSING (0/2)" "$out" 'info +MISSING \(0/2\)'
expect_match "missing per-core -> MISSING (0/3)" "$out" 'per-core +MISSING \(0/3\)'

# Present files: real listing lines must count as ok.
mkdir -p "$TMP/dev/info" "$TMP/dev/conf"
: >"$TMP/dev/info/vmrp_libretro.info"
: >"$TMP/dev/info/nano_j2me_libretro.info"
: >"$TMP/dev/conf/fceumm_libretro_qnx.so.cfg"
: >"$TMP/dev/conf/vmrp_libretro_qnx.so.cfg"
: >"$TMP/dev/conf/nano_j2me_libretro_qnx.so.cfg"
{
    echo "--- current info ---"
    ls -l "$TMP/dev/info/vmrp_libretro.info" "$TMP/dev/info/nano_j2me_libretro.info"
    echo "--- per-core configs ---"
    ls -ldn "$TMP/dev/conf"/*.so.cfg
} >"$TMP/dump-present.txt" 2>&1
out=$(
    BB10_SOURCE_ONLY=1 sh -c '
        . "$1"
        CHECK_DUMP=$2
        INFO_DIR=$3
        CONFIG_DIR=$4
        report_check_summary
    ' sh "$DEPLOY" "$TMP/dump-present.txt" "$TMP/dev/info" "$TMP/dev/conf" 2>&1
)
expect_match "present info -> ok (2)" "$out" 'info +ok \(2\)'
expect_match "present per-core -> ok (3)" "$out" 'per-core +ok \(3\)'

# ---------------------------------------------------------------------------
group "log append (deploy-136.sh)"
printf 'PREFIX-KEEP\n' >"$TMP/custom.log"
BB10_SOURCE_ONLY=1 Q10_LOG="$TMP/custom.log" sh -c '
    . "$1"
    log_init
    printf "dump-line\n" | log_add
' sh "$DEPLOY" >/dev/null 2>&1
expect_match "Q10_LOG keeps existing content" "$(cat "$TMP/custom.log")" 'PREFIX-KEEP'
expect_match "Q10_LOG receives the dump" "$(cat "$TMP/custom.log")" 'dump-line'

# The default per-run log is truncated, unlike a caller-owned Q10_LOG.
out=$(
    BB10_SOURCE_ONLY=1 Q10_LOG_DIR="$TMP/dlogs" sh -c '
        . "$1"
        printf "STALE\n" >"$LOG_FILE"
        log_init
        cat "$LOG_FILE"
    ' sh "$DEPLOY" 2>&1
)
if printf '%s' "$out" | grep -q STALE; then
    bad "default log truncates per run" "STALE removed" "STALE still present"
else
    ok "default log truncates per run"
fi

# ---------------------------------------------------------------------------
group "diagnosis before truncation (build_cycle.sh)"
out=$(
    BB10_SOURCE_ONLY=1 sh -c '
        . "$1"
        LOG_DIR=$2
        MAX_LOG_BYTES=1200
        TAIL_LINES=5
        mkdir -p "$LOG_DIR"
        noisy() {
            i=0
            while [ "$i" -lt 400 ]; do
                echo "filler line $i padding padding padding"
                i=$((i + 1))
                if [ "$i" -eq 200 ]; then
                    echo "error: only-error-in-the-middle"
                fi
            done
            return 1
        }
        run_logged noisy-fail noisy
    ' sh "$CYCLE" "$TMP/logs" 2>&1
)
expect_match "middle error reaches the summary" "$out" 'only-error-in-the-middle'
if grep -q '^\[build_cycle: truncated ' "$TMP/logs/noisy-fail.log" 2>/dev/null; then
    ok "oversized log is capped after diagnosis"
else
    bad "oversized log is capped after diagnosis" "truncation marker" "no marker"
fi

# ---------------------------------------------------------------------------
group "cap idempotence and threshold semantics (build_cycle.sh)"
head -c 5000 /dev/zero | tr '\0' 'x' >"$TMP/big.log"
out=$(
    BB10_SOURCE_ONLY=1 sh -c '
        . "$1"
        MAX_LOG_BYTES=1000
        cap_log "$2"
        echo "size1=$(wc -c <"$2" | tr -d " ")"
        cap_log "$2"
        echo "size2=$(wc -c <"$2" | tr -d " ")"
    ' sh "$CYCLE" "$TMP/big.log" 2>&1
)
size1=$(printf '%s\n' "$out" | sed -n 's/^size1=//p')
size2=$(printf '%s\n' "$out" | sed -n 's/^size2=//p')
expect_eq "re-capping does not shrink the file" "${size1:-none}" "${size2:-other}"
# MAX_LOG_BYTES is a trigger, not a hard ceiling: the marker adds a few bytes.
if [ "${size1:-0}" -gt 1000 ]; then
    ok "capped size exceeds the threshold by the marker (${size1} > 1000)"
else
    bad "capped size exceeds the threshold by the marker" "> 1000" "$size1"
fi
markers=$(grep -c '^\[build_cycle: truncated ' "$TMP/big.log" 2>/dev/null || true)
expect_eq "exactly one truncation marker" "1" "$markers"

# ---------------------------------------------------------------------------
group "cross-chunk marker scan (q10ctl)"
python3 - "$Q10CTL" "$TMP" >"$TMP/py.out" 2>"$TMP/py2.err" <<'PY'
import sys
from importlib.machinery import SourceFileLoader
from pathlib import Path

mod = SourceFileLoader("q10ctl_mod", sys.argv[1]).load_module()
tmp = Path(sys.argv[2])

straddle = tmp / "straddle.log"
with open(straddle, "wb") as fh:
    fh.write(b"A" * ((1 << 20) - 5))
    fh.write(b"[q10ctl: truncated 999 -> 1; head 0 + tail 1]\n")
    fh.write(b"B" * 64)
plain = tmp / "plain.log"
plain.write_bytes(b"C" * 4096)
trimmed = tmp / "trim.log"
trimmed.write_bytes(b"D" * 1000 + b"E" * 4000)
mod.trim_log(trimmed, 1000)
first = trimmed.stat().st_size
mod.trim_log(trimmed, 1000)

for name, got, want in [
    ("marker across a 1 MiB chunk boundary", mod.has_marker(straddle), True),
    ("plain log has no marker", mod.has_marker(plain), False),
    ("trim is idempotent", trimmed.stat().st_size == first and mod.has_marker(trimmed), True),
]:
    print(("PASS " if got == want else "FAIL ") + name)
PY
if [ -s "$TMP/py2.err" ]; then
    bad "q10ctl module import" "no error" "$(head -3 "$TMP/py2.err")"
fi
while IFS= read -r line; do
    case "$line" in
        PASS*) ok "${line#PASS }" ;;
        FAIL*) bad "${line#FAIL }" "assertion true" "assertion false" ;;
    esac
done <"$TMP/py.out"

# ---------------------------------------------------------------------------
group "concurrency"
note_skip "concurrent runs never delete each other's directory" \
    "KNOWN LIMITATION: prune_runs only skips the current LOG_DIR; needs flock before parallel runs"

# ---------------------------------------------------------------------------
printf '\n%d passed, %d failed, %d skipped\n' "$pass" "$fail" "$skip"
[ "$fail" -eq 0 ] || exit 1
exit 0
