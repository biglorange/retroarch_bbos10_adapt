# Q10 Minimal Profiling Report — A-1 Original vs may_alias

Date: 2026-12-21
Status:

```text
Q10 PROFILING: COMPLETE
BASELINE RUN: PASS
CANDIDATE RUN: PASS
PROFILE DATA: VALID
GLYPH PATH IMPACT: INDIRECT
CORE VIDEO IMPACT: INCONCLUSIVE
PROCESS CPU IMPACT: INCONCLUSIVE
DEVICE RESTORE: PASS
FORMAL SOURCE MERGE: NOT AUTHORIZED
BAR BUILD / RELEASE: NOT AUTHORIZED
```

## 1. Scope and authorization boundary

This round was a minimal performance-attribution profiling experiment on Q10:

- Baseline: frozen original A-1 implementation (original `memcpy`-based pixel access).
- Candidate: same original A-1 source with only the frozen `exp-mayalias.patch` applied.
- Both compiled in independent temporary directories with the same QNX toolchain and
  `NJ_LIBRETRO_PROFILE_TIMING=ON`; only `PerfStaticText` was run, one fresh run per version
  (5 s warmup, 30 s steady sample).
- No formal source tree changes, no frozen baseline/A-1 candidate overwrite, no BAR build/install,
  no git commit/push/tag, no extra games/rounds, no release approval.

## 2. Versions, hashes, and build evidence

### Frozen inputs verified read-only

- Frozen fixed-2x baseline core SHA256 `3446b6b0aa97b62a2736b6272935e423acaa45297349f249997630d6092170f0`
- Frozen A-1 candidate core SHA256 `a38223ff09f9597a527fdc9c80930d8768ea5645f41ce32fdb1371b4e4183ac7`
- Frozen `exp-mayalias.patch` SHA256 `d65ff11aba2a3078a2f1153b4325c6ea3bf5cd56833774004c7148ec673c16ef`
- Source tree diff baseline vs candidate: only `src/gfx/nj_gfx.c` (see `q10-evidence/src-diff-files.txt`).
  - Baseline `nj_gfx.c` SHA256 `b2c72d8194d12d2a058ee75d5e69f5d3b6cbabec47c9506f20dfe4b43ee21e79`
  - Candidate `nj_gfx.c` SHA256 `a3974b565ca06633e3a4a7411401930465fa42f1a7c84c7b0df780b1797133fe`
  - Candidate source file is byte-identical to the frozen offline experiment exp source.
- A-1 call path verified: `nj_gfx_blit_coverage_glyph_fast()` is defined in `src/gfx/nj_gfx.c`
  and called from `src/gfx/nj_text.c::blit_glyph()`.

### Diagnostic QNX cores (independent build directories)

Toolchain/options common to both: QNX BBNDK `qcc -Vgcc_ntoarmv7le`, GCC 4.6.3, ARMv7 little-endian
Thumb-2, `-O3 -DNDEBUG -std=c99 -fPIC -Wall -Wextra -Werror=format`, Release CMake, libretro ON,
`NJ_BUILD_LIBRETRO_HW=OFF`, `NJ_LIBRETRO_LETTERBOX=enabled`, `NJ_BUILD_TESTS/SDL2/CLI/POSIX_NETWORK/WEB/EMBEDDED_PORTS=OFF`,
and `NJ_LIBRETRO_PROFILE_TIMING=ON` (adds `-DNJ_LR_PROFILE_TIMING=1`) for both.
Normalized CMake cache diff between baseline/candidate: empty (`cmake-cache-diff.txt`).
Full compile commands saved in `baseline-compile-command-*.txt`, `candidate-compile-command-*.txt`.

| Artifact | Size | SHA256 | Device cksum |
|---|---:|---|---:|
| Baseline diagnostic core | 2,913,047 B | `1957ce4bb8bac932730301fdfcdb13edb11ac8620afdda9ea6ab0f5183426008` | `2060030441 2913047` |
| Candidate diagnostic core | 2,913,063 B | `fe9e336239b650b3062a302f65a23062f5dbd997e27875690c4c7eda299579de` | `3999708772 2913063` |

