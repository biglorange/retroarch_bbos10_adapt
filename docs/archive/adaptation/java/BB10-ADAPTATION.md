# BB10 / Q10 adaptation

`bb10` is the BlackBerry 10 (QNX Neutrino) and Q10 libretro branch of
`nano_j2me`. It is based on upstream `lucinhu/nano_j2me` **0.6.1** (the
original adaptation started from 0.5.65). Upstream history and authorship are
preserved; upstream `main` stays untouched and is merged into `bb10` rather
than rebased.

## Local changes

- **QNX/BB10 libretro port** (`src/port/libretro/nj_port_libretro.c`): Q10
  output path with internal 2× frame expansion and square-screen letterbox, a
  60 fps default cap, real-time handling for sub-frame `Thread.sleep()` with
  fast-load modes, extra L2/R2/L3/R3 key bindings, optional frontend shutdown,
  and opt-in timing/profile diagnostics.
- **Frame scheduling** (`src/midp/nj_lib_midlet.c`): the Java-thread slice per
  frame scales with the configured frame-rate cap instead of staying fixed at
  8 ms.
- **D4 Java font clarity** (`src/gfx/nj_ttf.[ch]`, `src/gfx/nj_font_ttf.c`):
  opt-in 125% linear coverage gain (`nj_ttf_enable_coverage_boost()`), enabled
  only for the MIDP logical TTF face; raw `nj_ttf` and HD physical faces are
  unchanged. D4 is frozen as COMPLETED.
- **Build and diagnostics** (`CMakeLists.txt`, `cmake/NjRunners.cmake`): QNX
  links `libsocket`; local options `NJ_LIBRETRO_LETTERBOX=auto|enabled|disabled`
  (`enabled` by default on QNX), `NJ_LIBRETRO_NO_SHUTDOWN`,
  `NJ_LIBRETRO_PROFILE_TIMING`, `NJ_LIBRETRO_TEST_FPS` and
  `NJ_LIBRETRO_TEST_FASTLOAD`; opt-in RMS diagnostic logging
  (`NJ_RMS_DIAG`, off by default) in `src/midp/nj_lib_rms.c`.
- **QNX C-library compatibility** (`src/port/libretro/nj_port_libretro.c`):
  undefine QNX `math.h` function-like macros for libm names that collide with
  `nj_libc.h` declarations and `nj_port::log()`.

The libretro option table in
[libretro/nano_j2me.md](libretro/nano_j2me.md) lists the full current
set of options and defaults. On QNX, `nano_j2me_letterbox` defaults to enabled;
pass `-DNJ_LIBRETRO_LETTERBOX=disabled` for the upstream full-frame default.

## Build and verification

Host build and test (fixtures need a JDK and Pillow):

```sh
cmake -S . -B build-sync -G Ninja \
  -DCMAKE_BUILD_TYPE=Release \
  -DNJ_BUILD_TESTS=ON -DNJ_BUILD_LIBRETRO=ON -DNJ_BUILD_CLI=ON \
  -DNJ_BUILD_SDL2=OFF -DNJ_BUILD_EMBEDDED_PORTS=OFF -DNJ_BUILD_WEB=OFF \
  -DNJ_LIBRETRO_LETTERBOX=enabled
cmake --build build-sync
cmake --build build-sync --target nj_fixtures
ctest --test-dir build-sync --output-on-failure
```

QNX cross-build uses `bb10-qnx.cmake` from the BB10 toolchain tree:

```sh
cmake -S . -B build-qnx -G Ninja \
  -DCMAKE_TOOLCHAIN_FILE=<workspace>/tools/build/env/bb10-qnx.cmake \
  -DCMAKE_BUILD_TYPE=Release \
  -DNJ_BUILD_TESTS=OFF -DNJ_BUILD_SDL2=OFF -DNJ_BUILD_CLI=OFF \
  -DNJ_BUILD_LIBRETRO=ON -DNJ_LIBRETRO_NO_SHUTDOWN=OFF \
  -DNJ_BUILD_POSIX_NETWORK=OFF -DNJ_BUILD_WEB=OFF \
  -DNJ_BUILD_EMBEDDED_PORTS=OFF -DNJ_LIBRETRO_LETTERBOX=enabled
cmake --build build-qnx --target nano_j2me_libretro
```

Status for the 0.6.1 sync (2026-12-21):

| Check | Result |
| --- | --- |
| Host build (libretro, CLI, tests) | PASS |
| Host `ctest` after `nj_fixtures` | 171/173 PASS; two CLI-harness tests fail because they expect an in-tree `build/nj2me` path |
| QNX cross-build (`nano_j2me_libretro.so`) | PASS |
| Q10 device installation/run | NOT TESTED for this sync; D4 evidence remains frozen from the earlier verified build |
| BAR packaging/installation | NOT PERFORMED |

### Host CTest registration follow-up (2026-12-22)

The original 0.6.1 sync record above remains historical (171/173 passed;
`test_input_effect` and `test_key_codes` failed because their CTest
registrations did not pass `NJ_BIN` and the scripts default to
`<source>/build/nj2me`).

Fix: in `cmake/tests/Midlets.cmake`, both `test_input_effect` and
`test_key_codes` now pass `NJ_BIN=$<TARGET_FILE:nj2me-cli>`. No product source
or test scripts were changed.

Verification (Host build directory `ra136-adapt/work/build/nano-sync-host`,
Release, Ninja, `/usr/bin/cc`, non-cross, `CMAKE_HOME_DIRECTORY` pointing to
this repository):

