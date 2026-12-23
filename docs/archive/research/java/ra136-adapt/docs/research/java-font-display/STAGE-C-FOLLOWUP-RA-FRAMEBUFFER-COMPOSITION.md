# Stage C Follow-up — Zero-copy Frontend Framebuffer Check & Ordered 1×/2× Composition Study

Date: 2026-12-21
Workspace: `/tmp/opencode/stage-c-display/` (offline read-only investigation; no Q10 operation,
no formal source modification, no BAR build).

Status:

```text
Q10 GET_CURRENT_SOFTWARE_FRAMEBUFFER AVAILABILITY: NOT IMPLEMENTED / RETURNS FALSE
FRONTEND FRAMEBUFFER ZERO-COPY ROUTE ON CURRENT Q10 RA 1.3.6.3: BLOCKED
1x SCENE + 2x TEXT ORDERED COMPOSITION: ARCHITECTURE STUDY ONLY, NO PROTOTYPE YET
Q10 DEVICE ACCESS: NONE
FORMAL SOURCE MERGE: NOT AUTHORIZED
```

## 1. Question and sources

Question: does Q10's RetroArch 1.3.6.3-ES2 implement
`RETRO_ENVIRONMENT_GET_CURRENT_SOFTWARE_FRAMEBUFFER`, and can the current core use a frontend-owned
software framebuffer for zero-copy output?

Sources checked read-only:

- QNX RetroArch source tree: `$PROJECT_ROOT/ra136-adapt/work/src/retroarch-136-es2/`
- Q10 build binary: `$PROJECT_ROOT/ra136-adapt/baseline-20261207/RetroArch-1.3.6.3-ES2`
  and exact device copy `/tmp/opencode/q10-a1-ab/tmp/device_RetroArch`
  (both SHA256 `82571bfd2157c3d3f09a02b77d8fe139e7dc4894bed3112260c5cf0381ced94c`,
  cksum `3321294276 1841654`).
- Core `libretro.h` and `src/port/libretro/nj_port_libretro.c` in the Stage C independent copy.
- Raw command outputs: `evidence/ra-software-framebuffer-check.txt`.

## 2. Findings: Q10 RA 1.3.6.3 does NOT supply a software framebuffer

| Layer | Finding |
|---|---|
| Header | `libretro-common/include/libretro.h:894` defines `RETRO_ENVIRONMENT_GET_CURRENT_SOFTWARE_FRAMEBUFFER (40 | RETRO_ENVIRONMENT_EXPERIMENTAL)` = `0x10028` / `65576`; the struct `retro_framebuffer` is declared at line 1996. Header presence alone does not mean support. |
| Environment dispatch | `dynamic.c:1624-1626` handles the command and immediately returns `video_driver_get_current_software_framebuffer((struct retro_framebuffer*)data)`. It does not log “UNSUPPORTED” here; a missing driver hook simply returns `false`. |
| Video pokes | `gfx/video_driver.c:1877-1886`: returns `true` only if `video_driver_poke && video_driver_poke->get_current_software_framebuffer && hook(data, fb)`; otherwise returns `false`. |
| Driver implementations | Search of all `gfx/` sources (all video drivers, including `gl.c`, `sdl*`, `vulkan.c`, QNX context) finds **zero** assignments/implementations of `get_current_software_framebuffer`. |
| Active GL driver | Build flags include `-DHAVE_OPENGLES -DHAVE_OPENGLES2 -DHAVE_MENU -DHAVE_FBO`; `gl.c:2803-2835` initializes `gl_poke_interface` without the trailing two fields (`get_current_software_framebuffer`, `get_hw_render_interface`), so C zero-initializes them to `NULL`. |
| Binary confirmation | `gl_poke_interface` at `0x18599c` (size `0x4c` = 19 pointers). Word at field offset `0x44` (`get_current_software_framebuffer`) = `0x00000000`; offset `0x48` = `0x00000000`. `gl_get_poke_interface` at `0xc200` returns this table. |
| Binary function | `video_driver_get_current_software_framebuffer` at `0x29718` loads `video_driver_poke`, then loads pointer at `[poke + #0x44]`; if zero it returns 0 (`mov r0, r3` at `0x2974c`). Therefore on the actual Q10 binary it always returns false. |

Result: on Q10 RA 1.3.6.3, the core cannot obtain a frontend framebuffer. `/proc`/PSS controls or
buffer properties (resolution, pixel format, pitch, memory location, cached/uncached flags) are not
returned because the call fails before filling `struct retro_framebuffer`. There is no existing
frontend framebuffer to test.

### What would be required if a future frontend supported it

