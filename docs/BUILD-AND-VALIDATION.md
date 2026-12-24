# Build and validation

## One-command build / test / release

```sh
./build.sh check                 # toolchain/dependency checks + mandatory LFS64/QNX host gates
./build.sh setup                 # verify/create locked FreeType venv and Java/QNX profiles
./build.sh build                 # build CURRENT checkouts + BAR into out/ (RetroArch default: release + LFS64 ON)
./build.sh test                  # fast basic artifact/BAR/host tests for the latest build
./build.sh all                   # setup + build (normal, not a tag release)
./build.sh release               # tag at current root HEAD required; dirty allowed and marked -dirty
./build.sh release --tag v1.3.6.4
# or: make check-env / setup / build / test / all / release [RELEASE_ARGS="--tag v1.3.6.4"]
```

Single implementation: `build.sh` dispatches to `tools/build/*.sh`; the Makefile only calls `build.sh`.

Mandatory host gates (LFS64 default matrix + explicit source selection + QNX
frontend lifecycle ASan/UBSan regressions) run from `check-env.sh` before every
normal build/release, and from `run-basic-tests.sh` when invoked standalone as
`./build.sh test`.  `BB10_TEST_OUTPUT_DIR` may point `run-basic-tests.sh` at an
isolated custom build output directory; default remains `out/`.

### BB10/QNX LFS64 default and QNX lifecycle policy (2026-12-24)

- **LFS64 is ON by default for all BB10/QNX build types (Release, Debug, Test)**
  via the shared resolver `tools/build/build-config.py`.  Non-BB10 platforms are
  not overridden.
- The canonical RetroArch production variant is `release` (no explicit variant
  argument is also `release`); `release-lfs64` is a compatibility alias with
  identical flags (`-D_FILE_OFFSET_BITS=64`) and output behavior.  `off64` is a
  legacy LFS64-on alias.  `off32` / `--no-lfs64` is diagnostic-only
  (`lfs64_enabled=false`, `diagnostic_no_lfs64=true`, `release_eligible=false`)
  and is rejected by normal build/BAR and release manifest gates.
- The QNX build script compiles an `off_t`/`__OFF_BITS__` ABI probe for every
  LFS64 build; `BUILD-INFO.txt` records `lfs64_default`, `lfs64_enabled`,
  `lfs64_config`, `lfs64_abi_check`, `release_eligible` and `extra_cflags`.
  The root manifest records `build_configuration.lfs64_enabled`,
  `lfs64_config`, `diagnostic_no_lfs64`, `release_eligible` and
  `validation.lfs64_release_gate`.
- **QNX frontend lifecycle**: Screen window/context and Screen/Navigator event
  registrations are application-level and persist across driver
  reinitialization (content load, Java `SET_SYSTEM_AV_INFO`, repeated loads).
  Driver destroy/reinit only releases/recreates EGL state.  Final
  `frontend_qnx_shutdown()` releases Screen resources once after video driver
  teardown, before `bps_shutdown()`; initialization failures clean only
  resources created by that call.  `tests/qnx/run_host_regressions.sh` exercises
  real `qnx_ctx.c`/`qnx_input.c`/`platform_qnx.c` production code with QNX test
  doubles under ASan/UBSan.
- **Status**: `LFS64_STATUS=COMPLETE`, `LFS64_DEFAULT=ON`,
  `LFS64_PLATFORM=BB10_QNX`, `Q10_GT_2GIB_ROM_TEST=LEGACY_DEFERRED_NOT_REQUIRED`
  (no need to seek or test >2 GiB ROMs); existing LFS64 test evidence remains
  valid.  QNX lifecycle host/QNX/device status is tracked in `PROJECT-STATE.md`
  and the maintenance report.

### Source/version policy (tag identity, no fixed-commit gate)

- All builds use the **current actual source checkout**; HEAD commit, branch ancestry,
  historical M11 commits, source diff whitelists and dirty working trees are never build
  or release gates. Git metadata is recorded only for version identification and audit.
- `tools/build/source-state.py` produces one unified state record per repository:
  `branch`, `head`, `tags_at_head`, `dirty`, `tracked_modified`, `staged_changes`,
  `untracked_files`, counts/path summaries, `tree_hash`, `tracked_diff_digest`,
  `untracked_digest`, `source_fingerprint` (audit only), and `version`.
- Composite version = root repository tag/base + aggregate dirty suffix:
  `build_dirty = root_dirty OR any(participating_project_dirty)`. The default build
  participates in the root + `retroarch`, `java`, `mrp`, `nanocoat`; NanoCoat is optional and
  can be excluded via `BB10_PARTICIPATING_PROJECTS=retroarch,java,mrp` (or source-state
  `--participating`). The same list drives both aggregate dirty calculation and the actual
  build steps: an excluded project is not built, its output is omitted from manifest/artifacts,
  and its dirty state does not change the composite version. `retroarch`, `java` and `mrp`
  are required for BAR packaging and cannot be excluded. Root and subprojects each keep their
  own `version` in the manifest/build-info; subproject tags are never required or synchronized.
