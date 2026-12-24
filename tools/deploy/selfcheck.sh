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
group "q10ctl profile/identity/security tests (test-q10ctl.py)"
if python3 "$HERE/test-q10ctl.py" >"$TMP/q10ctl-tests.out" 2>&1; then
    ok "q10ctl offline profile/layout/parameter/SSH tests"
else
    bad "q10ctl offline profile/layout/parameter/SSH tests" "all assertions pass" "$(tail -5 "$TMP/q10ctl-tests.out" | tr '\n' '|')"
fi

# ---------------------------------------------------------------------------
group "install-bar-136 explicit BAR and metadata"
INSTALL="$HERE/install-bar-136.sh"
BBROOT="$TMP/bbndk-root"
mkdir -p "$BBROOT/host_10_3_1_12/linux/x86/usr/lib"
: >"$BBROOT/host_10_3_1_12/linux/x86/usr/lib/BarDeploy.jar"
FAKEJAVA="$TMP/fake-java8"
cat >"$FAKEJAVA" <<'EOF'
#!/bin/sh
printf '%s\n' "$@" >"${FAKE_JAVA_ARGV:?}"
exit 0
EOF
chmod +x "$FAKEJAVA"

make_test_bar() { # PATH PACKAGE_NAME PACKAGE_ID VERSION
    python3 - "$1" "$2" "$3" "$4" <<'PY'
import sys, zipfile
bar, name, pid, ver = sys.argv[1:5]
manifest = (
    "Archive-Manifest-Version: 1.5\r\n\r\n"
    "Package-Type: application\r\n"
    "Package-Name: %s\r\nPackage-Id: %s\r\nPackage-Version: %s\r\n\r\n"
    "Application-Name: RetroArch\r\nApplication-Version: %s\r\n"
    % (name, pid, ver, ver)
)
with zipfile.ZipFile(bar, "w") as z:
    z.writestr("META-INF/MANIFEST.MF", manifest)
PY
}
make_test_bar "$TMP/valid.bar" "com.RetroArch" "gYABgCVlRf6IPt9rEjoC-3ISxas" "1.3.6.3"
make_test_bar "$TMP/bad-version.bar" "com.RetroArch" "gYABgCVlRf6IPt9rEjoC-3ISxas" "1.0.2"
make_test_bar "$TMP/bad-id.bar" "com.evil.RetroArch" "gYABgCVlRf6IPt9rEjoC-3ISxas" "1.3.6.3"
python3 - "$TMP/duplicate-field.bar" "$TMP/case-duplicate.bar" "$TMP/per-entry.bar" "$TMP/wrapped.bar" "$TMP/duplicate-other.bar" "$TMP/split-package.bar" <<'PY'
import sys, zipfile
bases = {
    "dup": (
        "Package-Type: application\r\n"
        "Package-Name: com.RetroArch\r\nPackage-Id: gYABgCVlRf6IPt9rEjoC-3ISxas\r\n"
        "Package-Version: 1.3.6.3\r\nPackage-Version: 1.0.2\r\n\r\n"
        "Application-Name: RetroArch\r\nApplication-Version: 1.3.6.3\r\n"
    ),
    "case": (
        "Package-Type: application\r\n"
        "Package-Name: com.RetroArch\r\nPackage-Id: gYABgCVlRf6IPt9rEjoC-3ISxas\r\n"
        "Package-Version: 1.3.6.3\r\npackage-version: 1.0.2\r\n\r\n"
        "Application-Name: RetroArch\r\nApplication-Version: 1.3.6.3\r\n"
    ),
    "perentry": (
        "Package-Type: application\r\n\r\n"
        "Archive-Asset-Name: native/x\r\n"
        "Package-Id: gYABgCVlRf6IPt9rEjoC-3ISxas\r\n"
        "Package-Version: 1.3.6.3\r\nApplication-Version: 1.3.6.3\r\n"
    ),
    "wrapped": (
        "Package-Type: application\r\n"
        "Package-Name: com.Retro\r\n Arch\r\n"
        "Package-Id: gYABgCVlRf6IPt9rEjoC-3ISxas\r\n"
        "Package-Version: 1.3.6.3\r\n\r\n"
        "Application-Name: RetroArch\r\nApplication-Version: 1.3.6.3\r\n"
    ),
    "dup-other": (
        "Package-Type: application\r\npackage-type: asset\r\n"
        "Package-Name: com.RetroArch\r\nPackage-Id: gYABgCVlRf6IPt9rEjoC-3ISxas\r\n"
        "Package-Version: 1.3.6.3\r\n\r\n"
        "Application-Name: RetroArch\r\nApplication-Version: 1.3.6.3\r\n"
    ),
    "split": (
        "Package-Type: application\r\nPackage-Name: com.RetroArch\r\n\r\n"
        "Package-Type: application\r\nPackage-Id: gYABgCVlRf6IPt9rEjoC-3ISxas\r\n"
        "Package-Version: 1.3.6.3\r\n\r\n"
        "Application-Name: RetroArch\r\nApplication-Version: 1.3.6.3\r\n"
    ),
}
for out, key in zip(sys.argv[1:7], ("dup", "case", "perentry", "wrapped", "dup-other", "split")):
    with zipfile.ZipFile(out, "w") as z:
        z.writestr("META-INF/MANIFEST.MF", bases[key])