From `libretro.h`:
- Core sets `width`, `height`, `access_flags` (write/read); frontend sets `data`, `pitch`,
  `format`, `memory_flags` (cached/uncached). Core must validate exact `width`/`height`/`pitch`,
  pixel format compatibility, and cached memory suitability; pass the exact `data` pointer to
  `video_cb` with matching dimensions/pitch; the pointer is valid only during the current
  `retro_run()` call.
- Beetle PSX-style defensive use: reject/fallback on unsupported format/stride, interlace/history
  requirements, or unsuitable memory; keep own `send` buffer fallback. Core must not assume the
  frontend buffer format equals `SET_PIXEL_FORMAT` (frontend may return another format).
- Current core synchronization constraint: the VM runs on its own thread and `lr_display_hd()`
  runs on the VM thread inside `nj_midp_present()`, while the frontend framebuffer is only valid
  inside `retro_run()` on the frontend thread. Directly writing into a frontend buffer requires
  moving conversion into `retro_run()` with a safe frame snapshot/lock or synchronizing VM
  production to the frontend call; it cannot simply be obtained once and handed to the VM thread.
- Even if supported, it would only remove the `hd_front→send` intermediate copy (Host measured
  ~0.26–0.32 ms/frame) and perhaps the separate `hd_front` allocation. It would **not** remove the
  2× physical-surface drawing duplicate work (the dominant 2.9–3.9× total cost) nor the
  ARGB→RGB565 conversion (~0.8–1.1 ms/frame Host) unless frontend format/stride permits direct
  ARGB output (GLES/EGL frontend upload path is not a software framebuffer provider in this RA
  build).
- Therefore frontend framebuffer zero-copy is **blocked by current Q10 RA 1.3.6.3**, not a
  short-term implementation target. Core must retain `send` buffer / existing fallback.

## 3. Current core output data flow (for comparison)

`src/port/libretro/nj_port_libretro.c`:
- `LR_HD_SCALE = 2`, `letterbox = enabled`: logical 240×320 (`back/front`), physical HD ARGB8888
  480×640, output `640×640` RGB565.
- VM thread `nj_midp_hd_present()` → `hd_present_frame()` → `lr_display_hd()`:
  1. clear `hd_front` 640×640×2 = 819,200 B;
  2. convert 480×640 physical ARGB8888 → 640×640 RGB565 (letterboxed center);
  3. `lr_blit()` back→front logical copy 240×320×4 = 307,200 B (“save-state compatibility”);
  4. `posted++`.
- Frontend thread `retro_run()`: if `posted > consumed`, `memcpy(send, hd_front, 819,200 B)`,
  then `video_cb(send, 640, 640, 1280)`.
- Core currently does not call `GET_CURRENT_SOFTWARE_FRAMEBUFFER` anywhere; no feature detection
  exists. `SET_HW_RENDER` path is compiled out on QNX (`NJ_BUILD_LIBRETRO_HW=OFF`).

## 4. 1× scene + high-resolution text: ordered composition study

Goal: preserve MIDP drawing semantics (ordered operations, clipping, alpha, M3G interaction,
logical getRGB/save-state/collision) while avoiding duplicating every draw at two resolutions.
This is a design study only; no overlay prototype is started.

### 4.1 Why a simple text overlay is incorrect

MIDP drawing is ordered:
`drawString` → `drawImage(sprite)` → `fillRect` → `drawString`.
A final pass that blits all text on top changes occlusion. A later image/fill can cover earlier
text; a later text can cover an image; alpha blending and clipping happen in order. A text-only
overlay must therefore either be replayed in exact draw order or be invalidated/recomposited when
later draws overlap.

### 4.2 Current fixed-2× semantics that must be preserved

- `nj_gfx_mirror_context()` / `nj_hd_surfaces.c` maintain logical 1× surfaces as authoritative and
  physical 2× ARGB surfaces as display mirrors; draw ops are executed in both (text: 2× TTF
  `blit_outline()` plus 1× `blit_glyph()`; primitives: `hd_block`/`hd_polygon`/`hd_curve` plus
  logical draw; images/M3G have mirror paths; M3G has its own HD state/readback paths).
- `nj_midp_present()` also has a Canvas fast path (`present_canvas_direct` / HD companion) and
  M3G flush/readback ordering, video overlay ordering, saved-state/pointer compatibility.
- Any alternative must keep logical 1× pixels exact for `getRGB`, collisions, save-state and
  logical fallbacks, and keep 2× glyph clarity.

### 4.3 Candidate architectures and constraints

