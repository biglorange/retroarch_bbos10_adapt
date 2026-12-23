# M11 formal BAR Q10 verification (2026-12-23)

- Host regression: pre-fix cycle 2 `bridge_insert() failed 0x280004 exists.` rc=1; post-fix 3 cycles PASS normal + ASan/UBSan.
- QNX builds from committed tree: MIDI 307,122 B / `b790764e…`; no-MIDI 274,994 B / `87f0581e…`; 68 warnings/0 errors each; `text_relocs=0`, no `DT_TEXTREL`, two `ldr lr,[lr]`.
- Q10 M11-C: pre-fix failure reproduced on M9 candidate; fixed MIDI/no-MIDI 3-cycle lifecycle PASS; `br_mr_exit` probe PASS; isolated testroot cleaned.
- Formal BAR: `barchecker` rc=0; signer verify unsigned (not RDK/AUTHOR signed); manifest asset SHA-512 verified; payload hashes match finalized/M11 candidates.
- Q10 formal install: `result::success`, actual `com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas` / `gYABgCVlRf6IPt9rEjoC-3ISxas` / `1.3.6.3`.
- Post-install `deploy-136.sh --apply`: result=ok, backup retained; appdata cores now new MRP/Java; final `--check` `result=ok warnings=0`.
- Launch: PID 49352908; user normal exit confirmed; no residual RetroArch/test processes.
- Installed-core MRP lifecycle: `--cycles 3` PASS (`LIFECYCLE_DONE`, RC=0).
- User data: saves/states/save dirs/info identical to pre-M11 and M10 post baseline; no content/saves/states modified in last 90 min; config changed only by deploy managed-key merge + normal app save (backup retained).
- Historical BARs/candidates/evidence unchanged; `.deployData` SHA256 unchanged; password temp file removed.
