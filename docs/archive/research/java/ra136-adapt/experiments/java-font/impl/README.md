# Java font plan A — formal implementation evidence kit

This directory holds the offline implementation evidence for
`../../JAVA-FONT-HD-IMPLEMENTATION-REPORT.md`. It does not connect to the Q10,
does not build/install a BAR, does not replace RC artifacts, and does not
commit or push git.

## Working copy

The implementation was developed in an independent copy of the formal source
tree:

```
$PROJECT_ROOT/ra136-adapt/work/src/nano-j2me-src
  -> /tmp/opencode/java-hd-impl/src
```

Only these two files differ:

- `src/port/libretro/nj_port_libretro.c`
- `tests/test_libretro_frontend.c`

The unified diff is `formal-hd.patch` (regenerate against the formal tree if
needed; the final formal-tree application is recorded in the implementation
report).

## Contents

- `formal-hd.patch` — exact patch of the two allowed files.
- `tools/harness_impl.c` — copy of the Java experiment libretro harness with
  `HARNESS_PIXFMT=xrgb8888` support (tests bpp=4 XRGB8888 fallback).
- `evidence/` — generated JSON/CSV/log evidence:
  - `ctest_full.log` — full host CTest run (165 tests; 3 unrelated failures
    documented in the report).
  - `check_libretro_frontend.log` — 20/20 libretro frontend conformance runs.
  - `check_libretro_fonts.log` — external/builtin/missing/invalid font checks.
  - `logical_invariance.json` — 7 fixtures: logical 240x320 frame diff_px=0
    against baseline; formal HD output equals prototype where available.
  - `geometry_matrix.json` — 32/32 screen x rotation x letterbox geometry
    cases (4 screen sizes x 4 rotations x 2 letterbox modes), using LoopDemo
    full-canvas output so the non-black bbox must equal the expected game box
    exactly.
  - `validation_run.log` — output of `tools/run_validation.py` (geometry, xrgb,
    pointer, logical, fallback, output paths).
  - `xrgb_bpp4_matrix.json` — 16/16 XRGB8888 bpp=4 geometry/rotation cases.
  - `pointer_formula_check.json` — 147,968 normalized pointer samples across
    all screen/rotation/letterbox combinations, 0 mismatches vs k=1.
  - `fallback_validation.log`, `fallback_matrix.json` — forced HD allocation
    failure (validation-only source copy with HD_BYTE_LIMIT=1): scale 2→1
    downgrade, output stays 640x640, equals 2x nearest of baseline for RGB565
    and XRGB8888 in rotations 0/90/180/270.
  - `output_paths.json` — selected complete-frame fixtures (video, images,
    game, loop, Canvas, clip, M3G still, transform font).
  - `font_metrics_formal.json` — formal core Q10 720x720 simulation metrics
    (meets plan A thresholds).
  - `perf_bench.json`, `perf_skip_hd_work.json` — 5-scenario host performance
    comparison (baseline/prototype/formal) and conversion-work lower bound.
  - `cycle_state_test.log` — `test_libretro_frontend --cycle` (83 checks PASS,
    includes serialize/restore, refused states, reset-after-restore).
  - `qnx_configure.log`, `qnx_build.log` — QNX ARM cross-compile check
    (not copied to `cores/` or deployed).

## Reproduction notes

Host build used the independent copy:

```sh
cmake -S /tmp/opencode/java-hd-impl/src -B /tmp/opencode/java-hd-impl/build-host -G Ninja \
  -DCMAKE_BUILD_TYPE=Release -DNJ_BUILD_TESTS=ON -DNJ_BUILD_SDL2=OFF \
  -DNJ_BUILD_CLI=ON -DNJ_BUILD_LIBRETRO=ON -DNJ_LIBRETRO_LETTERBOX=enabled \
  -DNJ_LIBRETRO_NO_SHUTDOWN=OFF -DNJ_BUILD_POSIX_NETWORK=OFF -DNJ_BUILD_WEB=OFF \
  -DNJ_BUILD_EMBEDDED_PORTS=OFF
cmake --build /tmp/opencode/java-hd-impl/build-host --parallel 8
cmake --build /tmp/opencode/java-hd-impl/build-host --target nj_fixtures
ctest --test-dir /tmp/opencode/java-hd-impl/build-host --output-on-failure -j 4
```

QNX cross-compile check (isolated build dir; no deploy):

```sh
. $PROJECT_ROOT/bb10-nanocoat/toolchain/bb10-env.sh
cmake -S /tmp/opencode/java-hd-impl/src -B /tmp/opencode/java-hd-impl/build-qnx -G Ninja \
  -DCMAKE_TOOLCHAIN_FILE=$PROJECT_ROOT/bb10-nanocoat/toolchain/bb10-qnx.cmake \
  -DCMAKE_BUILD_TYPE=Release -DNJ_BUILD_TESTS=OFF -DNJ_BUILD_SDL2=OFF \
  -DNJ_BUILD_CLI=OFF -DNJ_BUILD_LIBRETRO=ON -DNJ_LIBRETRO_LETTERBOX=enabled \
  -DNJ_BUILD_POSIX_NETWORK=OFF -DNJ_BUILD_WEB=OFF -DNJ_BUILD_EMBEDDED_PORTS=OFF
cmake --build /tmp/opencode/java-hd-impl/build-qnx --target nano_j2me_libretro --parallel 8
```

Validation-only builds (`validate-logical`, `validate-fallback`,
`validate-skip`) were isolated copies used only to collect the logical dump,
forced-downgrade and conversion lower-bound evidence. Their instrumentation is
**not** included in `formal-hd.patch` or the formal source.