PY
printf 'not a zip archive\n' >"$TMP/malformed.bar"
python3 - "$TMP/no-manifest.bar" <<'PY'
import sys, zipfile
with zipfile.ZipFile(sys.argv[1], "w") as z:
    z.writestr("native/RetroArch", b"x")
PY

run_install() { # BAR_ARG...
    rm -f "$TMP/java.argv"
    Q10_PASSWORD=dummy QNX_SDP_ROOT="$BBROOT" JAVA8="$FAKEJAVA" \
        FAKE_JAVA_ARGV="$TMP/java.argv" sh "$INSTALL" "$@"
}
if run_install dummy >"$TMP/install-no-bar.out" 2>&1; then
    bad "install-bar rejects missing explicit BAR" "nonzero exit" "exit 0"
else
    ok "install-bar rejects missing explicit BAR"
fi
if [ ! -e "$TMP/java.argv" ]; then ok "missing BAR never invokes BarDeploy"; else bad "missing BAR never invokes BarDeploy" "no java call" "java invoked"; fi

if run_install dummy "$TMP/bad-version.bar" >"$TMP/install-badver.out" 2>&1; then
    bad "install-bar rejects wrong BAR version" "nonzero exit" "exit 0"
else
    ok "install-bar rejects wrong BAR version"
fi
if [ ! -e "$TMP/java.argv" ]; then ok "wrong BAR version never invokes BarDeploy"; else bad "wrong BAR version never invokes BarDeploy" "no java call" "java invoked"; fi

if run_install dummy "$TMP/bad-id.bar" >"$TMP/install-badid.out" 2>&1; then
    bad "install-bar rejects wrong BAR identity" "nonzero exit" "exit 0"
else
    ok "install-bar rejects wrong BAR identity"
fi
if run_install dummy "$TMP/duplicate-field.bar" >"$TMP/install-dup.out" 2>&1; then
    bad "install-bar rejects duplicate conflicting manifest field" "nonzero exit" "exit 0"
else
    ok "install-bar rejects duplicate conflicting manifest field"
fi
if run_install dummy "$TMP/case-duplicate.bar" >"$TMP/install-case.out" 2>&1; then
    bad "install-bar rejects case-insensitive duplicate manifest field" "nonzero exit" "exit 0"
else
    ok "install-bar rejects case-insensitive duplicate manifest field"
fi
if run_install dummy "$TMP/per-entry.bar" >"$TMP/install-perentry.out" 2>&1; then
    bad "install-bar rejects required fields only in per-entry section" "nonzero exit" "exit 0"
else
    ok "install-bar rejects required fields only in per-entry section"
fi
if run_install dummy "$TMP/wrapped.bar" >"$TMP/install-wrapped.out" 2>&1; then
    ok "install-bar accepts valid continuation-wrapped manifest value"
else
    bad "install-bar accepts valid continuation-wrapped manifest value" "exit 0" "$(tail -3 "$TMP/install-wrapped.out" | tr '\n' '|')"
fi
if run_install dummy "$TMP/duplicate-other.bar" >"$TMP/install-dup-other.out" 2>&1; then
    bad "install-bar rejects duplicate non-required attribute in section" "nonzero exit" "exit 0"
else
    ok "install-bar rejects duplicate non-required attribute in section"
fi
if run_install dummy "$TMP/split-package.bar" >"$TMP/install-split.out" 2>&1; then
    bad "install-bar rejects Package fields split across sections" "nonzero exit" "exit 0"