Dynamic symbol names identical; both contain the same profiling log strings/implementation
(`prof t=...` and `nano_j2me_profile.log`).

QNX fast-function disassembly (`q10-evidence/{baseline,candidate}-fast.asm`, `fast-disasm-summary.txt`):
- Baseline: function size `0x408`; two `blx memcpy@plt` in the pixel/hot paths plus the stack-check
  failure call outside the loop.
- Candidate: function size `0x3fc`; **zero `bl`/`blx` calls**; opaque store and blended load/store
  use direct 32-bit instructions.

### Profiling implementation

- `NJ_LIBRETRO_PROFILE_TIMING=ON` enables `NJ_LR_PROFILE_TIMING=1`;
  `lr_prof_report()` emits every 2 s to the frontend log and `<save_dir>/nano_j2me_profile.log`
  (on Q10: `/accounts/1000/shared/misc/retroarch/saves/nano_j2me_profile.log`).
- Fields include `run ms/call`, `vm ms/frame fps busy/idle`, `blit/present`, `video ms/s`, `audio ms/s`,
  frame/paint/native/gfx counts, heap; plus `prof clock` and `prof cpu`.
- `present`/`blit` remained `0.00ms x0` in both runs because the fixed-2x HD path does not increment
  `pf_blits`; **present was not directly measured**.
- There is no coverage-glyph-specific timer in the existing profiling build. Per instructions, no new
  timing logic was added. The glyph path is therefore **INDIRECT**, not directly measured; `video`
  is the libretro video-callback wall time and is not equated to glyph function time.

## 3. Device precheck and protection

- Device: BlackBerry Q10, model `SQN100-2`, OS `10.3.3.3216` (matches baseline).
- RetroArch application package manifest version `1.3.6.3`; app binary size 1,841,654 B,
  cksum `3321294276 1841654`.
- Pre-test device core: cksum `2370928065 2895899`, owner `89:10192`, mode 755;
  host backup SHA256 `98872a93e1ec13924e9d5b90bdba690f2a0c770a66b6a47b8628fc30930fe7dd`.
- Pre-test config checksums recorded: `retroarch.cfg 1799757427/51508`,
  `retroarch-core-options.cfg 2923845768/2959`, `nano_j2me_libretro_qnx.so.cfg 1346761646/506`,
  `core.dat 2234283670/1609`, `content_history.lpl 360420767/5988`.
- Actual device core/config/history backed up locally to `/tmp/opencode/a1-q10-profiling/q10-backup/`
  and hash-verified (`q10-evidence/device-backup-sha256.txt`).
- Free space: `/dev/emmc/user0` 7.5 GB available; no process running; screen locked/idleCharging.
- `PerfStaticTextpaced.jar` (SHA256 `041e2cf8c6c8c1fc39b40c8182e05e6045ccb51fe0fecb25aa184510f2a7b9e3`)
  was temporarily staged to `content/QA/` (device cksum `1406148572 2544`) and removed after test.

## 4. Actual test conditions and runs

Both runs used the same navigator launch path, same content, same config, screen/orientation
(`top_up`, 720x720), audio state, and fresh RetroArch process; profile log was cleared before each
run; core cksum and `/proc/PID/pmap` mapped path were checked at both sample boundaries.

| Item | Baseline | Candidate |
|---|---|---|
| Fresh RA PID | `18301169` | `19255534` |
| Core cksum at T0/T1 | `2060030441 2913047` | `3999708772 2913063` |
| pmap path | `.../data/cores/nano_j2me_libretro_qnx.so` | same |
| Sample T0 -> T1 (device) | `09:29:52` -> `09:30:22` (30 s) | `09:33:47` -> `09:34:18` (31 s) |
| Steady profile reports | 15 reports, t=41.242–69.272 s from load | 15 reports, t=28.437–56.449 s from load |
| Process CPU utime/stime | 44.154/2.834 -> 74.504/3.686 | 39.308/3.065 -> 69.579/3.932 |
| ΔCPU / wall | 31.202 s / 30 s = **104.0%** of one core | 31.138 s / 31 s = **100.4%** of one core |
| map_size / map_private | 136.671 MB / 117.878 MB | 136.703 MB / 117.910 MB |
| map_phys / map_shared | 18.757 / 18.792 MB | 18.757 / 18.792 MB |
| flt_exec | 627 | 623 |

