# Build and validation

## One-command build

```sh
./build.sh check     # tools/build/check-env.sh
./build.sh setup     # tools/build/setup-env.sh
./build.sh build     # tools/build/build-all.sh
./build.sh all       # setup + build
# or: make check-env / make setup / make build / make all
```

Single implementation: `build.sh` dispatches to `tools/build/*.sh`; the Makefile only calls `build.sh`.

## Build order (production)

1. Verify independent project Git repos and root index boundary (`check-env.sh`).
2. Verify host build tools, QNX/BBNDK/QCC, FreeType Python venv, Java JDK profile, BAR tools, deploy tools, native deps.
3. Build RetroArch from `projects/retroarch` (`bb10-adapt`, production tree verified equivalent to M11 commit `244c8a9c…` except `bb10-adapt/`):
   `projects/retroarch/bb10-adapt/scripts/build-retroarch-136.sh release-lfs64` → `out/cores/RetroArch`.
4. Build MRP native ARM core MIDI (`VMRP_ENABLE_MIDI=1`) and no-MIDI (`VMRP_ENABLE_MIDI=0`) from `projects/mrp` (`bb10-adapt`, production verified M11 `72124d92…`):
   `projects/mrp/tools/build_qnx.sh` → `out/cores/vmrp_libretro_qnx.so`, `out/cores/vmrp_libretro_qnx-nomidi.so`.
5. Build Java ME core from `projects/java` (`bb10-adapt`, production verified M11 `308dc496…`):
   `projects/java/bb10-adapt/scripts/build-nano-136.sh` → `out/cores/nano_j2me_libretro_qnx.so`.
6. Package BAR using stock base `out/releases/stock/RetroArch-1_3_6_3-ES2.bar`, `tools/build/repack-bar-frontend.py` and `tools/build/repack-bar-136.py` with `config/info`, `artifacts/cores/*.info` and `artifacts/baselines/baseline-20261207/MHeiM.ttf`:
   output `out/releases/build-<timestamp>/RetroArch-BB10-1.3.6.3-ES2-BUILD-<timestamp>.bar`.
7. Validate BAR metadata/payload hashes and run `blackberry-barchecker`; write `out/manifests/build-<timestamp>.json` and `out/manifests/build-latest.json`.

No device/Q10 operation occurs. No build output or BAR is committed to git.

## Project build details

- **RetroArch**: QCC 4.6.3 `-Vgcc_ntoarmv7le`, single TU `griffin/griffin.c` + 3 NEON asm objects, PIE, flags from historical M11 build script; `-D_FILE_OFFSET_BITS=64`. Patch `0001-P03…` is already committed in the source baseline.
- **MRP / VMRP**: `Makefile.qnx.native`, `CC=qcc`, `VMRP_ENABLE_MIDI=1/0`, `MIDI_DIR=$PROJECT_ROOT/modules/midi-synth`, no TEXTREL; final M11 payload hash recorded in `artifacts/manifests/cores.json`.
- **Java / nano_j2me**: CMake + Ninja with `projects/nanocoat/toolchain/bb10-qnx.cmake`, `NJ_LIBRETRO_LETTERBOX=enabled`, Release, libretro only.
- **BAR**: unsigned release-mode (`Application-Development-Mode: false`), package `com.RetroArch`, version `1.3.6.3`.

## Validation entry points

- Environment: `./build.sh check` / `tools/build/check-env.sh` (includes `check-qnx-env.sh`, `check-freetype-env.sh`, `check-java-env.sh`, `check-bar-toolchain.sh`, `check-deploy-tools.sh`).
- Host regressions (not re-run in consolidation):
  - MRP: `projects/mrp/tests/run_bridge_lifecycle_test.sh`, lowpage test, MIDI module `make -C modules/midi-synth test` / `san`.
  - Java: Host CMake/CTest with `.venv/freetype/bin/python`; fixtures use locked JDK 17.
- BAR check: `blackberry-barchecker <bar>` plus manifest/payload verification in `build-all.sh`.
- Deploy tools selfcheck: `sh tools/deploy/selfcheck.sh` (offline; no device).
- Historical validation evidence: `artifacts/validation/q10/{m8-unified-acceptance,m9-mrp-fix,m10-devmode-bar-mrp-followup,m11-bridge-lifecycle}/`, `artifacts/validation/{java,mrp,retroarch,unified-q10,code-fixes}/`.

## Common environment errors

- QNX missing/wrong: `check-qnx-env.sh` reports expected `4.6.3,gcc_ntoarmv7le` / GNU ld 2.24 / sysroot missing library and stops; no fallback to host libraries or other QNX versions. Set `QNX_SDP_ROOT` or restore `toolchain/bbndk`.
- FreeType venv mismatch: reports expected vs actual Python/Pillow/FreeType; run `./build.sh setup`.
- Java mismatch: reports expected OpenJDK `17.0.21.1+2`; set `JAVA_HOME` to that exact JDK.
- Stock base BAR missing: restore `out/releases/stock/RetroArch-1_3_6_3-ES2.bar` from the external backup; base stock BAR is required for the historical repack flow.
- Q10 operations: not part of build; `deploy-136.sh` defaults to read-only `--check`; `--apply` requires explicit approval.
