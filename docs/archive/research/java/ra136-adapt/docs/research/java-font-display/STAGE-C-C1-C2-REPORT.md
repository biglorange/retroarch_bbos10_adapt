# Stage C — C1 Output-chain Prototype & C2 Draw-order/Overlap Profiling (Offline)

Date: 2026-12-21
Workspace: `/tmp/opencode/stage-c-c1/` and `/tmp/opencode/stage-c-c2/`
No Q10 access, no formal source modification, no frozen baseline change, no BAR build.

Status:

```text
STAGE C DISPLAY ATTRIBUTION: COMPLETE
C1 OUTPUT-CHAIN PROTOTYPE: COMPLETE OFFLINE (BOUNDED; NOT DEFAULT / NOT MERGED)
C2 DRAW-ORDER / OVERLAP PROFILING: INITIAL OFFLINE PASS
FIXED-2X LOCAL OUTPUT OPTIMIZATION: STOPPED PER PROJECT DIRECTION
A-1 / MAY_ALIAS: FROZEN
Q10 DEVICE ACCESS: NOT AUTHORIZED
FORMAL SOURCE MERGE / BAR / RELEASE: NOT AUTHORIZED
```

## 1. C1 output-chain prototype (independent copy)

Changes tested in `/tmp/opencode/stage-c-c1/src` (patch: `stage-c-c1/evidence/c1.patch`):

1. `retro_run()` HD path: swap `send`/`hd_front` buffers instead of `memcpy` 640×640
   (819,200 B) every posted frame. VM writes only the non-frontend buffer; frontend receives
   the completed buffer for its `video_cb` call and VM continues in the other buffer.
2. `lr_display_hd()`: removed per-frame full-frame `memset` of 640×640 (819,200 B). Both output
   buffers are calloc zero-initialized; the centered 480×640 game region is fully overwritten
   each frame; constant letterbox bars remain zero. Full clears remain in state-restore /
   logical-fallback paths.
3. `lr_display_hd()`: removed per-frame logical `back→front` `lr_blit()` copy; `lr_pack_state()`
   refreshes `front` lazily before serializing state (and non-HD `lr_display_present()` still
   calls `lr_blit()` normally).
4. All changes are local to the port; no changes to drawing/font/M3G paths.

Verification:
- Host original frozen-A1 core vs C1 core: **69/69 byte-identical** across fixtures, stress,
  RGB565 and XRGB8888 geometry matrices (`stage-c-c1/evidence/byte_identity_c1_vs_frozen_a1.json`).
- `test_libretro_frontend` with PerfStaticText: **PASS (46 checks, 0 failed, 1 skipped)** including
  save-state serialize/unserialize roundtrip and frame geometry (`logs/test_frontend_c1_final.log`).

Host stage timing (alternating pairs, same diagnostic build; Host frequency noise affects total CPU):

| Stage | Reference median | C1 median | Change |
|---|---:|---:|---:|
| HD clear | 0.11–0.12 ms/frame | **0** | -100% |
| `lr_blit` logical copy | 0.047–0.048 ms/frame | **0** | -100% |
| `hd_front→send` copy | 0.29–0.32 ms/frame | **0** (pointer swap) | -100% |
| HD conversion | unchanged | unchanged | noise (±0–7%) |
| Total steady CPU | noisy 3–7 ms/frame | noisy | static -1% to scroll -10% / star -18% paired, M3GFull +7% noise |

Direct stage savings are ~0.45–0.49 ms/frame (~8–9% of fixed-2× Host static budget); total
steady CPU is dominated by Host frequency drift and cannot be read as a precise total percentage.
No Q10 measurement is implied. Per project direction, this is a **bounded low-risk result only**;
do not pursue further fixed-2× output-chain local optimization as the main path.

## 2. C2 draw-order / overlap profiling (initial offline pass)

Instrumentation in `/tmp/opencode/stage-c-c2/src` (diagnostic-only copy):
- Text: counts `nj_gfx_draw_text` string ops, marks actual logical 1× covered glyph pixels per
  surface (`blit_glyph_impl`), per-pixel frame stamp distinguishes same-frame vs previous-frame text.
- Non-text: MIDP Graphics native wrappers count fill/rect/line/arc/round/triangle/image/region/
  drawRGB calls and process their clipped bounding rectangle against existing text marks.
- M3G: counts `vm->m3g_renders++` scene/immediate render entries and text↔M3G order transitions.
- Readbacks: `Image.getRGB`, DirectGraphics `getPixels*`, Sprite collision native entries, and
  save-state pack calls.
- Output frames: compares logical `front` 240×320 frame-to-frame (changed pixels, unchanged frames,
  >=80% changed full-redraw heuristic).

`prof c2` final counters are in `stage-c-c2/evidence/c2_stats.json`; scenarios ran 120 frames
(A1Stress 60) on Host.

