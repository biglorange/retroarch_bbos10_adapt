TESTROOT=/accounts/1000/appdata/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/data/m9-mrp-fix-20261223-083737
for i in 1 2 3; do
  rm -rf "$TESTROOT/saves/lifecycle-sep$i"
  mkdir -p "$TESTROOT/saves/lifecycle-sep$i"
  chown -R apps:10192 "$TESTROOT/saves"
  chmod -R a+rwX "$TESTROOT/saves"
  rm -f "$TESTROOT/logs/lifecycle-sep$i.log" "$TESTROOT/logs/lifecycle-sep$i.stdout"
  on -u "101921000:10192,1000,1001,10193,411" /bin/sh -c "cd '$TESTROOT'; export HOME='$TESTROOT' TMPDIR='$TESTROOT/tmp' TMP='$TESTROOT/tmp' TEMP='$TESTROOT/tmp'; export M9_SAVE_DIR='$TESTROOT/saves/lifecycle-sep$i' M9_SYSTEM_DIR='$TESTROOT/system' M9_CORE_ASSETS_DIR='$TESTROOT/system'; '$TESTROOT/bin/m9_mrp_lifecycle' --core '$TESTROOT/cores/vmrp_libretro_qnx.so' --content '$TESTROOT/content/Mrp/wavtest_love.mrp' --log '$TESTROOT/logs/lifecycle-sep$i.log' --cycles 1" > "$TESTROOT/logs/lifecycle-sep$i.stdout" 2>&1
  echo M9_RC=$? >> "$TESTROOT/logs/lifecycle-sep$i.stdout"
  echo "=== cycle $i ==="
  cat "$TESTROOT/logs/lifecycle-sep$i.log"
  tail -3 "$TESTROOT/logs/lifecycle-sep$i.stdout"
done
