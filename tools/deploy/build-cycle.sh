#!/bin/sh
# One-shot build/check/log cycle for BB10 RetroArch cores.
#
# Default is build + read-only check; it never writes to the device.
#
# Usage:
#   tools/build_cycle.sh build          # build VMRP + nano_j2me (default both)
#   tools/build_cycle.sh check          # read-only deploy-136.sh --check
#   tools/build_cycle.sh logs           # collect device log + print errors
#   tools/build_cycle.sh all            # build + check (+ logs with WITH_DEVICE=1)
#   APPLY=1 tools/build_cycle.sh deploy # explicit device write
#
# Environment:
#   CORE=vmrp|nano|both        default both
#   JOBS=<n>                   default nproc
#   LOG_DIR=<dir>              default $LOG_ROOT/cycle-<timestamp>
#   LOG_ROOT=<dir>             default bb10-mrp/test-runs
#   KEEP_RUNS=<n>              cycle runs kept under LOG_ROOT, default 8
#   MAX_AGE_DAYS=<n>           older cycle runs pruned, default 30
#   MAX_LOG_BYTES=<n>          per-file cap, default 33554432 (32 MiB)
#   TAIL_LINES=<n>             default 40
#   SYNC_RA136=1               copy built cores/info into ra136-adapt/cores
#   WITH_DEVICE=1              run q10ctl collect-logs after build/check
#   APPLY=1                    allow deploy-136.sh --apply
#   ORIGINAL_BAR=<path>        forwarded to build scripts
#   Q10_HOST=<ip>              pin the device; skips USB/LAN/Tailscale probing
#   Q10_PROBE_TIMEOUT / Q10_PROBE_RETRIES
#                              forwarded to deploy-136.sh (default 15s, 2 tries)
#
# Full logs stay in $LOG_DIR; only errors + a short tail are printed.  Logs
# live under test-runs/ (git-ignored) so old runs can be pruned by count and
# age, and any single file is capped at MAX_LOG_BYTES by keeping head + tail.
set -eu

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
BB10_DIR=$(CDPATH= cd -- "$SCRIPT_DIR/../.." && pwd)
TOOLS_DIR="$BB10_DIR/tools/build"
DEPLOY_DIR="$BB10_DIR/tools/deploy"
LOG_ROOT=${LOG_ROOT:-$BB10_DIR/out/logs/test-runs}
LOG_DIR=${LOG_DIR:-$LOG_ROOT/cycle-$(date +%Y%m%d-%H%M%S)-$$}
KEEP_RUNS=${KEEP_RUNS:-8}
MAX_AGE_DAYS=${MAX_AGE_DAYS:-30}
MAX_LOG_BYTES=${MAX_LOG_BYTES:-33554432}
case "$MAX_LOG_BYTES" in ''|*[!0-9]*|0) MAX_LOG_BYTES=33554432 ;; esac
case "$KEEP_RUNS" in ''|*[!0-9]*) KEEP_RUNS=8 ;; esac
case "$MAX_AGE_DAYS" in ''|*[!0-9]*) MAX_AGE_DAYS=30 ;; esac
TAIL_LINES=${TAIL_LINES:-40}
CORE=${CORE:-both}
JOBS=${JOBS:-$(nproc 2>/dev/null || echo 4)}
TASK=${1:-}
START_TS=$(date +%s)
export JOBS

say() { printf '%s\n' "$*"; }
die() { say "build_cycle: $*" >&2; exit 1; }

finish() {
    _rc=$?
    _elapsed=$(( $(date +%s) - START_TS ))
    if [ "$_rc" -eq 0 ]; then _result=ok; else _result=fail; fi
    printf 'result=%s rc=%s task=%s log=%s elapsed=%ss\n' \
        "$_result" "$_rc" "${TASK:-none}" "$LOG_DIR" "$_elapsed"
}
trap finish EXIT

# Prune old cycle runs: keep the newest KEEP_RUNS and drop anything older
# than MAX_AGE_DAYS.  Only cycle-* directories under LOG_ROOT are touched.
prune_runs() {
    [ -d "$LOG_ROOT" ] || return 0
    if [ "$KEEP_RUNS" -gt 0 ]; then
        ls -1dt "$LOG_ROOT"/cycle-* 2>/dev/null |
            tail -n +"$((KEEP_RUNS + 1))" |
            while IFS= read -r _old; do
                case "$_old" in "$LOG_DIR") continue ;; esac
                rm -rf "$_old"
            done
    fi
    if [ "$MAX_AGE_DAYS" -gt 0 ]; then
        find "$LOG_ROOT" -maxdepth 1 -type d -name 'cycle-*' \
            -mtime +"$MAX_AGE_DAYS" -exec rm -rf {} + 2>/dev/null || true
    fi
}

