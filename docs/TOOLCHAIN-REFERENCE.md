# Toolchain reference

Human-readable view generated from `tools/build/env/toolchain-manifest.json`. Do not edit versions here without updating the manifest and check scripts.

- **Production required and host-validated tools** are listed in the table. `build_profile` indicates `production` (QNX target), `production-host` (required host build support), `host-validation` (host-only tests), `research`, `optional`, or `deploy`.
- **Docker GCC 9 = `ABANDONED_UNAVAILABLE`** (disabled, not checked, never retried).
- **XIAZY Clang 19 / LLD 19 = `RESEARCH_ONLY`** (not part of default build).

| Tool | Category | Version | Status | Profile | Required | Purpose / invocation |
|---|---|---|---|---|---|---|
| qnx-bbndk | qnx | 10.3.1.12 host / 10.3.1.995 target | LOCKED | production | yes | BB10/QNX SDK, sysroot and host packaging tools; `$QNX_SDP_ROOT/toolchain layout via tools/build/env/qnx.sh` |
| qcc-gcc-4.6.3 | qnx | 4.6.3,gcc_ntoarmv7le | LOCKED | production | yes | C/C++ cross compiler for production binary; `qcc -Vgcc_ntoarmv7le` |
| ntoarmv7-ld | qnx | 2.24 | LOCKED | production | yes | QNX target linker/ar/ranlib/strip/objcopy; `ntoarmv7-ld / qcc link stage` |
| qnx-sysroot-libs | native-library | libfreetype 2.5.3, zlib 1.2.8, libpng 1.6.2, EGL/GLESv2/OpenAL/asound/bps/packageinfo/screen | LOCKED | production | yes | Target sysroot headers and shared libraries; `qcc default sysroot search` |
| python-freetype-venv | python | 3.14.10 | LOCKED | production-host | yes | Isolated Python for FreeType/font fixture tooling; `.venv/freetype/bin/python (explicit path)` |
| pillow | python-package | 13.0.0 | LOCKED | production-host | yes | Font/PNG test fixture generation and validation; `.venv/freetype/bin/python -c 'import PIL'` |
| pillow-freetype | native-library | 2.14.3 (libfreetype .so.6.20.6) | LOCKED | production-host | yes | FreeType used by Pillow for TTF tests; `.venv/freetype/lib/python3.14/site-packages/pillow.libs/libfreetype-57f805ba.so.6.20.6` |
| uv | host-tool | 0.14.0 | HOST_PROVIDED | production-host | no | Create/install the pinned FreeType venv; `uv venv / uv pip install` |
| java-jdk-17 | java | 17.0.21.1+2 | LOCKED | production-host | yes | Host javac for fixture/JAR generation and Java-based BBNDK packaging tools; `$JAVA_HOME/bin/java; $JAVA_HOME/bin/javac --release 8 for primary fixtures (some legacy diagnostic scripts use -source 8 -target 8)` |
| java8-legacy-runtime | java | 1.8.0_514-b01 | HOST_PROVIDED | deploy-legacy | no | Legacy TLSv1 BarDeploy sideload helper only; `/usr/lib/jvm/java-8-openjdk/jre/bin/java` |
| gradle | java-build-tool | 7.6.6 | OPTIONAL | optional | no | Upstream SquirrelJME tooling retained; `toolchain/gradle/gradle-7.6.6/bin/gradle` |
| blackberry-nativepackager | bar-tool | BBNDK 10.3.1 BarPackager.jar (2014) | LOCKED | optional-package | no | Native BAR packaging host tool; `blackberry-nativepackager (uses JAVA_HOME java)` |
| blackberry-deploy | deploy-tool | BBNDK 10.3.1 BarDeploy.jar | LOCKED | deploy | no | Device install/uninstall/launch host utility (not executed in consolidation); `blackberry-deploy` |
| blackberry-barchecker | bar-tool | BBNDK 10.3.1 BarChecker.jar (2014-08-08) | LOCKED | production-host | yes | Validate BAR metadata and contents; `blackberry-barchecker <bar>` |
| python-repack-tools | build-script-runtime | CPython 3.14.10 + tools/build/repack-bar-136.py, repack-bar-frontend.py, repack_bar.py | LOCKED | production-host | yes | BAR manifest rebuild and payload injection; `python3 tools/build/repack-bar-136.py ...` |
| docker-engine | container-runtime | 29.10.2 build 57d3ebd50e (Compose 5.8.1) | HOST_PROVIDED | research | no | Container runtime retained only for research Clang/LLD environment; `docker (research only)` |
| xiazy-clang19-lld | alternative-compiler | clang 19.1.7 (3+b1), LLD 19.1.7, binutils 2.45 (Debian trixie) | RESEARCH_ONLY | research | no | Research/alternative toolchain; not production; `docker image ghcr.io/xiazy/blackberry10-toolchain@sha256:66e1ff0f8d994bf560ba7dd180c2bef9e595b3fde2a97dd45e6f809ee1ee5feb` |
| gnu-make | host-build | 4.4.1 | HOST_PROVIDED | production-host | yes | Makefile evaluation; `make` |
| cmake | host-build | 3.31.6 | HOST_PROVIDED | production-host | yes | Configure Java/NanoCoat cross builds; `cmake` |
| ninja | host-build | 1.13.2 | HOST_PROVIDED | production-host | yes | CMake generator; `ninja / cmake -G Ninja` |
| gcc-host | host-validation | 16.2.1 | HOST_PROVIDED | host-validation | no | Host unit tests and ASan/UBSan validation only; `gcc` |
| git | vcs | 2.98.0 | HOST_PROVIDED | production-host | yes | Independent project Git repositories and recovery; `git` |
| tar-zstd | archive | GNU tar 1.35 / zstd 1.6.0 | HOST_PROVIDED | production-host | yes | Backup and restoration; `tar --zstd` |
| patch | host-build | 2.8.1 | HOST_PROVIDED | production-host | no | Apply source patches in legacy build variants; `patch -p1` |
| coreutils-sha256sum | archive | 9.12 | HOST_PROVIDED | production-host | yes | SHA256 integrity verification; `sha256sum` |
| rsync | host-tool | 3.5.2 | HOST_PROVIDED | optional | no | Optional file synchronization; `rsync` |
| zip-unzip | archive | zip 3.0 / unzip 6.00 | HOST_PROVIDED | optional | no | BAR/archive inspection; `zip/unzip` |
| perl | host-tool | 5.44.0 | HOST_PROVIDED | optional | no | Misc build scripts; `perl` |
| sed-awk | host-tool | sed 4.10 / gawk 5.4.2 | HOST_PROVIDED | production-host | yes | Shell text processing; `sed/awk` |
| host-binutils | host-build | 2.47 | HOST_PROVIDED | host-validation | no | Host ar/ranlib/strip/objcopy; `ar/ranlib/strip/objcopy` |
| putty-plink-pscp | deploy-tool | 0.85-1 | HOST_PROVIDED | deploy | no | Q10 SSH/SCP transport for deploy scripts (not executed); `plink/pscp -batch -hostkey ...` |
| docker-gcc9 | abandoned-toolchain | n/a | **ABANDONED_UNAVAILABLE** | abandoned | false | Historical record only; disabled; no check/setup/recovery script; never retry. |

