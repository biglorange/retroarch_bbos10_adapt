# Compatibility sampling — batch 1 results

Date: 2026-12-08
RC frozen.

## Java

### Assassins_Creed.jar

1. Load: PASS
2. Run: PASS
3. Audio: initial PASS; after a period of play, audio disappears.
   OBSERVED / OPEN; suspected high-load/performance-related, not confirmed.
   Recorded as KI-JAVA-001, non-blocking.
4. B slow motion: no obvious effect. NOT VERIFIED; not classified as a
   core/RC defect. Test note only.
5. Save: game does not expose save; skipped.
6. Exit: PASS (returns to RA UI).
7. No residual audio: PASS.

### Prince_of_Persia.jar

1. Load: PASS
2. Run: PASS
3. Audio: PASS
4. B slow motion: no obvious effect. NOT VERIFIED; test note only.
5. Save: game does not expose save; skipped.
6. Exit: PASS.
7. No residual audio: PASS.

## MRP

### zhuxian.mrp

1-7: PASS (load, run, audio, B slow motion, save/load, exit, no residue).

### gxcb_n.mrp

1-7: PASS (load, run, audio, B slow motion, save/load, exit, no residue).

## Conclusion

Batch 1 passed; RC remains frozen. AC audio disappearance is recorded as an
open compatibility observation, not a release blocker. Java B slow motion
needs a dedicated, reproducible Java test before any conclusion.