# Cap one log file: keep the head and the tail with a marker in between, so a
# runaway build or an 11 MB device log cannot fill the disk or the context.
cap_log() {
    _f=$1
    [ -f "$_f" ] || return 0
    _sz=$(wc -c <"$_f" | tr -d ' ')
    if [ "$_sz" -le "$MAX_LOG_BYTES" ]; then
        return 0
    fi
    # Already capped: re-cutting would shrink the file on every run, because
    # head+tail+marker is itself slightly larger than the cap.
    if grep -q '^\[build_cycle: truncated ' "$_f" 2>/dev/null; then
        return 0
    fi
    _head=$((MAX_LOG_BYTES / 8))
    _tail=$((MAX_LOG_BYTES - _head))
    _tmp="$_f.capped.$$"
    {
        head -c "$_head" "$_f"
        printf '\n[build_cycle: truncated %s bytes -> %s; head %s + tail %s]\n' \
            "$_sz" "$MAX_LOG_BYTES" "$_head" "$_tail"
        tail -c "$_tail" "$_f"
    } >"$_tmp" && mv -f "$_tmp" "$_f" || rm -f "$_tmp"
}

run_logged() {
    name=$1
    shift
    log="$LOG_DIR/$name.log"
    say "==> $name (log: $log)"
    if "$@" >>"$log" 2>&1; then
        cap_log "$log"
        say "    ok"
        return 0
    fi
    say "    FAILED; errors:" >&2
    # Search the untruncated log first: the only error line may sit in the
    # middle, which cap_log would drop.
    _hits=$(grep -nE 'error|fatal|undefined reference|cannot find|No such file|FAILED' \
        "$log" | head -n 40 || true)
    if [ -n "$_hits" ]; then
        printf '%s\n' "$_hits" >&2
    else
        say "    no error-pattern match; first 10 lines:" >&2
        head -n 10 "$log" >&2 || true
    fi
    say "    --- tail ---" >&2
    tail -n "$TAIL_LINES" "$log" >&2 || true
    cap_log "$log"
    return 1
}

build_vmrp() {
    _b="$BB10_DIR/projects/mrp/tools/build_qnx.sh"
    [ -x "$_b" ] || die "missing $_b"
    run_logged build-vmrp "$_b"
}

build_nano() {
    _b="$BB10_DIR/projects/java/bb10-adapt/scripts/build-nano-136.sh"
    [ -x "$_b" ] || die "missing $_b"
    run_logged build-nano "$_b"
}

build_selected() {
    case "$CORE" in
        vmrp) build_vmrp ;;
        nano) build_nano ;;
        both) build_vmrp; build_nano ;;
        *) die "CORE must be vmrp|nano|both" ;;
    esac
}

sync_ra136() {
    [ "${SYNC_RA136:-0}" = "1" ] || return 0
    say "==> sync to out/cores"
    mkdir -p "$BB10_DIR/out/cores"
    for f in "$BB10_DIR/out/cores/vmrp_libretro_qnx.so" "$BB10_DIR/out/cores/nano_j2me_libretro_qnx.so"; do
        [ -f "$f" ] || die "missing $f"
    done
    ls -l "$BB10_DIR/out/cores/"
}

check_deploy() {
    [ -x "$DEPLOY_DIR/deploy-136.sh" ] || die "missing $DEPLOY_DIR/deploy-136.sh"
    run_logged deploy-check "$DEPLOY_DIR/deploy-136.sh" --check
}

apply_deploy() {
    [ "${APPLY:-0}" = "1" ] || die "refusing device write; set APPLY=1 explicitly"
    [ -x "$DEPLOY_DIR/deploy-136.sh" ] || die "missing $DEPLOY_DIR/deploy-136.sh"
    run_logged deploy-apply "$DEPLOY_DIR/deploy-136.sh" --apply
}

collect_logs() {
    [ "${WITH_DEVICE:-0}" = "1" ] || return 0
    [ -x "$TOOLS_DIR/q10ctl" ] || die "missing $TOOLS_DIR/q10ctl"
    label="cycle-$(date +%H%M%S)"
    run_logged q10ctl-logs "$TOOLS_DIR/q10ctl" collect-logs --label "$label"
    latest=$(ls -1dt "$BB10_DIR"/out/logs/test-runs/*/ 2>/dev/null | head -n 1 || true)
    [ -n "$latest" ] || return 0
    log="$latest/logs/log"
    [ -f "$log" ] || return 0
    say "==> device log errors ($log)"
    _hits=$(grep -nE 'error|fatal|SIGSEGV|SIGBUS|undefined|failed' "$log" | tail -n 40 || true)
    if [ -n "$_hits" ]; then
        printf '%s\n' "$_hits"
    else
        say "    no error-pattern match in device log"
    fi
    cap_log "$log"
}

# Sourced by tools/selfcheck.sh: define the helpers without creating a run
# directory, pruning, or dispatching a task.
if [ "${BB10_SOURCE_ONLY:-0}" = "1" ]; then
    trap - EXIT
    return 0 2>/dev/null || exit 0
fi

mkdir -p "$LOG_DIR"
prune_runs

case ${1:-} in
    build)
        build_selected
        sync_ra136
        ;;
    check)
        check_deploy
        ;;
    logs)
        WITH_DEVICE=1 collect_logs
        ;;
    deploy)
        apply_deploy
        ;;
    all)
        build_selected
        sync_ra136
        check_deploy
        collect_logs
        ;;
    *)
        sed -n '2,30p' "$0"
        exit 2
        ;;
esac