| Option | Idea | Main problem / risk | Initial assessment |
|---|---|---|---|
| A. Single 2× draw + lazy 1× | Draw only into 2× physical surfaces; reconstruct 1× logical on demand by downsampling only for getRGB/save-state/collisions | 2× blend/antialias rounding and 2× TTF raster do not necessarily downsample to the exact existing 1× logical pixels; collisions/getRGB may change behavior; every logical consumer needs audit | Medium-high risk; must prove pixel-exact 1× reconstruction, unlikely cheaply |
| B. Canonical 1× + 2× text only with ordered compositor | Keep 1× logical as current; record/emit 2× text separately; display 2× = upscale(1× non-text background) + ordered 2× text with occlusion/alpha handling | Need separate non-text baseline or per-pixel history; text baked into 1× currently, later blends/overwrites make separating text from background non-trivial; M3G/transparency/rotation and overlapping text increase complexity | High potential, high correctness risk; needs command/order model and invalidation design |
| C. Tile/region cache for 1×/2× | MAME-like dirty-tile caching: cache unchanged 2× regions, regenerate only dirty tiles; arbitrary MIDP draws dirty intersecting tiles; text ops integrated in tile order | Arbitrary-coordinate drawing/mixed text/images/M3G makes tile invalidation and per-tile ordering hard; animation/full-screen redraws still dirty most tiles; cache memory overhead | Medium; useful for static backgrounds/menus, not a general fix; requires prototype/measurement first |
| D. Keep 2× mirror, reduce output work | Direct convert to `send`/double-buffer swap, lazy `lr_blit`, bar-only clear, dirty output skip | Only addresses output chain (~20–39% VM CPU in Stage C; conversion ~86% of HD present); does not remove duplicate drawing; dirty skip complicated; expected bounded gain | Low-medium risk; suitable incremental experiment, not root fix |
| E. GLES2/FBO/hardware composition | Use frontend GLES2 context/FBO for final composition/upload | Q10 RA 1.3.6.3 supports GLES2 but core `NJ_BUILD_LIBRETRO_HW=OFF`; needs context/proc interface, texture/sampler path, compatibility/rollback; high effort and Q10 GPU sync/upload behavior unknown | High risk; defer |

### 4.4 Correctness questions that must be answered before a text-overlay prototype

1. How often do real fixtures/games interleave text with later non-text draws, and how much text
   area is later overwritten/partially blended? (Current fixtures: PerfStaticText/Scroll, XCB,
   M3G/star; need a draw-order/overlap measurement pass.)
2. Can 1× logical pixels be separated from text contribution exactly, or must 2× output replay
   ordered commands/tiles? A text-only layer cannot reproduce alpha/overlapping text/image
   blends without an ordered model.
3. How do M3G flushes/readback, video overlays, `present_canvas_direct`, and mutable images with
   physical companions interact with text-layer ordering?
4. How many logical pixel reads (`getRGB`, collision, save-state) occur per frame, and what exact
   1× pixel semantics do they require?
5. Memory budget: a 2× text mask/layer or tile cache adds memory (e.g. 640×640 coverage/mask and
   snapshots); Q10 memory headroom must be checked later on device if a prototype is approved.

### 4.5 Recommended next offline work (no merge, no device)

1. **Output-chain low-risk prototype (independent copy)**: eliminate `hd_front→send` copy by
   converting directly into `send`/double-buffer swap; clear only constant letterbox bars; make
   logical `lr_blit` lazy on save-state/non-HD fallback; instrument same Stage C stage timers and
   verify pixel/state consistency. Expected bounded gain; does not replace duplicate-draw work.
2. **Draw-order/overlap profiling** on Host fixtures/corpus samples: count text vs non-text ops,
   overlapping later-draw coverage, M3G/text interleave, getRGB/collision frequency to decide
   whether ordered text compositing is feasible or whether single-2×/lazy-1×/tile-cache variants
   are more promising.
3. **Architecture design spike** (paper or minimal throwaway experiment only after data): define
   ordered display-list/tile/text-layer contract and prove exact equality on existing 69-case
   matrix before considering implementation.
4. Keep A-1/may_alias frozen; do not reopen them. Do not modify RetroArch frontend or build BAR.

## 5. Evidence index

- `evidence/ra-software-framebuffer-check.txt` (source snippets, driver search, binary hash match,
  GL poke table dump, video_driver binary disassembly)
- `/tmp/opencode/q10-a1-ab/tmp/device_RetroArch` (Q10 binary copy, exact match to baseline build)
- `STAGE-C-DISPLAY-CHAIN-REPORT.md` (Host Stage C stage breakdown and 1× diagnostic comparison)
- Stage C evidence: `evidence/stage_breakdown_norm.json`, `evidence/host_stage_matrix.json`,
  `evidence/host1x_summary.json`, `prof/*/stderr.txt`
