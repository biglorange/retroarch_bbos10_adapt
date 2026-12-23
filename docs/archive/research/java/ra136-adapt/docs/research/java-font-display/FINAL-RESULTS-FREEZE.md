# Final Results Freeze — 2026-12-21

This freezes the completed A-1 investigation at the current evidence boundary.
No further device access, source changes, builds, or tests are authorized by this record.

```text
STAGE B: COMPLETE
HOST HOTSPOT ATTRIBUTION: COMPLETE
QNX CODEGEN EXPERIMENT: PASS
Q10 PROFILING: COMPLETE
PROFILE DATA: VALID

GLYPH PATH IMPACT: INDIRECT
CORE VIDEO IMPACT: INCONCLUSIVE
PROCESS CPU IMPACT: INCONCLUSIVE
CLEAR Q10 REGRESSION: NOT OBSERVED

DEVICE RESTORE: PASS
FORMAL SOURCE MERGE: NOT AUTHORIZED
BAR BUILD / RELEASE: NOT AUTHORIZED
```

## Key boundary

- QNX `may_alias` codegen/QEMU advantage was not shown to translate into a
  confirmable Q10 device performance improvement.
- Q10 profiling measured `vm`, `run`, `video` callback, `audio`, and process CPU.
  `video` is the libretro video-callback wall time, not the execution time of
  `nj_gfx_blit_coverage_glyph_fast()`. `present`/`blit` were not populated by
  the fixed-2x HD path profiler.
- Therefore this result does not prove `may_alias` is ineffective and does not
  prove it improves Q10 performance. No clear Q10 regression was observed.
- Device restore PASS: original core, four configs, and `content_history.lpl`
  restored and hash/checksum verified; diagnostic files cleaned; no RetroArch
  process left; SSH/RPC disconnected.
- Only remaining cosmetic device state: navigator retains the stale last-window
  entry and screen remains unlocked (`requestDeviceLock` had no effect). A local
  Home/lock-screen press resolves it; core/config restoration is unaffected.

## Stop decision

- Stop pursuing further Q10 performance numbers for now; keep results frozen.
- Do not proceed to formal source merge or A-2.
- If future work is separately authorized, the meaningful next step is a
  diagnostic-only build that times `nj_gfx_blit_coverage_glyph_fast()`
  directly and correlates it with `nj_text.c` call counts, rather than
  inferring glyph cost from the whole `video` callback.

## Evidence locations

- Q10 profiling report: `/tmp/opencode/a1-qnx-codegen/Q10-PROFILING-REPORT.md`
- Q10 raw evidence: `/tmp/opencode/a1-qnx-codegen/q10-evidence/`
- Offline codegen report: `/tmp/opencode/a1-qnx-codegen/A1-QNX-CODEGEN-EXPERIMENT-REPORT.md`
- Host hotspot report: `/tmp/opencode/a1-hotspot/A1-HOTSPOT-ATTRIBUTION-REPORT.md`
- Stage B record: `/tmp/opencode/q10-a1-ab/evidence/STAGE-B-RECORD.md`
