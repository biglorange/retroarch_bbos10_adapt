#!/bin/sh
# Deploy current VMRP + nano_j2me cores into the installed RetroArch 1.3.6
# BB10 app, with the Q10 input mapping and Chinese font config.
#
# The default is read-only check. Nothing is written unless --apply is used.
#
# Real layout on the Q10:
#   config / per-core cfg : /accounts/1000/shared/misc/retroarch
#   cores / info / assets : <appdata>/data (RetroArch "~/" root)
#
# The main retroarch.cfg is merged key-by-key.  It is never replaced wholesale,
# so unrelated user settings survive a deploy.  RetroArch 1.3.6 uses the first
# occurrence of a key, so an existing key is edited in place instead of adding
# a second, inert copy.
#
# Usage:
#   ./deploy-136.sh --check
#   ./deploy-136.sh --apply
#   ./deploy-136.sh --restore <backup-dir>
#
# Environment overrides:
#   Q10_HOST (explicit host; skips probing)
#   Q10_HOSTS (space/comma separated probe order; default USB, LAN, Tailscale)
#   Q10_PROBE_TIMEOUT (seconds per probe, default 15)
#   Q10_PROBE_RETRIES (attempts per probe host, default 2)
#   Q10_USB_RETRIES (deprecated alias for Q10_PROBE_RETRIES)
#   Q10_SKIP_USB_PROBE=1 (skip 169.254.0.1 even if a link-local address exists)
#   Q10_CMD_TIMEOUT / Q10_COPY_TIMEOUT (remote command / file copy seconds)
#   Q10_USER, Q10_KEY, Q10_HOSTKEY
#   Q10_APP_DATA (defaults to the 1.3.6 app data dir)
#   Q10_CONFIG_DIR (defaults to shared/misc/retroarch)
#   Q10_SYSTEM_DIR (defaults to shared/misc/retroarch/system)
#   Q10_UID, Q10_GID (optional; when unset, detected from the installed app's native directory owner)
#   Q10_SKIP_RUNNING_CHECK=1 (testing only; skips the pidin guard)
#   Q10_VERBOSE=1 (check: also print the full device dump to stdout)
#   Q10_LOG=<path> (append the full check dump to this file)
#   Q10_LOG_DIR / Q10_LOG_KEEP (log directory, files kept; default 20)
#   Q10_STRICT=1 (check: exit 1 when a summary item is missing/drifted)
#
# Output policy: --check prints a fixed summary (host, item states, result)
# and keeps the full dump in the log file; --apply keeps its progress lines
# because they are the record of what was written.
#
set -eu

HOST="${Q10_HOST:-}"
HOSTS=$(printf '%s' "${Q10_HOSTS:-169.254.0.1 192.168.123.108 100.74.248.99}" | tr ',' ' ')
PROBE_TIMEOUT="${Q10_PROBE_TIMEOUT:-15}"
PROBE_RETRIES="${Q10_PROBE_RETRIES:-${Q10_USB_RETRIES:-2}}"
SKIP_USB_PROBE="${Q10_SKIP_USB_PROBE:-0}"
CMD_TIMEOUT="${Q10_CMD_TIMEOUT:-30}"
COPY_TIMEOUT="${Q10_COPY_TIMEOUT:-120}"
USER="${Q10_USER:-root}"
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PROJECT_ROOT=$(CDPATH= cd -- "$HERE/../.." && pwd)
ROOT="$PROJECT_ROOT"
KEY="${Q10_KEY:-$PROJECT_ROOT/q10-root/keys/id_rsa.ppk}"
KEY=$(CDPATH= cd -- "$(dirname -- "$KEY")" && pwd)/$(basename -- "$KEY")
HOSTKEY="${Q10_HOSTKEY:-SHA256:OiFtjdurVikFuGGihdplNqdJhjxvKFQSNNigSVB0szU}"

APP_ID="com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas"
APP_DIR="/apps/$APP_ID"
DATA_DIR="${Q10_APP_DATA:-/accounts/1000/appdata/$APP_ID/data}"
CONFIG_DIR="${Q10_CONFIG_DIR:-/accounts/1000/shared/misc/retroarch}"
CONFIG_FILE="$CONFIG_DIR/retroarch.cfg"
CORE_OPTIONS_FILE="$CONFIG_DIR/retroarch-core-options.cfg"
CORE_DIR="$DATA_DIR/cores"
INFO_DIR="$DATA_DIR/info"
SYSTEM_DIR="${Q10_SYSTEM_DIR:-$CONFIG_DIR/system}"
RUNTIME_DIR="$PROJECT_ROOT/artifacts/runtime"
TMP_BASE="${TMPDIR:-/tmp/opencode}"
APPLY_UID="${Q10_UID:-}"
APPLY_GID="${Q10_GID:-}"
VERBOSE="${Q10_VERBOSE:-0}"
STRICT="${Q10_STRICT:-0}"
LOG_DIR="${Q10_LOG_DIR:-$TMP_BASE/deploy-136-logs}"
LOG_KEEP="${Q10_LOG_KEEP:-20}"
LOG_FILE="${Q10_LOG:-$LOG_DIR/deploy-136-$(date +%Y%m%d-%H%M%S)-$$.log}"

