# Stage C — Fixed-2× Display Chain Cost Attribution (Offline Initial Study)

Date: 2026-12-21
Workspace: `/tmp/opencode/stage-c-display/` (independent experiment copy; no Q10 access)
Basis: frozen A-1 source from `/tmp/opencode/a1-validation/a1/src` (read-only copy); no formal source/frozen
baseline modified; no BAR built.

Status:

```text
STAGE C DISPLAY CHAIN INVESTIGATION: INITIAL OFFLINE PASS
HOST STAGE BREAKDOWN: COLLECTED
1x DIAGNOSTIC COMPARISON: COLLECTED (Host diagnostic only)
Q10 OPERATION: NONE
FORMAL SOURCE CHANGE / RELEASE: NOT AUTHORIZED
```

## 1. What was measured

Diagnostic-only instrumentation added to the independent copy (see `tools/apply_stage_c_diag.py`,
`evidence/changed-files-vs-frozen-a1.txt`, `evidence/instrumented-source-hashes.txt`):

- `nj_gfx_blit_coverage_glyph_fast()` wrapper: calls, total ns, bbox pixels;
- `nj_text.c::blit_glyph()` wrapper: calls, coverage calls, total ns;
- `lr_display_hd()` split timers:
  - memset of full `hd_front` (clear);
  - ARGB8888→RGB565 conversion loop (conversion);
  - `lr_blit()` logical back→front copy;
  - total HD present calls/time;
- `retro_run()` `hd_front`→`send` copy (send);
- VM thread CPU per frame (`CLOCK_THREAD_CPUTIME_ID` around `nj_midp_frame`);
- existing `NJ_LIBRETRO_PROFILE_TIMING` report (`prof t=`, `prof stage t=`) and `HARNESS_STEADY`
  process CPU.

Host build: Release, libretro, `NJ_LIBRETRO_PROFILE_TIMING=ON`, `NJ_LIBRETRO_LETTERBOX=enabled`;
paced 60 Hz harness, 300 frames, fixtures PerfStaticTextpaced / PerfScrollTextpaced /
PerfM3Gpaced / M3GFullPaced / 星辰变. Two sequential runs per scenario. Host CPU frequency/load drift
is visible in absolute values (roughly 1.4–1.6× between intervals), so **normalized percentages per
report are the primary evidence**; absolute ms/frame figures are indicative medians.

A separate diagnostic variant `build-host1x` was built from the same instrumented source with only
`LR_HD_SCALE` changed from 2 to 1, to measure the total cost of the fixed-2× display stack on Host.
It is a diagnostic lower-bound experiment, not a production core and not a Q10 measurement.

## 2. Fixed-2× display chain: code path map

1. `nj_port_libretro.c`: `LR_HD_SCALE = 2`; `lr_video_init()` creates logical `back/front` buffers and
   HD output `out_w/out_h = 640×640` letterbox for the 240×320 logical canvas (480×640 physical region
   centered with 80 px black bars each side).
2. `nj_hd_surfaces.c` / `nj_gfx_hd.inc`: `nj_midp_hd_target()` / `nj_gfx_mirror_context()` allocate
   physical 2× ARGB8888 surfaces (screen and mutable images) and redirect every draw through the
   mirror path. The logical 1× surface remains authoritative (getRGB/collisions/snapshots), so drawing
   is duplicated between logical and physical surfaces. For text, `nj_text.c::nj_gfx_draw_text()`
   calls `blit_outline(physical,...,scale=2)` for the 2× TTF glyph and then also calls
   `blit_glyph(target=logical,...)` for the 1× logical glyph.