## Java compilation compatibility target

`projects/java` is a C99 runtime/libretro core (no Gradle/Maven/Ant build). Host Java 17.0.21.1+2 compiles fixture/test Java sources:

- Primary fixture profile: `javac --release 8` → source 8, target 8, release 8, class major 52, Java SE 8 API restricted + MIDP/CLDC stubs; API target CLDC 1.0/1.1 + MIDP 2.0 (+ optional JSRs).
- Legacy diagnostic scripts with `javac -source 8 -target 8` → source/target 8, class major 52, **no** release/API lock (resolves host JDK 17 java.* APIs).
- `tools/midp_stubs.py` (compile-only stubs): `javac -proc:none -nowarn -d classes` with no `--release` → host default source/target 17, class major 61; never packaged/shipped.
- Product runtime: nano_j2me embedded C99 VM needs no host JDK; its loader does not validate class major (skips minor+major bytes). Packaging JDK: OpenJDK 17 host `java` for BBNDK Jar tools. Deploy/SafeDeploy JDK: OpenJDK 8 `1.8.0_514-b01` only for legacy `install-bar-136.sh` TLSv1 BarDeploy.
- Exact historical compiler of pre-existing fixture JARs: unknown/not recorded; existing fixture class majors are 52 (malformed fixture intentionally 45). Evidence: `tools/build/env/java-toolchain.json`, `docs/BUILD-AND-VALIDATION.md`.

## Production / optional / abandoned / host split

- **Production (QNX/QCC)**: BBNDK 10.3.1, qcc GCC 4.6.3, ntoarmv7-ld 2.24, sysroot libs; `tools/build/check-qnx-env.sh`.
- **Production host support**: fixed FreeType venv (CPython 3.14.10/Pillow 13.0.0/FreeType 2.14.3), JDK 17.0.21.1+2, BBNDK Java BAR tools, Python repack scripts, Make/CMake/Ninja/GNU tools, Git/tar/zstd/SHA256.
- **Optional**: Gradle 7.6.6, Java 8 legacy deploy JRE, Unicorn legacy, Putty deploy transport, zip/unzip/perl/rsync.
- **Research only**: XIAZY Clang 19 / LLD 19 Docker image + Docker Engine (not in default build; no Q10 validation).
- **Abandoned**: Docker GCC 9 = `ABANDONED_UNAVAILABLE`.
- **Host validation**: host GCC 16.2.1, CMake/CTest 3.31.6, ASan/UBSan; never mixed with QNX production binaries.

## Recovery of tools

- QNX/BBNDK and Gradle are local ignored directories under `toolchain/`; restore from the external backup or reinstall the locked BBNDK 10.3.1.12 / target 10.3.1.995. QNX license files are not committed.
- FreeType venv: `./build.sh setup` (uses `uv` + `requirements-freetype.lock`).
- Host JDK 17/JDK 8: host packages; matches the locked versions above. No JDK binaries/licenses are committed.
- BAR/deploy tools come from the BBNDK host tools with `blackberry-*` wrappers requiring `java` from JDK 17 (legacy install helper uses Java 8).
- No official BlackBerry signing service/tool credentials are required or investigated: `OFFICIAL_SIGNING_UNAVAILABLE_PERMANENTLY`; current release path is `UNSIGNED_RELEASE_MODE_SIDELOAD_VALIDATED`.
