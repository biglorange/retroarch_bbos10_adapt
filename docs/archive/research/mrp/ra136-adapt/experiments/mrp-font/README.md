# MRP/VMRP font pipeline — offline evidence kit

This directory contains the repeatable offline evidence for
`../../JAVA-VS-MRP-FONT-PIPELINE.md`. Nothing here connects to the Q10,
modifies formal sources/configs, rebuilds a BAR, or touches frozen artifacts.

## Contents

- `outputs/asm_320.ppm` — host Linux VMRP libretro capture of
  `bb10-mrp/vmrp/mrc/asm/asm.mrp` (240x320 RGB565 converted to PPM, frame 60).
- `outputs/gs2_title_320.ppm` — `神兽传说2.mrp` title frame 180 (ASCII copy).
- `outputs/gs2_prompt_320.ppm` — `神兽传说2.mrp` prompt frame 360
  (`是否开启声音?` / `开启` / `关闭`), after pointer taps at the title screen.
- `outputs/run_asm.log`, `outputs/run_gs2_prompt.log` — harness stderr
  (`av: 240x320`).
- `mrp_font_sim.py` — verifies captured pixels against `gb16.uc2` bitmaps,
  builds a controlled MRP fixture with the same MEDIUM strings as the Java
  `FontMatrix` fixture, simulates the Q10 path
  (`240x320 -> 320x320 letterbox -> 720x720 2.25x GL_NEAREST`), and compares
  with the existing Java metrics.
- `outputs/mrp_runtime_verification.json`, `outputs/mrp_metrics.json`,
  `outputs/mrp_metrics.csv` — generated results.
- `outputs/*.png` — simulated MRP Q10 frames and
  `java_vs_mrp_med_dark_720.png` (top: Java TTF default; middle: Java scheme A
  host prototype; bottom: MRP gb16 hard 1bpp).

## How the captures were made (offline host)

```sh
cd <repo root>
mkdir -p /tmp/opencode/mrp-exp/save /tmp/opencode/mrp-exp/save2

# built-in test MRP
ra136-adapt/experiments/java-font/tools/libretro_harness \
  bb10-mrp/build/libretro-linux/vmrp_libretro.so \
  "$PWD/bb10-mrp/tests/runtime" /tmp/opencode/mrp-exp/save \
  "$PWD/bb10-mrp/vmrp/mrc/asm/asm.mrp" 60 \
  /tmp/opencode/mrp-exp/asm.ppm

# real game: ASCII filename is required because the guest path is generated
# by cfunction.ext itself; non-ASCII UTF-8 names fail start_dsm in this host run.
cp "Games/Java/角色扮演/神兽传说系列/神兽传说2.mrp" /tmp/opencode/mrp-exp/gs2.mrp
VMRP_CLICKS="120,160,190,205;120,160,240,260" \
ra136-adapt/experiments/java-font/tools/libretro_harness \
  bb10-mrp/build/libretro-linux/vmrp_libretro.so \
  "$PWD/bb10-mrp/tests/runtime" /tmp/opencode/mrp-exp/save2 \
  /tmp/opencode/mrp-exp/gs2.mrp 360 \
  /tmp/opencode/mrp-exp/gs2-360.ppm
```

The host Linux core is built from `bb10-mrp/vmrp-miyooflip` and outputs the
native 240x320 guest frame (see `av: 240x320` in logs). The Q10 QNX core
(`ra136-adapt/cores/vmrp_libretro_qnx.so`, same hash as
`ra136-adapt/work/build/vmrp-release2/vmrp_libretro_qnx.so`) outputs the same
240x320 guest frame letterboxed into 320x320 at `x=40`; `mrp_font_sim.py`
applies that exact letterbox before the 720x720 nearest simulation.

The guest runtime (`bb10-mrp/tests/runtime/cfunction.ext` and
`mythroad/system/gb16.uc2`) is byte-identical to the deployed
`ra136-adapt/runtime/` copies (SHA256 `8f85e3cf…cad5` and `6a6d8190…2dd5`).

## Reproduce the verification / metrics

```sh
python3 ra136-adapt/experiments/mrp-font/mrp_font_sim.py
```

Result summary (all text checks `mismatched_bits=0`, i.e. pixel-exact to
`gb16.uc2`):

- `asm.mrp`: 4 lines, 3 unique screen colors (black/white/red; no AA shades).
- `gs2` prompt: 3 strings, 2 unique colors (black/white; no AA shades).
- At Q10 720x720 simulation, MRP 1bpp has `core_frac_ink=1.0`,
  `mid_frac_ink=0.0`, `edge_ramp_px_mean=1.0`, whereas Java TTF MEDIUM default
  has `0.0422/0.8183/8.63` and Java scheme A host prototype has
  `0.3187/0.5798/3.11` (see `mrp_metrics.json`).

## Evidence limits

- This is an offline host capture + simulation, not a Q10 screenshot.
- The host Linux core and QNX core share the guest `cfunction.ext`/font path;
  the QNX output envelope was verified from QNX source/disassembly.
- Games may draw custom bitmap fonts; the tests cover the system
  `_DrawText`/`_DrawTextEx`/`mr_platDrawChar` path.