| Scenario | Text ops / glyph px (total) | Same-frame nontext overlap | Prev-frame overwrite | M3G frames / both | Changed px/frame | Unchanged frames | Readbacks (getRGB/getPixels/coll/save) |
|---|---:|---:|---:|---:|---:|---:|---|
| PerfStaticText | 1440 / 1.480M | 12.3k (0.83%) | 98.3% | 0 / 0 | 0% | 119/119 | 0/0/0/0 |
| PerfScrollText | 1440 / 1.453M | 12.3k (0.85%) | 98.3% | 0 / 0 | 17.64% | 0/119 | 0/0/0/0 |
| PerfM3Gpaced | 120 / 0.049M | 408 (0.83%) | 98.3% | 120 / 118 | 0% | 119/119 | 0/0/0/0 |
| M3GFullPaced | 120 / 0.071M | 589 (0.83%) | 98.3% | 120 / 118 | 0% | 119/119 | 0/0/0/0 |
| 星辰变 sample | 0 / 0 | 0 | 0 | 0 / 0 | 0% | 119/119 | 0/0/0/0 |
| A1GameCanvas | 240 / 0.147M | 1.2k (0.83%) | 97.8% | 0 / 0 | 0.84% | 118/119 | 0/0/0/0 |
| A1Lcdui | 720 / 0.342M | 0% | 0% | 0 / 0 | 0% | 119/119 | 0/0/0/0 |
| FontMatrix | 1080 / 0.506M | 4.2k (0.83%) | 98.3% | 0 / 0 | 0% | 119/119 | 0/0/0/0 |
| TextDemo | 3600 / 0.354M | 2.9k (0.83%) | 98.2% | 0 / 0 | 0% | 119/119 | 0/0/0/0 |
| TransformFontDemo | 720 / 0.179M | 1.3k (0.70%) | 82.9% | 0 / 0 | 0% | 119/119 | 0/0/0/0 |
| A1Stress (60 fr) | 405 / 0.370M | 24.1k (6.52%) | 84.7% | 0 / 0 | 0% | 14/14 | 0/0/0/0 |

Observations (preliminary, fixture-limited):
- Within a frame, subsequent non-text drawing overlaps a very small fraction of newly drawn text
  (~0–0.9% in most fixtures; 6.5% in A1Stress) in these samples. Most non-text ops are full-screen
  background `fillRect` **before** text (hence ~98% previous-frame text overwrite, not same-frame
  occlusion), plus `drawLine` calls. This is favorable for an ordered background-then-text layer.
- Full-screen background redraw occurs every frame in text fixtures; static fixtures' final frame is
  unchanged (119/119 identical frames), PerfScroll changes 17.6% of pixels/frame. Static repeated
  output is high, but animated cases are not static; local-update tricks cannot be assumed to make
  whole-frame cost disappear.
- M3G samples (PerfM3G/M3GFull) show M3G renders and text every frame (118/119 both); transitions
  measured mostly M3G→text (`minterleave_mt=120`), one text→M3G; no non-text image overlap in these
  fixtures. Real-game M3G/text layering remains unmeasured.
- `getRGB`/getPixels/collision/save-state calls were 0 in all sampled fixture windows; real games
  may call these more (e.g., collision/blitting paths), so this must be rechecked on real corpus.
- No image/RGB/region/alpha overlap samples appeared in these fixtures (only fills/lines); the
  important cases (transparent sprites over/under text, rotated images, M3G-image-text mixing) are
  not yet represented.

Limitations: non-text hooks are at MIDP Graphics native wrappers, not every internal LCDUI/engine
draw; bbox-based intersection over-approximates shapes/alpha/clip; `overlap_clipped` counts bbox
clipping broadly and is not a precise clip metric; text mask tracks logical surfaces ≤320 side;
XCB jar is not available in the Host workspace; 星辰变 sampled scene had no text. Results are
directional for fixtures, not proof about all games.

## 3. Response to current project direction

Per latest direction:
- Stop further fixed-2× local output optimization (C1 kept as bounded verified artifact; not default).
- Keep A-1/may_alias frozen; do not reopen them.
- C2 initial fixture data supports continuing **ordered layer feasibility research**, but the sample
  lacks real-game image/transparent/M3G overlap and readback calls; no overlay prototype yet.
- Native 1× font rasterization study: proposed next bounded experiment with explicit metrics
  (glyph coverage/contrast/stroke continuity/readability at 240×320 and upscaled 720×720, no extra
  whole-frame draw work, pixel/behavior regression), not blind TTF parameter tuning. The stop
  criterion: any clarity improvement that requires sustained whole-game extra drawing must not be
  adopted as default.
- Original 1× remains the performance reference; fixed-2× remains the clarity reference; final
  desired outcome is clearly readable text within Q10 budget, not maximum font quality.

## 4. Evidence paths

- C1: `/tmp/opencode/stage-c-c1/` (`evidence/c1.patch`, `c1_perf.json`,
  `byte_identity_c1_vs_frozen_a1.json`, `logs/compare-c1-2.log`, `logs/test_frontend_c1_final.log`)
- C2: `/tmp/opencode/stage-c-c2/` (`evidence/c2_stats.json`, `profiles/<scenario>/stderr.txt`,
  `src/src/gfx/nj_c2_diag.c`, `tools/run_c2.py`)
- Prior Stage C reports: `STAGE-C-DISPLAY-CHAIN-REPORT.md`,
  `STAGE-C-FOLLOWUP-RA-FRAMEBUFFER-COMPOSITION.md`
