TESTROOT=/accounts/1000/appdata/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/data/m9-mrp-fix-20261223-083737
for name in wavtest_mixed1 wavtest_mixed2 gxcb_n; do
  rm -rf "$TESTROOT/saves/exit-other-$name"; mkdir -p "$TESTROOT/saves/exit-other-$name"
  chown -R apps:10192 "$TESTROOT/saves"; chmod -R a+rwX "$TESTROOT/saves"
  rm -f "$TESTROOT/logs/exit-other-$name.log" "$TESTROOT/logs/exit-other-$name.stdout"
  on -u "101921000:10192,1000,1001,10193,411" /bin/sh -c "cd '$TESTROOT'; export HOME='$TESTROOT' TMPDIR='$TESTROOT/tmp' TMP='$TESTROOT/tmp' TEMP='$TESTROOT/tmp'; export M8_SAVE_DIR='$TESTROOT/saves/exit-other-$name' M8_SYSTEM_DIR='$TESTROOT/system' M8_CORE_ASSETS_DIR='$TESTROOT/system'; export M8_FRAMES=400 M8_INPUT_SCRIPT='$TESTROOT/logs/seq_exit_probe.txt'; '$TESTROOT/bin/m9_mrp_probe' --core '$TESTROOT/cores/m9_debug_vmrp.so' --content '$TESTROOT/content/Mrp/$name.mrp' --log '$TESTROOT/logs/exit-other-$name.log'" > "$TESTROOT/logs/exit-other-$name.stdout" 2>&1
  echo "M9_RC=$?" >> "$TESTROOT/logs/exit-other-$name.stdout"
  echo "=== $name ==="
  grep -nE "ext call (mr_exit|exit)\(|mythroad|game exit|game ended|M9_RC|FRONTEND_DONE|RUN_END|ERROR" "$TESTROOT/logs/exit-other-$name.stdout" | tail -20
  cat "$TESTROOT/logs/exit-other-$name.log" | grep -E "FRONTEND_|RUN_END|ERROR|game exit" | tail -10
done