die() { echo "deploy-136: $*" >&2; exit 1; }

# Progress line: printed and appended to the log file, so an --apply run leaves
# a record of what was written without redirecting the whole transcript.
say() {
    printf '%s\n' "$*"
    [ -n "${LOG_FILE:-}" ] && printf '%s\n' "$*" >>"$LOG_FILE" 2>/dev/null || true
}

# Logging is best effort: a read-only check must not fail because $TMPDIR is
# not writable.  prune_logs keeps the newest LOG_KEEP check logs.
log_init() {
    _d=$(dirname -- "$LOG_FILE")
    mkdir -p "$_d" 2>/dev/null || return 0
    # Q10_LOG names a log the caller owns: append to it, never truncate.
    if [ -z "${Q10_LOG:-}" ]; then
        : >"$LOG_FILE" 2>/dev/null || return 0
    fi
    [ -z "${Q10_LOG:-}" ] || return 0
    [ "$LOG_KEEP" -gt 0 ] || return 0
    ls -1t "$_d"/deploy-136-*.log 2>/dev/null | tail -n +"$((LOG_KEEP + 1))" |
        while IFS= read -r _old; do rm -f "$_old"; done
}

log_add() {
    [ -n "${LOG_FILE:-}" ] || return 0
    cat >>"$LOG_FILE" 2>/dev/null || true
}

# Size column of the `ls -l` line for a path in the check dump.  Empty when
# the file is missing or the line is an error message.
dump_line() {
    [ -f "${CHECK_DUMP:-}" ] || return 0
    grep -F -- "$1" "$CHECK_DUMP" 2>/dev/null | head -n 1
}

dump_size() {
    _line=$(dump_line "$1")
    case "$_line" in ''|*'No such file'*|*'cannot access'*) return 1 ;; esac
    _size=$(printf '%s\n' "$_line" | awk 'NF >= 5 { print $(NF - 4) }')
    case "$_size" in ''|*[!0-9]*) return 1 ;; esac
    printf '%s\n' "$_size"
}

# True when the dump has a real listing line for the path, i.e. not an ls error.
have_path() {
    _line=$(dump_line "$1")
    case "$_line" in ''|*'No such file'*|*'cannot access'*|*'Permission denied'*) return 1 ;; esac
    return 0
}

need_tools() {
    command -v plink >/dev/null 2>&1 || die "plink not found"
    command -v pscp >/dev/null 2>&1 || die "pscp not found"
    [ -f "$KEY" ] || die "SSH key not found: $KEY"
    for f in \
        "$PROJECT_ROOT/artifacts/cores/vmrp_libretro_qnx.so" \
        "$PROJECT_ROOT/artifacts/cores/nano_j2me_libretro_qnx.so" \
        "$PROJECT_ROOT/artifacts/cores/vmrp_libretro.info" \
        "$PROJECT_ROOT/artifacts/cores/nano_j2me_libretro.info" \
        "$PROJECT_ROOT/config/retroarch-1.3.6.cfg" \
        "$PROJECT_ROOT/config/per-core/fceumm_libretro_qnx.so.cfg" \
        "$PROJECT_ROOT/config/per-core/vmrp_libretro_qnx.so.cfg" \
        "$PROJECT_ROOT/config/per-core/nano_j2me_libretro_qnx.so.cfg" \
        "$RUNTIME_DIR/cfunction.ext"; do
        [ -f "$f" ] || die "missing: $f"
    done
    [ -d "$RUNTIME_DIR/mythroad" ] || die "missing: $RUNTIME_DIR/mythroad"
    mkdir -p "$TMP_BASE"
}

probe_host() {
    _host=$1
    _errf="${TMP_BASE}/probe-$$-$_host.err"
    mkdir -p "$TMP_BASE" 2>/dev/null || true
    _rc=0
    if command -v timeout >/dev/null 2>&1; then
        _out=$(timeout -k 2 "$PROBE_TIMEOUT" plink -ssh -batch -hostkey "$HOSTKEY" \
            -i "$KEY" "$USER@$_host" "echo q10-ok" 2>"$_errf") || _rc=$?
    else
        _out=$(plink -ssh -batch -hostkey "$HOSTKEY" -i "$KEY" \
            "$USER@$_host" "echo q10-ok" 2>"$_errf") || _rc=$?
    fi
    if [ "$_rc" -ne 0 ]; then
        PROBE_ERR=$(tr -d '\r' <"$_errf" 2>/dev/null | grep -v '^$' | tail -n 2 | tr '\n' ' ') || true
        if [ -z "${PROBE_ERR:-}" ]; then
            if [ "$_rc" -eq 124 ]; then
                PROBE_ERR="timed out after ${PROBE_TIMEOUT}s"
            else
                PROBE_ERR="exit $_rc"
            fi
        fi
        rm -f "$_errf"
        return 1
    fi
    rm -f "$_errf"
    _out=$(printf '%s' "$_out" | tr -d '\r')
    if [ "$_out" != "q10-ok" ]; then
        PROBE_ERR="unexpected reply: $_out"
        return 1
    fi
    return 0
}

