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

### Java compilation compatibility target (evidence-based)

`projects/java` is a C99 runtime/libretro core with no Gradle/Maven/Ant build files; Java
compilation is limited to host test fixtures/JARs and compile-only MIDP stub generation.

| Item | Result | Evidence |
|---|---|---|
| Host JDK / compiler | Arch Linux OpenJDK `17.0.21.1+2` (x86_64), `javac 17.0.21.1` | `tools/build/env/java-toolchain.json`, `check-java-env.sh` |
| Source language level | Java 8 for fixture sources (`-source 8` or `--release 8`); compile-only stubs default to 17 | `tools/make_*_jar.sh`, `tools/check_*`, `tools/midp_stubs.py:2096` |
| Target bytecode level | 8 (major 52) for fixture JARs; 17 (major 61) for local `build/midp-stubs/classes` | generated fixture JARs parsed by class header; local stubs 160 classes major 61 |
| Release level / API lock | `--release 8` profile: release 8, Java SE 8 API restricted + MIDP/CLDC stubs. Legacy `-source 8 -target 8` scripts: release unset, JAVA APIS resolved from host JDK 17 (not Java 8 API-locked). `midp_stubs.py`: no release, compile-only, never packaged. | `tests/ioapi/README.md`, `tools/midp_stubs.py:2096`, `tools/check_cldc_api.py`, `tools/build_j2me_source.sh` |
| Class major verification | `--release 8` probe -> 52; `-source 8 -target 8` probe -> 52; default probe -> 61; existing `tests/fixtures/*.jar` -> 52 (malformed fixture intentionally 45) | temporary JDK 17 probe under ignored `out/tmp`, `javap`/class-header reads |
| Minimum runtime | nano_j2me is an embedded C99 VM and needs no host JDK; major-52 fixtures correspond to Java SE 8 bytecode on a standard JVM. `nj_class.c` skips minor+major bytes rather than enforcing a version; API target is CLDC 1.1 / MIDP 2.0 (+ optional JSRs) | `projects/java/src/core/nj_class.c:671`, `docs/COMPATIBILITY.md` |
| API compatibility target | CLDC 1.0/1.1 + MIDP 2.0 + optional JSR extensions via `tools/midp_stubs.py` / `tools/m3g_stubs.py`; Java SE APIs restricted to Java 8 only under `--release 8` | `projects/java/tools/midp_stubs.py`, `docs/COMPATIBILITY.md` |
| Packaging JDK | OpenJDK `17.0.21.1+2` host `java` drives BBNDK Jar packaging tools (`blackberry-nativepackager`, `blackberry-barchecker`, `blackberry-deploy`) | `tools/build/env/qnx-toolchain.json`, `check-bar-toolchain.sh` |
| Deploy/SafeDeploy JDK | OpenJDK `8` `1.8.0_514-b01` only for `tools/deploy/install-bar-136.sh` legacy TLSv1 BarDeploy; not used for compiling or packaging | `tools/deploy/install-bar-136.sh`, `tools/build/env/java-toolchain.json` |
| Historical fixture compiler | exact historical javac version for pre-existing fixture JARs: **unknown / not recorded** (class major 52 verified) | class headers of `tests/fixtures/*.jar`; no build log records compiler version |

No source or build script was changed for this compatibility target. `-source 8 -target 8`
is explicitly not equivalent to `--release 8`; legacy scripts that use it are documented
as not API-locked to Java 8.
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
