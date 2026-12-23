#!/bin/sh
TESTROOT="$1"
CORE="$2"
CONTENT="$3"
LOG="$4"
SECS="$5"
cd "$TESTROOT" || exit 1
. "$TESTROOT/bin/ra_env.sh"
export HOME="$TESTROOT"
export TMPDIR="$TESTROOT/tmp"
export TMP="$TESTROOT/tmp"
export TEMP="$TESTROOT/tmp"
"$TESTROOT/bin/RetroArch" -v --config "$TESTROOT/shared/misc/retroarch/retroarch.cfg" -L "$CORE" "$CONTENT" > "$LOG" 2>&1 &
pid=$!
echo "RA_PID=$pid" > "$LOG.meta"
sleep "$SECS"
if kill -0 "$pid" 2>/dev/null; then
   echo "ALIVE_AFTER_${SECS}s=YES" >> "$LOG.meta"
   kill -9 "$pid" 2>/dev/null
   echo "KILLED_BY_TEST=YES" >> "$LOG.meta"
else
   echo "ALIVE_AFTER_${SECS}s=NO" >> "$LOG.meta"
fi
wait "$pid" 2>/dev/null
rc=$?
echo "RA_RC=$rc" >> "$LOG.meta"