# True when the host has a 169.254.x (USB/link-local) interface.  Probing
# 169.254.0.1 without one only burns PROBE_TIMEOUT seconds twice.
have_link_local() {
    if command -v ip >/dev/null 2>&1; then
        ip -o -4 addr show 2>/dev/null | grep -q '169\.254\.' && return 0
        return 1
    fi
    if command -v ifconfig >/dev/null 2>&1; then
        ifconfig 2>/dev/null | grep -q '169\.254\.' && return 0
        return 1
    fi
    return 0
}

# Probe in USB -> LAN -> Tailscale order unless Q10_HOST was given.
# Every candidate gets PROBE_RETRIES attempts: transient handshake failures on
# the Q10 (high RTT jitter, Wi-Fi power save, relay renegotiation) are common
# and used to fail the whole run after a single 8 s attempt.
select_host() {
    case "$PROBE_RETRIES" in
        ''|*[!0-9]*|0) PROBE_RETRIES=1 ;;
    esac
    if [ -n "$HOST" ]; then
        [ "$VERBOSE" = "1" ] && echo "deploy-136: probing explicit $HOST" >&2
        PROBE_ERR=
        probe_host "$HOST" || die "explicit host unreachable: $HOST${PROBE_ERR:+ ($PROBE_ERR)}"
        return 0
    fi
    for _candidate in $HOSTS; do
        if [ "$_candidate" = "169.254.0.1" ] && [ "$SKIP_USB_PROBE" != "1" ] && ! have_link_local; then
            [ "$VERBOSE" = "1" ] && echo "deploy-136: skip 169.254.0.1 (no 169.254.x interface)" >&2
            continue
        fi
        _attempts=$PROBE_RETRIES
        while [ "$_attempts" -gt 0 ]; do
            [ "$VERBOSE" = "1" ] && echo "deploy-136: probing $_candidate" >&2
            PROBE_ERR=
            if probe_host "$_candidate"; then
                HOST=$_candidate
                [ "$VERBOSE" = "1" ] && echo "deploy-136: using $HOST" >&2
                return 0
            fi
            if [ -n "${PROBE_ERR:-}" ]; then
                echo "deploy-136:   $_candidate failed: $PROBE_ERR" >&2
            fi
            _attempts=$((_attempts - 1))
            if [ "$_attempts" -gt 0 ]; then
                sleep 2
            fi
        done
    done
    die "device unreachable; tried: $HOSTS (set Q10_HOST=<ip> to skip probing)"
}

run_timeout() {
    _seconds=$1
    shift
    if command -v timeout >/dev/null 2>&1; then
        timeout -k 5 "$_seconds" "$@"
    else
        "$@"
    fi
}

remote() { run_timeout "$CMD_TIMEOUT" plink -ssh -batch -hostkey "$HOSTKEY" -i "$KEY" "$USER@$HOST" "$@"; }
remote_script() { run_timeout "$CMD_TIMEOUT" plink -ssh -batch -hostkey "$HOSTKEY" -i "$KEY" "$USER@$HOST" sh -s; }
put() { run_timeout "$COPY_TIMEOUT" pscp -batch -hostkey "$HOSTKEY" -i "$KEY" "$1" "$USER@$HOST:$2"; }
get() { run_timeout "$COPY_TIMEOUT" pscp -batch -hostkey "$HOSTKEY" -i "$KEY" "$USER@$HOST:$1" "$2"; }
sum() { remote "cksum '$1' 2>/dev/null" | tr -d '\r' | awk 'NF >= 2 {print $1" "$2; exit}'; }

# The BB10 app uid/gid come from the installed bundle.  The app runs as
# "apps" (uid 89 on BB10 10.3), NOT as the numeric appdata uid used by some
# older manual deployments.  A wrong owner makes navigator fail with
# err 13 / EACCES before the ELF can read its config.
detect_ids() {
    if [ -z "$APPLY_UID" ] || [ -z "$APPLY_GID" ]; then
        ids=$(remote "ls -ldn '$APP_DIR/native' 2>/dev/null" | tr -d '\r' |
              awk 'NF >= 4 {print $3" "$4; exit}')
        APPLY_UID="${APPLY_UID:-${ids%% *}}"
        APPLY_GID="${APPLY_GID:-${ids##* }}"
    fi
    case "$APPLY_UID" in
        ''|*[!0-9]*) die "cannot detect installed app UID (got: $APPLY_UID)" ;;
    esac
    case "$APPLY_GID" in
        ''|*[!0-9]*) die "cannot detect installed app GID (got: $APPLY_GID)" ;;
    esac
    echo "app ids: $APPLY_UID:$APPLY_GID"
}

check_running() {
    [ "${Q10_SKIP_RUNNING_CHECK:-0}" = "1" ] && return 0
    if remote "pidin ar 2>/dev/null" | tr -d '\r' | awk '$2 ~ /RetroArch/ { found = 1 } END { exit !found }'; then
        die "RetroArch 1.3.6 appears to be running; close it first"
    fi
}

