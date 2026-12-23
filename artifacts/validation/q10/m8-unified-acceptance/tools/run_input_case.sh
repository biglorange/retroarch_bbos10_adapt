#!/bin/sh
TESTROOT="$1"
FRAMES="$2"
LOG="$3"
CORE_LOG="$4"
SEQ="$5"
SEQ_OUT="$6"
DELAY="$7"
cd "$TESTROOT" || exit 1
. "$TESTROOT/bin/ra_env.sh"
export HOME="$TESTROOT"
export TMPDIR="$TESTROOT/tmp"
export TMP="$TESTROOT/tmp"
export TEMP="$TESTROOT/tmp"
export M8_PROBE_LOG="$CORE_LOG"
export M8_PROBE_FRAMES="$FRAMES"
export M8_PROBE_SHUTDOWN=1
"$TESTROOT/bin/RetroArch" -v --config "$TESTROOT/shared/misc/retroarch/retroarch.cfg" -L "$TESTROOT/cores/m8_probe_libretro_qnx.so" "$TESTROOT/content/m8_dummy.bin" > "$LOG" 2>&1 &
pid=$!
echo "=== RA_PID_LAUNCH=$pid ===" > "$SEQ_OUT.launch"
sleep "$DELAY"
{
echo "=== NAV_STATE_BEFORE_INJECT ==="
cat /pps/services/navigator/state | grep -E "curr_window|fullscreen|isDeviceLocked|windows_size|orientation"
echo "=== FOCUSINFO_BEFORE_INJECT ==="
"$TESTROOT/bin/focusinfo" p
} > "$SEQ_OUT.nav" 2>&1
M8_INJECT_PID="$pid" "$TESTROOT/bin/m8_input_seq" "$SEQ" > "$SEQ_OUT" 2>&1
seq_rc=$?
i=0
while kill -0 "$pid" 2>/dev/null && [ "$i" -lt 80 ]; do
   sleep 1
   i=$((i+1))
done
if kill -0 "$pid" 2>/dev/null; then
   kill -9 "$pid" 2>/dev/null
   echo "KILLED_TIMEOUT" >> "$LOG"
fi
wait "$pid"
rc=$?
echo "RA_RC=$rc SEQ_RC=$seq_rc WAITED=$i" >> "$LOG"