3. `lr_display_hd()` (called on present) does, every frame:
   - `memset(hd_front, 0, 640×640×2 = 819,200 B)`;
   - convert 480×640 = 307,200 ARGB8888 pixels to RGB565 via `lr_565_row_from_argb`;
   - copy `back→front` logical 240×320×4 = 307,200 B via `lr_blit()` ("Keep the logical front current
     for save-state compatibility");
   - increment `posted`.
4. `retro_run()` then copies `hd_front→send` 640×640×2 = 819,200 B for each new frame, and invokes
   `video_cb(send, 640, 640, 1280)`; RetroArch GLES2/EGL handles the final 720×720 presentation.
   `pf_blits`/`present` are not incremented in this HD path, so existing profiler `blit/present` fields
   are 0x0.

## 3. Host stage shares (fixed-2× + frozen A-1, median per 2 s report)

Primary normalized numbers are relative to VM-thread CPU (`vm_cpu × 60 ms/s` from the same report).
Raw medians are from the last steady report of the two runs (300 frames each).

| Scenario | fast glyph % VM | blit_glyph % VM | HD present % VM | clear % of HD | convert % of HD | lr_blit % of HD | send % VM | Raw medians (ms/frame): fast / HD / send |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| PerfStaticText | 42.1% | 43.6% | 24.2% | 9.6% | 86.2% | 4.0% | 6.1% | 1.79 / 1.03 / 0.26 |
| PerfScrollText | 41.8% | 43.4% | 24.6% | 9.6% | 86.5% | 4.0% | 6.2% | 2.02 / 1.19 / 0.30 |
| PerfM3Gpaced | 2.3% | 2.4% | 36.1% | 9.7% | 86.1% | 4.2% | 9.1% | 0.06 / 0.94 / 0.23 |
| M3GFullPaced | 1.6% | 1.6% | 19.6% | 9.9% | 86.1% | 3.9% | 5.0% | 0.10 / 1.25 / 0.32 |
| 星辰变 sample | 0% | 0% | 39.2% | 9.6% | 86.5% | 3.8% | 9.7% | 0 / 1.23 / 0.30 |

Observation:
- HD output present is consistently **~20–39% of VM CPU** across scenes, and its internal split is
  stable: **ARGB→RGB565 conversion ~86%**, full-frame clear ~10%, logical copy ~4%.
- `send` copy is an additional **~0.23–0.32 ms/frame (~5–10% of the measured VM workload)**.
- Fixed-2× output conversion/clear/copy is only part of the story: text/2D/3D drawing is also performed
  twice (logical 1× + physical 2×). For static/scroll, fast glyph path alone is ~42% VM CPU; M3G/star
  have almost no glyph work, yet fixed-2× still overhead from mirrored surfaces and HD output.

## 4. Diagnostic 1× vs fixed-2× total comparison (Host only)

Same harness/fixtures, 300 frames, two runs each. `1x` = diagnostic source with `LR_HD_SCALE=1`
(no physical 2× mirror/HD output; still letterboxed 320×320 output). Values are steady process
CPU ms/frame (median, range).

| Scenario | fixed-2× median (range) | 1× diagnostic median (range) | fixed-2× / 1× |
|---|---:|---:|---:|
| PerfStaticText | 5.00 (4.86–5.13) | 1.70 (1.60–1.80) | ~2.9× |
| PerfScrollText | 5.38 (5.22–5.54) | 1.56 (1.41–1.70) | ~3.4× |
| M3GFullPaced | 6.40 (6.14–6.66) | 1.63 (1.63–1.63) | ~3.9× |
| 星辰变 sample | 3.09 (3.06–3.13) | 1.05 (1.03–1.08) | ~2.9× |

In the 1× diagnostic runs, static/scroll glyph call rate was ~14.5k/s vs ~29k/s in fixed-2×:
the fixed-2× path draws both a 2× physical glyph and a 1× logical glyph per character (same duplicate
draw applies to other primitives through the mirror). This explains why output-chain-only savings
cannot recover most of the fixed-2× cost. The 1× diagnostic intentionally removes the sharp-text
feature; its values are an architectural upper bound, not a proposal to ship 1× or a Q10 prediction.
(The prior Q10 stage comparison independently showed original ≈69% vs fixed-2× ≈102% single-core CPU
for XCB; Q10 was not accessed in this round.)

## 5. Architecture direction assessment (no alternative implemented/merged)

1. **Logical 1× drawing + only higher-resolution glyphs**
   - Potential: removes duplicate non-text 2× drawing and most physical-surface cost.
   - Constraint: if final output remains 1× (upscaled by GL), simply supersampling glyphs into 1×
     cannot preserve 2× edge clarity after the final GL upscale. To preserve current sharpness, a 2×
     output/compositor plus 2× text overlay is needed.
   - Main difficulty: draw order and occlusion (text drawn before/after sprites, images, M3G, alpha
     blending, clipping, animations), LCDUI/Canvas/M3G mixing, save-state/getRGB logical source
     compatibility. Needs a prototype with explicit ordering/invalidation semantics; high risk.
2. **Keep fixed-2× architecture but cut per-frame output conversion/copy**
   - Biggest sub-cost is conversion (~86% of HD present; ~0.8–1.1 ms/frame Host). Candidate experiments:
     dirty-region/incremental RGB565 update or skip unchanged frames (needs dirty tracking across all
     mirror writes; complex for M3G/sprites); NEON/SIMD conversion or frontend XRGB8888 trade-off
     (more bytes/upload; not measured); avoiding full-frame `hd_front` clear (only constant letterbox
     bars need clearing; ~10% of HD present, small win); removing `lr_blit` per-frame logical copy
     (lazy copy on save-state/fallback; ~4% of HD present, small win); converting directly into `send`
     or swapping buffers to remove the 819 KB `hd_front→send` copy (~0.26–0.32 ms/frame, ~5–10% VM,
     moderate win). These are lower-risk incremental experiments, but together likely recover only the
     output-chain portion, not the duplicate-draw cost.
3. **Local high-resolution composition**
   - Retains 1× background and composites 2× glyph coverage only where text is drawn. Attractive in
     principle, but requires resolving z-order with subsequent/previous 1× draws, transparent sprites,
     M3G flush/readback, dirty invalidation and text-on-text overlaps. Likely the highest-risk option
     without a formal rendering-layer redesign.

## 6. Limitations / next steps

- Host CPU frequency/load drift (1.4–1.6× between intervals) makes absolute Host ms/frame noisy;
  percentages per report are stable but come from 2 reports per scenario. No Q10 measurements were made
  in this stage.
- `video_cb`/present on a real Q10 frontend is not modeled in the Host harness (audio/video callback
  times were 0 in Host bench mode). The Q10 prior profiling showed the video callback wall period but
  without direct glyph/display sub-timers; this offline study isolates the core-side display chain.
- Next offline experiment (not executed): in an independent copy, prototype one low-risk output-chain
  change at a time (e.g. bar-only clear + direct-to-send conversion / lazy logical copy) and measure
  the same stage metrics; separately evaluate a dirty-region design and the text-overlay architecture
  before any device test. A-1/may_alias remain separate frozen experiments; no merge is proposed.

## 7. Evidence index (`/tmp/opencode/stage-c-display/`)

- `evidence/stage_breakdown_norm.json`: normalized per-report stage shares and raw values.
- `evidence/host_stage_matrix.json`: two fixed-2× runs per scenario.
- `evidence/host1x_summary.json`: diagnostic 1× comparison runs and profile snippets.
- `prof/<scenario>-<run>/stderr.txt`: full profile logs (including `prof stage` and `HARNESS_STEADY`).
- `prof/1x-<scenario>-<run>/stderr.txt`: diagnostic 1× logs.
- `tools/apply_stage_c_diag.py`: diagnostic instrumentation patch script.
- `evidence/changed-files-vs-frozen-a1.txt`, `evidence/instrumented-source-hashes.txt`.
