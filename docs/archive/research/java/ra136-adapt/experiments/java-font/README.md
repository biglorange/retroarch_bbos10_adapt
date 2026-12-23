# Java font investigation — offline experiment kit

Standalone, repeatable offline experiments for the nano_j2me font clarity investigation. Nothing here connects to the Q10, modifies formal sources, rebuilds the BAR, or touches frozen artifacts.

## Contents

- `fixtures/FontMatrix.java` — controlled MIDlet fixture drawing Chinese/Latin/digits/punctuation at SMALL/MEDIUM/LARGE, dark-on-light and light-on-dark.
- `fixtures/textdemo.jar` — build of the upstream `tests/textdemo/TextDemo.java`.
- `fixtures/system/nano_j2me/font.ttf` — copy of `ra136-adapt/baseline-20261207/MHeiM.ttf` (same bytes as device `font.ttf`).
- `tools/libretro_harness.c` — copy of `bb10-mrp/tests/libretro_harness.c` used to capture the real libretro 320x320 output.
- `tools/font_metrics.c` — dumps builtin/TTF font descriptors, fitted em sizes and glyph boxes using the core's actual font code.
- `tools/simulate.py` — Q10 GL texture sampling simulation (nearest/linear, 2.25x, integer 2x, multi-step, resolution sweep, HD rasterization comparisons, synthetic stem/MTF tests).
- `build/` — isolated host Linux builds (`nano-linux`, `nano-linux-mono`).
- `outputs/base320/` — captured libretro 320x320 frames and logs.
- `outputs/hd/` — CLI `--render-scale 1/2/3` frames used only for the rasterization-resolution experiment.
- `outputs/sim/` — simulated 720x720/Q10 images, `metrics.csv`, `metrics.json`, mapping CSV/PNG.
- `outputs/figures/` — side-by-side comparison sheets.
- `run_captures.sh` — rebuild/run all captures.
- `build_fixtures.sh` — rebuild both fixture JARs.
- `params.json` — all display/font/scaling parameters used by the simulation.
- `proto/` — implementation-before source audit and isolated host HD prototype:
  - `hd-prototype.patch` — prototype patch (only `nj_port_libretro.c`; includes experiment-only logical-frame dump code)
  - `run_prototype.sh` — rebuild prototype from a fresh copy of the core source and rerun key captures
  - `logical_validation.json`, `pointer_map_check.json`, `memory_breakdown.json`,
    `prototype_q10_metrics.json` — validation data
  - `outputs/` — prototype 640x640 captures, rotation/state/perf logs
  See `../JAVA-FONT-HD-PREIMPLEMENTATION-AUDIT.md` for the audit and results.

## Reproduce

```sh
cd <repo root>
ra136-adapt/experiments/java-font/build_fixtures.sh
ra136-adapt/experiments/java-font/run_captures.sh
python3 ra136-adapt/experiments/java-font/tools/simulate.py
# rebuild the metrics dumper (host C tool compiled against core font sources)
gcc -O2 -DNJ_USE_LIBC=1 -DNJ_ENABLE_TTF=1 -DNJ_ENABLE_FONT_CJK=1 \
  -DNJ_ENABLE_FONT_CJK_AA=1 \
  -Ira136-adapt/work/src/nano-j2me-src/include \
  -Ira136-adapt/work/src/nano-j2me-src/src/gfx \
  -Ira136-adapt/work/src/nano-j2me-src/src/core \
  ra136-adapt/experiments/java-font/tools/font_metrics.c \
  ra136-adapt/work/src/nano-j2me-src/src/gfx/nj_font.c \
  ra136-adapt/work/src/nano-j2me-src/src/gfx/nj_font_ttf.c \
  ra136-adapt/work/src/nano-j2me-src/src/gfx/nj_ttf.c -lm \
  -o ra136-adapt/experiments/java-font/tools/font_metrics

ra136-adapt/experiments/java-font/tools/font_metrics \
  ra136-adapt/baseline-20261207/MHeiM.ttf \
  > ra136-adapt/experiments/java-font/outputs/font_metrics_MHeiM.txt
```

Inputs are the same source tree used for the Q10 core (`ra136-adapt/work/src/nano-j2me-src`). The host core is built with the same `NJ_ENABLE_TTF=1`, `NJ_ENABLE_FONT_CJK=1`, `NJ_ENABLE_FONT_CJK_AA=1` and `NJ_LIBRETRO_LETTERBOX=enabled` macros recorded in `work/build/nano-letterbox/CMakeCache.txt`.

## Evidence limits

The simulation models RetroArch 1.3.6's GLES2 path from source (`video_smooth=false`, 1:1 viewport, single pass, `GL_NEAREST`, 320→720 = 2.25x). It is not a device screenshot. All 720x720 images here are offline simulations of the documented Q10 path, not Q10 runtime captures.