# Replace the first "key = ..." line, or append the key once when absent.
# Values are literal strings and are always written quoted.
set_kv() {
    _file=$1
    _key=$2
    _val=$3
    if grep -q "^$_key = " "$_file"; then
        awk -v k="$_key" -v v="$_val" '
            BEGIN { done = 0 }
            index($0, k " = ") == 1 && !done {
                print k " = \"" v "\""
                done = 1
                next
            }
            { print }
        ' "$_file" > "$_file.merge"
        mv "$_file.merge" "$_file"
    else
        printf '%s = "%s"\n' "$_key" "$_val" >> "$_file"
    fi
}

# The keys this adapter owns.  Everything else in the user's config is kept.
merge_config() {
    _file=$1
    set_kv "$_file" user_language "11"
    set_kv "$_file" menu_navigation_browser_filter_supported_extensions_enable "false"
    set_kv "$_file" rgui_browser_directory "$CONFIG_DIR/content"

    set_kv "$_file" assets_directory "$DATA_DIR/assets"
    set_kv "$_file" libretro_directory "$CORE_DIR"
    set_kv "$_file" libretro_info_path "$INFO_DIR"
    set_kv "$_file" libretro_path "$CORE_DIR/nano_j2me_libretro_qnx.so"
    set_kv "$_file" xmb_font "$DATA_DIR/assets/fonts/MHeiM.ttf"
    set_kv "$_file" video_font_path "$DATA_DIR/assets/fonts/MHeiM.ttf"
    set_kv "$_file" video_font_enable "true"
    set_kv "$_file" video_font_size "32"

    set_kv "$_file" config_save_on_exit "true"
    set_kv "$_file" system_directory "$SYSTEM_DIR"
    set_kv "$_file" savefile_directory "$CONFIG_DIR/saves"
    set_kv "$_file" savestate_directory "$CONFIG_DIR/states"
    set_kv "$_file" screenshot_directory "$CONFIG_DIR/screenshots"

    set_kv "$_file" input_driver "qnx_input"
    set_kv "$_file" input_joypad_driver "qnx"
    # The rebuilt frontend's qnx_joypad driver enumerates the built-in Q10
    # keypad as a joypad device, so autodetect shows
    # "Blackberry keypad (82/66) not configured." at every start.  There are
    # no external gamepads on this target, so keep autodetect off.
    set_kv "$_file" input_autodetect_enable "false"
    set_kv "$_file" input_libretro_device_p1 "1"
    set_kv "$_file" input_player1_start "rshift"
    set_kv "$_file" input_player1_start_btn "226"

    set_kv "$_file" input_overlay_enable "false"
    set_kv "$_file" input_overlay_enable_autopreferred "false"
    set_kv "$_file" input_overlay_hide_in_menu "true"
    set_kv "$_file" input_overlay ""
    set_kv "$_file" input_overlay_opacity "0.0"
    set_kv "$_file" input_overlay_scale "1.0"

    set_kv "$_file" input_menu_toggle "shift"
    set_kv "$_file" input_menu_toggle_btn "112"
    set_kv "$_file" input_pause_toggle "p"
    set_kv "$_file" input_pause_toggle_btn "nul"
    set_kv "$_file" input_toggle_fast_forward "g"
    set_kv "$_file" input_toggle_fast_forward_btn "nul"
    set_kv "$_file" input_slowmotion "b"
    set_kv "$_file" input_slowmotion_btn "nul"
    set_kv "$_file" input_frame_advance "v"
    set_kv "$_file" input_frame_advance_btn "118"
    set_kv "$_file" input_exit_emulator "escape"
    set_kv "$_file" input_enable_hotkey "nul"
    set_kv "$_file" input_enable_hotkey_btn "nul"

    set_kv "$_file" video_aspect_ratio "1.000000"
    set_kv "$_file" video_aspect_ratio_auto "false"
    set_kv "$_file" core_specific_config "true"
}

# The device file currently contains some v2-style metadata lines that 1.3.6
# does not parse as plain key/value options.  Add the exact legacy key so the
# rebuilt core's new default cannot be overridden by an old "disabled" value.
merge_core_options() {
    set_kv "$1" nano_j2me_letterbox "enabled"
}

# Upload a file over an existing one after copying its metadata to a temp path,
# then atomically rename.  If the destination is new, give it app ownership.
install_file() {
    _src=$1
    _dst=$2
    _mode=${3:-0660}
    _l=$(cksum "$_src" | awk '{print $1" "$2}')
    _r=$(sum "$_dst")
    if [ "$_l" = "$_r" ]; then
        say "unchanged: $_dst"
        return 0
    fi
    _tmp="$_dst.ra136-adapt.tmp.$$"
    remote "if [ -f '$_dst' ]; then cp -p '$_dst' '$_tmp'; else : > '$_tmp'; fi"
    put "$_src" "$_tmp"
    remote "
        if [ ! -s '$_tmp' ]; then rm -f '$_tmp'; exit 1; fi
        mv '$_tmp' '$_dst'
        if [ '$4' = new ]; then
            chown $APPLY_UID:$APPLY_GID '$_dst' 2>/dev/null || true
            chmod $_mode '$_dst'
        fi
    "
}

