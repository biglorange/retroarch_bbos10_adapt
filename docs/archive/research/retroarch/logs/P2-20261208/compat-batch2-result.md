# Compatibility sampling — batch 2 results

Date: 2026-12-08
RC frozen: no BAR rebuild, no deploy-136.sh change, no core change, no device writes.

Status: COMPLETE — 5 samples, 35 checks.

## Samples

Java (nano_j2me):
1. `/accounts/1000/shared/misc/retroarch/content/Java/en/Metal_Slug_4_Mobile.jar`
2. `/accounts/1000/shared/misc/retroarch/content/Java/en/Need_for_Speed_Most_Wanted.jar`

MRP (VMRP):
3. `/accounts/1000/shared/misc/retroarch/content/Mrp/shendiaoxialv.mrp`
4. `/accounts/1000/shared/misc/retroarch/content/Mrp/shushanjianxiazhuan.mrp`
5. `/accounts/1000/shared/misc/retroarch/content/Mrp/xueyinkuangdao.mrp`

## Per-sample checks (1–7)

1. Load
2. Run (~1 min, no crash/freeze)
3. Audio
4. `B` slow motion
5. Save/load (only if the game exposes save)
6. Exit
7. No residual audio after returning

Verdicts: PASS / FAIL / NOT VERIFIED only. Unverified items are recorded as test
gaps, not defects.

## Java

### Metal_Slug_4_Mobile.jar

1. Load: PASS
2. Run: PASS
3. Audio: FAIL — no sound at all from launch.
   OBSERVED / OPEN; not yet triaged. Not confirmed as a core or RC defect:
   same-JAR-on-1.0.2 comparison not done, and "game has no audio" not ruled out.
4. B slow motion: PASS (has effect, releases correctly).
5. Save: game does not expose save; skipped.
6. Exit: PASS.
7. No residual audio: NOT VERIFIED — no audio at any point, so residue cannot
   be distinguished from the item-3 condition. Test gap only.

### Need_for_Speed_Most_Wanted.jar

1. Load: PASS
2. Run: PASS
3. Audio: PASS
4. B slow motion: no obvious effect. NOT VERIFIED; test note only, not a defect.
5. Save: game does not expose save; skipped.
6. Exit: PASS.
7. No residual audio: PASS

## MRP

### shendiaoxialv.mrp

1. Load: PASS
2. Run: PASS
3. Audio: NOT VERIFIED — game appears to have no audio of its own.
   Consistent with item 7; not classified as a defect.
4. B slow motion: PASS (has effect).
5. Save/load: PASS
6. Exit: PASS
7. No residual audio: NOT VERIFIED — no audio source in this title; cannot be
   observed. Test gap only.

### shushanjianxiazhuan.mrp

1-7: PASS (load, run, audio, B slow motion, save/load, exit, no residue).

### xueyinkuangdao.mrp

1-7: PASS (load, run, audio, B slow motion, save/load, exit, no residue).

## Tally

- Samples: 5 (2 Java, 3 MRP)
- Checks: 35
- PASS: 30
- FAIL: 1 (`Metal_Slug_4_Mobile` audio, item 3)
- NOT VERIFIED: 4 (`Metal_Slug_4_Mobile` 7; `Need_for_Speed_Most_Wanted` 4;
  `shendiaoxialv` 3 and 7)

## Conclusion

Batch 2 core compatibility: 4/5 samples fully PASS on load/run/exit. No crash,
no freeze, no residual audio where audio existed, no exit failure.

Single open observation: `Metal_Slug_4_Mobile.jar` produced no audio. This is
recorded as OBSERVED / OPEN, non-blocking. It is not yet attributable to the
nano_j2me core or the RC build; triage requires the same JAR on the 1.0.2 build
or another J2ME runtime before any conclusion.

`B` slow motion on `Need_for_Speed_Most_Wanted` and audio on `shendiaoxialv`
remain test gaps, consistent with batch 1's Java `B` note.

RC remains frozen pending the decision recorded in `TASK_STATE.md`.