- Version rules:
  - tag at HEAD + aggregate clean: `v1.3.6.4` (actual tag name, lightweight or annotated)
  - tag at HEAD + aggregate dirty: `v1.3.6.4-dirty` (one suffix; release allowed;
    dirty is explicit and never blocks)
  - no tag, Git available: `dev-g<7-char-short-hash>` / `...-dirty`
  - Git unavailable / not a Git repository: `dev-unknown`; ordinary build continues
  - one tag at HEAD: used automatically; multiple tags at HEAD: `release` **requires**
    explicit `--tag <tag>` (never guesses); ordinary `build/test/all` never resolves ambiguity
    by string sorting — it uses `dev-g<7-char-hash>` (with `-dirty` if needed), records all
    `tags_at_head` in manifest/state and keeps `selected_tag`/`root_tag` null; `--tag` must
    exist and point to current HEAD
  - `release` without a valid HEAD tag stops with a clear message; tags are never
    auto-created/moved/deleted/fetched/pushed
- BAR numeric version:
  - release tag must be four-component numeric `vX.Y.Z.W`: `X`, `Y`, `Z` each `0..999`
    and `W` (buildId) `0..65535`, canonical decimal without leading zeros (e.g. `01` is
    rejected). Mapping: `Package-Version` / `Application-Version` = `X.Y.Z.W`, and
    `bar-descriptor.xml` `<versionNumber>X.Y.Z</versionNumber>` / `<buildId>W</buildId>`.
    Dirty does not alter numeric fields; `-dirty` appears only in filename/manifest/build-info.
    `Package-Id` (`com.RetroArch` / app package id) is unchanged.
  - dev builds (no tag or multiple ambiguous HEAD tags) keep stable base `1.3.6.3`; the Git
    hash is never put into numeric BAR fields.
  - non-numeric, missing-`v`-prefix (e.g. `1.3.6.4`), truncated, out-of-range or
    leading-zero tag formats stop `release` with an explicit unsupported-version error;
    ordinary build continues with base `1.3.6.3` and a warning.
  - `validate-bar.py` requires `native/bar-descriptor.xml` and verifies manifest
    `Package-Version`/`Application-Version` and descriptor `versionNumber`/`buildId` all match
    the expected numeric version exactly.
- Manifest `out/manifests/build-<timestamp>.json` + `build-latest.json` (schema 2) records
  top-level aggregate `version`/`dirty`/`bar_application_version`, `aggregate_source_state`
  (`dirty_by_repository`, `participating_projects`, aggregate fingerprint), root's own
  `root.version`, all four project states with individual versions, toolchain/build
  configuration, per-artifact path/size/SHA256/composite version/tests result/profile/source
  metadata. Per-artifact `*.build-info.json` files use the composite version and include the
  aggregate source state.
- BAR internal `Application-Development-Mode: false`; version/dirty identity is carried in
  the artifact filename, BAR numeric fields, per-artifact build-info and manifest.
- Dirty/tracked/untracked fingerprints are audit data only, not a reproducibility guarantee
  and never a gate.

## Build order (production)

1. `check-env.sh`: verify host tools, QNX/BBNDK/QCC, FreeType venv, Java profile, BAR tools,
   deploy tools, native deps; run mandatory host gates (`tools/build/run-host-gates.sh`:
   LFS64 default/source-selection tests + QNX lifecycle/ASan/UBSan regressions); print project
   Git state informationally (dirty/missing GB is allowed).
2. Build RetroArch from current `projects/retroarch` with canonical
   `release` (LFS64 default ON):
   `projects/retroarch/bb10-adapt/scripts/build-retroarch-136.sh release` → `out/cores/RetroArch`.
3. Build MRP native ARM core MIDI (`VMRP_ENABLE_MIDI=1`) and no-MIDI (`VMRP_ENABLE_MIDI=0`)
   from current `projects/mrp`: `projects/mrp/tools/build_qnx.sh` →
   `out/cores/vmrp_libretro_qnx.so`, `out/cores/vmrp_libretro_qnx-nomidi.so`.
4. Build Java ME core from current `projects/java`:
   `projects/java/bb10-adapt/scripts/build-nano-136.sh` → `out/cores/nano_j2me_libretro_qnx.so`.
5. Build NanoCoat core from current `projects/nanocoat`: `projects/nanocoat/scripts/build-core.sh` →
   `out/cores/squirreljme_libretro_qnx.so`.
6. Package BAR using stock base `out/releases/stock/RetroArch-1_3_6_3-ES2.bar`,
   `tools/build/repack-bar-frontend.py`, `tools/build/repack-bar-136.py`, `config/info`,
   `artifacts/cores/*.info`, `artifacts/baselines/baseline-20261207/MHeiM.ttf`;
   repack tools receive `--application-version <numeric BAR version>`; output filename
   `out/releases/build-<timestamp>/RetroArch-BB10-<bar-version>-ES2-<aggregate-version>-<timestamp>.bar`.
