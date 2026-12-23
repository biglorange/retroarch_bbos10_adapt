# Stage B Q10 A/B Record (2026-12-21)

Stage B status: COMPLETE

## Verdict

```text
STAGE B: COMPLETE

A-1 HOST FEASIBILITY: PASS
A-1 Q10 IMAGE:
  PerfStaticText: EXACT MATCH
  XCB MENU: SMALL DIFFERENCE / UNRESOLVED

A-1 Q10 CPU:
  NO MEASURABLE IMPROVEMENT
  NO CLEAR REGRESSION

A-1 Q10 MEMORY:
  NO SIGNIFICANT INCREASE OBSERVED

A-1 Q10 3D:
  NFS3D NOT TESTED

DEVICE RESTORE: PASS
DEVICE CLEANUP: PASS

A-1 OVERALL:
  VISUAL PRESERVATION: PASS FOR TESTED STATIC FIXTURE
  PERFORMANCE BENEFIT ON Q10: NOT DEMONSTRATED
  RELEASE: NOT AUTHORIZED
```

## Notes

- All tested Q10 scenes kept RetroArch near ~100% of one CPU core; this does not
  by itself prove A-1 failed to reduce glyph drawing cost. The dominant cost
  source remains undetermined (other rendering/frontend work vs. limited A-1
  share in current content).
- Host 36%–50% gains cannot be generalized to Q10.
- XCB menu difference (0.8314% pixels) remains unresolved; not claimed as
  animation/cursor-only.
- 星辰变 candidate +1.44 MB is single-round only; not established as a stable
  increase. Design expectation: A-1 adds no persistent allocation.
- NFS 3D was cancelled by user; recorded NOT TESTED, not as an A-1 failure.

## Next phase (proposed, not executed)

Targeted hotspot attribution:
1. Core-internal timing: glyph cache hit, cache miss, glyph blit, normal primitive draw.
2. Scene comparison: PerfStaticText, PerfScrollText, M3GFull.
3. Frontend cost: framebuffer handling, video callback, GLES, other frontend paths.

Keep fixed 2x and A-1 as experimental baselines for now.
No formal source changes, no device operations, no BAR build.
