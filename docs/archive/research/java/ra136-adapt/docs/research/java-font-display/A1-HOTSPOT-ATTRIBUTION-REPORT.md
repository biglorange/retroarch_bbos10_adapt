# A-1 Offline Hotspot Attribution Report

Date: 2026-12-21
Workspace: `/tmp/opencode/a1-hotspot/` (independent experiment copy)
Status: OFFLINE ONLY — no formal source changes, no frozen baseline changes, no Q10 access, no BAR build.

## 1. Method

- Copied the frozen fixed-2x baseline and A-1 source trees into `/tmp/opencode/a1-hotspot/{baseline,a1}` and built host
  Release cores with `NJ_LIBRETRO_PROFILE_TIMING=ON`.
- Diagnostic-only instrumentation added to these copies only:
  - VM thread CPU per frame (`CLOCK_THREAD_CPUTIME_ID` around `nj_midp_frame`);
  - `lr_display_hd()` fixed-2x conversion time/calls;
  - main-thread `retro_run()` send-copy time;
  - coverage-glyph blit time/calls/pixels in `blit_glyph()` (baseline generic loop vs A-1 fast call);
  - TTF glyph cache lookup probes/hits/misses and rasterisation time;
  - modified harness (`tools/harness_hot.c`) prints steady process CPU excluding load.
- Each scenario exercised the same jar via `harness_hot`, pinned single core (`taskset -c 2`), 300 paced 60 Hz
  frames, sequential runs (2 runs per core/scenario). Shared-host CPU-frequency noise is visible in absolute values;
  paired direction and stage shares are consistent.

## 2. Host steady-state attribution

| Scenario | Core | Steady CPU ms/frame (median, range) | VM CPU ms/frame | HD present ms/frame | Glyph blit ms/frame | Glyph share of steady CPU |
|---|---|---:|---:|---:|---:|---:|
| PerfStaticText | Baseline | 8.33 (7.84–8.82) | 8.09 | 1.20 | 5.35 | 64% |
| PerfStaticText | A-1 | 5.54 (5.37–5.70) | 4.76 | 1.18 | 2.05 | 37% |
| PerfScrollText | Baseline | 8.44 (8.18–8.69) | 8.01 | 1.21 | 5.25 | 62% |
| PerfScrollText | A-1 | 4.92 (4.32–5.53) | 5.01* | 1.26 | 2.14 | 43% |
| PerfM3Gpaced | Baseline | 3.93 (3.89–3.98) | 3.55 | 1.29 | 0.19 | 5% |
| PerfM3Gpaced | A-1 | 3.74 (3.66–3.82) | 3.31 | 1.23 | 0.07 | 2% |
| M3GFullPaced | Baseline | 6.07 (5.23–6.92) | 5.42 | 1.01–1.25 | 0.22 | 4% |
| M3GFullPaced | A-1 | 6.46 (6.39–6.53) | 6.06 | 1.19–1.22 | 0.10 | 1.5% |
| 星辰变 sample | Baseline | 3.18 (3.15–3.22) | 3.18 | 1.25 | 0 | 0% |
| 星辰变 sample | A-1 | 2.87 (2.50–3.24) | 2.53 | 0.95–1.28 | 0 | 0% |

\* A-1 scroll VM-thread CPU sample slightly exceeded process steady sample due to host timer noise; relative glyph
and total CPU ratios are the meaningful values.

Glyph-path timing ratio (A-1 / Baseline), measured over ~29k coverage glyph calls/s and ~9.4M bbox pixels/s:
- PerfStaticText: **0.383 (-61.7%)**; steady total **0.664 (-33.6%)**.
- PerfScrollText: **0.407 (-59.3%)**; steady total **0.583 (-41.7%, noisy)**.
- PerfM3Gpaced: glyph time 0.19→0.07 ms/frame, total within noise.
- M3GFullPaced: glyph time 0.22→0.10 ms/frame, total within noise/no clear change.
- 星辰变 sampled scene: **0 coverage-glyph calls** in the steady interval; A-1 fast path was not exercised. TTF probes
  were 12.4/s and rasterisation ~1.4–2.3 ms/s, negligible.

### Static-text breakdown after A-1 (median, ms/frame)
- total steady CPU: **5.54**
- VM-thread CPU: **4.76**
  - fixed-2x HD present conversion: **1.18** (21% of total; unchanged by A-1)
  - coverage glyph blit: **2.05** (37% of total; down from 5.35)
  - other VM/interpreter/graphics work: **~1.53** (28%; unchanged by A-1)
- main/frontend harness remainder: **~0.3–0.8** (send-copy ~0.3 ms/call in `retro_run`; real GL/EGL not modeled)

## 3. TTF cache finding