else
    ok "install-bar rejects Package fields split across sections"
fi
if run_install dummy "$TMP/malformed.bar" >"$TMP/install-malformed.out" 2>&1; then
    bad "install-bar rejects malformed BAR" "nonzero exit" "exit 0"
else
    ok "install-bar rejects malformed BAR"
fi
if run_install dummy "$TMP/no-manifest.bar" >"$TMP/install-nomanifest.out" 2>&1; then
    bad "install-bar rejects BAR without manifest" "nonzero exit" "exit 0"
else
    ok "install-bar rejects BAR without manifest"
fi
if Q10_HOST=dummy run_install "$TMP/valid.bar" >"$TMP/install-one-arg.out" 2>&1; then
    bad "install-bar requires two positional args (no Q10_HOST shortcut)" "nonzero exit" "exit 0"
else
    ok "install-bar requires two positional args (no Q10_HOST shortcut)"
fi
if run_install dummy "$TMP/no-such-bar.bar" >"$TMP/install-missing.out" 2>&1; then
    bad "install-bar rejects missing BAR path" "nonzero exit" "exit 0"
else
    ok "install-bar rejects missing BAR path"
fi

rm -f "$TMP/java.argv"
if (cd "$TMP" && Q10_PASSWORD=dummy QNX_SDP_ROOT="$BBROOT" JAVA8="$FAKEJAVA" \
    FAKE_JAVA_ARGV="$TMP/java.argv" sh "$INSTALL" dummy valid.bar) >"$TMP/install-ok.out" 2>&1; then
    ok "install-bar accepts explicit valid BAR with fake host tool"
else
    bad "install-bar accepts explicit valid BAR with fake host tool" "exit 0" "$(tail -3 "$TMP/install-ok.out" | tr '\n' '|')"
fi
if [ -f "$TMP/java.argv" ]; then
    java_args=$(tr '\n' ' ' <"$TMP/java.argv")
    expect_match "install-bar passes resolved absolute BAR to BarDeploy" "$java_args" "$(printf '%s' "$TMP/valid.bar")"
    expect_match "install-bar invokes -installApp" "$java_args" "-installApp"
else
    bad "install-bar passes explicit BAR to BarDeploy" "java argv file" "missing"
fi

# ---------------------------------------------------------------------------
group "build-cycle q10ctl path and run association"
got=$(BB10_SOURCE_ONLY=1 sh -c '. "$0"; printf "%s" "$Q10CTL"' "$CYCLE")
expect_eq "build-cycle Q10CTL path is tools/deploy/q10ctl" "$HERE/q10ctl" "$got"

RUNS=$(CDPATH= cd -- "$TMP" && pwd)/runs
mkdir -p "$RUNS/run-ok/logs" "$RUNS/foreign/logs"
printf 'error: only-this-cycle-log\n' >"$RUNS/run-ok/logs/log"
printf 'error: foreign-cycle-log\n' >"$RUNS/foreign/logs/log"
cat >"$RUNS/run-ok/meta.json" <<JSON
{"run_id":"run-ok","label":"cycle-test","kind":"collect-logs","run_dir":"$RUNS/run-ok","tool":{"name":"q10ctl"},"status":{"ok":true}}
JSON
cat >"$RUNS/foreign/meta.json" <<JSON
{"run_id":"foreign","label":"other-cycle","kind":"collect-logs","run_dir":"$RUNS/foreign","tool":{"name":"q10ctl"},"status":{"ok":true}}
JSON
cat >"$TMP/cycle-result.json" <<JSON
{"ok":true,"kind":"collect-logs","label":"cycle-test","run_id":"run-ok","run_dir":"$RUNS/run-ok"}
JSON
out=$(BB10_SOURCE_ONLY=1 sh -c '. "$1"; select_cycle_run "$2" "$3" "$4"' sh "$CYCLE" "$TMP/cycle-result.json" "cycle-test" "$RUNS" 2>"$TMP/select.err")
expect_eq "select_cycle_run returns exact archived run" "$RUNS/run-ok" "$out"
if BB10_SOURCE_ONLY=1 sh -c '. "$1"; select_cycle_run "$2" "$3" "$4"' sh "$CYCLE" "$TMP/cycle-result.json" "wrong-label" "$RUNS" >/dev/null 2>&1; then
    bad "select_cycle_run rejects label mismatch" "nonzero exit" "exit 0"
