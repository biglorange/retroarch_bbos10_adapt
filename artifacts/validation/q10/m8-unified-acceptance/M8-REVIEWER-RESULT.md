# M8 Independent Reviewer Result

Date: 2026-12-23
Reviewer: independent `reviewer` subagent (read-only; did not modify files, device, or Git refs)
Final verdict: **PASS_WITH_NOTES**

## Scope and progression

- First pass reviewed report/matrix/environment/root-cause draft and returned `BLOCKED` pending raw-log/integrity cross-check; raised SHOULD_FIX on over-certain MRP root-cause wording.
- Second pass inspected RetroArch/MRP raw logs and root-cause evidence; still `BLOCKED` pending Java/LFS64/BAR/device-manifest/host-integrity cross-check; raised notes on Java RC evidence and BAR hypothesis wording.
- Third pass inspected Java/LFS64/BAR/host evidence and manifest diff; returned `BLOCKED` pending full pre/post manifest comparison, Java return-code evidence, untracked-file membership, and removing declarative MRP mechanism wording.
- Final pass verified `checks/manifest-verification.txt`, `java/logs/return-codes.txt`, `checks/host-untracked-diff.txt`, revised BAR/root-cause wording, and current matrix/report consistency; returned **PASS_WITH_NOTES**.

## Final findings

- **MUST_FIX**: None.
- **SHOULD_FIX (resolved by main agent)**: Narrow two MRP mechanism claims for consistency (section 5.2 line 102 and section 12 line 199). Main agent updated both to explicitly conditional/test-set-limited wording and adjusted conclusion to "本次已测试内容/前端组合"; `mrp/root-cause-static.txt` also includes the reviewer caveat that fault-time registers/stack were not captured.
- **NOTES**:
  - Device manifest integrity confirmed: `checks/manifest-verification.txt` shows 484 lines each, exactly 2 differing data lines (timestamp and `/accounts/1000/shared` root mtime), 378 identical checksum lines.
  - Six custom Java starts confirmed: `java/logs/return-codes.txt` shows `FRONTEND_DONE_count=1` and `JAVA_RC=0` for probe1, ff_unsupported, ff_supported, input, state, geometry; stdout files show `JAVA_RC=0`.
  - Untracked additions at check time confined to M8 evidence: `checks/host-untracked-diff.txt` records 47 new entries, 0 removals, `new_outside_M8_evidence_dir=0`; later tracked documentation edits do not affect untracked comparison.
  - BAR diagnosis preserves uncertainty: report labels specific password mismatch `HYPOTHESIS/UNKNOWN`; matrix `M8-BAR-01` notes updated accordingly; no credential leaked and no retry.
  - MRP static evidence covers both MIDI and no-MIDI candidates: disassembly/relocation present in `mrp/root-cause-static.txt`; missing fault-time register/stack capture explicitly caveated.
  - Matrix keeps MRP load failures `FAIL`, unreachable lifecycle/audio/exit items `BLOCKED`, and did not claim audible MIDI PASS.

## Main-agent verification of reviewer claims

Main agent independently read the raw logs and generated the cited verification files:
- Verified EGL/GLES2/OpenAL shutdown and RC=0 in `retroarch/logs/context-run3.log`; asset first/second copy behavior; touch/trackpad core/sequence outputs.
- Verified MRP crash offsets/ref=0 in all three custom-probe stdouts and candidate RetroArch log/meta; verified M7 diff, MIDI/no-MIDI disassembly and R_ARM_ABS32 relocation in `mrp/root-cause-static.txt`.
- Verified Java logs: `ff_calls=1` vs `120`, `#65585` count=1 in 301 lines / 12s, `input_hits=61`, state size 44,347,456 and both save/load cycles ok, geometry 640x640/font loaded, six `JAVA_RC=0`/`FRONTEND_DONE` starts.
- Verified LFS64 safe output and sparse-attempt note; BAR script/password requirement/prior failure log/no retry/no secret.
- Verified pre/post manifest full comparison (`checks/manifest-verification.txt`), device environment post snapshot, host candidate/historical BAR/worktree/root state and untracked membership (`checks/host-untracked-diff.txt`).
- Updated `M8-REVIEW-01` in matrix to `PASS` with this reviewer verdict recorded; overall acceptance remains **`Q10_FAILED`** due real MRP dynamic failures and BLOCKED items.