- After warm-up, coverage glyph lookup hits were ~100%; misses occurred only during initial load (~116 misses).
- Per-glyph linear cache probe averaged **9.9 entries/call** (static/scroll) and **5–12** on M3G/star samples.
- Steady rasterisation time was 0 ms/s; initial miss burst cost was ~4.7–9.1 ms/s in the first 2 s only.
- Conclusion: TTF lookup/rasterisation is not a steady hotspot in these scenarios; the hotspot is the per-pixel
  coverage glyph blit path (and, in M3G, non-text rendering).

## 4. QNX ARM static codegen findings (frozen cores, read-only disassembly)

Evidence files: `evidence/qnx-base-blit_glyph.asm`, `evidence/qnx-a1-blit_glyph.asm`,
`evidence/qnx-a1-fast.asm`, `evidence/qnx-base-blend_cov.asm`, `evidence/qnx-base-blend_pixel.asm`,
`evidence/qnx-base-lr_display_hd.asm`, `evidence/host-a1-fast.asm`.

Facts:
- QNX baseline `blit_glyph` coverage loop (0x134946–0x1349a0) loads one coverage byte per bbox pixel and calls
  `nj_gfx_blend_coverage` for every non-zero pixel. Inside, it calls exported helpers (`nj_gfx_dev_x`,
  `nj_gfx_dev_y`, then `nj_gfx_blend_pixel` for partial coverage / `nj_plot` for full coverage).
- QNX A-1 `nj_gfx_blit_coverage_glyph_fast` is 1032 bytes; the inner loop uses `umull` magic-division for `/255`
  (no integer-division helper call), but GCC 4.6.3 emits **two `blx memcpy@plt` calls per partially covered pixel**
  (one to load destination into stack, one to store result) and one `memcpy@plt` call for an opaque store
  (0x132030, 0x1320c8; PLT 0x31564 resolves to `memcpy` via relocation 0x28a7ec).
- Host GCC 16 inlines the same 4-byte `memcpy` calls into plain moves: `host-a1-fast.asm` contains **zero call
  instructions** in the whole fast function.
- Same fixed-2x `lr_display_hd` exists in both cores (0x356e4 baseline / 0x35734 A-1, identical 0x438 bytes);
  it clears the 640×640 RGB565 `hd_front`, converts every 480×640 physical ARGB pixel to RGB565, and calls
  `lr_blit` each frame. Host measurement: ~1.2 ms/frame; this cost is not changed by A-1.
- QNX core has `NJ_BUILD_LIBRETRO_HW=OFF` (software libretro rendering). Q10 RA 1.4 runs GLES2/EGL at 720×720
  (`Video @ 960x960` request in direct log; `GL: Using resolution 720x720`; Adreno 225; GLSL stock shader;
  `eglSwapInterval(1)`); the host harness replaces video callback/GL with a stub.

Inference (not directly measured on Q10):
- A-1 removes the per-pixel `nj_gfx_blend_coverage`/`nj_gfx_blend_pixel` call chains on QNX too, so it should still
  reduce glyph-path work, but the out-of-line `memcpy@plt` calls per pixel shrink the advantage relative to Host.
- The fixed-2x HD conversion and 640×640 send copy add per-frame memory traffic independent of A-1; their relative
  share grows as text cost drops.

## 5. Q10 vs Host: facts, hypotheses, unknowns

Facts from Stage B / existing logs:
- All tested Q10 scenes stayed at ~97–103% of one CPU core for the whole 30 s; Stage B measured process-wide CPU,
  not frames presented or core-side stage time.
- Q10 core options all logged `N/A` in direct launch (`RetroArch 1.4.0`), so core defaults apply: 240×320 canvas,
  fps cap 60, sleep realtime, fastload always, deterministic disabled, letterbox enabled (QNX default). Host
  benchmark used deterministic=enabled and device=nokia6230; a Host control run with deterministic=disabled and
  device=generic still showed 8.09→5.81 ms/frame and glyph 295→124 ms/s, so this config difference does not explain
  the missing Q10 gain.
- Q10 core calls `RETRO_ENVIRONMENT_GET_FASTFORWARDING` (0x10031) every `retro_run()`; RA 1.4 does not support it.
  The direct-launch log contained 14,141 `Environ UNSUPPORTED (#65585)` lines out of 14,420 (≈60/s), proving
  per-frame unsupported-command logging in the frontend path (sink-dependent cost under navigator launch unknown).
- Q10 RA uses GLES2/GLSL/EGL vsync and 720×720 resolution; Host harness stub callback does not include texture
  upload/GL draw/EGL swap/audio backend costs.

Hypotheses (need device-side verification if authorized later; not presented as confirmed):
1. Q10 absolute per-frame cost is several times Host's 5–8 ms; both baseline and A-1 may remain above the 16.7 ms
   60 Hz budget once HD conversion + RA frontend are included, so process CPU stays saturated (throughput/dropped
   frames could differ while CPU% stays ~100%).