Note: baseline steady sample occurred later after content load (~41–69 s) than candidate (~28–56 s),
because of manual content-open timing; both satisfied >=5 s warmup + 30 s steady sampling. Both
logs show gradual drift over elapsed time (VM frame time rises and heap grows over the run).
A time-aligned overlap subset is therefore also reported below as a sensitivity check.

## 5. Raw profiling summary and stage comparison

Medians per 2 s report. `vm_ms/s` = median(`vm ms/frame * vm fps`); `video ms/call` = `video / 60`;
`video/frame` = `video / frames fps`. `blit/present` were not populated (0x0).

### 5.1 Actual prescribed sample windows (15 reports = ~30 s each)

| Metric | Baseline | Candidate | Change |
|---|---:|---:|---:|
| vm ms/frame | 40.200 | 37.400 | -7.0% |
| vm ms/s (VM-thread wall rate) | 1007.5 | 1003.6 | -0.4% |
| vm fps / frames/s | 25.0 / 25.3 | 27.0 / 26.5 | +8.0% / +4.7% |
| run ms/call @ calls/s | 15.9 @ 60 | 16.0 @ 60 | +0.6% |
| video ms/s (wall) | 884.2 | 887.2 | +0.3% |
| video ms/call | 14.737 | 14.787 | +0.3% |
| video ms/game frame | 35.57 | 32.62 | -8.3% |
| audio ms/s | 15.1 | 14.1 | -6.6% (noisy) |
| busy / idle | 95% / 5% | 95% / 5% | 0 |
| paints/s | 25 | 27 | +8.0% |
| heap median | 6968 K | 5676 K | elapsed-time difference |
| present / blit | 0.00 ms x0 | 0.00 ms x0 | not measured |

### 5.2 Time-aligned overlap subset (both 14 reports, ~26–55 s after load)

Baseline t=29.237–55.265 s; Candidate t=28.437–54.447 s:

| Metric | Baseline | Candidate | Change |
|---|---:|---:|---:|
| vm ms/frame | 38.150 | 37.400 | -2.0% |
| vm ms/s | 1008.825 | 1003.0 | -0.6% |
| vm fps / frames/s | 26.5 / 26.5 | 27.0 / 26.75 | +1.9% / +0.9% |
| run ms/call | 16.0 | 16.0 | 0.0% |
| video ms/s | 884.45 | 887.5 | +0.3% |
| video ms/call | 14.741 | 14.792 | +0.3% |
| audio ms/s | 15.3 | 14.1 | -7.8% (noisy) |
| heap median | 5465 K | 5557 K | +1.7% |
| busy / idle | 95% / 5% | 95% / 5% | 0 |

Raw files: `q10-evidence/04-baseline-profile.log`, `07-candidate-profile.log`,
`profile-analysis.json`. Outlier reports with large audio/video spikes (e.g. audio 108/95 ms/s)
were retained in raw logs but do not materially change medians.

## 6. Interpretation and evidence limitations

- Both runs show the core VM thread continuously busy (~95%, ~1.0 s/s) and total process CPU near
  one full core. In both versions, `video` callback wall time is ~884–888 ms/s (~14.74–14.79 ms per
  60 Hz frontend call), `run` ~16 ms/call, and `audio` small (~14–15 ms/s). `video` is wall time
  around the libretro callback (including frontend blocking/display behavior), not a CPU counter and
  not glyph time.
- The visible `vm ms/frame` decrease in actual windows (-7.0%) sits alongside an elapsed-runtime
  mismatch: the aligned overlap reduces it to -2.0%, while `vm ms/s` changes only -0.4% to -0.6%.
  Baseline/candidate differences are therefore within single-run noise and elapsed-time drift and do
  not establish a reliable core-stage improvement.
- Process CPU is ~1 core saturated in both (`104.0%` vs `100.4%` with 30 s vs 31 s wall and 1 s
  timestamp resolution); this is not a credible demonstration of process CPU reduction. No clear
  regression is established either.