report_check_summary() {
    warns=0
    missed=""
    add_warn() { warns=$((warns + 1)); missed="$missed $1"; }
    report() { printf '  %-10s %s\n' "$1" "$2"; }

    if have_path "$APP_DIR/native/RetroArch"; then
        report app ok
    else
        report app "MISSING"; add_warn app
    fi

    if have_path "$CONFIG_FILE"; then
        report config ok
    else
        report config "MISSING"; add_warn config
    fi

    cores_bad=""
    cores_ok=0
    for _c in vmrp nano_j2me; do
        case "$_c" in
            vmrp) _local="$PROJECT_ROOT/artifacts/cores/vmrp_libretro_qnx.so" ;;
            nano_j2me) _local="$PROJECT_ROOT/artifacts/cores/nano_j2me_libretro_qnx.so" ;;
        esac
        _want=$(wc -c <"$_local" | tr -d ' ')
        if _got=$(dump_size "$CORE_DIR/${_c}_libretro_qnx.so"); then
            if [ "$_got" = "$_want" ]; then
                cores_ok=$((cores_ok + 1))
            else
                cores_bad="$cores_bad $_c=$_got/$_want"
            fi
        else
            cores_bad="$cores_bad $_c=missing"
        fi
    done
    if [ -z "$cores_bad" ]; then
        report cores "ok ($cores_ok)"
    else
        report cores "DRIFT$cores_bad"; add_warn cores
    fi

    _info=0
    for _f in vmrp_libretro.info nano_j2me_libretro.info; do
        if have_path "$INFO_DIR/$_f"; then _info=$((_info + 1)); fi
    done
    if [ "$_info" -eq 2 ]; then
        report info "ok (2)"
    else
        report info "MISSING ($_info/2)"; add_warn info
    fi

    _percore=0
    for _f in fceumm_libretro_qnx.so.cfg vmrp_libretro_qnx.so.cfg \
                nano_j2me_libretro_qnx.so.cfg; do
        if have_path "$CONFIG_DIR/$_f"; then _percore=$((_percore + 1)); fi
    done
    if [ "$_percore" -eq 3 ]; then
        report per-core "ok (3)"
    else
        report per-core "MISSING ($_percore/3)"; add_warn per-core
    fi

    if have_path "$SYSTEM_DIR/cfunction.ext" &&
       have_path "$SYSTEM_DIR/mythroad"; then
        report runtime ok
    else
        report runtime MISSING; add_warn runtime
    fi

    if _fsize=$(dump_size "$SYSTEM_DIR/nano_j2me/font.ttf"); then
        report font "ok ($_fsize)"
    else
        report font MISSING; add_warn font
    fi
}

