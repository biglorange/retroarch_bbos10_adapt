# A-1 QNX Codegen Experiment Report

Date: 2026-12-21
Workspace: `/tmp/opencode/a1-qnx-codegen/` (independent experiment copy)
Status:

```text
QNX CODEGEN EXPERIMENT: COMPLETE (OFFLINE ONLY)
EXPLICIT 32-BIT ACCESS ELIMINATES MEMCPY@PLT: CONFIRMED
PIXEL CONSISTENCY: PASS
QNX TARGET-ARCH BENCHMARK: PASS (QNX GCC 4.6.3 ARMv7 + QNX libc memcpy, QEMU A9/A15)
Q10 PERFORMANCE IMPACT: NOT QUANTIFIED
Q10 DEVICE PROFILING: NOT PERFORMED / NOT AUTHORIZED
FORMAL SOURCE MERGE: NOT AUTHORIZED
RELEASE: NOT AUTHORIZED
```

All work was done in an independent copy derived from the frozen A-1 source.
No formal source, frozen fixed-2x baseline, frozen A-1 candidate, or Q10 device was modified/accessed;
no BAR was built.

## 1. Experiment change and safety analysis

Relative to frozen A-1, only `src/gfx/nj_gfx.c` changed in `exp/`:
`evidence/exp-mayalias.patch` (SHA256 `d65ff11aba2a3078a2f1153b4325c6ea3bf5cd56833774004c7148ec673c16ef`).

Change:
1. Added an explicitly aliasing 32-bit pixel helper type:
   `typedef nj_u4 nj_gfx_alias_u4 __attribute__((__may_alias__));`
2. Extended fast-path eligibility with runtime alignment guards:
   - `((uintptr_t)g->surf->pixels & 3u) == 0`
   - `(((unsigned int)g->surf->stride) & 3u) == 0`
   If either fails, `nj_gfx_blit_coverage_glyph_fast()` returns 0 and the unchanged generic
   byte-wise coverage path runs.
3. Replaced the four 4-byte `memcpy` operations in the eligible ARGB8888 fast loop with
   direct aligned `nj_gfx_alias_u4` loads/stores (`*p = v`, `dst = *p`, `*p = out`).

Safety reasoning / facts:
- `nj_surface_ok()` alone does **not** require pixel or stride alignment; therefore the new guards are
  necessary and make unaligned surfaces fall back instead of faulting or misbehaving.
- With base and stride both 4-byte aligned, every pixel address
  `base + y*stride + x*4` is 4-byte aligned; `stride >= width*4` is already enforced by `nj_surface_ok()`.
- `may_alias` is the GCC type attribute for this aliasing use (the build is GCC 4.6.3, `-O3`); plain
  `uint32_t *` casts were not used. The original fast path only accepts `NJ_PIXFMT_ARGB8888`
  with bpp 4; RGB565/RGB888 surfaces still return 0 and use the generic path.
- No new external symbols/dependencies; QNX dynamic symbol names are identical between orig and exp.
- Compile passed with the exact QNX candidate flags (`-Vgcc_ntoarmv7le -O3 -DNDEBUG -std=c99 -fPIC
  -Wall -Wextra -Werror=format`) without new warnings/errors.

## 2. QNX ARM disassembly comparison (GCC 4.6.3, Thumb-2)

Artifacts:
- `orig/build-qnx/libretro/nano_j2me_libretro.so`: size 2,900,175 B,
  SHA256 `ea1d2450fe2181ce182c025fa1a8baa747f671fc2a8164bb7d370232df21388b`
- `exp/build-qnx/libretro/nano_j2me_libretro.so`: size 2,900,191 B,
  SHA256 `6e65fdc9cba92fe66e3a193548fa448ac765c85f01967a5e3cb5b1284ad6bcf7`
- Disassembly: `evidence/exp-qnx-fast.asm`, plus earlier `orig` evidence in
  `/tmp/opencode/a1-hotspot/evidence/qnx-a1-fast.asm`.

