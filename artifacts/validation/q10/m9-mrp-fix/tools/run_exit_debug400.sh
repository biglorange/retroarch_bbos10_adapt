TESTROOT=/accounts/1000/appdata/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/data/m9-mrp-fix-20261223-083737
rm -rf "$TESTROOT/saves/exit-debug400"
mkdir -p "$TESTROOT/saves/exit-debug400"
chown -R apps:10192 "$TESTROOT/saves"
chmod -R a+rwX "$TESTROOT/saves"
rm -f "$TESTROOT/logs/exit-debug400.log" "$TESTROOT/logs/exit-debug400.stdout"
on -u "101921000:10192,1000,1001,10193,411" /bin/sh -c "cd '$TESTROOT'; export HOME='$TESTROOT' TMPDIR='$TESTROOT/tmp' TMP='$TESTROOT/tmp' TEMP='$TESTROOT/tmp'; export M8_SAVE_DIR='$TESTROOT/saves/exit-debug400' M8_SYSTEM_DIR='$TESTROOT/system' M8_CORE_ASSETS_DIR='$TESTROOT/system'; export M8_FRAMES=400 M8_INPUT_SCRIPT='$TESTROOT/logs/seq_exit_probe.txt'; '$TESTROOT/bin/m9_mrp_probe' --core '$TESTROOT/cores/m9_debug_vmrp.so' --content '$TESTROOT/content/Mrp/wavtest_love.mrp' --log '$TESTROOT/logs/exit-debug400.log'" > "$TESTROOT/logs/exit-debug400.stdout" 2>&1
echo M9_RC=$? >> "$TESTROOT/logs/exit-debug400.stdout"
echo "=== log ==="
cat "$TESTROOT/logs/exit-debug400.log"
echo "=== exit ext ==="
grep -nE "ext call (mr_exit|exit)\(|mythroad|game exit|game ended" "$TESTROOT/logs/exit-debug400.stdout" | sed -n "1,80p"
echo "=== tail ==="
tail -20 "$TESTROOT/logs/exit-debug400.stdout"