else
    ok "select_cycle_run rejects label mismatch"
fi
cat >"$RUNS/run-ok/bad-meta.json" <<JSON
{"run_id":"run-ok","label":"foreign","kind":"collect-logs","run_dir":"$RUNS/run-ok","tool":{"name":"q10ctl"},"status":{"ok":true}}
JSON
cp "$RUNS/run-ok/meta.json" "$TMP/meta-good.json"
cp "$RUNS/run-ok/bad-meta.json" "$RUNS/run-ok/meta.json"
if BB10_SOURCE_ONLY=1 sh -c '. "$1"; select_cycle_run "$2" "$3" "$4"' sh "$CYCLE" "$TMP/cycle-result.json" "cycle-test" "$RUNS" >/dev/null 2>&1; then
    bad "select_cycle_run rejects meta.json label mismatch" "nonzero exit" "exit 0"
else
    ok "select_cycle_run rejects meta.json label mismatch"
fi
cp "$TMP/meta-good.json" "$RUNS/run-ok/meta.json"
cat >"$RUNS/run-ok/bad-status-meta.json" <<JSON
{"run_id":"run-ok","label":"cycle-test","kind":"collect-logs","run_dir":"$RUNS/run-ok","tool":{"name":"q10ctl"},"status":{"ok":false}}
JSON
cp "$RUNS/run-ok/bad-status-meta.json" "$RUNS/run-ok/meta.json"
if BB10_SOURCE_ONLY=1 sh -c '. "$1"; select_cycle_run "$2" "$3" "$4"' sh "$CYCLE" "$TMP/cycle-result.json" "cycle-test" "$RUNS" >/dev/null 2>&1; then
    bad "select_cycle_run rejects meta status not ok" "nonzero exit" "exit 0"
else
    ok "select_cycle_run rejects meta status not ok"
fi
cp "$TMP/meta-good.json" "$RUNS/run-ok/meta.json"
if [ -e "$RUNS/run-ok/meta.json" ]; then rm -f "$RUNS/run-ok/meta.json"; fi
if BB10_SOURCE_ONLY=1 sh -c '. "$1"; select_cycle_run "$2" "$3" "$4"' sh "$CYCLE" "$TMP/cycle-result.json" "cycle-test" "$RUNS" >/dev/null 2>&1; then
    bad "select_cycle_run rejects missing meta.json" "nonzero exit" "exit 0"
else
    ok "select_cycle_run rejects missing meta.json"
fi
cp "$TMP/meta-good.json" "$RUNS/run-ok/meta.json"
ln -sfn "$RUNS/run-ok" "$RUNS/run-link"
cat >"$TMP/cycle-link.json" <<JSON
{"ok":true,"kind":"collect-logs","label":"cycle-test","run_id":"run-link","run_dir":"$RUNS/run-link"}
JSON
if BB10_SOURCE_ONLY=1 sh -c '. "$1"; select_cycle_run "$2" "$3" "$4"' sh "$CYCLE" "$TMP/cycle-link.json" "cycle-test" "$RUNS" >/dev/null 2>&1; then
    bad "select_cycle_run rejects symlink run_dir" "nonzero exit" "exit 0"
else
    ok "select_cycle_run rejects symlink run_dir"
fi
rm -f "$RUNS/run-link"
cat >"$RUNS/run-ok/bad-meta-run.json" <<JSON
{"run_id":"run-ok","label":"cycle-test","kind":"collect-logs","run_dir":"$RUNS/foreign","tool":{"name":"q10ctl"},"status":{"ok":true}}
JSON
cp "$RUNS/run-ok/bad-meta-run.json" "$RUNS/run-ok/meta.json"
if BB10_SOURCE_ONLY=1 sh -c '. "$1"; select_cycle_run "$2" "$3" "$4"' sh "$CYCLE" "$TMP/cycle-result.json" "cycle-test" "$RUNS" >/dev/null 2>&1; then
    bad "select_cycle_run rejects meta.run_dir mismatch" "nonzero exit" "exit 0"
else
    ok "select_cycle_run rejects meta.run_dir mismatch"