| Item | Original frozen A-1 | Experiment exp |
|---|---|---|
| `nj_gfx_blit_coverage_glyph_fast` size | `0x408` (1032 B) | `0x3fc` (1020 B) |
| Calls inside fast function (`bl`/`blx`/PLT) | 2 `blx memcpy@plt` per partial pixel; 1 per opaque store | **0 calls** |
| Opaque store path | `blx memcpy@plt` | single `str.w` to 4-byte aligned pixel |
| Partial blend pixel path | 2 × `blx memcpy@plt` + blend math | `ldr.w` dst + `umull` magic `/255` math + `str.w` out |
| Source alpha / rounding arithmetic | unchanged | unchanged |
| `blit_glyph` size | `0x180` | `0x180` (only fast call unchanged) |
| Dynamic symbol names / imports | — | identical set; no new imports |
| External `memcpy` symbol still in core | yes (used elsewhere) | yes (used elsewhere); not in fast function |

Key confirmed point: the experimental fast function contains **zero `bl`/`blx` instructions**, including
both semi-transparent (`sa != 255` / partial coverage) and opaque (`sa == 255`, `cov == 255`) paths.

## 3. Pixel consistency verification

### Host original A-1 vs experiment exp
- `evidence/byte_identity_exp_vs_orig.json`: **69/69 byte-identical**, all pass.
  - 15 fixture/stress cases: FontMatrix, TextDemo, TransformFontDemo, M3GStill, A1Stress 5/15/30/60,
    A1GameCanvas, A1Lcdui, M3GFullPaced, PerfStaticTextPaced 30, PerfScrollTextPaced 30/90,
    星辰变 120.
  - 32 RGB565 geometry cases: 4 screens × 4 rotations × 2 letterbox.
  - 16 XRGB8888 geometry cases: 2 screens × 4 rotations × 2 letterbox.
  - 4 builtin-font fallback cases + 2 missing-external-font cases.
- Because frozen fixed-2x baseline vs frozen A-1 was already 69/69 identical, this establishes
  baseline = original A-1 = experiment across the same matrix.

### Targeted alignment / aliasing / fallback test
`tools_test_align.c` (also built with ASan+UBSan against exp `nj_gfx.c`):
- Aligned ARGB8888 surface: fast path returns 1; mixed zero/partial/opaque coverage with opaque and
  semi-transparent (alpha 0x80) colors matches the reference per-pixel arithmetic exactly.
- Unaligned base pointers (+1/+2/+3 bytes), stride not divisible by 4 (+1/+2), and RGB565 format:
  fast path returns 0 and leaves the surface completely unchanged (generic fallback guaranteed).
- Result: `ALIGN_TEST PASS`; sanitizer build also PASS.
- Existing targeted ctest: `test_clip`, `test_gfx`, `test_hd_surfaces`, `test_font_coverage`,
  `test_hd_font` — 5/5 passed.

## 4. QNX target-architecture offline benchmark