- Glyph-path timing cannot be isolated from the existing profiling output (`GLYPH PATH IMPACT:
  INDIRECT`). `present`/`blit` were not directly measured. QEMU 2.29x–5.09x speedups are not
  converted to Q10 expectations.
- No memory anomaly attributable to the patch: map_size/private differed by +0.032 MB between
  fresh processes (noise); no crash, black screen, EGL failure, or storage issue was observed;
  profile logs were continuous and valid throughout both sample windows.
- Single fresh run per version, manual navigation timing, shared thermal/background state, and no
  repeated pairs mean a small effect cannot be separated from noise. This is performance
  attribution data, not release acceptance.

## 7. Device restore and cleanup

- RetroArch stopped; no RetroArch process remains (candidate PID `19255534` killed at 09:35).
- Original core restored from actual pre-test backup: device cksum `2370928065 2895899`,
  size 2,895,899 B, owner `89:10192`, mode 755 (`q10-evidence/09-restore-cleanup.log`).
- Config checksums after restore match pre-test exactly:
  `retroarch.cfg 1799757427/51508`, `retroarch-core-options.cfg 2923845768/2959`,
  `nano_j2me_libretro_qnx.so.cfg 1346761646/506`, `core.dat 2234283670/1609`,
  `content_history.lpl 360420767/5988`.
- Removed `content/QA` staged fixture, `saves/nano_j2me_profile.log`, temporary restore/core files;
  `/var/tmp` has no test files; pre-existing user saves/history/backup directories were not deleted.
- Device finally has no diagnostic process and no leftover QA/profile-log file. **Note:** navigator
  state still showed the stale last-window entry (`curr_window::com.RetroArch...`,
  `fullscreen::19255534`, `idleMode::not idle`, unlocked) after `kill -9`; `requestDeviceLock` had no
  effect, same behavior as prior Stage B cleanup; user should press Home/lock if needed.
- Host RPC/SSH connection disconnected (`rpc.sock`/daemon stopped).

## 8. Final status and conclusion

```text
Q10 PROFILING: COMPLETE
BASELINE RUN: PASS
CANDIDATE RUN: PASS
PROFILE DATA: VALID
GLYPH PATH IMPACT: INDIRECT
CORE VIDEO IMPACT: INCONCLUSIVE
PROCESS CPU IMPACT: INCONCLUSIVE
DEVICE RESTORE: PASS
FORMAL SOURCE MERGE: NOT AUTHORIZED
BAR BUILD / RELEASE: NOT AUTHORIZED
```

Conclusion: this single-run minimal profiling provides valid Q10 stage data but **no reliable
evidence that eliminating `memcpy@plt` improves observable Q10 core/process performance**. Stage
times and process CPU are effectively saturated/unchanged within the noise and elapsed-time drift
of one run; glyph-path timing is not directly instrumented in the existing profiler. No regression
was observed either. Do not merge to formal source, build BAR, or release based on this result.

## 9. Evidence index (`/tmp/opencode/a1-qnx-codegen/q10-evidence/`)

- `00-precheck.log`, `01-stage-fixture.log`, `02-install-baseline.log`, `03-baseline-launch.log`,
  `04-baseline-sample.log`, `04-baseline-profile.log`, `05-stop-baseline.log`, `06-candidate-launch.log`,
  `07-candidate-sample.log`, `07-candidate-profile.log`, `08-pre-restore-state.log`,
  `09-restore-cleanup.log`, `10-final-state.log`
- `diag-core-hashes.txt`, `cmake-cache-diff.txt`, `cmake-options-*.txt`,
  `baseline-compile-command-*.txt`, `candidate-compile-command-*.txt`,
  `baseline-fast.asm`, `candidate-fast.asm`, `fast-disasm-summary.txt`, `dyn-names-diff.txt`,
  `device-backup-sha256.txt`, `perfstatic-fixture-sha256.txt`, `profile-analysis.json`,
  `src-diff-files.txt`, `exp-mayalias-local.patch`
- Host build/backup workspace: `/tmp/opencode/a1-q10-profiling/` (`q10-backup/`, `baseline-build/`,
  `candidate-build/`, `evidence/`)
