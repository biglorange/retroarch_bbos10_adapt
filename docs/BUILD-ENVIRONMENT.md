# Build environment

All versions below were captured from the historical successful M11 build records and the current host on 2026-12-23. The machine-readable source of truth is `tools/build/env/*`:
`toolchain-manifest.json`, `qnx-toolchain.json`, `java-toolchain.json`, `requirements-freetype.lock`, `dependencies.json`.

## Production profile

| Component | Locked version / value | How it is selected |
|---|---|---|
| QNX SDP / BBNDK | 10.3.1.12 host, 10.3.1.995 target | `QNX_SDP_ROOT` (default `$PROJECT_ROOT/toolchain/bbndk`) via `tools/build/env/qnx.sh` |
| QCC | GCC 4.6.3 `gcc_ntoarmv7le` | `$QNX_HOST/usr/bin/qcc -Vgcc_ntoarmv7le` |
| QNX linker/binutils | GNU ld 2.24 (`ntoarmv7-ld`, ar/ranlib/strip/objcopy/readelf 2.24) | BBNDK host tools |
| Target ABI | ARMv7le, ELF32 little-endian EABI5, softfp | `-Vgcc_ntoarmv7le -mfloat-abi=softfp -mfpu=vfpv3-d16 -mthumb -mlittle-endian -fPIE` |
| QNX sysroot deps | FreeType 2.5.3, zlib 1.2.8, libpng 1.6.2; EGL/GLESv2/OpenAL/asound/bps/packageinfo/screen/socket/m/c | BBNDK target sysroot (never host libs) |
| Python (font/FreeType) | CPython 3.14.10 x86_64 Linux, isolated venv `.venv/freetype` | `tools/build/setup-freetype-env.sh` / `check-freetype-env.sh`; explicit `.venv/freetype/bin/python` |
| Pillow / FreeType wheels | Pillow 13.0.0; bundled FreeType 2.14.3 (`pillow.libs/libfreetype-*.so.6.20.6`) | `tools/build/env/requirements-freetype.lock` via `uv 0.14.0` |
| Java host JDK / compiler | Arch Linux OpenJDK 17.0.21.1+2 (x86_64), `JAVA_HOME=/usr/lib/jvm/java-17-openjdk`, `javac 17.0.21.1` | `tools/build/env/java.sh`; primary fixture profile `javac --release 8` -> class major 52, Java SE 8 API + MIDP/CLDC stubs; legacy `-source 8 -target 8` scripts -> major 52, not API-locked; `midp_stubs.py` compile-only stubs -> major 61 (host default), never packaged |
| Java product runtime | nano_j2me is C99 with embedded VM and requires no host JDK; API target CLDC 1.0/1.1 + MIDP 2.0 (+ optional JSRs). Product packaging JDK is the host JDK 17 for BBNDK Jar tools. | `projects/java/CMakeLists.txt`, `src/core/nj_class.c`, `tools/midp_stubs.py` |
| Java legacy deploy JRE | Arch Linux OpenJDK 8 `1.8.0_514-b01` | only `tools/deploy/install-bar-136.sh` (optional, TLSv1 legacy); not a compiler or packaging JDK |
| Gradle (optional) | 7.6.6 (`toolchain/gradle/gradle-7.6.6`) | retained upstream tooling; not invoked by current CMake builds |
| VBAR packaging | BBNDK `blackberry-nativepackager`, `blackberry-barchecker`, `blackberry-deploy` (BarChecker.jar dated 2014-08-08) + `tools/build/repack-bar-136.py`, `repack-bar-frontend.py` | `tools/build/check-bar-toolchain.sh`; run with `JAVA_HOME` 17 |
| Deploy transport | PuTTY `plink`/`pscp` 0.85-1; deploy scripts in `tools/deploy/` | `tools/build/check-deploy-tools.sh` (no Q10 operation) |
| Build systems | GNU Make 4.4.1, CMake 3.31.6, Ninja 1.13.2, GNU patch 2.8.1, GNU sed 4.10, gawk 5.4.2, tar 1.35, zstd 1.6.0, Git 2.98.0, GNU coreutils sha256sum 9.12, Info-ZIP zip 3.0/unzip 6.00, Perl 5.44.0, host binutils 2.47 | host tools checked by `check-env.sh` |
| Host validation | Host GCC 16.2.1, CMake/CTest 3.31.6, ASan/UBSan | host-only tests; never used for QNX target binaries |
| Native third-party | `modules/midi-synth` (local v1, compiled into MRP); Unicorn 1.0.2 history archived external; Dynarmic unavailable (empty) | `tools/build/env/dependencies.json` |

## Alternate / research profile

- XIAZY Clang 19 + LLD 19 Docker image: `ghcr.io/xiazy/blackberry10-toolchain@sha256:66e1ff0f8d994bf560ba7dd180c2bef9e595b3fde2a97dd45e6f809ee1ee5feb`, clang 19.1.7 (3+b1), LLD 19.1.7, GNU binutils 2.45, Debian trixie amd64. Status: `RESEARCH_ONLY`; no Q10 runtime validation; never auto-selected. Docker Engine 29.10.2 (Compose 5.8.1) is retained only for this research environment.
- Docker GCC 9 (`sw7ft/bb10-gcc9:latest`): **`ABANDONED_UNAVAILABLE`**, disabled, not checked, not initialized, not built. Historical record only; no revisit.

## Environment variables

- `PROJECT_ROOT`: root repository directory (set by every script).
- `QNX_SDP_ROOT`: BBNDK root (default `$PROJECT_ROOT/toolchain/bbndk`); exports `QNX_HOST`, `QNX_TARGET`, `PATH`, `LD_LIBRARY_PATH`.
- `JAVA_HOME`: host JDK 17 profile; `JAVA8_LEGACY_HOME`: optional Java 8 for legacy deploy.
- `OUT_ROOT` / `VMRP_ENABLE_MIDI` / `JOBS`: optional build script overrides.
- `PYTHONPYCACHEPREFIX`: set to `out/tmp/pyc` during Python syntax checks to keep sources clean.

## Initialization and checks

- `./build.sh setup` → FreeType venv (`setup-freetype-env.sh`), Java profile check, QNX check.
- `./build.sh check` → full environment check including project repos, host tools, QNX, FreeType venv, Java, BAR tools, deploy tools, native deps, manifest validation; prints `ENV_CHECK=PASS/FAIL`.
- Missing/mismatched tools fail with expected vs actual and recovery instructions; no silent fallback or version substitution.