Method (offline, target compiler/ISA, not Host GCC):
- Compiled the exact frozen-A-1 and experiment fast functions with the same QNX GCC 4.6.3
  `qcc -Vgcc_ntoarmv7le -O3 ... -fPIC` flags/defines as the QNX core. The exp benchmark function
  object size `0x3fc` matches the QNX core function size exactly; original benchmark object is
  `0x404` (static call to memcpy; slightly smaller than shared core's `0x408`, conservative for orig).
- Original benchmark links QNX target libc.a `memcpy.o` (the actual QNX memcpy implementation, not a Host
  implementation). Experiment links no memcpy for the fast path.
- Minimal freestanding ARMv7 Thumb-2 executable (`_start` + Linux syscall exit/write only) executes under
  `qemu-arm-static -cpu cortex-a9` (and consistency checked on `-cpu cortex-a15`), pinned to host CPU 2.
- Workload: 480×640 ARGB8888 surface, 16×16 coverage glyphs at 600 grid positions/frame (153,600 bbox
  pixels/frame), 4 patterns: mixed glyph, all-partial, all-opaque, sparse; plus semi-transparent color
  mode. Each run prints a FNV checksum of the full surface; orig/exp checksums are identical in every mode.
- QEMU is not a Q10 hardware/cycle-accurate model; absolute seconds are not Q10 timings. The relative
  QNX-generated-code comparison is the measurement.

Cortex-A9, 5 alternating runs, median wall seconds:

| Mode | Frames / calls / bbox pixels | orig A-1 (QNX memcpy) | exp explicit 32-bit | exp/orig | Speedup |
|---|---:|---:|---:|---:|---:|
| mixed, sa=255 | 100 / 60k / 15.36M | 1.2428 s | 0.3349 s | 0.269 | **3.71×** |
| all partial, sa=255 | 40 / 24k / 6.14M | 1.1872 s | 0.3272 s | 0.276 | **3.63×** |
| opaque, sa=255 | 100 / 60k / 15.36M | 1.4425 s | 0.2833 s | 0.196 | **5.09×** |
| sparse, sa=255 | 100 / 60k / 15.36M | 0.5151 s | 0.2245 s | 0.436 | **2.29×** |
| mixed, sa=128 | 100 / 60k / 15.36M | 1.7958 s | 0.5951 s | 0.331 | **3.02×** |

Cortex-A15 consistency run (3 alternating runs): 3.68×, 3.64×, 5.16×, 2.29×, 3.03× — same ranking.
Raw data: `evidence/qnx-qemu-bench.json`, `evidence/qnx-qemu-bench-a15.json`.

Interpretation:
- Removing per-pixel `memcpy@plt` calls yields a large relative improvement in QNX-generated glyph
  code on target ARMv7 ISA across all tested coverage mixes; opaque path benefits most, sparse least
  (fewer nonzero pixels), and semi-transparent path is still ~3× faster because blend math remains.
- Output checksums are identical, consistent with the 69/69 Host byte-identity matrix and alignment test.

## 5. Boundary / remaining unknowns

- No Q10 device access was performed; Q10 performance impact remains **not quantified**.
- QEMU emulates instructions/ABI, not Q10 Krait cache/memory bandwidth or the RetroArch GLES/EGL
  frontend; relative ranking is evidence for target codegen, not a Q10 FPS/CPU prediction.
- Host ASan/UBSan targeted test does not replace full sanitizer/regression campaign if this change
  later enters formal review; no formal source merge is proposed yet.
- This experiment did not modify `lr_display_hd`, `retro_run` copy, TTF cache, or frontend paths.

## 6. Next step recommendation

The offline gate for considering a Q10 profiling run is met:
1. `memcpy@plt` calls inside A-1 fast path are eliminated in QNX disassembly for both opaque and
   blended paths.
2. Target-architecture offline benchmark shows consistent improvement with identical output checksums.
3. Host 69/69 pixel identity and targeted alignment/sanitizer tests pass.

Recommended next action (requires separate explicit authorization; not done):
- Prepare/authorize **one** QNX profiling run on Q10, ideally one fresh baseline and one fresh
  experiment/A-1 candidate run (not the full Stage B matrix), using `NJ_LIBRETRO_PROFILE_TIMING=ON`
  in an independent build to capture core-side `vm`/`present`/`video`/`audio` stage times and compare
  against process total CPU. This would separate core glyph/HD cost from frontend GLES/EGL/audio/log cost.
- Do not merge to formal source or build BAR until device profiling is reviewed and separately approved.

## 7. Evidence index (`/tmp/opencode/a1-qnx-codegen/`)

- `evidence/exp-mayalias.patch`, `evidence/artifacts.sha256`
- `evidence/exp-qnx-fast.asm`, `evidence/qnx-a1-fast.asm` (from hotspot evidence), `evidence/bench-*-fast.asm`
- `evidence/byte_identity_exp_vs_orig.json`, `logs/compare-exp-vs-orig.log`
- `evidence/qnx-qemu-bench.json`, `evidence/qnx-qemu-bench-a15.json`
- `orig/build-qnx/libretro/nano_j2me_libretro.so` (orig A-1 rebuild), `exp/build-qnx/libretro/nano_j2me_libretro.so` (experiment)
- `bench/{_start.s,bench_main.c,func_orig.c,func_exp.c,build_bench.sh,run_bench.py}`
- `tools_test_align.c`, `tools_test_align_san`
- Frozen inputs unchanged: `/tmp/opencode/a1-validation/dist/nano_j2me_libretro_a1_qnx.so`
  SHA256 `a38223ff...`; fixed-2x baseline core SHA256 `3446b6b0...`.