- Reconfigured the existing Host build directory; built target `nj2me-cli`
  (output `nj2me`, 5,737,312 B).
- Target CTest: `test_input_effect` PASS, `test_key_codes` PASS (2/2).
- Full CTest (run after the CLI-only build): 220 registered; 211 passed, 4
  skipped, 2 failed (`check_corpus_size_retry`, `check_flat_wording`), 3 not
  run (`test_hd_font`, `test_ttf`, `test_vm_font_data`; their test executables
  were not built by the CLI-only build). The two failures are separate
  CLI-path registration issues outside this two-test fix; full suite is not
  claimed PASS.
- No product functionality source changes; QNX cross-build, Q10 and BAR
  remain unchanged.

### Remaining Host CTest registration and full-suite follow-up (2026-12-22)

Follow-up to the two CTest failures above:

- `check_corpus_size_retry` and `check_flat_wording` also failed because their
  `cmake/tests/Integration.cmake` registrations did not pass `NJ_BIN`;
  `tools/run_game_corpus.sh` defaults to `<source>/build/nj2me`.
- Fix: both registrations now pass `NJ_BIN=$<TARGET_FILE:nj2me-cli>`. No
  shell test scripts or product sources were changed.
- Reconfigured the existing Host build directory
  (`ra136-adapt/work/build/nano-sync-host`; Ninja, Release, `/usr/bin/cc`,
  non-cross) and built the default Host targets; all registered CTest
  executables, including `test_hd_font`, `test_ttf`, and
  `test_vm_font_data`, were generated.

Focused CTest (5 tests):

- `check_corpus_size_retry`: PASS
- `check_flat_wording`: PASS
- `test_hd_font`: PASS
- `test_ttf`: FAIL — `tests/test_ttf.c:1423: U+0038 at 16px: ink ratio
  1.1018 is outside 10%` (884 checks, 1 failure, 0 skipped sections)
- `test_vm_font_data`: PASS

Full Host CTest (default serial run):

- 220 registered; 215 passed; 1 failed (`test_ttf`); 4 skipped
  (`check_sf2_loader`, `check_paint_pump`, `test_client_ui`,
  `check_libretro_3d_keys`); 0 not run.
- The full suite is not claimed PASS because `test_ttf` still fails.
- `test_input_effect` and `test_key_codes` remain PASS.
- `test_ttf` failure is recorded separately; no product source or test
  expectation was changed in this task. Host tests do not replace QNX
  cross-build, Q10 device validation, or BAR packaging.

### Dedicated TTF test environment and full Host CTest (2026-12-22)

Root-cause follow-up established that the `test_ttf` failure is caused by the
reference FreeType version, not by `nj_ttf` or D4:

- Same `test_ttf` binary, product source, font, and Pillow 13.0.0:
  - system FreeType 2.15.0: `U+0038`@16px ink ratio 1.1018 -> FAIL;
  - isolated FreeType 2.14.3: ink ratio 1.0825 -> PASS (`884 checks, 0
    failures`).
- System font: `/usr/share/fonts/liberation/LiberationMono-Regular.ttf`
  (SHA256 `47ed5b5fcfe6b3c9228937b05de9c769f5fa55b777d539af0f65172f0a24c90b`).
- Historical project note recorded Pillow 12.2.0 + FreeType 2.14.3; Pillow
  12.2.0 is not installed locally, but FreeType 2.14.3 is sufficient to flip
  the result with Pillow held constant.

Dedicated environment created for this repository (outside the source tree,
not relying on another project's venv):

```text
$PROJECT_ROOT/ra136-adapt/work/venv/nano-ttf-ft2143
Python 3.14.10 / Pillow 13.0.0 / bundled FreeType 2.14.3
```

System FreeType remains 2.15.0 and was not modified. Run the TTF oracle with:

```sh
NJ_PYTHON=$PROJECT_ROOT/ra136-adapt/work/venv/nano-ttf-ft2143/bin/python
```

Verification in that environment:

- `test_ttf` standalone: `884 checks, 0 failures, 0 skipped sections`.
- Full Host CTest (same existing Host build directory, default serial run):
  220 registered; 216 passed; 4 skipped (`check_sf2_loader`,
  `check_paint_pump`, `test_client_ui`, `check_libretro_3d_keys`);
  0 failed; 0 not run.
- No product source, test threshold, or CTest registration was changed for
  this environment fix. QNX cross-build, Q10 validation, and BAR packaging
  remain unchanged.

## Research archive

The Java font clarity research is kept in this repository under the original
`ra136-adapt/` layout so the report links stay usable:

- [Research master report](../ra136-adapt/docs/research/java-font-display/MASTER-REPORT.md)
  and [D4 delivery notes](../ra136-adapt/docs/research/java-font-display/stage-d/d4/README.md)
  (including Q10 evidence and manual authorization record).
- [Offline experiment kit](../ra136-adapt/experiments/java-font/README.md).
- Seven top-level design/root-cause reports: `ra136-adapt/JAVA-*.md`.

Local build artifacts, generated fixtures and large raw captures are
intentionally not committed.

## Syncing upstream

Fetch `lucinhu/nano_j2me`, merge the new upstream release into `bb10` (do not
rebase a published `bb10` branch), and keep the local QNX socket link, option
defaults, D4 font change and QNX `math.h` compatibility shim. When adding or
changing a libretro option, update `docs/libretro/nano_j2me.md` and run
`check_libretro_option_docs`.