7. Validate BAR metadata/payloads (`tools/build/validate-bar.py`) and run `blackberry-barchecker`.
8. In `release` mode only (after build/BAR validation), run `tools/build/run-basic-tests.sh` and
   record `tests_result=PASS`; write manifest. Normal `build` records `tests_result=NOT_RUN`
   (run `./build.sh test` separately). Basic tests cover ELF32/ARM/ABI, required libs,
   libretro exports, BAR metadata/payload/barchecker, manifest LFS64 gate, and the fast MRP
   host bridge lifecycle test; they do not run Q10 or the M8–M11 suite. Host gates are
   re-run inside `run-basic-tests.sh` (no environment marker may skip them); release mode
   therefore executes the short host gate suite again after packaging to remain fail-closed.

No device/Q10 operation occurs. No build output or BAR is committed to git. Historical M11/phase
validation assets remain in `artifacts/` and are not deleted or used as build gates.

## Project build details

- **RetroArch**: QCC 4.6.3 `-Vgcc_ntoarmv7le`, single TU `griffin/griffin.c` + 3 NEON asm objects, PIE; canonical `release` has LFS64 (`-D_FILE_OFFSET_BITS=64`) ON by default with compile-time `off_t`/`__OFF_BITS__` ABI check; `release-lfs64` is a compatibility alias; `off32`/`--no-lfs64` is diagnostic-only and rejected by normal build/BAR gates; builds current `projects/retroarch` tree and records Git state only in BUILD-INFO.
- **MRP / VMRP**: `Makefile.qnx.native`, `CC=qcc`, `VMRP_ENABLE_MIDI=1/0`, `MIDI_DIR=$PROJECT_ROOT/modules/midi-synth`, no TEXTREL; builds current tree without M11/D1 history gates.
- **Java / nano_j2me**: CMake + Ninja with `projects/nanocoat/toolchain/bb10-qnx.cmake`, `NJ_LIBRETRO_LETTERBOX=enabled`, Release, libretro only; builds current tree without VERIFIED_COMMIT/clean gate.
- **NanoCoat**: CMake + Ninja with `projects/nanocoat/toolchain/bb10-qnx.cmake`, `squirreljme_libretro` target; builds current source tree; upstream revision remains `unknown / not established`.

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
- **BAR**: unsigned release-mode (`Application-Development-Mode: false`), package `com.RetroArch`; numeric version from release tag `vX.Y.Z.W` (dev base `1.3.6.3`), descriptor updated in lockstep, Package-Id unchanged.

## Validation entry points

- Environment: `./build.sh check` / `tools/build/check-env.sh` (includes `check-qnx-env.sh`, `check-freetype-env.sh`, `check-java-env.sh`, `check-bar-toolchain.sh`, `check-deploy-tools.sh`).
- Host regressions (not re-run in consolidation):
  - MRP: `projects/mrp/tests/run_bridge_lifecycle_test.sh`, lowpage test, MIDI module `make -C modules/midi-synth test` / `san`.
  - Java: Host CMake/CTest with `.venv/freetype/bin/python`; fixtures use locked JDK 17.
- BAR check: `blackberry-barchecker <bar>` plus `tools/build/validate-bar.py` metadata/payload verification in `build-all.sh` and `run-basic-tests.sh`.
- Deploy tools selfcheck: `sh tools/deploy/selfcheck.sh` (offline; no device).
- Historical validation evidence: `artifacts/validation/q10/{m8-unified-acceptance,m9-mrp-fix,m10-devmode-bar-mrp-followup,m11-bridge-lifecycle}/`, `artifacts/validation/{java,mrp,retroarch,unified-q10,code-fixes}/`.

## Common environment errors

- QNX missing/wrong: `check-qnx-env.sh` reports expected `4.6.3,gcc_ntoarmv7le` / GNU ld 2.24 / sysroot missing library and stops; no fallback to host libraries or other QNX versions. Set `QNX_SDP_ROOT` or restore `toolchain/bbndk`.
- FreeType venv mismatch: reports expected vs actual Python/Pillow/FreeType; run `./build.sh setup`.
- Java mismatch: reports expected OpenJDK `17.0.21.1+2`; set `JAVA_HOME` to that exact JDK.
- Stock base BAR missing: restore `out/releases/stock/RetroArch-1_3_6_3-ES2.bar` from the external backup; base stock BAR is required for the historical repack flow.
- Q10 operations: not part of build; `deploy-136.sh` defaults to read-only `--check`; `--apply`/`--restore` require explicit approval. 完整 Q10 真机边界、人工授权/交接规则与工具能力见 [`operations/Q10-DEVICE-OPERATIONS.md`](operations/Q10-DEVICE-OPERATIONS.md)（涉及 Q10 前强制阅读）；`q10ctl` 只读三命令见 [`../tools/deploy/README-q10ctl.md`](../tools/deploy/README-q10ctl.md)。