2. Q10 RA frontend/GLES/EGL/audio/logging plus fixed-2x HD memory traffic consumes enough CPU that A-1's core-side
   saving is masked at the process level.
3. QNX GCC 4.6.3 `memcpy@plt` calls in the A-1 fast loop reduce the real QNX gain versus Host. Static evidence
   confirms the codegen difference; magnitude unknown without Q10 measurement.

Unknowns:
- Actual Q10 core-side breakdown (`vm_cpu`, glyph blit, HD present, send copy) vs frontend remainder.
- Actual frames presented / dropped frames per version on Q10.
- Whether navigator-launched RA routes stderr logs to a costly sink.

## 6. Answers to the four attribution questions

1. **Does A-1 actually reduce glyph draw-path work?**
   Host: yes — coverage-glyph blit time falls ~60% (5.35→2.05 ms/frame static; 5.25→2.14 scroll),
   and total steady CPU falls ~34–42%. QNX static codegen still removes per-pixel helper call chains, but
   GCC 4.6.3 emits two `memcpy@plt` calls per partial pixel; Q10 magnitude is unproven.

2. **Is saved time offset by other 2D/M3G rendering cost?**
   Host static/scroll: no — total CPU decreases clearly; remaining fixed cost is HD present ~1.2 ms + other VM
   ~1.5 ms + frontend stub ~0.3–0.8 ms. M3G/M3GFull: glyph work is only ~0.2 ms/frame (~3–5%), so A-1 inherently
   cannot move those scenes; observed changes are noise. 星辰变 sampled scene invoked zero coverage glyphs, so
   it cannot validate A-1 path performance.

3. **Are framebuffer/video callback/GLES/frontend the main bottleneck?**
   Host: no — core VM thread dominates, and after A-1 remaining time is split among glyph still ~2.0 ms,
   fixed-2x HD present ~1.2 ms, other VM ~1.5 ms, frontend stub ~0.3–0.8 ms. Real host GL is not measured.
   Q10: unknown; GLES2/EGL + HD conversion + per-frame logging are plausible contributors but not yet separated.

4. **Why is Host vs Q10 hotspot distribution different?**
   Concrete offline differences: x86 GCC 16 inlines A-1's 4-byte moves (0 calls in fast path) while QNX GCC 4.6.3
   emits PLT `memcpy` calls per blended pixel; fixed-2x HD conversion/memory traffic is proportionally larger
   after text optimization; Q10 includes RA GLES2/GLSL/EGL vblank/audio/logging not present in the Host harness;
   Q10 process CPU% is saturated and cannot reveal throughput or sub-stage timing; device defaults differ
   (deterministic off/device generic), ruled out as primary cause by the Host control run.

## 7. Recommended next offline work (not done; no authorization needed for offline copies)

1. **QNX codegen experiment in the independent copy**: replace A-1's 4-byte `memcpy` load/store with explicit
   32-bit/byte stores (only after checking alignment and strict-aliasing constraints), rebuild QNX candidate
   offline, and inspect ARM disassembly to confirm `memcpy@plt` disappears from the inner loop. Do not modify
   frozen baseline/candidate or formal source.
2. **Prepare a QNX profile build** (`NJ_LIBRETRO_PROFILE_TIMING=ON`, independent copy) for a future authorized
   diagnostic run; it writes `nano_j2me_profile.log` to save directory and reports `run`, `vm`, `video`, `audio`,
   `present`/send copy and core/present stages even if RA stderr is not visible. One fresh baseline and one fresh
   candidate run would separate core-side work from frontend remainder; no need to repeat the full Stage B matrix.
3. Only if core-side profile shows M3G/non-text VM dominating should M3G internals be instrumented for a possible
   A-2 discussion; A-2 is not justified by current data.
4. Keep XCB pixel diff (0.8314%) as a separate unresolved static-image item; it was not re-examined here.

## 8. Evidence index (`/tmp/opencode/a1-hotspot/`)

- `evidence/host_profile_matrix.json`: raw two-run Host measurements per scenario/core.
- `prof/<scenario>-<core>-<run>/stderr.txt`: full profile logs including `prof hot` and `HARNESS_STEADY`.
- `evidence/qnx-*.asm`: QNX ARM disassembly of baseline/A-1 glyph paths and HD present.
- `evidence/host-a1-fast.asm`: Host x86-64 A-1 fast-path disassembly (zero calls).
- `tools/harness_hot.c`, `tools/harness_hot`: steady-state process CPU harness.
- `tools/apply_diag.py`, `tools/run_matrix.py`: diagnostic patch/applier and matrix runner.
- Frozen inputs used read-only: `/tmp/opencode/java-hd-impl/build-qnx/libretro/nano_j2me_libretro.so` (baseline),
  `/tmp/opencode/a1-validation/dist/nano_j2me_libretro_a1_qnx.so` (A-1 candidate), `/tmp/opencode/a1-validation/{baseline,a1}/src`.