fi
cp "$TMP/meta-good.json" "$RUNS/run-ok/meta.json"
cat >"$RUNS/run-ok/bad-meta-tool.json" <<JSON
{"run_id":"run-ok","label":"cycle-test","kind":"collect-logs","run_dir":"$RUNS/run-ok","tool":{"name":"other"},"status":{"ok":true}}
JSON
cp "$RUNS/run-ok/bad-meta-tool.json" "$RUNS/run-ok/meta.json"
if BB10_SOURCE_ONLY=1 sh -c '. "$1"; select_cycle_run "$2" "$3" "$4"' sh "$CYCLE" "$TMP/cycle-result.json" "cycle-test" "$RUNS" >/dev/null 2>&1; then
    bad "select_cycle_run rejects meta.tool mismatch" "nonzero exit" "exit 0"
else
    ok "select_cycle_run rejects meta.tool mismatch"
fi
cp "$TMP/meta-good.json" "$RUNS/run-ok/meta.json"
rm -f "$RUNS/run-ok/logs/log"
if BB10_SOURCE_ONLY=1 sh -c '. "$1"; select_cycle_run "$2" "$3" "$4"' sh "$CYCLE" "$TMP/cycle-result.json" "cycle-test" "$RUNS" >/dev/null 2>&1; then
    bad "select_cycle_run rejects run without logs/log" "nonzero exit" "exit 0"
else
    ok "select_cycle_run rejects run without logs/log"
fi
printf 'error: only-this-cycle-log\n' >"$RUNS/run-ok/logs/log"
printf '[1,2,3]\n' >"$TMP/cycle-array.json"
if BB10_SOURCE_ONLY=1 sh -c '. "$1"; select_cycle_run "$2" "$3" "$4"' sh "$CYCLE" "$TMP/cycle-array.json" "cycle-test" "$RUNS" >/dev/null 2>&1; then
    bad "select_cycle_run rejects non-object JSON" "nonzero exit" "exit 0"
else
    ok "select_cycle_run rejects non-object JSON"
fi
cat >"$TMP/cycle-traversal.json" <<JSON
{"ok":true,"kind":"collect-logs","label":"cycle-test","run_id":"../run-ok","run_dir":"$RUNS/../run-ok"}
JSON
if BB10_SOURCE_ONLY=1 sh -c '. "$1"; select_cycle_run "$2" "$3" "$4"' sh "$CYCLE" "$TMP/cycle-traversal.json" "cycle-test" "$RUNS" >/dev/null 2>&1; then
    bad "select_cycle_run rejects run_id traversal" "nonzero exit" "exit 0"
else
    ok "select_cycle_run rejects run_id traversal"
fi
mkdir -p "$TMP/outside/run-ok/logs"
cp "$RUNS/run-ok/logs/log" "$TMP/outside/run-ok/logs/log"
cat >"$TMP/cycle-outside.json" <<JSON
{"ok":true,"kind":"collect-logs","label":"cycle-test","run_id":"run-ok","run_dir":"$TMP/outside/run-ok"}
JSON
if BB10_SOURCE_ONLY=1 sh -c '. "$1"; select_cycle_run "$2" "$3" "$4"' sh "$CYCLE" "$TMP/cycle-outside.json" "cycle-test" "$RUNS" >/dev/null 2>&1; then
    bad "select_cycle_run rejects run_dir outside test-runs root" "nonzero exit" "exit 0"
else
    ok "select_cycle_run rejects run_dir outside test-runs root"
fi

FAKE_BB10="$TMP/fake-bb10"
FAKE_RUN_ROOT="$FAKE_BB10/out/logs/test-runs"
mkdir -p "$FAKE_RUN_ROOT/cycle-run-test/logs" "$FAKE_BB10/tools/deploy" "$TMP/cycle-logs"
printf 'error: fake-device-error\n' >"$FAKE_RUN_ROOT/cycle-run-test/logs/log"
cat >"$FAKE_RUN_ROOT/cycle-run-test/meta.json" <<JSON
{"run_id":"cycle-run-test","label":"__LABEL__","kind":"collect-logs","run_dir":"$FAKE_RUN_ROOT/cycle-run-test","tool":{"name":"q10ctl"},"status":{"ok":true}}
JSON
cat >"$TMP/fake-q10ctl" <<'EOF'
#!/bin/sh
label=""
while [ "$#" -gt 0 ]; do
    case "$1" in
        --label) label=$2; shift 2 ;;
        *) shift ;;
    esac
