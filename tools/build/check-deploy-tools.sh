#!/bin/sh
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PROJECT_ROOT=$(CDPATH= cd -- "$HERE/../.." && pwd)
fail=0
for s in deploy-136.sh install-bar-136.sh migrate-content-136.sh build-cycle.sh selfcheck.sh; do
    if [ -x "$PROJECT_ROOT/tools/deploy/$s" ] && sh -n "$PROJECT_ROOT/tools/deploy/$s"; then echo "PASS deploy-script: $s"; else echo "FAIL deploy-script: $s"; fail=1; fi
done
if [ -f "$PROJECT_ROOT/tools/deploy/q10ctl" ]; then
    if PYTHONPYCACHEPREFIX="$PROJECT_ROOT/out/tmp/pyc" python3 -m py_compile "$PROJECT_ROOT/tools/deploy/q10ctl" 2>/dev/null; then echo "PASS deploy-tool: q10ctl (python syntax)"; else echo "FAIL deploy-tool: q10ctl"; fail=1; fi
fi
if [ -f "$PROJECT_ROOT/tools/deploy/selfcheck.sh" ]; then
    _selfcheck_log=$(mktemp "${TMPDIR:-/tmp}/deploy-selfcheck.XXXXXX") || exit 1
    if sh "$PROJECT_ROOT/tools/deploy/selfcheck.sh" >"$_selfcheck_log" 2>&1; then
        echo "PASS deploy-tool: offline selfcheck/tests"
    else
        echo "FAIL deploy-tool: offline selfcheck/tests"
        tail -n 30 "$_selfcheck_log"
        fail=1
    fi
    rm -f "$_selfcheck_log"
fi
for t in plink pscp; do
    if command -v "$t" >/dev/null 2>&1; then echo "PASS deploy-transport: $t ($("$t" -V 2>&1 | head -1))"; else echo "FAIL deploy-transport: missing $t"; fail=1; fi
done
echo "INFO deploy-device: not accessed (no Q10 operation; Q10 key path under protected q10-root is not checked here)"
exit $fail