do_check() {
    need_tools
    select_host
    log_init
    CHECK_DUMP="$TMP_BASE/deploy-136-check.$$"
    trap 'rm -f "$CHECK_DUMP"' EXIT INT TERM

    remote "
        echo '--- app ---'
        ls -l '$APP_DIR/native/RetroArch' 2>&1
        echo '--- current config ---'
        ls -ldn '$CONFIG_FILE' 2>&1
        grep -E '^(libretro_directory|libretro_info_path|assets_directory|xmb_font|video_font_path|config_save_on_exit|input_driver|input_joypad_driver|input_player1_start_btn|input_overlay_enable|core_specific_config|video_aspect_ratio) = ' '$CONFIG_FILE' 2>&1 || true
        echo '--- current cores ---'
        ls -l '$CORE_DIR/vmrp_libretro_qnx.so' '$CORE_DIR/nano_j2me_libretro_qnx.so' 2>&1 || true
        echo '--- current info ---'
        ls -l '$INFO_DIR/vmrp_libretro.info' '$INFO_DIR/nano_j2me_libretro.info' 2>&1 || true
        echo '--- per-core configs ---'
        ls -ldn '$CONFIG_DIR'/*.so.cfg 2>&1 || true
        echo '--- VMRP runtime (system dir) ---'
        echo 'system: $SYSTEM_DIR'
        ls -ld '$SYSTEM_DIR' 2>&1 || true
        ls -l '$SYSTEM_DIR/cfunction.ext' 2>&1 || true
        ls -ld '$SYSTEM_DIR/mythroad' 2>&1 || true
        echo '--- Chinese font sources ---'
        ls -l '$DATA_DIR/assets/fonts/FZPingXYSJW.TTF' 2>&1 || true
        ls -l '$SYSTEM_DIR/nano_j2me/font.ttf' 2>&1 || true
    " >"$CHECK_DUMP" 2>&1 || true

    {
        printf '== deploy-136 check %s host=%s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$HOST"
        cat "$CHECK_DUMP"
    } | log_add

    [ "$VERBOSE" = "1" ] && cat "$CHECK_DUMP"

    report_check_summary

    printf 'deploy-136: check host=%s result=%s warnings=%s\n' \
        "$HOST" "$([ "$warns" -eq 0 ] && echo ok || echo warn)" "$warns"
    [ -n "$missed" ] && printf '  missing:%s\n' "$missed"
    printf '  full log: %s\n' "$LOG_FILE"

    if [ "$warns" -gt 0 ] && [ "$STRICT" = "1" ]; then
        return 1
    fi
    return 0
}

do_apply() {
    need_tools
    select_host
    detect_ids
    check_running
    log_init

    stamp=$(date +%Y%m%d-%H%M%S)-$$
    backup="$CONFIG_DIR/.ra136-adapt-backup-$stamp"
    work="$TMP_BASE/deploy-136.$$"
    mkdir -p "$work"
    trap 'rm -rf "$work"' EXIT INT TERM

    say "backup: $backup"
    remote_script <<EOF
set -e
mkdir '$backup'
mkdir -p '$backup/per-core' '$backup/cores' '$backup/info' '$backup/system'
if [ -f '$CONFIG_FILE' ]; then cp -p '$CONFIG_FILE' '$backup/retroarch.cfg'; fi
if [ -f '$CORE_OPTIONS_FILE' ]; then cp -p '$CORE_OPTIONS_FILE' '$backup/retroarch-core-options.cfg'; fi
for f in '$CONFIG_DIR'/*.so.cfg; do
    if [ -f "\$f" ]; then cp -p "\$f" '$backup/per-core/'; fi
done
if [ -f '$CORE_DIR/vmrp_libretro_qnx.so' ]; then cp -p '$CORE_DIR/vmrp_libretro_qnx.so' '$backup/cores/'; fi
if [ -f '$CORE_DIR/nano_j2me_libretro_qnx.so' ]; then cp -p '$CORE_DIR/nano_j2me_libretro_qnx.so' '$backup/cores/'; fi
if [ -f '$INFO_DIR/vmrp_libretro.info' ]; then cp -p '$INFO_DIR/vmrp_libretro.info' '$backup/info/'; fi
if [ -f '$INFO_DIR/nano_j2me_libretro.info' ]; then cp -p '$INFO_DIR/nano_j2me_libretro.info' '$backup/info/'; fi
if [ -f '$SYSTEM_DIR/cfunction.ext' ]; then cp -p '$SYSTEM_DIR/cfunction.ext' '$backup/system/cfunction.ext'; fi
if [ -d '$SYSTEM_DIR/mythroad' ]; then cp -Rp '$SYSTEM_DIR/mythroad' '$backup/system/mythroad'; fi
if [ -f '$SYSTEM_DIR/nano_j2me/font.ttf' ]; then mkdir -p '$backup/system/nano_j2me'; cp -p '$SYSTEM_DIR/nano_j2me/font.ttf' '$backup/system/nano_j2me/font.ttf'; fi
echo 'backup done'
EOF

    install_file "$PROJECT_ROOT/artifacts/cores/vmrp_libretro_qnx.so" "$CORE_DIR/vmrp_libretro_qnx.so" 0755 new
    install_file "$PROJECT_ROOT/artifacts/cores/nano_j2me_libretro_qnx.so" "$CORE_DIR/nano_j2me_libretro_qnx.so" 0755 new
    install_file "$PROJECT_ROOT/artifacts/cores/vmrp_libretro.info" "$INFO_DIR/vmrp_libretro.info" 0644 new
    install_file "$PROJECT_ROOT/artifacts/cores/nano_j2me_libretro.info" "$INFO_DIR/nano_j2me_libretro.info" 0644 new

    # Merge the managed keys into the real config, or seed it from the template
    # on a fresh install.  The remote file is only replaced when content
    # actually changes, so repeated --apply runs are idempotent.
    if remote "test -f '$CONFIG_FILE'"; then
        get "$CONFIG_FILE" "$work/current.cfg" || die "cannot read existing config: $CONFIG_FILE"
        [ -s "$work/current.cfg" ] || die "existing config is empty: $CONFIG_FILE"
        cp "$work/current.cfg" "$work/merged.cfg"
        seeded=0
    else
        cp "$PROJECT_ROOT/config/retroarch-1.3.6.cfg" "$work/merged.cfg"
        echo "config missing; seeding from template"
        seeded=1
    fi
    merge_config "$work/merged.cfg"

    if [ "$seeded" = 0 ] && [ "$(sum "$CONFIG_FILE")" = "$(cksum "$work/merged.cfg" | awk '{print $1" "$2}')" ]; then
        echo "config unchanged: $CONFIG_FILE"
    else
        if [ "$seeded" = 1 ]; then
            install_file "$work/merged.cfg" "$CONFIG_FILE" 0666 new
        else
            install_file "$work/merged.cfg" "$CONFIG_FILE" 0660 keep
        fi
    fi

    if remote "test -f '$CORE_OPTIONS_FILE'"; then
        get "$CORE_OPTIONS_FILE" "$work/core-options.cfg" || die "cannot read core options: $CORE_OPTIONS_FILE"
        opts_seeded=0
    else
        : > "$work/core-options.cfg"
        opts_seeded=1
    fi
    merge_core_options "$work/core-options.cfg"
    if [ "$opts_seeded" = 1 ]; then
        install_file "$work/core-options.cfg" "$CORE_OPTIONS_FILE" 0666 new
    else
        install_file "$work/core-options.cfg" "$CORE_OPTIONS_FILE" 0660 keep
    fi

    for name in fceumm_libretro_qnx.so.cfg vmrp_libretro_qnx.so.cfg nano_j2me_libretro_qnx.so.cfg; do
        src="$PROJECT_ROOT/config/per-core/$name"
        dst="$CONFIG_DIR/$name"
        if remote "test -f '$dst'"; then
            install_file "$src" "$dst" 0660 keep
        else
            install_file "$src" "$dst" 0666 new
        fi
    done

    # The long-lived save roots must be writable by the app's effective group.
    # Only directories are adjusted: existing save files belong to the user and
    # are left untouched.  SetGID makes newly created RMS/files inherit 10188.
    remote "
        for d in '$CONFIG_DIR/saves/nano_j2me' '$CONFIG_DIR/saves/vmrp'; do
            mkdir -p \"\$d\"
            # QNX has no chgrp; use chown uid:gid.  The app's gid changes on a
            # clean install, so existing save files must follow it too or the
            # app can only read them.
            chown -R $APPLY_UID:$APPLY_GID \"\$d\" 2>/dev/null || true
            find \"\$d\" -type d -exec chmod 2775 {} \\; 2>/dev/null || true
            find \"\$d\" -type f -exec chmod 0664 {} \\; 2>/dev/null || true
        done
        # VMRP falls back to system/vmrp when GET_SAVE_DIRECTORY is empty.
        # A clean install changes the app gid, so this historical runtime
        # directory must follow it or MRP loading fails at prepare_runtime.
        for d in '$SYSTEM_DIR/vmrp'; do
            mkdir -p \"\$d\"
            chown -R $APPLY_UID:$APPLY_GID \"\$d\" 2>/dev/null || true
            find \"\$d\" -type d -exec chmod 2775 {} \\; 2>/dev/null || true
            find \"\$d\" -type f -exec chmod 0664 {} \\; 2>/dev/null || true
        done
    "

    # VMRP needs cfunction.ext + mythroad/ in the system directory; the core
    # copies them into its writable runtime directory on load.
    remote "mkdir -p '$SYSTEM_DIR/nano_j2me'"
    install_file "$RUNTIME_DIR/cfunction.ext" "$SYSTEM_DIR/cfunction.ext" 0644 new
    runtime_parent="$SYSTEM_DIR/.ra136-mythroad-$$"
    remote "rm -rf '$runtime_parent'; mkdir -p '$runtime_parent'"
    pscp -batch -hostkey "$HOSTKEY" -i "$KEY" -r \
        "$RUNTIME_DIR/mythroad" "$USER@$HOST:$runtime_parent/"
    remote "
        if [ ! -d '$runtime_parent/mythroad' ]; then rm -rf '$runtime_parent'; exit 1; fi
        rm -rf '$SYSTEM_DIR/.ra136-mythroad-old.$$'
        if [ -d '$SYSTEM_DIR/mythroad' ]; then mv '$SYSTEM_DIR/mythroad' '$SYSTEM_DIR/.ra136-mythroad-old.$$'; fi
        mv '$runtime_parent/mythroad' '$SYSTEM_DIR/mythroad'
        rm -rf '$SYSTEM_DIR/.ra136-mythroad-old.$$' '$runtime_parent'
    "
    # Reuse the Chinese font that ships with 1.3.6 for nano_j2me text.
    remote "
        if [ -f '$DATA_DIR/assets/fonts/FZPingXYSJW.TTF' ]; then
            cp '$DATA_DIR/assets/fonts/FZPingXYSJW.TTF' '$SYSTEM_DIR/nano_j2me/font.ttf'
        elif [ -f '$DATA_DIR/assets/fonts/MHeiM.ttf' ]; then
            cp '$DATA_DIR/assets/fonts/MHeiM.ttf' '$SYSTEM_DIR/nano_j2me/font.ttf'
        fi
        chown -R $APPLY_UID:$APPLY_GID '$SYSTEM_DIR/cfunction.ext' '$SYSTEM_DIR/mythroad' '$SYSTEM_DIR/nano_j2me' 2>/dev/null || true
        chmod 0644 '$SYSTEM_DIR/cfunction.ext' 2>/dev/null || true
        chmod -R a+rX '$SYSTEM_DIR/mythroad' '$SYSTEM_DIR/nano_j2me' 2>/dev/null || true
    "

    remote "
        chown $APPLY_UID:$APPLY_GID '$CORE_DIR/vmrp_libretro_qnx.so' '$CORE_DIR/nano_j2me_libretro_qnx.so'
        chmod 0755 '$CORE_DIR/vmrp_libretro_qnx.so' '$CORE_DIR/nano_j2me_libretro_qnx.so'
        chown $APPLY_UID:$APPLY_GID '$INFO_DIR/vmrp_libretro.info' '$INFO_DIR/nano_j2me_libretro.info'
        chmod 0644 '$INFO_DIR/vmrp_libretro.info' '$INFO_DIR/nano_j2me_libretro.info'
    "

    for pair in \
        "$PROJECT_ROOT/artifacts/cores/vmrp_libretro_qnx.so:$CORE_DIR/vmrp_libretro_qnx.so" \
        "$PROJECT_ROOT/artifacts/cores/nano_j2me_libretro_qnx.so:$CORE_DIR/nano_j2me_libretro_qnx.so" \
        "$PROJECT_ROOT/artifacts/cores/vmrp_libretro.info:$INFO_DIR/vmrp_libretro.info" \
        "$PROJECT_ROOT/artifacts/cores/nano_j2me_libretro.info:$INFO_DIR/nano_j2me_libretro.info" \
        "$PROJECT_ROOT/config/per-core/fceumm_libretro_qnx.so.cfg:$CONFIG_DIR/fceumm_libretro_qnx.so.cfg" \
        "$PROJECT_ROOT/config/per-core/vmrp_libretro_qnx.so.cfg:$CONFIG_DIR/vmrp_libretro_qnx.so.cfg" \
        "$PROJECT_ROOT/config/per-core/nano_j2me_libretro_qnx.so.cfg:$CONFIG_DIR/nano_j2me_libretro_qnx.so.cfg" \
        "$work/core-options.cfg:$CORE_OPTIONS_FILE" \
        "$work/merged.cfg:$CONFIG_FILE"; do
        src=${pair%%:*}; dst=${pair#*:}
        l=$(cksum "$src" | awk '{print $1" "$2}')
        r=$(sum "$dst")
        [ "$l" = "$r" ] || die "checksum mismatch: $dst (local $l, device $r)"
        say "installed: $dst ($r)"
    done

    say ""
    say "rollback:"
    say "  $0 --restore $backup"
    printf 'deploy-136: apply host=%s result=ok backup=%s log=%s\n' \
        "$HOST" "$backup" "$LOG_FILE"
}

do_restore() {
    backup="$1"
    [ -n "$backup" ] || die "restore requires a backup directory"
    need_tools
    select_host
    detect_ids
    remote "test -d '$backup'" || die "backup not found on device: $backup"
    remote_script <<EOF
set -e
if [ -f '$backup/retroarch.cfg' ]; then
    cp -p '$backup/retroarch.cfg' '$CONFIG_FILE.restore.tmp'
    mv '$CONFIG_FILE.restore.tmp' '$CONFIG_FILE'
else
    rm -f '$CONFIG_FILE'
fi
if [ -f '$backup/retroarch-core-options.cfg' ]; then
    cp -p '$backup/retroarch-core-options.cfg' '$CORE_OPTIONS_FILE.restore.tmp'
    mv '$CORE_OPTIONS_FILE.restore.tmp' '$CORE_OPTIONS_FILE'
else
    rm -f '$CORE_OPTIONS_FILE'
fi
for f in fceumm_libretro_qnx.so.cfg vmrp_libretro_qnx.so.cfg nano_j2me_libretro_qnx.so.cfg; do
    if [ -f '$backup/per-core/'\$f ]; then
        cp -p '$backup/per-core/'\$f '$CONFIG_DIR/'\$f
    else
        rm -f '$CONFIG_DIR/'\$f
    fi
done
for f in vmrp_libretro_qnx.so nano_j2me_libretro_qnx.so; do
    if [ -f '$backup/cores/'\$f ]; then
        cp -p '$backup/cores/'\$f '$CORE_DIR/'\$f
    else
        rm -f '$CORE_DIR/'\$f
    fi
done
for f in vmrp_libretro.info nano_j2me_libretro.info; do
    if [ -f '$backup/info/'\$f ]; then
        cp -p '$backup/info/'\$f '$INFO_DIR/'\$f
    else
        rm -f '$INFO_DIR/'\$f
    fi
done
if [ -f '$backup/system/cfunction.ext' ]; then
    cp -p '$backup/system/cfunction.ext' '$SYSTEM_DIR/cfunction.ext'
else
    rm -f '$SYSTEM_DIR/cfunction.ext'
fi
if [ -d '$backup/system/mythroad' ]; then
    rm -rf '$SYSTEM_DIR/mythroad'
    cp -Rp '$backup/system/mythroad' '$SYSTEM_DIR/mythroad'
else
    rm -rf '$SYSTEM_DIR/mythroad'
fi
if [ -f '$backup/system/nano_j2me/font.ttf' ]; then
    mkdir -p '$SYSTEM_DIR/nano_j2me'
    cp -p '$backup/system/nano_j2me/font.ttf' '$SYSTEM_DIR/nano_j2me/font.ttf'
else
    rm -f '$SYSTEM_DIR/nano_j2me/font.ttf'
fi
echo restored
EOF
}

# Sourced by tools/selfcheck.sh to exercise the summary helpers offline; the
# device-facing dispatch below is skipped in that case.
if [ "${BB10_SOURCE_ONLY:-0}" = "1" ]; then
    return 0 2>/dev/null || exit 0
fi

MODE=check
RESTORE_DIR=
while [ $# -gt 0 ]; do
    case "$1" in
        --check) MODE=check ;;
        --apply) MODE=apply ;;
        --restore) MODE=restore; shift; RESTORE_DIR="${1:-}" ;;
        -h|--help) sed -n '2,36p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
        *) die "unknown argument: $1" ;;
    esac
    shift
done

case "$MODE" in
    check) do_check ;;
    apply) do_apply ;;
    restore) do_restore "$RESTORE_DIR" ;;
esac