done
run_dir="$FAKE_RUN_ROOT/cycle-run-test"
python3 - "$run_dir/meta.json" "$label" <<'PY'
import json, sys
p, label = sys.argv[1], sys.argv[2]
d = json.load(open(p))
d["label"] = label
json.dump(d, open(p, "w"))
PY
printf '{"ok":true,"kind":"collect-logs","label":"%s","run_id":"cycle-run-test","run_dir":"%s","logs":{"ok":true,"status":"ok"}}\n' "$label" "$run_dir"
EOF
chmod +x "$TMP/fake-q10ctl"
out=$(BB10_SOURCE_ONLY=1 sh -c '
    . "$1"
    BB10_DIR=$2 Q10CTL=$3 LOG_DIR=$4 WITH_DEVICE=1 TAIL_LINES=5
    FAKE_RUN_ROOT=$5
    export FAKE_RUN_ROOT
    collect_logs
' sh "$CYCLE" "$FAKE_BB10" "$TMP/fake-q10ctl" "$TMP/cycle-logs" "$FAKE_RUN_ROOT" 2>&1 || true)
expect_match "collect_logs uses returned cycle run and prints device errors" "$out" 'fake-device-error'
expect_match "collect_logs reports validated run path" "$out" "$FAKE_RUN_ROOT/cycle-run-test"

# ---------------------------------------------------------------------------
group "deploy-136 detected UID/GID and comments"
out=$(BB10_SOURCE_ONLY=1 sh -c '
    . "$0"
    remote() { echo "drwxr-xr-x 2 1000 1001 4096 Jan 1 /apps/x/native"; }
    detect_ids
' "$DEPLOY" 2>&1)
expect_match "detect_ids derives UID/GID from installed app owner" "$out" 'app ids: 1000:1001'
out=$(BB10_SOURCE_ONLY=1 Q10_UID=89 Q10_GID=10188 sh -c '
    . "$0"
    remote() { echo "drwxr-xr-x 2 1000 1001 4096 Jan 1 /apps/x/native"; }
    detect_ids
' "$DEPLOY" 2>&1)
expect_match "explicit Q10_UID/Q10_GID override detection" "$out" 'app ids: 89:10188'
if grep -q 'defaults 89:10188' "$DEPLOY"; then
    bad "deploy UID/GID header comment matches implementation" "no fixed default claim" "stale 89:10188 default comment"
else ok "deploy UID/GID header comment matches implementation"; fi
if grep -q 'detected from the installed app' "$DEPLOY"; then
    ok "deploy UID/GID header documents auto-detection"
else
    bad "deploy UID/GID header documents auto-detection" "auto-detection text" "missing"
fi

# ---------------------------------------------------------------------------
group "protected formal BAR"
PROTECTED_BAR=$(CDPATH= cd -- "$HERE/../.." && pwd)/out/releases/m11-20261223/RetroArch.bar
if [ -f "$PROTECTED_BAR" ]; then
    got_hash=$(sha256sum "$PROTECTED_BAR" | awk '{print $1}')
    expect_eq "protected M11 formal BAR unchanged" \
        "9b1063953f5a5c5e0026a8558dc0684bc7b01ee084ad9dcf022da544e2443ddf" "$got_hash"
    rm -f "$TMP/java.argv"
    if Q10_PASSWORD=dummy QNX_SDP_ROOT="$BBROOT" JAVA8="$FAKEJAVA" \
        FAKE_JAVA_ARGV="$TMP/java.argv" sh "$INSTALL" dummy "$PROTECTED_BAR" >"$TMP/install-m11.out" 2>&1; then
        ok "install-bar validates real M11 formal BAR metadata (fake host tool)"
    else
        bad "install-bar validates real M11 formal BAR metadata (fake host tool)" "exit 0" "$(tail -3 "$TMP/install-m11.out" | tr '\n' '|')"
    fi
    got_hash2=$(sha256sum "$PROTECTED_BAR" | awk '{print $1}')
    expect_eq "protected M11 formal BAR still unchanged after metadata test" "$got_hash" "$got_hash2"
else
    note_skip "protected M11 formal BAR unchanged" "local formal BAR not present"
fi

# ---------------------------------------------------------------------------
group "concurrency"
note_skip "concurrent runs never delete each other's directory" \
    "KNOWN LIMITATION: prune_runs only skips the current LOG_DIR; needs flock before parallel runs"

# ---------------------------------------------------------------------------
printf '\n%d passed, %d failed, %d skipped\n' "$pass" "$fail" "$skip"
[ "$fail" -eq 0 ] || exit 1
exit 0
