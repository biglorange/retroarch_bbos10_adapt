# BB10 RetroArch 三套交叉编译工具链对比评估

> **2026-12-22 状态定稿（当前策略，优先于下文历史实验描述）**：QNX/qcc 是 BB10 正式构建的**唯一主工具链**；XIAZY Clang 19 + LLD 19 仅作为**备用路线**，只在 qcc 遇到明确且无法正常解决的问题时针对具体问题评估，现有实验结果不等于正式构建验收（无 Q10 设备验证）；**Docker GCC9 已正式放弃**，不恢复、不调查、不使用、不纳入未来计划（下文历史章节中“暂停”等表述仅保留为当时实验记录）。生产源码/脚本/RC 未因工具链实验改变。

日期：2026-12-18（初版 2026-12-17；2026-12-18 追加 Docker 实测更新，见 §12）  
范围：RetroArch 1.3.6.3-ES2（BB10/Q10）、nano_j2me、VMRP/MRP 核心、实际第三方依赖、BB10 SDK/运行时及 BAR 打包流程  
目标设备（背景信息，本会话**未连接设备**）：BlackBerry Q10 SQN100-2，ARMv7，BB10 10.3.3.3216，当前 GLUI / LFS64 功能保留现状

> **2026-12-18 更新提示**：本机已安装 Docker 29.10.2 并配置国内镜像 + SOCKS5 代理；`ghcr.io/xiazy/blackberry10-toolchain:latest` 与 `sw7ft/bb10-gcc9:latest` 已实际拉取/导入并完成构建测试。§3.2/§3.3/§5.2/§11 中旧的 `BLOCKED / 未验证` 状态已由 **§12** 的实测结果取代（保留历史调查记录）。**§13（2026-12-18 链接器实验）进一步验证**：XIAZY Clang 19 使用镜像内 **LLD 19** 链接最小程序、RetroArch 及 BAR 后均通过 `blackberry-barchecker`（PIE + RELRO），静态/ELF/ABI 差异已记录，但**尚未做设备验证**；GCC 9 已正式放弃（历史记录中“暂停”仅指当时状态）；QNX 官方工具链继续作为唯一生产方案。

> **2026-12-18 第四轮更新提示（§16）**：已在独立实验目录完成 **LLD 19.1.7 ARM attributes 合并补丁**（源码级修复，非输入排列/属性注入）、**VMRP `backend_native_arm.S` PIC 改造副本**（无 `-z notext`、无 TEXTREL）、**三组件固定路径回归**、**动态加载静态审计**及 **Linux 主机端 ASan/UBSan 与功能回归**。生产源码/构建脚本/RC/设备边界均未改变；仍未做设备验证，未提交 Git。

> **2026-12-22 后续核验说明：** 本报告 VMRP 部分使用的“当前源码”指 `bb10-mrp/vmrp-miyooflip` 这一受保护副本，不是当前正式源码仓库 `ra136-adapt/work/src/vmrp-miyooflip`（`bb10` / `fd7d7949999ef942efcd668c05797536e1a4b8e4`）。311,359 B / SHA256 `efa5ed4fcdb350bdfcf0f63c2bcd2bcafaebc2c87d2796dd52313a76a2929f36` 产物来自前者，且缺少 `br_exit` / `mr_exit` 回调修复；306,639 B / SHA256 `93f7635a868e3140d3186c1bae3af724d558b8e58ec90970836faba22eab82b4`（cksum `2524938555`）为有生产记录支持的退出修复版本。二者现已确认分类为 `DIFFERENT SOURCE`。本文原实验记录保留其历史语境，不应将其中的“当前源码”解释为正式源码仓库。原文提及受保护副本的具体 commit `d0568ad` 仅为历史记载；该 commit 未在本次核验中独立验证，因受保护区域限制，不将其作为已确认的正式仓库 commit。

标注约定：

- **FACT**：本会话实际执行命令并看到输出。
- **DOC**：来自仓库文档或上游公开仓库文件。
- **UNVERIFIED / BLOCKED**：本会话未执行或环境不可得，不把推测写成结论。

---

## 0. 执行摘要（先看结论）

1. **继续使用 QNX 官方工具链（GCC 4.6.3）作为生产基线。** 本会话在独立目录实际完成了 RetroArch、nano_j2me、VMRP 及 `-O0/-O2/-O3/-Os/-flto` 矩阵构建；编译、链接、ABI/ELF/依赖检查均可复核。nano_j2me 的 `-O3` 独立重建与生产核心**字节一致**；RetroArch 的 `-O2` 独立重建除 `.strtab` 输出路径外段布局与符号一致。
2. **GCC 9 已正式放弃，不再纳入当前构建计划。** 2026-12-18 已实际导入 `sw7ft/bb10-gcc9:latest`（5.6 GB，内含未解压的 GCC 9.3.0 + BBNDK 10.3.1.995 归档；extrowerk 仍只是构建脚本而非镜像）。镜像内 CMake 3.5.1 过旧且无 ninja，无法配置 nano_j2me；其 patched QNX `stdint.h` 在 `-std=gnu99`/`-std=c99` 下丢失 `UINT*_C`/`UINT*_MAX`/`SIZE_MAX`，当前生产 RetroArch、VMRP、nano 均编译失败。用 `-std=gnu11` 诊断性绕过后三组件可编译（nano 需主机 CMake 3.31），但前端链接结果缺 `GNU_RELRO`（ld 报 `-z relro ignored`），`blackberry-barchecker` 失败；RetroArch 还多出 `libgcc_s.so.1` 依赖。**不适合直接替代当前生产配置；该路线已正式放弃，不恢复、不调查、不使用。**
3. **XIAZY Clang 19 已通过独立 LLD 链接实验的 barchecker 门禁，但仍不能直接迁移生产（未做设备验证）。** 2026-12-18 已实际拉取/导入 GHCR 镜像并通过 `bb10-toolchain-doctor`：Debian clang **19.1.7 (3+b1)**、GNU Binutils **2.45**、cmake 3.31.6、qcc 缺失、无 ninja/barchecker。用实验包装器去掉 qcc `-V` 参数后，RetroArch、nano_j2me、VMRP 三个组件**均编译成功**；GNU ld 2.45 armnto 因缺少 PIE 脚本/RELRO 支持导致 barchecker 失败，但 **§13 改用镜像内 LLD 19（`ld.lld -m armelf_linux_eabi -pie -z relro -z notext ...`）链接后，最小程序、完整 RetroArch 及 repacked BAR 均通过 `blackberry-barchecker`（PIE+RELRO）**。§16 已通过实验性 LLD 源码补丁修复 `.ARM.attributes` 合并（前端输出恢复 `VFPv3 + NEONv1`），并在独立 VMRP 副本中消除 TEXTREL；仍存在 UND/段布局差异及未验证 QNX 运行时加载/执行的问题，不能直接作为生产方案。
4. **统一 Docker 构建环境不是当前必需项。** 两个 Docker 方案已能用于隔离的构建兼容性研究，但都需要修补/适配（XIAZY：需使用 LLD 链接器替代 GNU ld 2.45 armnto，并处理包装器/属性差异，仅备用路线；GCC9：已正式放弃，不再修补或考虑用于 CI/生产）；当前不应替换现有 QNX 构建流程。
5. **不建议混合工具链。** libretro 核心虽是动态加载、C ABI 简单，且本项目三个组件均为 C（无 C++ 异常/RTTI），但现有证据无法证明跨编译器运行时（compiler-rt/libgcc、emulated TLS、stack protector、原子内建、链接器布局）在 QNX 上兼容；在未完成真实构建与设备测试前不得推荐混合。
6. **如果将来优先尝试迁移，先选 nano_j2me**：它是当前 JAR 性能痛点的核心、纯 C99/CMake、无手写汇编；RetroArch 次之；VMRP 最后（含 ARM 汇编与信号/ucontext 后端）。
7. **Q10 上 JAR 卡顿不能归因于编译器版本。** 本会话无设备运行性能数据；静态分析只能确认 `nj_interp_run` 等解释器/解码/渲染函数是代码体积大头。应先使用源码已有的 `NJ_LIBRETRO_PROFILE_TIMING` 与设备侧 profiling 定位瓶颈，再做编译器对比测试。
8. 本会话**未修改生产源码、生产构建脚本、RC 基线、核心源码或现有构建目录**，未连接 Q10，未提交 Git。2026-12-18 仅按授权修改了本机 Docker 配置（`/etc/docker/daemon.json`、systemd proxy drop-in、启用 docker 服务）并新增实验脚本/产物于 `ra136-adapt/work/toolchain-compare-20261217/docker/`。

---

## 1. 当前工作区与生产基线核对（FACT）

| 项 | 值 |
|---|---|
| 仓库路径 | `$PROJECT_ROOT` |
| 分支 / HEAD | `master` / `1cec70b06a8b40e4f3d41d1cd91e216eba04d13f` |
| 工作区状态 | 存在既有未提交改动（`AGENTS.md`、`bb10-mrp/dist` 3 个二进制、若干既有 untracked 文件）；本会话未触碰，未清理 |
| RetroArch 当前源码 | `ra136-adapt/work/src/retroarch-136-es2-79bfcb19`，`HEAD=79bfcb19cef9a937dea337bc56dbf23a25bde2a2` + P03（`git diff` sha256 `f1bb1cb5…f9254`） |
| 生产构建产物（LFS64 候选） | `work/build/release-lfs64/RetroArch` 1,846,925 B，sha256 `0aac90904aceed22c72de88cddb7675a34eff081ca03eb23dac0e90b779ac18f` |
| 生产 BAR | `work/build/release-lfs64/RetroArch-1_3_6_3-ES2-LFS64-ra136-20261216.bar` 83,996,200 B，sha256 `fd222763a8948579f7cbcf71f27987d00331fb4dc85df0b651fcd4df9c9440dd` |
| 冻结 RC BAR | `ra136-adapt/dist/RetroArch-1_3_6_3-ES2-ra136-20261207.bar` sha256 `73a063e79286b79d2c7b430ec2b296126a328afb5a377124a06098221f3730c3` |
| 本会话实验目录（独立、在 `.gitignore` 的 `work/` 下） | `ra136-adapt/work/toolchain-compare-20261217/` |

说明：未连接设备；当前设备状态以既有文档为准，不在本报告重复验证。

---

## 2. 组件清单与依赖矩阵

### 2.1 组件清单

| 组件 | 当前版本/来源 | 构建方式 | 编译器 | 依赖 |
|---|---|---|---|---|
| RetroArch 主程序 | 基线 `79bfcb19`（libretro/RetroArch PR #4389 merge）+ P03；当前产物带 LFS64 | `scripts/build-retroarch-136.sh release-lfs64`；单 TU `griffin/griffin.c`（1118 行，包含 442 处 `#include`）+ 3 个 NEON `.S`，`-fPIE -pie` | `qcc -Vgcc_ntoarmv7le` → GCC 4.6.3 | 系统动态库：`libbps.so.3`, `libpackageinfo.so.1`, `libsocket.so.3`, `libasound.so.2`, `libOpenAL.so.1`, `libpng16.so.0`, `libc.so.3`, `libz.so.2`, `libscreen.so.1`, `libEGL.so.1`, `libGLESv2.so.1`, `libfreetype.so.1`, `libm.so.2`（13 项，顺序与 BAR 内 RC 前端一致） |
| nano_j2me 核心 | 源码 `ra136-adapt/work/src/nano-j2me-src`，CMake `project(nano_j2me VERSION 0.5.65 LANGUAGES C)`；本地相对 `bb10-mrp/third_party/nano-j2me-src` 有 2 个文件改动（忽略/诊断/保存目录等，当前生产源为 work 副本） | CMake + Ninja，`bb10-qnx.cmake`，Release（`-O3`），严格 C99；`NJ_BUILD_LIBRETRO=ON`、`NJ_LIBRETRO_LETTERBOX=enabled` 等 | `qcc -Vgcc_ntoarmv7le`（GCC 4.6.3） | 仅 `libsocket.so.3`, `libm.so.2`, `libc.so.3`；内建 JPEG/PNG/GIF/TTF/CJK/inflate/WAV 等编解码；无外部第三方库、无 `.S` |
| VMRP/MRP 核心 | 源码 `bb10-mrp/vmrp-miyooflip`（libretro API 1，`library_version="1.0"`）；生产二进制为历史 `306,639 B` 版本，当前源码含后续提交（`d0568ad` 2026-12-08） | `Makefile.qnx.native` + GNU make；C 源 + `backend_native_arm.S` + `bb10-mrp/midi-synth/src/midi_player.c`（`VMRP_ENABLE_MIDI=1`）；`-O2 -g -Wall -Wextra -std=gnu99 -fPIC -shared` | `qcc -Vgcc_ntoarmv7le`（GCC 4.6.3） | `libsocket.so.3`, `libm.so.2`, `libc.so.3`；vendored `cJSON.c`；不使用 Unicorn（native ARM 后端） |
| 其他 18 个内置核心 | RC BAR `native/assets/cores/` 内预置二进制：`4do, dosbox, fceu_next, fceumm, gambatte, genesis_plus_gx, mednafen_ngp, mednafen_pce_fast, mednafen_vb, mednafen_wswan, nestopia, nxengine, pcsx_rearmed, prboom, snes9x_next, tyrquake, vba_next, vecx`（加 nano/vmrp 共 20 个 `.so`；另有 `.empty` 占位） | **工作区无这些核心源码/构建脚本**，只有预编译 `.so` | 历史预编译产物（具体编译器未在当前仓库复核） | 无法在本会话重新编译；不属于三工具链可重建范围，需明确记录为缺失 |
| BAR 打包/校验 | 当前流程由主机 Python `scripts/repack-bar-frontend.py`（内部用 `bb10-mrp/tools/repack_bar.py`）替换 `native/RetroArch`、重算 MANIFEST、剥离签名、保留 `Application-Development-Mode: false`；校验用 NDK `blackberry-barchecker`（Java 8）；安装用 NDK `blackberry-deploy`/`install-bar-136.sh` | 主机 Python + zip + NDK 工具，不依赖交叉编译器 | — | 主机 Python3、Java 8（barchecker/deploy）、NDK host tools |

### 2.2 实际第三方依赖来源

- **RetroArch**：没有预编译第三方 `.a/.so` 参与链接；全部为 BB10 10.3.1.995 target sysroot 内的系统库（ALSA、OpenAL、libpng、zlib、FreeType、EGL/GLESv2、libscreen、libbps、libpackageinfo 等）。源码树 `deps/` 内有若干 vendored 源码目录（7zip、civetweb、glm、glslang、libvita2d、nuklear、SPIRV-Cross、stb、zlib），经 `griffin.c` 条件编译/链接，编译单元没有独立外部工具链依赖。
- **nano_j2me**：无外部库依赖；自带解码器/字库数据。
- **VMRP**：仅 vendored cJSON + 项目自带 `midi-synth` 源码；无 Unicorn 链接依赖（当前 production backend=`native`）。
- **系统运行时/ABI 基础**：`libc.so.3`、`libm.so.2`、`libsocket.so.3` 等均来自本地 BBNDK sysroot `bb10-nanocoat/toolchain/bbndk/target_10_3_1_995/qnx6/armle-v7/`；前端额外 13 项系统库。所有当前产物为 ELF32 ARM EABI5 soft-float ABI，无 `libstdc++`/`libgcc_s` 动态依赖。

---

## 3. 三套工具链核实结果

### 3.1 A：QNX 官方工具链（本地实测，FACT）

| 项 | 实测值 | 证据 |
|---|---|---|
| NDK 路径 | `bb10-nanocoat/toolchain/bbndk`；host `host_10_3_1_12/linux/x86`，target `target_10_3_1_995/qnx6` | `bb10-env.sh`、路径检查 |
| `qcc` | `host_10_3_1_12/linux/x86/usr/bin/qcc`（32-bit x86 ELF 包装器）；`qcc -V` 列出 `4.6.3,gcc_ntoarmv7le` 等目标 | `logs/toolchain-checks.txt` |
| 实际编译器 | `arm-unknown-nto-qnx8.0.0eabi-gcc (GCC) 4.6.3`（**不是仅凭 qcc 名称推断**：直接执行工具链 gcc `--version` 与 `qcc -v` 输出 `cc1` 路径确认） | 同上 |
| Binutils | `GNU ld (GNU Binutils) 2.24`、`GNU assembler (GNU Binutils) 2.24` | 同上 |
| Clang | 未发现 NDK 内 clang 编译器；本会话构建均由 GCC 4.6.3 完成（NDK 搜索 `clang*` 为空） | 目录检查 |
| 目标参数/ABI | `arm-unknown-nto-qnx8.0.0eabi`；ELF32 little-endian ARM EABI5，soft-float ABI；运行参数 `-marm -mcpu=cortex-a9 -mfpu=vfpv3-d16/-mfpu=neon -mfloat-abi=softfp`；`.ARM.attributes` 显示 `Tag_CPU_name "7-A"`、`VFPv3-D16` / 前端 `VFPv3+NEONv1`，`Tag_ABI_PCS_wchar_t=4`、`enum_size=int`、`align_needed=8-byte` | `readelf -A/-h` |
| 标准支持 | GCC 4.6.3：项目使用 `-std=gnu99`（RetroArch/MRP）和严格 `-std=c99`（nano_j2me）均编译通过；无 C11/C++ 现代特性需求被验证 | 构建日志 |
| 链接器/运行时 | GNU ld 2.24；QNX CRT (`crt1.o/crti.o/crtn.o`)、`libc.so.3`、`libm.so.2` 等；RetroArch PIE 依赖解释器 `/usr/lib/ldqnx.so.2`；核心为 `ET_DYN` 共享对象 | `readelf -l/-d` |
| 优化支持 | `-O0/-O2/-O3/-Os/-flto`（`-O2 -flto`）三组件均构建成功（见 §5） | `results.tsv`、各日志 |

### 3.2 B：Docker GCC 9 工具链（核实结果：部分为公开资料，实际构建 BLOCKED）

| 项目 | 核实 | 状态 |
|---|---|---|
| `extrowerk/bb10-gcc9` 仓库 | GitHub 仓库存在；浅克隆 commit `4e163669c021dba5bfae88cb7fa1f5c97dca5e8c`（2021-06-13 "Cleanup"） | **FACT（仓库可获取）** |
| `extrowerk/bb10-gcc9` 性质 | **不是 Docker 镜像仓库**：仓库只有 `build.sh/download.sh/env.sh/bin/*` 和三份补丁 tarball，无 Dockerfile；用于在已安装官方 BBNDK 的 POSIX 主机上从 GNU 源码构建 GCC 9.3.0（`download.sh`: gcc 9.3.0、binutils 2.35、gmp 6.1.0、isl 0.18、mpc 1.0.3、mpfr 3.1.4） | **FACT（文件检查）** |
| extrowerk 配置 | `env.sh` 硬编码 `/Data/Port/BB10`（Haiku 来源痕迹），引用 `bbndk/host_10_3_1_12`、`target_10_3_1_995`；复制并 patch BBNDK 头文件到自建 `qnx800` 布局；目标名为 `arm-blackberry-qnx8eabi`；`build.sh` 默认 CPU 参数 `-mthumb -mcpu=cortex-a9 -mfpu=neon-vfpv3 -mfloat-abi=softfp` | **FACT（源码检查）** |
| extrowerk 已知限制 | `README.txt` 自述 "Extensive testing has not been performed"；`<cmath>` 需配置、`std::execution` 不可用；Cascades 与 libstdc++ 不兼容（Dinkum 内部名）；构建需要 BBNDK + 5 GB 磁盘 + 主机 gcc/JDK | **DOC（上游 README）** |
| `sw7ft/bb10-gcc9:latest` | 本机网络无法访问 Docker Hub：`curl -4 https://hub.docker.com/v2/repositories/sw7ft/bb10-gcc9/` 多次 TLS reset/timeout；`auth.docker.io` 连接被 reset；本地无 Docker/Podman 镜像缓存 | **UNVERIFIED（镜像存在性/版本/tag/digest 未核实）** |
| sw7ft 相关公开文档 | BerryCore 仓库 `toolchain/Docker-Container/README.md` 声称 Docker Hub 容器 `sw7ft/bb10-gcc9`，包含 "GCC 9.3.0 ARM cross-compiler, QNX 8.0.0 target, OpenSSL, FLTK"；`toolchain/README.md` 又称预配置容器为私有 `sw7ft/bb10-ndk`（需申请凭据），并说明容器内 `toolchain_transfer/` 归档需手动解压；两处文档对镜像名描述不一致；仓库无该镜像 Dockerfile/CI | **DOC + 发现不一致** |
| BerryCore 设备侧 GCC 9 记录 | `ports/GCC-ARM-TODO.md` 记录 ARM-native GCC 9.3.0 端口被移除（子进程启动失败、缺 QNX defines、specs 损坏、头文件路径缺失），工作替代是 GCC 4.6.3。注意这是**设备端 ARM 原生编译器**，不等同 x86 主机交叉 Docker 镜像，但作为维护风险证据保留 | **DOC** |
| 实际获取/构建 | 无 Docker/Podman/skopeo/crane；GitHub LFS 测速 5 MiB 范围 25 s 仅收到 700,416 B（约 28 KB/s），316 MB `gcc-9.3.0-qnx8.tar.gz` 不具可行性；未下载未构建 | **BLOCKED** |

### 3.3 C：XIAZY 完整 BB10 Docker 工具链（仓库/镜像元数据核实，实际构建 BLOCKED）

| 项 | 核实值 | 状态 |
|---|---|---|
| 仓库 | `https://github.com/XIAZY/blackberry10-toolchain`；默认分支 `main`；浅克隆 commit `0384a8801ffe69162e548d58898d24d8e2a88426`（2026-10-10 22:19 -0400，Merge PR #4）；创建 2026-09-28，15 stars/3 forks | **FACT（GitHub API/克隆）** |
| 镜像 | `ghcr.io/xiazy/blackberry10-toolchain:latest` 存在；OCI image index 含 `linux/amd64`（manifest `sha256:66e1ff0f8d994bf560ba7dd180c2bef9e595b3fde2a97dd45e6f809ee1ee5feb`）、`linux/arm64` 及 attestation；amd64 image config created `2026-10-11T02:04:39Z`；label `Clang and GNU binutils 2.45 BB10 cross-builder` | **FACT（GHCR manifest/config 下载到 `evidence/xiazy-*.json`）** |
| 编译器声明核实 | Dockerfile `ARG LLVM_VERSION=19.1.7`，`FROM debian:trixie-slim` 安装发行版 `clang`，并在构建时断言 `clang --version` 主版本为 19；**精确 patch 版本 19.1.7 未在镜像内直接执行核实**（镜像未拉取/未运行） | **DOC + 部分 UNVERIFIED** |
| Binutils | Dockerfile `ARG BINUTILS_VERSION=2.45`（校验 sha256 `c50c0e7f…`），从 GNU 源码构建 `--target=arm-unknown-nto-qnx6.5.0eabi`，要求 `ld -V` 含 `armnto`；同时 `apt install lld llvm` | **DOC/Dockerfile** |
| SDK/sysroot | 来自 BBNDK 10.3.1.995 target payload（archive.org `bbndk.win32.libraries.10.3.1.995.zip`，sha256 `0b2fd17e…`），解出 `target_10_3_1_995/qnx6/usr/include`、`armle-v7/*`、`target-override/*`；host 打包工具取 2.1.0 Linux 安装包（4 个工具）；**qcc 被刻意移除且 doctor 若发现 qcc 报错** | **DOC/Dockerfile** |
| 包装器 `bb10-cc`/`bb10-c++` | Python gcc-compatible 驱动：ARM 编译 `clang --target=armv7-none-eabi -fPIC -marm -mcpu=cortex-a9 -mfpu=vfpv3-d16 -mfloat-abi=softfp -mno-unaligned-access -D__ARM__ -fstack-protector -nostdinc` + QNX 宏 + `-D_QNX_SOURCE` + 系统 include；链接用 `/opt/bb10-toolchain/bin/arm-unknown-nto-qnx6.5.0eabi-ld -m armnto`，`--hash-style=sysv`、`--dynamic-linker /usr/lib/ldqnx.so.2`、`-rpath-link`、`-lbps -lm -lc` + compiler-rt builtins；C++ 仅 `-std=gnu++98 -fno-exceptions -fno-rtti`（本项目三组件均为 C，不受影响） | **FACT（`evidence/xiazy-bb10-cc`）** |
| compiler-rt | 独立 stage 用 clang 交叉编 `compiler-rt builtins`，ARMv7/VFPv3-D16/softfp/PIC（`-marm -mcpu=cortex-a9 -mfpu=vfpv3-d16 -mfloat-abi=softfp -fPIC -O2`）；Dockerfile 检查 `__aeabi_memcpy/memset/memclr/d2lz/l2d` 符号；x86 目标另外构造 | **DOC/Dockerfile** |
| 打包/签名工具 | 镜像含 `blackberry-nativepackager`、`blackberry-deploy`、`blackberry-signer`、`blackberry-debugtokenrequest`；`bb10-build` 支持 CMake 项目生成 unsigned dev BAR；不含 `blackberry-barchecker`；qcc 不存在 | **DOC/Dockerfile** |
| CI/可复现性 | `.github/workflows/image.yml` 在 amd64/arm64 runner 构建并推 GHCR `latest`/`sha-<short>`；支持 digest 固定；输入与工具链下载多数带 SHA256 校验；依赖 archive.org/wayback 等外部 URL 可达性 | **FACT/DOC** |
| 实际镜像获取/构建 | 本地无 Docker/Podman/skopeo；镜像压缩层共 23 层、约 2,193,796,419 B；GHCR 5 MiB range 测试约 15 s 仅 479,232 B（约 32 KB/s），无法在本会话拉取完整镜像；**未执行 bb10-build、未验证 cc wrapper、未生成 BAR** | **BLOCKED** |

---

## 4. 完整构建体系兼容性分析（分组件 × 工具链）

### 4.1 兼容性矩阵（2026-12-17 历史调查；最新实测见 §12/§13）

| 组件 | QNX 官方（GCC 4.6.3） | GCC 9（extrowerk/sw7ft） | XIAZY Clang 19 + Binutils 2.45 |
|---|---|---|---|
| RetroArch 主程序（C，单 TU，`-std=gnu99`，3 个 NEON `.S`，442 includes） | **FACT 构建通过**：`-O0/O2/O3/Os/flto` 均成功；单 TU 编译约 21 s（O2） | **UNVERIFIED/BLOCKED**：未取得可用 GCC9 工具链/镜像；静态风险：现有构建脚本硬编码 `qcc -Vgcc_ntoarmv7le`，GCC9 脚本产物名为 `arm-blackberry-qnx8eabi-*` 且路径布局不同，需改写；NEON `.S`/GNU asm 预期可由 GNU as 0.35 处理但未验证；C99 代码预期兼容；链接需要适配 sysroot 与 `-fPIE -pie` | **UNVERIFIED/BLOCKED**：未拉取镜像；静态说明：镜像无 qcc，现有 `build-retroarch-136.sh` 调 `qcc -Vgcc_ntoarmv7le` 必须改为 `bb10-cc`/CMake wrapper；`bb10-cc` 链接解析器会忽略 `-pie`（仅 `-shared` 与默认可执行分支，未把 `-pie` 传给 ld），需验证 PIE/DYN 输出与现有 BAR 运行要求；`-fPIC` 与 `--target=armv7-none-eabi` 已内置；`-frecord-gcc-switches`/单 TU 标志是否被 clang 接受未实测 |
| nano_j2me（C99 严格，CMake/Ninja，无 asm，96 个 `.c`；生产用 `-O3`） | **FACT 构建通过**：`-O0/O2/O3/Os/flto` 均成功；`-O3` 产物 sha256 与生产核心 `98872a93…` **完全一致** | **UNVERIFIED/BLOCKED**：CMake `CMAKE_C_COMPILER=qcc` 与 `-Vgcc_ntoarmv7le` 需换 GCC9 工具链；C99/无 asm/无外部库预期移植成本最低，但未编译 | **UNVERIFIED/BLOCKED**：未拉取镜像；静态：CMake 需改用 `bb10-cc`（镜像自带 toolchain.cmake 也可参考，但本项目 `bb10-qnx.cmake` 绑定 qcc）；C99/无 asm，潜在可行；需确认 `-fstack-protector`/compiler-rt 与产物体积/ABI |
| VMRP/MRP 核心（C99 + GNU ARM `.S` 含 `ldr lr, =1f` 等；`-O2 -g`） | **FACT 构建通过**：`-O0/O2/O3/Os/flto` 均成功；当前源码 O2 产物 `311,359 B` 与历史生产核心 `306,639 B` 不同（见 §5.1 来源漂移说明） | **UNVERIFIED/BLOCKED**：需改写 `Makefile.qnx.native` 的 `CC ?= qcc` 与 `QNX_FLAGS`；GCC9 汇编 GNU `.S` 预期兼容但 `-g` 调试与 `-shared` 链接需实测；`backend_native_arm.c` 依赖 QNX ucontext/信号布局（`uc_mcontext.cpu.gpr[]`）与目标头文件，换 sysroot 必须验证 | **UNVERIFIED/BLOCKED**：未拉取镜像；`bb10-cc` 编 `.S` 走 clang 集成汇编器，汇编语法预期兼容但未验证；核心依赖 `ucontext`/信号与 guest ARM 代码执行，需设备验证；镜像无 qcc 需换 wrapper |
| 其他 18 核心 | 仅有预编译 `.so`，**源码缺失，三套工具链均无法重建** | 同左 | 同左 |
| 第三方系统依赖（ALSA/OpenAL/png/z/libfreetype/EGL/GLES/screen 等） | 直接从本地 BBNDK 10.3.1.995 sysroot 链接，**已验证 13 项 NEEDED 与原版一致**；无需重新编译 | extrowerk 脚本把 BBNDK 10.3.1.995 头/库复制到自建布局并 patch 头文件；**未验证**这些补丁库是否完整满足 13 项及 OpenAL/ALSA 等链接 | 镜像解压同样的 10.3.1.995 target payload 到 `/opt/bb10-sdk/target/qnx6`；理论链接路径由 `bb10-cc` `-L$LIB` 提供；**未实测** |
| BAR 打包/签名 | 主机 Python repack 已验证（LFS64 BAR 与 RC BAR 仅 ELF+MANIFEST 变化）；`blackberry-barchecker` rc=0（此前验证）；安装脚本依赖 Java 8 + NDK host 工具 | extrowerk 仓库仅带旧 `bin/*` 脚本（指向外部 Java 工具），无 Docker 打包环境 | 镜像含 nativepackager/deploy/signer/debugtokenrequest + JRE；**但为 unsigned CMake dev BAR 流程，不包含本项目 repack Python 流程/barchecker**；未实测 |

### 4.2 ABI / 运行时要点（静态与已验证部分）

- **QNX 官方**：前端 + 两核心均 ELF32 ARM EABI5、`ET_DYN`、soft-float；前端 `.ARM.attributes` 含 NEONv1（来自 `-mfpu=neon`，因原始 flag 顺序 `-mfpu=vfpv3-d16` 后又被 `-mfpu=neon` 覆盖），nano/vmrp 为 VFPv3-D16（qcc 默认 target）；所有接口仍为 soft-float AAPCS，无 NEON 向量类型跨 `.so` 边界。**FACT（readelf -A）**。
- **TLS/原子/内建**：RetroArch 源码中检索到 27 处 `__thread/__atomic_/__sync_` 模式（主要条件平台/音频驱动），nano 2 处仅测试文件，VMRP 0 处；实际当前产物动态导入集合包含 `__aeabi_*` 辅助符号与本机 libc 动态库（`libc/libm/libsocket`）。QNX 现有构建工具链是 GCC 4.6.3 + QNX libc/libgcc 方案，verified 可运行（历史设备验证）。Clang 方案依赖镜像自建 compiler-rt builtins 替代 libgcc，且 `bb10-cc` ARM 参数未显示 `-femulated-tls`（x86 才有显式 `-femulated-tls`），这也是需要真机构建验证的兼容性风险，不能仅凭 ARM ELF 同样 ABI 判定可互换。**FACT/UNVERIFIED 明确区分**。
- **C/C++ 异常/RTTI**：三个被测组件均为 C，不涉及 C++ 异常/RTTI；extrowerk README 提到的 libstdc++/Cascades 冲突对本项目不直接触发，但若未来引入 C++ 组件会成为阻塞。
- **动态核心加载与 libretro ABI**：核心是独立 `.so`，通过 `dlopen` 加载；libretro C API v1 结构传递由 AAPCS softfp 对齐/枚举 4 字节/wchar 4 字节等基本约定决定。三工具链的设计目标都指向同一 QNX ARM EABI/softfp，但**没有实际产物/设备测试**证明混合工具链（不同 runtime helper/栈保护/链接器布局）可安全混用。

---

## 5. 独立构建验证（隔离目录）

实验根目录：`ra136-adapt/work/toolchain-compare-20261217/`  
- 脚本：`scripts/qnx_matrix.sh`、`scripts/qcc_opt.py`（只影响本次实验包装器，不修改源码/Makefile/CMake）。  
- 日志：`logs/`；结果：`results.tsv`、`results-memory.json`；产物：`build/<component>-<opt>/`。  
- **没有覆盖**已有生产构建目录 `ra136-adapt/work/build/{release-lfs64,retroarch-136-off32,retroarch-136-off64,...}`；没有修改源码或提交 Git。

### 5.1 QNX 官方工具链构建矩阵（FACT，实际执行）

编译参数均保持当前功能配置：RetroArch 使用 `build-retroarch-136.sh` 的 `release-lfs64` 全部宏及 `-D_FILE_OFFSET_BITS=64`；nano_j2me 使用当前 CMake/LFS64 无关的 `NJ_*` 功能选项、`NJ_LIBRETRO_LETTERBOX=enabled`；VMRP 使用 `Makefile.qnx.native` 当前默认（MIDI=1、native ARM 后端），仅替换优化级别/保留 `-flto` 附加标志。优化矩阵中 `-flto` 采用 `-O2 -flto`（编译+链接均加）。

| 组件 | 优化 | 状态 | 总耗时(s) | 产物大小(B) | 产物 SHA256（前16位） | 备注 |
|---|---:|---|---:|---:|---|---|
| RetroArch | `-O0` | OK | 5.9 | 2,541,838 | `041d5775fb0acf20` | 空日志 0 warning/0 error |
| RetroArch | `-O2` | OK | 21.1 | 1,846,982 | `6192440ee0cc4210` | 与生产 ELF 仅 `.strtab` 57 B 差异；`.text/.rodata/.data` 与 UND 集合一致 |
| RetroArch | `-O3` | OK | 31.0 | 2,264,463 | `c6bd686219a336f4` | |
| RetroArch | `-Os` | OK | 16.7 | 1,725,866 | `780885741642757e` | 体积最小 |
| RetroArch | `-O2 -flto` | OK | 21.6 | 1,846,990 | `3443129967d91d68` | `griffin.o` 9,177,656 B 含 `.gnu.lto_*` 段，LTO 生效；`build.log` 0 行 |
| nano_j2me | `-O0` | OK | 3.7 | 3,197,532 | `754bd1c88e2dafe8` | 15 warning / 0 error |
| nano_j2me | `-O2` | OK | 9.9 | 2,597,542 | `7ae78c5786b5cbf9` | 19 warning / 0 error |
| nano_j2me | `-O3` | OK | 12.6 | 2,895,899 | `98872a93e1ec1392` | **与生产核心 SHA256 完全一致**；32 warning / 0 error |
| nano_j2me | `-Os` | OK | 7.9 | 2,483,843 | `56dc3651ec539b56` | 19 warning / 0 error |
| nano_j2me | `-O2 -flto` | OK | 11.0 | 2,597,723 | `d26053617fd3bd38` | 19 warning / 0 error；LTO 链接成功 |
| VMRP | `-O0` | OK | 0.4 | 284,893 | `7e36a6e01e96da99` | 68 warning / 0 error |
| VMRP | `-O2` | OK | 0.7 | 311,359 | `efa5ed4fcdb350bd` | 69 warning / 0 error；**当前源码 O2 与历史生产核 306,639 B 不一致** |
| VMRP | `-O3` | OK | 0.8 | 346,287 | `4a211470641610e5` | 69 warning / 0 error |
| VMRP | `-Os` | OK | 0.6 | 292,595 | `d2bd8268e2326ed8` | 69 warning / 0 error |
| VMRP | `-O2 -flto` | OK | 0.8 | 315,001 | `2602e43dec6b7568` | 69 warning / 0 error；链接有 `DT_TEXTREL` warning（原 Makefile 链接也会出现） |

完整 SHA256 与时间记录在 `results.tsv`；各次完整构建日志在 `logs/<component>-<opt>.log`。

**生产基线核对结果（FACT）**：

1. **RetroArch**：隔离 O2 产物 `1,846,982 B` vs 生产 `release-lfs64/RetroArch` `1,846,925 B`，差异仅 57 B；`readelf -S` 除 `.strtab`（`0x019d45` vs `0x019d7e`）外所有段大小一致；UND 符号集合 sha256 相同（`44635f8949c55a22`）；`griffin.o` 均 2,329,172 B；确认只由输出目录路径字符串进入 `.strtab` 引起（生产路径字符串长度差 57 B）。
2. **nano_j2me**：O3 构建（Release）产物大小 2,895,899 B、SHA256 `98872a93e1ec13924e9d5b90bdba690f2a0c770a66b6a47b8628fc30930fe7dd` 与生产核心 `ra136-adapt/cores/nano_j2me_libretro_qnx.so` **完全相同**。
3. **VMRP**：当前源码 `bb10-mrp/vmrp-miyooflip` O2 产物 311,359 B / `efa5ed4f…` 与历史生产核心 `ra136-adapt/cores/vmrp_libretro_qnx.so`（306,639 B / `93f7635a…`）**不完全一致**；符号差为当前源码新增 `sigaddset` 导入、缺少旧二进制的 `strrchr`；当前源码最后提交 `d0568ad`（2026-12-08）晚于生产核心时间戳（2026-12-07）。**结论：当前源码可构建但历史核心的精确来源存在源码漂移，未在本会话被掩盖。** 构建基线以当前源码为准，不覆盖生产核心。
4. 量测内存：无 `/usr/bin/time`；Python `resource.getrusage(RUSAGE_CHILDREN).ru_maxrss` 一次运行得到整体峰值 `290,724 KB`（约 284 MiB，最大值来自 RetroArch 单 TU 编译阶段，非各步骤独立值）。链接耗时：RetroArch O2 单独链接阶段 <0.1 s（实测 wall 接近 0.0，精度 0.1 s）；nano_j2me/  VMRP 的总构建耗时主要来自编译。**FACT（方法限制已说明）**。

### 5.2 GCC 9 / Clang 19 构建矩阵（2026-12-17 历史记录：当时 BLOCKED；最新实测见 §12/§13）

| 工具链 | 构建环境 | 结果 | 具体原因（可复核） |
|---|---|---|---|
| GCC 9（extrowerk） | 本机交叉编译 | **BLOCKED / 未构建** | 仓库是构建脚本不是容器镜像；需要已安装官方 BBNDK + 主机编译器 + 下载源码，时间和所需组件在本会话不可得；无现成 `qcc` 替代驱动，现有构建脚本/CMake/Makefile 全部绑定 qcc。 |
| GCC 9（sw7ft/bb10-gcc9:latest） | Docker/Podman | **BLOCKED / 未构建** | `docker`、`podman`、`skopeo`、`crane` 均不存在；Docker Hub 访问 `curl` TLS reset/timeout，无法确认/拉取镜像；本地无缓存镜像或工具链。 |
| Clang 19（XIAZY） | Docker/Podman 或 GHCR 解包 | **BLOCKED / 未构建** | 无 docker/podman；GHCR 可查 manifest（amd64 digest `sha256:66e1ff0f…`，23 层约 2.19 GB 压缩），但 5 MiB range 测试约 15 s 仅 479,232 B（约 32 KB/s），完整拉取不可行；无本地缓存；未运行 `bb10-cc` / `bb10-toolchain-doctor` / `bb10-build`。 |

**不得把静态兼容性推断写成构建成功**：上述 B/C 行在最终对比表中全部标记未验证。

---

## 6. ELF / 代码生成 / 性能静态分析

### 6.1 QNX 构建产物静态对比（FACT）

- RetroArch 段大小（`readelf -S`，字节）：

| 优化 | `.text` | `.rodata` | `.data` | 文件总大小 |
|---|---:|---:|---:|---:|
| O0 | 1,824,304 | 399,280 | 7,364 | 2,541,838 |
| O2（基线） | 1,168,128 | 395,588 | 6,588 | 1,846,982 |
| O3 | 1,573,904 | 395,392 | 6,608 | 2,264,463 |
| Os | 1,066,440 | 375,005 | 6,588 | 1,725,866 |
| O2+flto | 1,168,080 | 395,588 | 6,588 | 1,846,990 |

- nano_j2me：`.text` 在 O0/O2/O3/Os/LTO 下分别为 1,347,724 / 812,128 / 1,129,108 / 704,064 / 813,092 B；`.rodata` 约 1.21–1.25 MB（大量字库/数据表），生产 O3 总大小 2,895,899 B，Os 总大小 2,483,843 B。**O3 生产核心与隔离重建逐字节一致**。
- VMRP：`.text` 分 O0/O2/O3/Os/LTO 为 72,476 / 41,084 / 47,364 / 38,292 / 40,956 B；`-O3` 反而比 `-O2` 代码大（47,364 vs 41,084），说明更高优化级不等于更小/必然更快。**注意当前源码 VMRP 产物不是生产 306,639 字节核心**。
- 所有 QNX 构建产物的动态依赖：RetroArch 13 项系统库与 RC 一致；nano/vmrp 仅 `libsocket.so.3/libm.so.2/libc.so.3`；UND 符号集合（RetroArch）在隔离 O2 与生产之间一致。`readelf -h` 显示所有产物均 ELF32/ARM/EABI5/soft-float ABI；前端 PIE `ET_DYN` 带 `Requesting program interpreter: /usr/lib/ldqnx.so.2`。
- 优化矩阵中 `-flto` 均成功；RetroArch 对象大小 2,329,172 B → 9,177,656 B 且出现 `.gnu.lto_*`；nano `flto` 中间对象明显变大并成功链接；VMRP LTO 链接产生 `DT_TEXTREL` 警告（与本 Makefile 链接方式一致，不是执行结论）。

### 6.2 nano_j2me 与 MRP 热点（静态）

- nano_j2me 生产核心符号表（`nm -S`）中最大代码函数包括 `nj_interp_run`（0x866c = 34,412 B，CLDC 1.1 字节码解释器主循环）、`sw_tri_band`、`mp3_frame`、`nj_jpeg_decode`、`h263_decode_mb`、`nj_amr_decode_frame`、`jr_setup` 等；运行路径由 VM 解释器 + 软件图形/音频编解码 + `nj_port_libretro.c`（5,106 行）的帧输出/音频回调组成。源码显示解释器支持可选 computed-goto 线程化分发，但 **qcc 构建的 `NJ_THREADED_DISPATCH=0`（Ninja defines 实测为 0）**，当前走便携 switch 回退路径。源码中已提供 `NJ_LIBRETRO_PROFILE_TIMING` 诊断选项可供后续设备侧 profiling 使用。
- VMRP 生产核心热点为 `mj_render`、`retro_run`、`retro_load_game`、`vmrp_audio_play`、`mj_load`、`parse_value` 及 native ARM 后端；其 `backend_native_arm.c` 使用 ARM guest 直接执行/信号与 `ucontext` 保存恢复寄存器（`uc_mcontext.cpu.gpr[]`），`backend_native_arm.S` 为手写 ARM 汇编上下文切换。任何编译器迁移都必须验证该后端信号/异常/寄存器行为，不能仅看普通 C ABI。
- 运行时性能**无本会话设备实测/无可复现微基准结果**：无 Q10 连接；QNX ELF 不能在主机直接运行，无交叉仿真器。**不得把 GCC9/Clang19 更新版本当作性能提升证明**；Q10 240×320 JAR 卡顿可能来自解释器分发、软件像素渲染/缩放、音频同步/解码或调度，需先用 `NJ_LIBRETRO_PROFILE_TIMING`/设备 profiling 定位。优化矩阵仅证明三组件在 QNX GCC 4.6.3 下所有优化级/`-flto` 均可成功构建及其静态体积差异。

---

## 7. Docker 构建体系评估（2026-12-17 历史调查；镜像实测与 LLD 链接结果见 §12/§13）

| 维度 | Docker GCC 9（extrowerk + sw7ft） | XIAZY Clang 19 |
|---|---|---|
| 仓库/文件基础 | extrowerk 仅 shell 构建脚本（无 Dockerfile）；sw7ft 只有 BerryCore 内 `Docker-Container/README.md` 描述，未见公开 Dockerfile/CI/tag/digest | GitHub 完整仓库：`Dockerfile` 多阶段、`docker-bake.hcl`、`bb10-cc`、CMake toolchain、selftest、ROOT/Cascades packager |
| SDK/镜像获取 | 需要用户自备官方 BBNDK 安装包；sw7ft 镜像文档要求容器内手动解压归档，且 `bb10-ndk` 为私有需凭据；Docker Hub 本机网络无法验证 | 镜像构建直接下载固定 SHA256 的 Linux host 打包工具、10.3.1.995 target 载荷、Binutils 2.45 源码、LLVM compiler-rt 源码，Dockerfile 可审计；但依赖 archive.org/wayback 文章 URL 可达性 |
| 编译器/工具链固定 | extrowerk 源码固定 gcc 9.3.0/binutils 2.35，但主机环境/BBNDK 版本未容器化；sw7ft 镜像 tag/digest/内容未验证 | Dockerfile 固定 `BINUTILS_VERSION=2.45`、`LLVM_VERSION=19.1.7`（clang 断言 major 19）；GHCR manifest 有 amd64/arm64；可固定 `@sha256:66e1ff0f…`（index digest 需按平台） |
| sysroot/ABI | 复制 BBNDK `10.3.1.995` 头/库并按脚本 patch 到自建 `qnx800`；C++/Cascades 限制明确 | 10.3.1.995 target 头/库+Cascades/Qt4；compiler-rt 为 ARMv7/VFPv3-D16/softfp/PIC，自带 ABI selftest；包装器 `bb10-cc` 无 qcc |
| 本项目接入成本 | 需把 RetroArch 单 TU 脚本、nano CMake 的 `qcc -V...`、MRP Makefile 的 `CC`/`QNX_FLAGS`、sysroot 路径全部改到新前缀；未验证 | 需把 `qcc` 驱动/CMake 工具链替换成 `bb10-cc`；现有脚本中 `-Vgcc_ntoarmv7le`、`-pie` 等 qcc/ld 行为需核对（`bb10-cc` 忽略 `-pie`）；BAR repack Python 可在容器中跑但镜像不含 `blackberry-barchecker`、本项目资产；未实际执行 |
| 打包/签名 | 旧 `bin/*` 脚本需外部 Java 工具；无容器内打包完整性说明 | 镜像含 nativepackager/deploy/signer/debugtokenrequest + JRE；`bb10-build` 只面向 CMake+descriptor 的 unsigned dev BAR，不等于本项目定制 repack 流程 |
| 缓存/CI/可复现性 | 无可复现 CI；脚本硬编码 Haiku 路径 `/Data/Port/BB10`、`HOST_CPU_COUNT=4`，依赖主机工具链和下载源码；2021 后未更新 | GitHub Actions 构建 amd64/arm64 并推 GHCR，带 sha/标签；digest 固定支持；Docker layer cache；构建脚本含 selftest (doctor) 在镜像构建时运行（未由本会话执行） |
| 维护成本 | 高：两套来源（didacticode/extrowerk、BerryCore/sw7ft）、无清晰公开 Dockerfile/registry 不可验证、QNX 专有文件分发限制、C++ 限制 | 中：单仓库、CI、多阶段、selftest、文档完整；但仍是社区个人项目（15 stars，2026 年新建）、Debian trixie/QNX armnto 适配需长期跟踪，当前本机无 Docker 无法实际试跑 |

**统一 Docker 结论**：现阶段不是必需；若为了可复现/CI 建立项目自有环境，XIAZY 的设计最值得参考/隔离实验，但不能直接当作已验证生产构建环境。GCC 9 没有可审计的现成统一容器证据，工程风险显著更高。

---

## 8. 混合工具链分析

- **架构事实**：RetroArch 为单 TU 可执行（PIE），nano_j2me/VMRP 为独立 `.so` 动态核心，通过 libretro v1 C API `dlopen`/符号查找；三者均 C 语言，无 C++ 异常/RTTI；动态依赖都收敛到 QNX `libc.so.3/libm.so.2/libsocket.so.3` 及前端额外系统库，无外部 C++ runtime。**FACT（源码/NEEDED/构建脚本）**。
- **可能兼容因素**：所有目标均是 ARMv7/EABI5/softfp；libretro 回调为 C 函数指针/结构体；QNX 官方前端和核心已是同一 ABI 但前端启用 NEON、核心默认 VFPv3-D16 仍可共存，说明跨编译选项的 softfp 调用边界本身可行（该共存已生产验证，非跨编译器证明）。
- **未消除风险（禁止据此推荐）**：
  1. 不同编译器 runtime helper 来源不同：QNX 用 GCC 4.6 libgcc/QNX libc 的 `__aeabi_*`，XIAZY Clang 依赖静态 `libclang_rt.builtins-armv7.a`，GCC9 依赖其 libgcc；若共享库/静态链接组件互相传 64 位除法/浮点辅助/内存函数，可能链接解析冲突或行为差异；本会话无跨工具链产物可测。
  2. TLS/emulated TLS、atomic builtins、stack protector guard（QNX libc `__stack_chk_guard` 与 GCC/Clang 默认）和 `.init_array`/ctor 布局在不同编译器下可能不同；源码虽核到少量 `__thread/__sync`，仍需实际链接检查。
  3. 链接器不同（QNX ld 2.24 vs XIAZY GNU ld 2.45）对 PIE、重定位、`armnto` 布局、`DT_TEXTREL` 等影响未验证；`bb10-cc` 对 `-pie` 处理与本项目 PIE 产物要求需核对。
  4. 不同编译器生成的结构体布局/枚举/wchar 规则静态看起来一致（XIAZY selftest 检查 4 字节 enum/wchar、8 字节对齐、softfp），但没有跨编译器 `.so` 与前端真机装载测试。
- **结论**：混合构建只是在理论上可能，**在本会话证据下不得推荐**。若未来探索，必须按“每个动态核心独立开关 + 静态符号/ABI 差分 + 设备验证回滚”的独立候选流程，而不是生产默认。

---

## 9. 最终对比表（2026-12-17 初版；2026-12-18 实测更新见 §12/§13，以下仅保留历史结构）

| 评价维度 | QNX 官方（GCC 4.6.3） | Docker GCC 9 | XIAZY Clang 19 |
|---|---|---|---|
| BB10 ABI 兼容性 | **已验证**：ELF32 ARM EABI5 softfp；生产前端/核心运行历史；ABI 属性、NEEDED、符号已核对 | **未验证/阻塞**；静态脚本指向 BBNDK 10.3.1.995 + GCC9 9.3.0，但无可用工具链/构建 | **未验证/阻塞**；Dockerfile/镜像元数据存在，compiler-rt 目标 ARMv7/VFPv3-D16/softfp 设计合理，但镜像未拉取/未运行，bb10-cc 无 qcc |
| RetroArch 构建 | **PASS**：独立目录 `-O0/O2/O3/Os/flto` 均成功；O2 与生产仅 `.strtab` 路径差异（57 B）；UND/段一致 | **未执行** | **未执行**（需改 qcc 驱动/脚本） |
| nano_j2me 构建 | **PASS**：全 5 档成功；**O3 与生产核心 SHA256 完全一致** | **未执行** | **未执行**（潜在移植成本最低，C99/CMake/无 asm） |
| MRP/VMRP 构建 | **PASS（全 5 档）**；但当前源码 O2 产物 `311,359 B` 与历史生产核 `306,639 B` 存在已记录的源码漂移（`sigaddset/strrchr`，`d0568ad` 更新晚于核心） | **未执行** | **未执行**；native ARM 汇编 + 信号/ucontext 后端风险最高 |
| 第三方依赖 | **已验证**：13 项系统 NEEDED 与 RC 一致；nano/vmrp 仅 socket/m/c；本地 sysroot 完整 | **未验证**：extrowerk 复制/patch BBNDK 头库路径复杂；无镜像 | **未验证**：镜像复用 10.3.1.995 target sysroot，理论上同源但未链接实测 |
| 运行性能 | **未验证（无设备基准）**；仅完成静态体积/反汇编/构建矩阵；生产 nano O3、RA O2、MRP O2；不能凭优化级推断速度 | **未验证** | **未验证** |
| 产物体积 | 已实测（§6.1）：RA O2 1,846,982 B、O3 2,264,463 B、Os 1,725,866 B；nano O3 2,895,899 B、Os 2,483,843 B、O2 2,597,542 B；VMRP O2 311,359 B、Os 292,595 B | **未验证** | **未验证** |
| BAR 打包 | 已验证生产 repack/校验流程；本地 Python repack 与 barchecker 工作流已有证据（历史验证） | **未验证**（仓库无完整 Docker 打包流程） | 镜像文档/Dockerfile 含打包/签名工具，但未运行，且与本项目 repack 流程不同 |
| Docker 完整性 | 不适用（本机原生工具链） | **未验证**（无 Dockerfile/公开镜像可查；文档不一致） | **仓库/Dockerfile/CI/GHCR 元数据 FACT**；实际容器运行 **BLOCKED** |
| 可复现性 | **已验证**：nano 字节一致，RA 仅路径 `.strtab`；MRP 当前源码漂移已记录；固定本地工具链 | **低/未验证**：脚本依赖主机环境/BBNDK 安装、硬编码路径、2021 后无更新、无 CI | **潜在好（Dockerfile 固定 hash/多阶段/CI）但本会话未拉取验证**；依赖外部归档 URL 可用性 |
| 维护成本 | **低**：现有项目构建脚本/工具链/证据完整，仅 GCC 4.6 较旧 | **高**：资料分散、脚本老化、无容器标准化、C++ 限制明确 | **中**：单仓库/CI/文档活跃但社区小众；需要适配 qcc 构建脚本并验证 QNX 特殊后端；当前环境无法拉取镜像 |

### 明确回答 8 个问题

1. **是否继续使用 QNX 官方工具链？**  
   **是。** 它是唯一在本会话中实际完成三组件全优化矩阵构建、ABI/依赖/符号核验并保持现有生产构建可复现的方案。保留 GCC 4.6.3 生产构建。

2. **GCC 9 是否值得迁移？**  
   **目前不值得。** 公开资料只有 `extrowerk/bb10-gcc9` 的非容器构建脚本；`sw7ft/bb10-gcc9:latest` 无法在本机网络/无 Docker 环境核实或获取，无法确认镜像真实内容、可复现性和 BAR 能力。其风险/适配成本高于当前可验证收益。

3. **XIAZY Clang 19 是否值得迁移？**  
   **目前不值得直接迁移生产，但值得作为后续独立实验候选。** 仓库和 GHCR 镜像架构最完整（固定版本/CI/selftest/打包工具齐全），但本会话未实际拉取/运行/编译；且它没有 qcc，现有脚本必须改造，`-pie`、compiler-rt、ARM 汇编、ucontext 行为都未在本项目验证。

4. **是否有必要建立统一 Docker 构建环境？**  
   **现阶段不必要。** 当前本地 QNX 构建已能复现；如果未来要做 CI 或隔离第三方实验，优先基于已核实的 XIAZY 仓库/Dockerfile 思路建立项目自有固定镜像（含本项目脚本、依赖与校验），而不是替换现有生产流程。GCC 9 目前不存在可审计的统一 Docker 基线。

5. **是否适合混合工具链？**  
   **当前证据不足以支持混合，不推荐。** 三组件都是 C 且动态核心 libretro ABI 简单，但跨编译器 runtime helper、TLS、stack protector、链接器 PIE/重定位与 ucontext/信号行为未验证；不得凭“都是 ARM ELF”推断可混用。若未来实验，需独立候选 + 静态差分 + 设备验证与回滚。

6. **哪些组件最值得优先尝试迁移？**  
   未来确需编译器实验时：**nano_j2me 优先**（性能痛点、干净 C99/CMake、无手写 asm、可量化）；**RetroArch 次之**（单 TU 构建成熟但 C 代码老、NEON asm/宏多、需适配驱动）；**VMRP 最后**（手写 ARM 汇编、信号/ucontext 动态执行后端风险最高）。前提是先做设备侧性能 profiling。

7. **哪套方案综合风险最低、维护成本最低？**  
   **QNX 官方工具链。** 已验证、无 Docker/网络依赖、现有维护证据完整；GCC 9 风险与维护成本最高；XIAZY Clang 19 居中但迁移与未验证运行时风险高于现有。

8. **哪套方案最有可能改善 Q10 上的运行性能？**  
   **没有足够证据判定任何一套优于另一套。** 理论上更新编译器可能改善 `nj_interp_run` 等热点代码质量，但本会话没有设备性能测试、没有 GCC9/Clang19 产物，且 JAR 慢也可能来自渲染/音频/调度；不能预设换编译器即可解决。首先应使用现有 `NJ_LIBRETRO_PROFILE_TIMING`/设备 profiling 定位瓶颈，再在独立目录针对热点做相同源码的编译器 A/B 实测。

### 推荐分阶段路线

- **阶段 0（现在）**：保持 QNX 官方生产构建与 RC 回滚基线不变；保留现有构建矩阵/证据；对 Q10 卡顿做设备侧 profiling（先确认瓶颈组件与阶段，不动生产配置）。
- **阶段 1（可选离线实验）**：若要做工具链研究，建立真正可用的容器环境后，先以 **XIAZY 镜像固定 digest** 尝试 **nano_j2me**（复制源码、独立输出目录、禁用修改现有源码）编译/静态比对；必须记录其 compiler-rt/无 qcc 适配；不要覆盖生产产物。
- **阶段 2（仅当阶段 1 构建+静态 ABI 通过）**：同一源码在 QNX/GCC9/Clang19 间做可复现微基准与设备侧 A/B/C 回归，保留 QNX RC 回滚；未通过设备验证前不升级基线。
- **不建议**：直接把 GCC9/Clang19 或混合构建投入当前生产；在缺少完整 Docker 镜像和实际编译证据前为外部镜像背书。

---

## 10. 关键证据与复现路径

所有本会话新产物在 `ra136-adapt/work/toolchain-compare-20261217/`（被 `.gitignore` 忽略，不提交）：

- `scripts/qnx_matrix.sh`：三组件 × 优化矩阵隔离构建脚本（不写生产目录/不改源码）
- `scripts/qcc_opt.py`：VMRP Makefile 的优化参数实验包装器
- `results.tsv`、`results-memory.json`：大小/SHA256/耗时/返回状态记录
- `logs/`：`ra-*.log`、`nano-*.log`、`vmrp-*.log`、`flto-probe.log`、`toolchain-checks.txt`
- `build/ra-*`、`build/nano-*`、`build/vmrp-*`：隔离实验产物（未覆盖生产）
- `evidence/`：`xiazy-manifest.json`、`xiazy-amd64-manifest.json`、`xiazy-config.json`、`xiazy-Dockerfile`、`xiazy-bb10-cc`、`xiazy-README.md`、`extrowerk-README.txt`、`extrowerk-env.sh`

本会话实际执行顺序（可按需重跑，均需本地环境且不改生产）：

```sh
# 只读基线核对
git -C $PROJECT_ROOT rev-parse --abbrev-ref HEAD
git -C $PROJECT_ROOT rev-parse HEAD
git -C $PROJECT_ROOT status --porcelain

# QNX 优化矩阵（隔离目录；sh 运行，勿用 zsh 处理变量分词）
sh ra136-adapt/work/toolchain-compare-20261217/scripts/qnx_matrix.sh retroarch
sh ra136-adapt/work/toolchain-compare-20261217/scripts/qnx_matrix.sh nano_j2me
sh ra136-adapt/work/toolchain-compare-20261217/scripts/qnx_matrix.sh vmrp

# 预期观察（本会话 FACT）
# - retroarch/nano_j2me/vmrp 的 O0/O2/O3/Os/flto 全部 status=OK
# - nano_j2me O3 产物 sha256 = 98872a93e1ec13924e9d5b90bdba690f2a0c770a66b6a47b8628fc30930fe7dd
# - retroarch O2 产物与生产 release-lfs64 仅 .strtab 路径长度不同
```

未执行、需环境/授权后才能补的项目：

- 拉取/运行 `ghcr.io/xiazy/blackberry10-toolchain@sha256:…` 做 `bb10-toolchain-doctor`、`bb10-cc` 编译 RetroArch/nano/VMRP、BAR 打包与安装验证；
- 获取 `sw7ft/bb10-gcc9` 镜像或从 extrowerk 脚本构建 GCC 9.3.0 工具链，核实其真实版本/补丁/镜像 tag；
- Q10 设备运行性能 profiling 与 GCC9/Clang19 产物的 A/B/C 回归（本会话未连接设备）；
- 18 个预置核心源码缺失，无法纳入三工具链重建矩阵。

---

## 11. 未验证事项与风险清单（2026-12-17 初版；其中 GCC9/Clang19 构建项已由 §12/§13 更新，其余设备/性能项仍有效）

| 项目 | 状态 |
|---|---|
| GCC 9 Docker 镜像存在性/tag/实际编译器版本/完整构建 | **已由 §12 更新**：镜像已导入/解压并实测（GCC 9.3.0/ld 2.35）；生产 C99 配置失败，`-std=gnu11` 绕过可编译；**GCC9 已正式放弃**（历史记录中“暂停”仅指当时状态，不恢复/不使用） |
| Clang 19 镜像实际运行、`bb10-cc` 兼容性、全组件编译/链接/ABI 实测 | **已由 §12/§13 更新**：镜像运行通过 doctor；三组件编译成功；GNU ld 2.45 链接产物 barchecker 失败；LLD 19 链接产物（最小/RetroArch/BAR）barchecker rc=0；未设备验证 |
| Clang 19 精确版本 19.1.7 的镜像内运行时验证 | **已由 §12 更新**：镜像内 `clang --version` 实测 `Debian clang version 19.1.7 (3+b1)` |
| GCC9/Clang19 产物运行性能/体积/警告 | 构建体积/警告已记录于 §12/§13；**运行性能未验证**（无设备测试） |
| Q10 上 JAR 慢的性能瓶颈归因 | **未验证**；仅静态代码分析，无设备 profiling |
| Q10 设备实际测试（任何工具链） | 本会话**未连接设备**，不重复历史结果 |
| 混合工具链运行时兼容性（TLS/compiler-rt/ucontext/链接器） | **未验证**，不推荐 |
| 18 个预置核心的源码与编译器来源 | 工作区缺失源码，**UNVERIFIED** |
| 当前 VMRP 源码 vs 历史生产核心 306,639 B 的精确差异（仅发现 `sigaddset`/`strrchr` 符号与时间漂移） | **FACT 已记录差异，根因未完全归因** |
| 当前源码 QNX 编译内存的逐步骤峰值 | 仅整体 child maxrss 284 MiB；**未使用 `/usr/bin/time`（系统无）** |
| 本会话任何 Git commit/生产改动 | 无（工作区既有未提交改动未触碰；报告与实验目录未提交） |

---

## 12. 2026-12-18 更新：Docker 配置、两个镜像实测与构建结果

### 12.1 本机 Docker 环境（FACT）

- `docker --version`：Docker version 29.10.2, build 57d3ebd50e；安装后服务初始为 disabled/inactive，已 `systemctl enable --now docker`。
- 已写 `/etc/docker/daemon.json`（`registry-mirrors`：`https://docker.m.daocloud.io`、`https://docker.1ms.run`、`https://docker.1panel.live`、`https://docker.xuanyuan.me`）。
- 已写 `/etc/systemd/system/docker.service.d/http-proxy.conf`：
  `HTTP_PROXY` / `HTTPS_PROXY` / `ALL_PROXY` = `socks5h://192.168.123.6:1080`，`NO_PROXY=localhost,127.0.0.1,::1`；`docker info` 实测显示 proxy 与 mirrors 生效。
- 限制：Docker bridge 网络在本机报 `failed to add the host <=> sandbox veth pair interfaces: operation not supported`；因此测试使用 `--network host`（doctor）或 `--network none`（本地构建），不使用 bridge。
- 镜像获取：daemon `docker pull` 经 SOCKS5 出现停滞；改为自写 `scripts/oci_fetch.py` 通过 SOCKS5 并行 range 下载并校验每层 sha256，生成 OCI layout 后用 `ctr -n moby images import --snapshotter overlayfs` 导入（Docker 与 containerd namespace `moby` 共享）。已成功导入两个镜像，`docker images` 可见。
- 镜像来源核实：
  - `ghcr.io/xiazy/blackberry10-toolchain:latest`：manifest index 含 amd64/arm64；amd64 manifest digest `sha256:66e1ff0f8d994bf560ba7dd180c2bef9e595b3fde2a97dd45e6f809ee1ee5feb`，image config created 2026-10-11；Docker 显示 disk 6.35GB / content 2.19GB。
  - `sw7ft/bb10-gcc9:latest`：manifest digest `sha256:1b58f0b066986eee6a60ff10454bf549de83b6f31e31916e237767704649c853`（2025-10-26）；architecture `386`；Docker 显示 disk 14.3GB / content 5.6GB。镜像内 `/root/toolchain-gcc9-archive/` 含 8 个未解压归档（约 1.6GB 压缩），按 `EXTRACTION_GUIDE.md` 解压到实验目录后共 3.2GB；镜像本身还预装 Momentics/BBNDK 10.3.1.995 + Eclipse，不是开箱即用的 GCC9 环境（需先手动解压并 source env.sh）。

### 12.2 XIAZY Clang 19 实测（FACT）

| 项 | 结果 |
|---|---|
| `bb10-toolchain-doctor` | **rc=0**，输出 `Debian clang version 19.1.7 (3+b1)`、`GNU ld (GNU Binutils) 2.45`、`qcc: absent`、Qt 4.8.6、self-test / bb10-cc C/C++ / qnx65 selftest 全部通过；日志 `docker/logs/xiazy-doctor.log` |
| 工具清单 | clang 19.1.7；ld/as/ar 2.45；cmake 3.31.6；make 4.4.1；python 3.13.5；`qcc` 不存在；`ninja` 不存在；`blackberry-nativepackager` 存在；`blackberry-barchecker` 不存在（日志 `xiazy-tools.log`） |
| 包装器适配 | 现有构建脚本使用 qcc 的 `-Vgcc_ntoarmv7le`；实验使用 `scripts/bb10_cc_exp.py` 仅剥离该选项后调用镜像 `/usr/local/bin/bb10-cc`。未修改镜像与项目源码。 |
| RetroArch 构建 | **PASS（编译+链接 rc=0）**，保持全部生产宏及 `-D_FILE_OFFSET_BITS=64`、`-O2` 等；输出 2,071,880 B，sha256 `7213643e2c73f619220e0670759c2521067caf243510217e66396edf717f0477`；仅 1 条警告（`qnx_input.c` tautological pointer compare）；日志 `xiazy-ra.log` |
| RetroArch ELF/ABI | **ELF32 ARM EABI5 softfp，但 `Type: EXEC (Executable file)`（非 PIE DYN）**；13 项 NEEDED 与生产一致；UND 305（生产 QNX 310），差异含 `atexit/exp2f/sprintf` vs `errno/llroundf/lroundf/opterr/optind/__snprintf_chk/__sprintf_chk/sqrtf` 等（详见 UND diff）；无 `GNU_RELRO` |
| nano_j2me 构建 | **PASS（rc=0）**；实验工具链文件 `scripts/bb10-xiazy.cmake`（QNX 平台 + `-lc` 标准库，因 `bb10-cc -shared` 不自动加 `-lc`）；CMake 3.31.6 用 Unix Makefiles（镜像无 ninja）；输出 3,593,112 B，sha256 `60fb2f744b11252751df6f9fdecde11b5544a6b686258e1621ac16452de657ce`；日志 `xiazy-nano5.log`（成功构建，无 error） |
| nano_j2me ELF/ABI | ELF32 ARM EABI5 softfp、`Type: DYN`；NEEDED 仅 `libsocket.so.3/libm.so.2/libc.so.3`；UND 113（与 QNX 相同数量，差异见 §12.4）；无 `GNU_RELRO` |
| VMRP 构建 | **PASS（rc=0）**；使用 `scripts/bb10_cc_exp.py` 包装 `Makefile.qnx.native`，并显式 `LDLIBS="-lsocket -lm -lc"`（因 `bb10-cc -shared` 不加 libc）；输出 376,856 B，sha256 `f7aaaee3cc55f5d60420fd20c202e17688f42838f22dc60455a4803e20db1088`；72 warning lines / 0 error；日志 `xiazy-vmrp.log` |
| VMRP ELF/ABI | ELF32 ARM EABI5 softfp、DYN（含 debug_info）；NEEDED 仅 socket/m/c；UND 102（当前源码含 `sigaddset`，与历史生产核的源码漂移一致） |
| BAR 打包 | 容器内 `repack-bar-frontend.py` **rc=0**，生成 `docker/xiazy/bar/RetroArch-1_3_6_3-ES2-XIAZY-clang19-20261218.bar` 84,024,606 B，sha256 `5b0a30a95e585c8181a6adf5a9ea69974cf11505a4e2a6cd57741f98b87c89d3` |
| `blackberry-barchecker` | **FAIL rc=1**：`ERROR: ... PIE - binary file is not position independent...` 和 `ERROR: ... RELRO - binary file is not compiled with RELRO...`。尝试加 `-Wl,-pie -Wl,-z,relro`：ld 日志 `warning: -z relro ignored`，输出仍为 `EXEC`、无 `GNU_RELRO`；加 `-pie` 参数会被 `bb10-cc` 链接解析器忽略（不传给 ld）；`-Wl,-pie` 传入后仍无法生成 DYN PIE（armnto ld 2.45 行为） |

### 12.3 GCC 9（sw7ft/bb10-gcc9）实测（FACT）

| 项 | 结果 |
|---|---|
| 镜像内工具 | GCC `arm-blackberry-qnx8eabi-gcc (GCC) 9.3.0`；`GNU ld (GNU Binutils) 2.35`；cmake **3.5.1**；make 4.1；python 3.5.2；`ninja` 缺失；`blackberry-nativepackager`/`blackberry-barchecker` 存在（`/root/qnx800/bin`）；日志 `sw7ft-tools.log` |
| 工具链解压 | 按镜像内文档解压 `qnx800_toolchain`/`bbndk_target`/`bbndk_host`/`gcc9_build`/`environment_and_docs` 到实验目录 `docker/sw7ft/root`（3.2GB）；`source bb10-gcc9/env.sh` 后 gcc 9.3.0/ld 2.35/g++ 9.3.0 可运行（`sw7ft-versions.log`） |
| 生产配置 `-std=gnu99` 测试 | **FAIL**：RetroArch 编译产生 **168 条 error**（首个：`UINT16_C(0xFFFF)`/`UINT32_C(0xFFFFFFFF)` 未定义/initializer not constant，`input_defines.h`）；VMRP `bridge.c:128/133: 'UINT32_MAX' undeclared`；nano 因镜像 CMake 3.5.1 `< 3.16` 直接配置失败，且严格 C99 host 测试报 `SIZE_MAX`/`UINT32_MAX`/`UINT16_MAX` undeclared |
| 根因 | 镜像内 patched `/root/qnx800/include/stdint.h` 与原始 BBNDK 不同：新增的 `#if (__cplusplus<201103) || (__STDC_VERSION__<201112L)` 分支使 C99 模式跳过 `INT*_C/UINT*_C` 以及 `UINT32_MAX` 等限制宏；`-std=gnu11` 下宏恢复（probe 验证通过）。这是 GCC9 镜像的头文件缺陷，不是源码错误 |
| 诊断性绕过 `-std=gnu11` | **三组件均编译链接成功（非当前生产标准配置）**：RetroArch（容器内）1,886,932 B，sha256 `67aaf5649824074f0216c8bd266c83653b7c0239382aa872490b31a3f7216916`，ELF32 ARM EABI5 `Type: DYN`（PIE），NEEDED 13 项 + **额外 `libgcc_s.so.1`**，UND 313，无 `GNU_RELRO`；nano（host CMake 3.31 + 解压的 GCC9 + 包装器）3,028,204 B，sha256 `6b165cfd2c453d6abfc0aefab2ecaeeaf9dd8b6a9e130e02b47021e9d8183e1b`，DYN，NEEDED 仅 socket/m/c，UND 114，无 `GNU_RELRO`；VMRP（host make + 包装器）471,592 B，sha256 `7f96b8a828a7b607c165b2d202d58723b7e47e2645026722076bd02d46eb4514`，DYN，NEEDED 仅 socket/m/c，UND 101，无 `GNU_RELRO`；日志 `sw7ft-ra-gnu11.log`、`sw7ft-nano-host-build.log`、`sw7ft-vmrp-gnu11.log` |
| GCC9 镜像 CMake 限制 | 镜像 CMake 3.5.1 报 `CMake 3.16 or higher is required`，无法按原 CMake 流程配置 nano_j2me；nano 成功产物是用主机 CMake 3.31 驱动同一解压 GCC9 工具链得到（且已用 `-std=gnu11` 绕过），非镜像内完整构建；镜像无 ninja |
| BAR 打包 | 容器内 `repack-bar-frontend.py` **rc=0**，生成 `docker/sw7ft/bar/RetroArch-1_3_6_3-ES2-GCC9-gnu11-20261218.bar` 84,008,858 B，sha256 `26a47dc76bfb831d5c1a8acc477486930447c1f55fe944281b0b6a2395cc0014` |
| `blackberry-barchecker` | **FAIL rc=1**：`ERROR: ... RELRO - binary file is not compiled with RELRO. Compile with -Wl,-z,relro linker option`（PIE 检查通过，ELF 是 DYN）；尝试 `-Wl,-z,relro` 时 GCC9 ld 2.35 报 `warning: -z relro ignored`，无法生成 `GNU_RELRO` |

### 12.4 三工具链产物对照（FACT，仅本会话实际构建）

| 组件/工具链 | 构建结果 | 大小(B) | ELF Type | NEEDED 差异 | GNU_RELRO | UND 数 | barchecker |
|---|---|---:|---|---|---|---:|---|
| RetroArch / QNX 生产基线 | 既有/隔离重建 PASS | 1,846,925 | DYN (PIE) | 13 项基线 | 有 | 310 | 通过（历史） |
| RetroArch / XIAZY Clang19 | 编译+链接 PASS | 2,071,880 | **EXEC** | 13 项一致 | **无** | 305 | **FAIL（PIE+RELRO）** |
| RetroArch / GCC9（gnu11 绕过） | 编译+链接 PASS | 1,886,932 | DYN (PIE) | 13 项 + **libgcc_s.so.1** | **无** | 313 | **FAIL（RELRO）** |
| nano_j2me / QNX 生产基线 | O3 字节一致 PASS | 2,895,899 | DYN | socket/m/c | 有 | 113 | 不单独校验 |
| nano_j2me / XIAZY Clang19 | 编译+链接 PASS | 3,593,112 | DYN | socket/m/c | 无 | 113 | — |
| nano_j2me / GCC9（gnu11 绕过，主机 CMake） | 编译+链接 PASS | 3,028,204 | DYN | socket/m/c | 无 | 114 | — |
| VMRP / QNX 生产基线 | 当前源码 O2 PASS（与历史核源码漂移） | 306,639（历史）/311,359（当前源码） | DYN | socket/m/c | 有 | 104 | 不单独校验 |
| VMRP / XIAZY Clang19 | 编译+链接 PASS | 376,856 | DYN | socket/m/c | 无 | 102 | — |
| VMRP / GCC9（gnu11 绕过） | 编译+链接 PASS | 471,592 | DYN | socket/m/c | 无 | 101 | — |

**UND 差异要点（FACT）**：
- RetroArch：QNX 310 vs XIAZY 305 vs GCC9 313。XIAZY 少/多符号包括 `errno/llroundf/lroundf/opterr/optind/__snprintf_chk/__sprintf_chk/sqrtf` vs `atexit/exp2f/sprintf`；GCC9 多 `isalnum/isalpha/isblank/isgraph/isprint/isspace/tolower/toupper`、少 `_Ctype/_Tolotab/_Touptab`，另多 `libgcc_s.so.1`。这些是编译器/头文件/fortify/优化差异，**不是等价二进制**，设备运行兼容性未验证。
- nano：QNX 113 / XIAZY 113 / GCC9 114；QNX 用 `__aeabi_idiv0/ldiv0/__gnu_uldivmod_helper`，XIAZY 用 `__aeabi_idiv/idivmod/uldivmod`，GCC9 多 `__memcpy_chk/__memmove_chk/__memset_chk/__snprintf_chk/__vsnprintf_chk`、少 `__stack_chk_fail/guard` 等；均仅依赖 socket/m/c（GCC9 未动态依赖 libgcc_s，XIAZY 静态 compiler-rt builtins 未出现在 NEEDED）。
- VMRP：当前源码构建均包含 `sigaddset`（与历史生产核 `93f7635a` 的源码漂移），故与 QNX 历史核心的 UND diff 含 `sigaddset/strrchr`；GCC9 另有 `__aeabi_ldivmod/__snprintf_chk/__sprintf_chk/isgraph` 等差异。

### 12.5 结论更新（与 §0/§9 的差异）

- 两个 Docker 镜像**真实存在且已实际构建**，不再是 BLOCKED；但：
  - **XIAZY Clang 19**：工具链/镜像最完整，三组件能编译；但当前 `bb10-cc` + GNU ld 2.45 armnto 产出**非 PIE、无 RELRO**，无法通过 BB10 官方 `blackberry-barchecker`，不能生成可安装验证的正式 BAR；还缺 ninja/barchecker（非关键，barchecker 可用主机 NDK 工具）。
  - **GCC 9**：需要先解压镜像内归档；当前配置下 **C99/GNU99 编译失败**（镜像 patched QNX stdint.h 缺陷），必须改 `-std=gnu11` 或修头文件；镜像 CMake 3.5.1 过旧（nano 需 ≥3.16）、无 ninja；绕过后的前端仍因 ld 不支持 RELRO 无法通过 barchecker，且多出 `libgcc_s.so.1` 依赖。维护成本/风险最高。
  - **QNX 官方**：仍是唯一无需修改标准/头文件/链接器即可生成通过 barchecker 的 PIE+RELRO 生产前端的方案。
- **§13 后续补充（2026-12-18）**：XIAZY 镜像内的 **LLD 19.1.7** 链接器可以绕过 GNU ld 2.45 armnto 的 PIE/RELRO 缺陷：最小程序、完整 RetroArch 及 repacked BAR 均通过 `blackberry-barchecker`（`-platformArchitecture armle-v7`，rc=0）。但 LLD 方案存在 `.ARM.attributes` 与 UND/段布局差异，且**未做设备运行验证**；GCC9 已正式放弃（历史记录中“暂停”仅指当时状态）；QNX 官方仍为唯一生产方案。
- **仍缺少 / 需用户确认的事项**：
  1. 是否授权我继续在**实验环境**修补两个 Docker 方案（不碰生产）：XIAZY 需修 `bb10-cc`/binutils 或改用可产生 PIE+RELRO 的链接方式（涉及工具链/镜像修改）；GCC9 需升级镜像 CMake/ninja、修 patched `stdint.h` 或接受 `-std=gnu11`、解决 RELRO 与 libgcc_s。若只保持现状，则两者结论为“可编译但不可作为生产 BAR”。
  2. 是否授权设备侧验证（本会话未连接 Q10；当前无任何 Docker 产物通过 barchecker，不建议安装；若后续修通 PIE/RELRO，仍需单独设备授权并保留 RC 回滚）。
  3. 是否需要我把本机 Docker 配置（daemon.json + systemd proxy drop-in）保留长期启用（当前已 enabled/active），或改回 disabled；以及是否需要将 Docker 镜像/OCI 缓存纳入归档（当前在 `ra136-adapt/work/toolchain-compare-20261217/docker/`，占用约 8GB+）。
  4. 是否需要项目自有 Dockerfile/CI（将修补后的构建脚本、GCC9/Clang 选择、QNX 工具链许可文件获取方式固定）；目前无签名密钥/debug token 需求（当前 BAR 为 unsigned dev 模式），若未来要正式签名需你提供签名密钥/令牌（本会话未涉及）。

### 12.6 本次 Docker 实验证据路径

- 脚本：`scripts/oci_fetch.py`、`scripts/bb10_cc_exp.py`、`scripts/bb10-xiazy.cmake`、`scripts/gcc9_cc_exp.sh`、`scripts/bb10-gcc9.cmake`、`scripts/gcc9_host_gcc.sh`、`scripts/gcc9_host_gcc_gnu11.sh`、`scripts/gcc9_cc_host_gnu11.sh`、`scripts/bb10-gcc9-host.cmake`、`scripts/bb10-gcc9-host-c99.cmake`
- 日志：`docker/logs/xiazy-{doctor,versions,tools,nano5,nano4,vmrp,ra,ra-pie,bar-repack,pie-probe}.log`；`docker/logs/sw7ft-{inspect,versions,tools,extract,probe,nano-cmake,nano-image-cmake,nano-host-cfg,nano-host-build,nano-c99-cfg,nano-c99-build,ra,ra-gnu11,ra-link,ra-relro-link,vmrp,vmrp-gnu11,bar-repack,bar-relro}.log`；`docker/logs/docker-config.txt`
- 产物：`docker/xiazy/build/{ra,nano-qnx,vmrp}`、`docker/xiazy/bar/`；`docker/sw7ft/build/{ra-gnu11,nano-gnu11,vmrp-gnu11,nano-c99}`、`docker/sw7ft/bar/`、`docker/sw7ft/root/`（解压工具链，3.2GB）
- 镜像 OCI 缓存：`docker/xiazy/oci/`、`docker/sw7ft/oci/`（每层 sha256 校验；未提交、未纳入生产）
- 未连接设备；未修改生产源码/脚本/RC；未提交 Git；报告与实验目录均未提交。

---

## 13. 2026-12-18 更新：XIAZY Clang 19 独立链接器实验（LLD 19 路线）

范围边界：**仅做 XIAZY Clang 19 的独立链接器实验**；GCC 9 暂停；设备验证未授权/暂停；不修改生产源码/构建脚本/RC；不连接 Q10；不做签名、安装或 BAR 提交；不绕过 barchecker。

### 13.1 本机 Docker 状态补充（FACT）

- 已执行 `sudo usermod -aG docker orange`；`getent group docker` 显示 `docker:x:964:orange`（新登录会话生效；本会话仍用 `sudo docker` 调用）。
- Docker 服务保持 enabled/active；`/etc/docker/daemon.json` 国内镜像配置与 `/etc/systemd/system/docker.service.d/http-proxy.conf` SOCKS5 配置保留；`docker pull` 经 daemon SOCKS5 仍不稳定（本轮实际采用并行 OCI 下载 + `ctr import`），**不把 `docker info` 显示代理视为拉取链路可靠**。
- 未删除实验产物/OCI 缓存；`sw7ft/root` 解压工具链仍保留待链接器实验收尾后再决定归档/清理。

### 13.2 GNU ld 2.45 armnto 的根因（FACT，源码级）

1. **`bb10-cc` 包装器**（`evidence/xiazy-bb10-cc`）：链接解析器中 `-pie` 不匹配任何特判，被归入 compile-only `cflags` 而**没有传给 ld**；`-Wl,-pie` 才会进入 `ld_args`。
2. 即使直接调用 GNU ld 2.45 并传 `-pie`，输出仍为 `ET_EXEC`；源码对比显示 stock `ld/emulparams/armnto.sh` 缺少 `GENERATE_PIE_SCRIPT=yes`（`armelf.sh` 有该行），因此默认脚本不是 PIE 脚本；传入 QNX ld 2.24 导出的 PIE 脚本 `linker-exp/qnx-pie.ld` 后，GNU ld 2.45 可输出 `ET_DYN` PIE（说明脚本缺失是 `-pie` 失效原因之一）。
3. `-z relro` 在 stock GNU ld 2.45 armnto 中被忽略：源码 `ld/emulparams/armnto.sh` 也缺少 `COMMONPAGESIZE`，而 `ld/emultempl/elf.em` / `armelf.em` 仅在 `if test -n "$COMMONPAGESIZE"` 时编译/接受 `-z relro`/`-z norelro` 选项并初始化 `link_info.relro`；因此即使加 QNX PIE 脚本得到 DYN PIE，仍无 `PT_GNU_RELRO`，barchecker 报 RELRO 失败。
4. QNX 官方 ld 2.24（本地 NDK）在同一最小对象上直接产出 `ET_DYN` + `/usr/lib/ldqnx.so.2` + `GNU_RELRO`（FACT，`/tmp/opencode/qnx-min-pie`）；生产 QNX 前端也有 `GNU_RELRO`，且生产 RetroArch 与 XIAZY GNU ld 前端**均无 `TEXTREL` 动态标记**（`readelf -dW` 实测；§14 更正此前 §13 的误记）。
5. 结论：**仅修 `bb10-cc` 包装器参数传递不足以解决**；需要修补 binutils `armnto` 链接仿真（至少 `GENERATE_PIE_SCRIPT=yes` 与 `COMMONPAGESIZE` 两处，本次只做源码分析，未重建 Binutils）或改用其它支持 PIE+RELRO 的链接器。

### 13.3 LLD 19 逐级验证（FACT，最小 → 完整 RetroArch）

镜像内 `/usr/bin/ld.lld` 为 Debian LLD 19.1.7；**不支持 `-m armnto`**（报 `unknown emulation: armnto`），使用 `-m armelf_linux_eabi` + QNX CRT/库/动态解释器完成链接。

| 阶段 | 命令/产物 | 结果 |
|---|---|---|
| 最小程序编译 | `bb10-cc -fPIE -c min.c -o min.o` | PASS（rc=0） |
| 最小程序 LLD 链接 | `ld.lld -m armelf_linux_eabi -pie -z relro -z notext --dynamic-linker /usr/lib/ldqnx.so.2 --hash-style=sysv -o min-lld-notext crt1.o crti.o min.o ... -lc libclang_rt.builtins-armv7.a crtn.o` | **PASS**：`linker-exp/min-lld-notext`，sha256 `e3d34229bc8c969d82ff4e3463cc6a595fc8a3c168ed8f3606fe045c4a53760c`；ELF32 ARM EABI5 softfp；`ET_DYN` PIE；解释器 `/usr/lib/ldqnx.so.2`；`GNU_RELRO` 存在；`FLAGS_1 PIE`；有 `TEXTREL`（QNX 生产前端无此标记，属 `-z notext` 产物差异，见 §14）；**barchecker rc=0**（默认与 `-platformArchitecture armle-v7` 均通过） |
| 完整 RetroArch 编译 | 保持生产宏/LFS64/`-O2`，用 `bb10_cc_exp.py` 编译 `griffin.c` 与 3 个 NEON `.S` | PASS（`RetroArch` 编译成功，1 条 warning，0 error） |
| 完整 RetroArch LLD 链接 | 同一批对象 + QNX `crt1.o/crti.o/crtn.o` + 生产 13 项库 + `libclang_rt.builtins-armv7.a`，命令见 `linker-exp/evidence/lld-link-commands.txt` | **PASS**：`docker/xiazy/build/ra/RetroArch-lld2`，2,244,420 B，sha256 `e5024fd88b113d5cb71782201c8ddb05cf43155f848ebafee634a2b284c13f7a`；`ET_DYN` PIE；解释器 `/usr/lib/ldqnx.so.2`；`GNU_RELRO` 存在；NEEDED 13 项与生产一致；UND 305（生产 310）；**barchecker rc=0**（`-platformArchitecture armle-v7` 通过） |
| BAR 重新打包 | 容器内 `repack-bar-frontend.py`（base RC BAR + `RetroArch-lld2`） | **PASS**：`docker/xiazy/bar-lld/RetroArch-1_3_6_3-ES2-XIAZY-clang19-lld-20261218.bar` 84,100,914 B，sha256 `4060d6941f163c79ba3643ebad65050ebceb8153a98562b258b545e80712633e`；**barchecker rc=0**（默认与 `-platformArchitecture armle-v7` 均通过） |
| 核心 LLD 链接 | `ld.lld -m armelf_linux_eabi -shared -z relro -z notext --hash-style=sysv ...` 链接 nano/VMRP | PASS：nano `nano_j2me_libretro-lld.so` sha256 `da30f881844c9768f0094c4905686388376d09e285fa55a85beaba0a70d05773`，VMRP `vmrp_libretro_qnx-lld.so` sha256 `e97216c61b2250dee16591593fadde658c69ea26d191126a5fef2f0b873b2af2`；两者 DYN、`GNU_RELRO` 存在、NEEDED 仍仅 socket/m/c |

**LLD 产物仍需注意的静态差异/风险（FACT，不构成设备通过）**：

- `.ARM.attributes`：QNX 生产前端与 XIAZY GNU-ld 前端显示 `Tag_FP_arch: VFPv3` + `Tag_Advanced_SIMD_arch: NEONv1`；LLD 输出仅显示 `Tag_FP_arch: VFPv3-D16`、无 NEONv1（`.ARM.attributes` 仅 0x1f 字节，疑似 LLD 未合并所有输入属性）；需评估/修复后再谈生产。
- 段布局/大小：LLD 输出 2,244,420 B vs GNU-ld XIAZY 2,071,880 B vs QNX 生产 1,846,925 B；LOAD 对齐 0x10000、`.got` 仅 0x20、`.data.rel.ro` 0xf724（GNU-ld/QNX 为 0x540/0x1534），`.rodata` 0x5deb8（生产 0x60944）；UND 差异（相对生产）：LLD 多 `atexit/exp2f/sprintf`，少 `errno/_in6addr_any/llroundf/lroundf/opterr/optind/__snprintf_chk/__sprintf_chk/sqrtf`；NEEDED 13 项一致。
- LLD 的 `-z notext` 生成 `TEXTREL` 动态标记；实测 QNX 生产前端与 XIAZY GNU ld 前端均**无** `TEXTREL` 动态标记（详见 §14 更正）；两者重定位/PLT/GOT 布局也不同；**QNX 动态加载器能否加载/执行 LLD 产物尚未在设备上验证**（设备阶段按授权暂停），不能把 barchecker 通过等同于设备可运行。
- 未修改镜像、Binutils 或生产脚本；所有脚本/产物/日志在 `ra136-adapt/work/toolchain-compare-20261217/linker-exp/` 与 `docker/xiazy/` 下。

### 13.4 三个问题的明确回答

1. **`bb10-cc` 为什么没有正确处理 `-pie`，能否只修包装器？**  
   裸 `-pie` 被包装器当作编译参数忽略、未传给 ld；`-Wl,-pie` 可传给 ld，但 stock GNU ld 2.45 `armnto` 缺少 PIE 脚本（`GENERATE_PIE_SCRIPT`）导致仍输出 EXEC；补 QNX PIE 脚本后能变 DYN，但仍因缺少 `COMMONPAGESIZE` 无法启用 `-z relro`、无 `GNU_RELRO`。**只修包装器参数传递不能通过 barchecker**；需改 binutils armnto 仿真或换链接器。

2. **镜像内 LLD 能否针对 QNX ARM 生成正确 PIE？**  
   **能通过静态/barchecker 门禁**：LLD 19.1.7 不支持 `-m armnto`，但用 `-m armelf_linux_eabi -pie -z relro -z notext --dynamic-linker /usr/lib/ldqnx.so.2 --hash-style=sysv` 生成 `ET_DYN` PIE、正确 QNX 解释器、`GNU_RELRO`；最小程序、完整 RetroArch、repacked BAR 均 `blackberry-barchecker` rc=0。**尚未验证设备运行时兼容性**，且存在 `.ARM.attributes` 缺失 NEONv1、段布局/UND 差异。

3. **是否存在能正确生成 PT_GNU_RELRO 的 ARM QNX 链接实现？**  
   **存在**：镜像内 LLD 19 已实测生成 `PT_GNU_RELRO` 并通过 barchecker；QNX 官方 ld 2.24 也生成 `GNU_RELRO`（生产基线及最小程序验证）。stock GNU ld 2.45 armnto 不支持（根因：`armnto.sh` 缺 `GENERATE_PIE_SCRIPT=yes` 与 `COMMONPAGESIZE`；仅源码分析，未重建修补后的 binutils）；镜像内无 ld.gold/mold。

### 13.5 当前状态与建议

- **生产方案不变**：QNX 官方 GCC 4.6.3；RC 未动。
- **GCC 9：已正式放弃**（不恢复、不调查、不使用、不纳入未来计划；历史记录中“暂停”仅指当时状态）。
- **设备验证：保持未授权/暂停**；LLD 产物仅完成离线/barchecker 门禁，设备侧未测；后续若继续，应先解决/解释 `.ARM.attributes`、段/UND 差异并取得设备授权，再按 nano_j2me → RetroArch → VMRP 顺序测试并保留 RC 回滚。
- **证据**：`linker-exp/evidence/`（`lld-link-commands.txt`、`barchecker-lld-results.log`、`binutils-2.45-armnto.sh`/`armelf.sh`/`armelf.em`/`elf.em`、`qnx-ld-pie-verbose.txt`、`xiazy-*-lld*.log`）、`linker-exp/min-lld-notext`、`docker/xiazy/build/ra/RetroArch-lld2`、`docker/xiazy/bar-lld/`；报告与实验目录均未提交 Git。

---

## 14. 2026-12-18 第二轮：NEON 属性、ELF 布局/重定位审计与统一 LLD 实验包装器

本轮按用户给定边界完成：只做 XIAZY Clang 19 + LLD 19 实验；GCC 9 暂停；设备验证/签名/安装暂停；未修改生产源码、生产构建脚本或 RC；未提交 Git。

### 14.1 NEON `.ARM.attributes` 丢失原因（FACT，已定位）

- **输入目标文件本身均带有 NEONv1**：`docker/xiazy/build/ra/griffin.o`、`float_to_s16_neon.o`、`s16_to_float_neon.o`、`sinc_resampler_neon.o` 的 `.ARM.attributes` 全部为 `Tag_CPU_name: "cortex-a9"`、`Tag_FP_arch: VFPv3`、`Tag_Advanced_SIMD_arch: NEONv1`（`griffin.o` 的 `.ARM.attributes` 大小 0x4d）。Clang 实际驱动参数（`bb10-cc -###` 记录于 `linker-exp/evidence/xiazy-clang-driver-flags.log`）为 `-target-cpu cortex-a9`、`+neon`、`+vfp3`、`+soft-float-abi`；生产编译参数最后的 `-mfpu=neon` 确实生效。因此**不是输入对象缺 NEON 属性，也不是 Clang 参数没传到**。
- **最小合并实验**（`linker-exp/neon/`，日志 `evidence/neon-*.log`）：
  - `neon_test.o`（Clang NEON intrinsics）与 `neon_asm.o`（NEON 汇编）均带 `VFPv3 + NEONv1`；`plain2.o`（`-mfpu=vfpv3-d16`）为 `VFPv3-D16`。
  - LLD 19 共享库：`plain2.o` 放第一位 → 输出仅 `VFPv3-D16`；`neon_test.o` 放第一位 → 输出 `NEONv1`。
  - LLD 19 可执行文件：`crt1.o` 放第一位 → 输出 `VFPv3-D16`；`neon_test.o` 放第一位 → 输出 `NEONv1`。
  - QNX 官方 ld 2.24 与 GNU ld 2.45 在相同输入下均合并输出 `VFPv3 + NEONv1`。
- **结论**：LLD 19 的 `.ARM.attributes` 行为是**只采用第一个输入文件的属性、不跨输入合并**（可执行文件以 QNX `crt1.o` 开头，故继承了 `crt1.o` 的 `VFPv3-D16`）；不是输入缺属性。按用户要求，**没有向最终 ELF 注入/伪造 `Tag_Advanced_SIMD_arch`**；这是 LLD 路线的未解决缺陷（可通过上游修复/可靠属性合并工具解决，或在评估中明确记录风险，但不能靠注入宣称修复）。

### 14.2 ELF 布局与重定位审计（FACT）

比较对象：`prod` = `work/build/release-lfs64/RetroArch`（1,846,925 B）；`xiazy_gnu` = XIAZY Clang 19 + GNU ld 2.45（2,071,880 B，EXEC 非 PIE）；`xiazy_lld` = XIAZY Clang 19 + LLD 19（2,244,420 B，PIE）；map 文件在 `linker-exp/layout/RetroArch-lld2.map`（767,671 B）。

**主要差异来源（不是 LLD 独有的）**：

| 项 | prod | xiazy_gnu | xiazy_lld | 结论 |
|---|---:|---:|---:|---|
| `.text` | 1,168,128 | 1,285,740 | 1,285,740 | **Clang 代码生成**比 GCC 4.6 大 117,612 B；LLD/GNU ld 相同 |
| `.rodata` | 395,588 | 376,424 | 384,696 | Clang/GNU ld 与 LLD 布局差异（约 -10.9KB） |
| `.data.rel.ro` | 5,428 | 63,268 | 63,268 | **Clang 编译产物**，LLD/GNU ld 完全相同；map 显示主要是 Clang 生成的 `.Lswitch.table.msg_hash_to_str_{fr,nl,eo,ru,jp,us}`（各 0x2424/0x2448 B，合计约 55 KB）及若干驱动表；不是 LLD 造成 |
| `.rel.dyn` | 12,312 B / 1,840 relocs | 72 B / 305 relocs | 124,640 B / 15,871 relocs | prod 与 LLD 均为 PIE，但 Clang 的 `.data.rel.ro` 指针表需要大量 `R_ARM_RELATIVE`；XIAZY GNU ld 是 EXEC，绝对地址在链接期解析，故 72 B 不可直接比较 |
| `.got` / `.got.plt` | 1,344 / 0 | 1,228 / 0 | 32 / 1,176 | LLD 将 PLT GOT 单独放到 `.got.plt`；两者合计 1,208 vs prod 1,344 |
| `.plt` / `.rel.plt` | 3,632 / 2,408 | 3,572 / 2,368 | 4,688 / 2,328 | LLD PLT 布局不同（+1,056 B） |
| `.symtab`/`.strtab` | 128,352 / 105,797 | 213,248 / 104,889 | 221,760 / 134,741 | Clang 调试符号/字符串更大（+122 KB 左右），非运行必需 |
| `.ARM.attributes` | 0x35 (53 B) | 0x37 (55 B) | 0x1f (31 B) | §14.1 的 LLD 首输入属性问题 |

**重定位类型/数量**（`ntoarm-readelf -rW` 统计）：

- `prod`：`R_ARM_RELATIVE` 1,523、`R_ARM_ABS32` 2、`R_ARM_GLOB_DAT` 14、`R_ARM_JUMP_SLOT` 301（总 1,840）。
- `xiazy_gnu`：`R_ARM_GLOB_DAT` 8、`R_ARM_COPY` 1、`R_ARM_JUMP_SLOT` 296（总 305；EXEC 无 PIE 相对重定位）。
- `xiazy_lld`：`R_ARM_RELATIVE` 15,565、`R_ARM_ABS32` 7、`R_ARM_GLOB_DAT` 8、`R_ARM_JUMP_SLOT` 291（总 15,871）。
- 增量与 `.data.rel.ro` 指针表对应（15,565 − 1,523 = 14,042 ≈ 新增 4 字节指针重定位）；未见 LLD 引入非 ARM 标准重定位类型，但 `R_ARM_ABS32` 7 vs prod 2，且 LLD 有 `DT_FLAGS TEXTREL`/`DT_TEXTREL`，prod 与 xiazy_gnu 均**没有** `TEXTREL`（更正 §13 旧记录）。

**程序头/动态标签/RELRO**：

- `prod`：2 个 `PT_LOAD`（`R E` 0x1850d0 + `RW` 0x03584），Align 0x1000；`PT_GNU_RELRO` 0x1688 B，覆盖 `.data.rel.ro`/`.dynamic`/`.got` 至 0x188000；`.gnu.hash`；有 `INIT_ARRAY/FINI_ARRAY`、`RELCOUNT`。
- `xiazy_lld`：4 个 `PT_LOAD`（`R`、`R E`、`RW`、`RW`），默认 Align 0x10000；`PT_GNU_RELRO` 0xf864 B（0x1db250..0x1eaab4，覆盖 `.data.rel.ro`/`.dynamic`/`.got`，`.got.plt` 在其外）；`.hash`（SYSV，因 `--hash-style=sysv`）；`FLAGS TEXTREL` + `FLAGS_1 PIE`；无 `INIT_ARRAY/FINI_ARRAY` 动态标签；无 `GNU_HASH`。
- `-z max-page-size=0x1000` 试验（`linker-exp/layout/RetroArch-lld-page1k`，同时 `--hash-style=gnu`）输出 2,241,976 B，4 个 `PT_LOAD` Align 0x1000，仍比 prod 大 395 KB；**页对齐不是主要体积来源**（仅约 2.4 KB 差异）。统一包装器已采用 `-z max-page-size=0x1000`。
- `PT_GNU_RELRO` 存在只证明段存在，不证明完整 RELRO（无 `BIND_NOW`/`-z now`；PLT GOT 在 RELRO 外），需按 QNX 加载器实际行为继续审查。

### 14.3 统一 LLD 实验包装器（FACT，已完成三组件构建验证）

- 文件：`linker-exp/wrapper/bb10_lld_driver.py`（可执行驱动）+ `linker-exp/wrapper/bb10-lld.cmake`；**不修改生产脚本**。
- 规则：
  - 编译/预处理/版本/查询调用委托给 XIAZY `/usr/local/bin/bb10-cc`（自动剥离 qcc 专用 `-Vgcc_ntoarmv7le`）。
  - 链接统一使用 `/usr/bin/ld.lld -m armelf_linux_eabi`；统一 QNX sysroot `/opt/bb10-sdk/target/qnx6/armle-v7`、CRT（可执行 `crt1.o/crti.o/crtn.o`，共享 `crti.o/crtn.o`）、`libclang_rt.builtins-armv7.a`（置于系统库之后，匹配 XIAZY `bb10-cc` 仅补 libc 缺失 helper 的行为）、`--dynamic-linker /usr/lib/ldqnx.so.2`、`--hash-style=sysv`、`-z relro -z notext -z max-page-size=0x1000`、`--no-undefined`（调用方传入时）。
  - 可执行/前端：传入 13 项系统库并显式 `--no-as-needed`，保持 NEEDED 13 项与生产一致；共享核心：仅用调用方库 + `-lc`，`--as-needed`，保持 NEEDED 3 项（socket/m/c）。
  - 每次链接生成 `<out>.map`、`<out>.link.log`、`<out>.elf-check.txt`（ELF header/segments/dynamic/attributes 摘要）；`BB10_LLD_LOG_FILE` 可记录全部编译/链接命令。
- 验证结果（`linker-exp/wrapper-build/`，日志/证据已复制到 `linker-exp/wrapper/evidence/`；**以下为 §14 初版，crt1S/TEXTREL 与最终包装器修订见 §15**）：

| 组件 | 结果 | 产物大小 / SHA256 | 检查 |
|---|---|---:|---|
| 最小程序 | PASS | 6,840 B / `6cf83d2ad415671d…` | DYN PIE、QNX 解释器、`GNU_RELRO`；**barchecker rc=0** |
| RetroArch（包装器编译+链接） | PASS | 2,244,424 B / `5ae99ef3f6c73193…` | DYN PIE、`GNU_RELRO`、NEEDED **13**、UND **305**；barchecker 文件 rc=0；repack BAR `a66950ef…` 84,100,701 B，**barchecker rc=0**（`-platformArchitecture armle-v7`） |
| nano_j2me（CMake + 包装器） | PASS | 3,636,892 B / `aeecbb6aec94f865…` | DYN、`GNU_RELRO`、NEEDED 3、SONAME 保留、UND 113；`.ARM.attributes` `VFPv3-D16`（与生产核心一致） |
| VMRP（Makefile + 包装器） | PASS | 388,428 B / `70ba2c716e7b00b7…` | DYN、`GNU_RELRO`、NEEDED 3、UND 102；`.ARM.attributes` `VFPv3-D16`（与生产核心一致） |

- 注：包装器首次试验发现两个问题并已修正后重测：① `--as-needed` 误用于前端会丢掉未直接引用但生产保留的 `libpackageinfo/libpng16`（改为前端 `--no-as-needed`，NEEDED 恢复 13）；② 把 compiler-rt builtins 放在 libc 之前会静态解析掉生产原本动态导入的 10 个 `__aeabi_*` helper（改为放在系统库之后，UND 305 与 XIAZY GNU ld 一致，且 `__aeabi_*` 动态导入与生产相同）。

### 14.4 当前仍未解决的风险与下一步

1. **LLD `.ARM.attributes` 首输入问题（前端）**：§14 当时 RetroArch 前端 LLD 产物仍标为 `VFPv3-D16`（缺 `NEONv1`）；**§16 已在 LLD 19.1.7 源码中实现 ARM attributes 合并并验证恢复 `VFPv3 + NEONv1`**，但该补丁仅存在于独立实验 LLD，生产仍使用 QNX 官方工具链。
2. **TEXTREL/加载器兼容性**：§14 当时 LLD 产物带 `TEXTREL`（`-z notext` 必需）；**§16 已在独立 VMRP 副本中用 `adr` + `GOT_PREL` 消除两处手写汇编 TEXTREL，三组件均无需 `-z notext`**；QNX 动态加载器对 LLD 产物（SYSV hash、动态标签/段布局差异）仍未做设备验证。
3. **RELRO/动态标签差异**：LLD 无 `INIT_ARRAY/FINI_ARRAY` 动态标签、使用 `.hash` 而非 `.gnu.hash`、`.got/.got.plt` 与 PLT 布局不同；`PT_GNU_RELRO` 存在不等于完整 RELRO，需结合加载器行为审计。
4. **设备阶段继续暂停**：当前无设备授权；barchecker/静态门禁通过不等于可运行，不安装/不签名/不连接 Q10。
5. **GCC 9 已正式放弃**（不恢复、不调查、不使用、不纳入未来计划）；QNX 官方仍为唯一生产方案；RC 不变；报告与实验产物均未提交 Git。

**证据路径**：`linker-exp/neon/`（最小 NEON 输入/合并实验）、`linker-exp/evidence/neon-*.log`、`linker-exp/evidence/xiazy-clang-driver-flags.log`、`linker-exp/layout/`（LLD map、page1k 试验、日志）、`linker-exp/wrapper/`（驱动、CMake 文件、`evidence/SHA256SUMS.txt`、`barchecker-wrapper-results.log`、三组件 link log/elf-check）、`linker-exp/wrapper-build/`（产物与 map）、`linker-exp/wrapper-test/min/`。

---

## 15. 2026-12-18 第三轮：TEXTREL 定位/消除、RELRO/动态标签审计、NEON 源码核实与最终包装器回归

本轮继续保持边界：仅 XIAZY Clang 19 + LLD 19 实验；GCC 9、设备验证、签名/安装暂停；未修改生产源码/生产构建脚本/RC；未提交 Git。

### 15.1 TEXTREL 定位与消除（FACT）

**根因**：LLD 前端 `.rel.dyn` 中的 7 条 `R_ARM_ABS32` 全部位于 `.text`（`AX` 可执行段），目标符号为 `errno`、`_init_libc`、`_preinit_array`、`atexit`、`_fini_array`、`_init_array`、`exit`；全部来自 QNX 预编译启动对象 **`crt1.o` 的 `.rel.text`**（`crt1.o` 共 14 条 `R_ARM_ABS32`：上述 7 个加 `main`、`__preinit_array_start/end`、`__fini_array_start/end`、`__init_array_start/end`）。这是 QNX 的**非 PIC 启动对象**，不是我们的 C/汇编代码。`crt1.o` 与生产 `_start` 的反汇编对比显示：**生产 QNX RetroArch 的 `_start` 与 `crt1S.o`（PIC 启动对象，使用 `R_ARM_CALL`/`R_ARM_GOT_BREL`/GOT）一致，而不是 `crt1.o`**；XIAZY sysroot 同样提供 `crt1S.o`。

**修复验证（不修改源码/链接器）**：

- 最小程序 + 完整 RetroArch 改用 `$SYSROOT/lib/crt1S.o`，**不再传 `-z notext`**：
  - 链接成功；ELF32 ARM EABI5 softfp、`ET_DYN` PIE、解释器 `/usr/lib/ldqnx.so.2`、`GNU_RELRO` 存在；
  - 动态标签**无 `FLAGS TEXTREL`、无 `DT_TEXTREL`**；
  - 完整 RetroArch `linker-exp/textrel/RetroArch-crt1S` 2,244,4xx B（sha256 `e3dd936e66ffe75e…`），NEEDED 13 项、UND 304、barchecker rc=0；`-z now` / `--hash-style=gnu` / `both` 变体均 barchecker rc=0；
  - `nano_j2me` 共享库同样**无需 `-z notext`**，链接成功且无 TEXTREL。
- **VMRP 仍无法消除 TEXTREL（在当前不改源码边界内）**：不传 `-z notext` 时 LLD 报错，来源是手写汇编 `bb10-mrp/vmrp-miyooflip/backend_native_arm.S` 的两条 `R_ARM_ABS32`（偏移 0x50 对 `.text` 的 `ldr lr, =1f`，0x54 对 `active_backend` 的 `ldr lr, =active_backend`）；保留 `-z notext` 时产物仍有 `FLAGS TEXTREL`/`DT_TEXTREL`。若未来允许改该汇编（如用 PC 相对/GOT 形式），才可进一步消除；本轮未修改。

**包装器更新**：默认可执行文件使用 `crt1S.o`、不再默认传 `-z notext`；`BB10_LLD_ALLOW_TEXTREL=1` 仅用于 VMRP（明确记录 `allow_textrel=1`），并新增 `BB10_LLD_Z_NOW=1`、`BB10_LLD_HASH_STYLE=sysv|gnu|both` 实验开关。

### 15.2 RELRO / BIND_NOW / hash 动态标签审计（FACT）

- 生产 QNX RetroArch：`PT_GNU_RELRO` 存在，但动态标签无 `BIND_NOW`/`FLAGS`，PLTGOT 位于 RELRO 结束处之外（lazy binding）；生产前端无 `TEXTREL`。
- LLD 默认（lazy，sysv hash）：`PT_GNU_RELRO` 覆盖 `.data.rel.ro/.dynamic/.got`，`.got.plt` 在 RELRO 外（与 lazy 行为一致），无 `TEXTREL`（使用 crt1S 后）；`FLAGS_1 PIE`。
- LLD `-z now`（最小与完整 RetroArch 均实测，完整版 `linker-exp/wrapper-test/now/RetroArch-now` sha256 `34800b404cf8e18f…`，barchecker rc=0）：
  - 动态标签出现 `FLAGS BIND_NOW`、`FLAGS_1 NOW PIE`；
  - `GNU_RELRO` 扩展为 0xfd20 B（0x1bd240..0x1ccf60），**覆盖 `.got.plt`**（`.got` 0x1cca7c..0x1ccab8，`.got.plt` 0x1ccab8..0x1ccf60），实现更完整的 RELRO 布局；
  - 生产未启用 `BIND_NOW`，QNX 加载器是否支持/接受 NOW 绑定未验证；因此 `-z now` 作为可选实验项记录，不默认启用。
- `--hash-style` 对比（最小与完整 RA 均链接/barchecker rc=0）：
  - `sysv`：仅 `.hash`，动态标签 `HASH`；
  - `gnu`：仅 `.gnu.hash`，动态标签 `GNU_HASH`（与生产 hash 类型一致）；
  - `both`：两者均有（动态标签同时出现 `GNU_HASH` 与 `HASH`）。
  - 未发现必须强制与生产完全相同的证据；当前包装器默认 `sysv`，可通过环境变量切换，需在后续兼容性评估中决定。
- 注意：`PT_GNU_RELRO` 存在（即使 `-z now`）只证明该段被生成；QNX 加载器实际 mprotect/绑定行为仍需设备阶段验证（仍暂停）。

### 15.3 NEON `.ARM.attributes` 的 LLD 源码级确认（FACT）

- 已下载 LLVM 19.1.7 `lld/ELF/InputFiles.cpp` 并核对（证据 `linker-exp/evidence/lld-19.1.7-arm-attributes-snippet.txt`）：LLD 在遇到 `SHT_ARM_ATTRIBUTES` 时仅解析并更新内部特性/VFP 参数，然后：
  `/* FIXME: Retain the first attribute section we see... In a full implementation we would merge all attribute sections. */ if (in.attributes == nullptr) { in.attributes = ...; }`
  即**只保留第一个属性段，明确尚未实现合并**。这与最小多输入排列实验（先放 `plain2.o` 输出 VFPv3-D16，先放 `neon_test.o` 输出 NEONv1；`crt1.o`/`crt1S.o` 先放导致前端继承 VFPv3-D16）完全一致。结论：不是 Clang 参数/输入对象缺 NEONv1，而是 LLD 19 的已知 FIXME 行为；未通过注入/篡改最终 ELF 属性绕过，需等待上游合并实现或独立可信的属性合并步骤（后者不在本轮范围）。

### 15.4 最终统一包装器回归与可复现性（FACT）

- 最终包装器：`linker-exp/wrapper/bb10_lld_driver.py`（默认 `crt1S.o`、不传 `-z notext`、`-z relro`、`-z max-page-size=0x1000`、`--hash-style=sysv`、前端 13 项 NEEDED/`--no-as-needed`、核心 3 项 NEEDED/`--as-needed` + 调用方库 + `-lc`、builtins 位于系统库之后、map/link log/elf-check 生成）；`bb10-lld.cmake` 同步更新。
- 最终三组件结果（证据 `linker-exp/wrapper/evidence/SHA256SUMS.txt`、`barchecker-wrapper-results.log`）：

| 组件 | 结果 | 大小(B) / SHA256 | 关键检查 |
|---|---|---:|---|
| 最小程序（crt1S） | PASS | 4,820（最终 `min-crt1S`）/ `6edc659f30dbb546…` | DYN PIE、QNX 解释器、`GNU_RELRO`、无 TEXTREL、barchecker rc=0 |
| RetroArch | PASS | 2,244,692 / `d516de2f44706c0a43da14e76a099a1a8c877b99b097ad7a8666fed0999aa99a` | DYN PIE、`GNU_RELRO`、NEEDED 13、UND 304、**无 TEXTREL**、barchecker rc=0；repack BAR `21cddbc19dc495848c55f7fdca54895258c375f208dec6499962140088a77108`（84,100,673 B）barchecker rc=0 |
| nano_j2me | PASS | 3,636,876 / `022f22b1915e6a0acc0ec03af946fc67d3c1619dcab895e2f5155d66bf4abb06` | DYN、`GNU_RELRO`、NEEDED 3、SONAME 保留、UND 113、**无 TEXTREL** |
| VMRP | PASS（带 `BB10_LLD_ALLOW_TEXTREL=1`） | 388,428 / `70ba2c716e7b00b750a983f3b04fa2993c026949463b871f8f947430722341fc` | DYN、`GNU_RELRO`、NEEDED 3、UND 102、TEXTREL 保留（手写汇编 `backend_native_arm.S` 的 `R_ARM_ABS32`） |

- 可复现性：
  - 同输入对象在不同输出目录重复链接：三组件产物 SHA256 **逐字节相同**（`wrapper-test/repro/` 与 `wrapper-build/` 对比）。
  - 从源码重新编译+链接：nano_j2me、VMRP 产物与 `wrapper-build/` **逐字节相同**；RetroArch 的 `griffin.o` 仅因 Clang `-frecord-command-line` 记录了 `-o <输出路径>` 导致 `.GCC.command.line` 不同（`wrapper-repro/ra/griffin.o` vs `wrapper-build/ra/griffin.o`），进而 ELF 不同；与 QNX 路径敏感性类似，需固定输出路径或规范化命令行记录才能跨目录字节一致。
- §15 当时仍未解决：前端 `.ARM.attributes`（LLD FIXME 首输入问题）；VMRP TEXTREL（源码汇编限制）。**两项已在 §16 的独立实验副本/修补 LLD 中解决并验证**；TEXTREL/QNX 加载器运行时兼容性、完整 RELRO/动态标签与生产差异仍需设备阶段验证，设备阶段继续暂停。

**本轮新增/更新证据路径**：`linker-exp/textrel/`（crt1S/无 notext 测试、`-z now`、hash 样式、RA 变体）、`linker-exp/evidence/lld-notext-test.log`、`linker-exp/evidence/lld-19.1.7-arm-attributes-snippet.txt`、`linker-exp/wrapper/evidence/SHA256SUMS.txt`、`barchecker-wrapper-results.log`、`linker-exp/wrapper-repro/`、`linker-exp/wrapper-test/repro/`、`linker-exp/wrapper-test/now/`；`docs/archive/management/LOCAL-ENVIRONMENT-CHANGES.md` 记录 Docker 组（≈ root 权限）等本机变更。

---

## 16. 2026-12-18 第四轮：LLD ARM attributes 合并补丁、VMRP PIC 消除 TEXTREL、三组件固定路径回归、动态加载静态审计与 Linux 主机 ASan/UBSan

本轮仍严格保持边界：只做 XIAZY Clang 19 + LLD 19 实验；GCC 9 暂停；未修改生产源码/生产构建脚本/RC；未连接 Q10、未安装/签名 BAR、未提交 Git。所有源码修改均在独立实验目录或 `/tmp/opencode` 的 LLD 源码副本中，生产 `bb10-mrp/vmrp-miyooflip/backend_native_arm.S` 未改动。

### 16.1 LLD 19.1.7 ARM attributes 合并（FACT，源码级修复）

**上游与构建环境**

- LLD 源码：LLVM project commit `cd708029e0b2869e80abe31ddb175f7c35361f90`（LLD 19.1.7，稀疏克隆 `/tmp/opencode/llvm-lld-sparse`）。
- 构建环境：XIAZY 镜像内 Debian clang 19.1.7 + 解压的 Debian `llvm-19-dev` 头文件/CMake 配置 + `libLLVM-19.so.19.1`；CMake 使用 `-DLLVM_LINK_LLVM_DYLIB=ON`、`-DLLVM_ENABLE_ZLIB=ON`、`-DLLVM_ENABLE_ZSTD=OFF`。为绕过镜像缺失 ZLIB imported target，`lld/ELF/CMakeLists.txt` 增加 `find_package(ZLIB REQUIRED)` 并使用 `${ZLIB_LIBRARY}`（仅构建环境适配）。
- 修补后实验 LLD：`linker-exp/lld-build-base8/bin/lld`，sha256 `ba47dc700e3ff58495709079c7b482430301a1753d0bd54edd8e389809cbd0da`；完整源码补丁 `linker-exp/lld-patched/evidence/lld-19.1.7-arm-attributes-merge.patch`（sha256 `8a0a7b6eb2239b54fb309446491e57643d15ef90d0f54d5d4a5626f2858cb53d`）。

**功能实现（不再只保留首个属性段）**

- `lld/ELF/InputFiles.cpp`：解析 `SHT_ARM_ATTRIBUTES` 仍调用 `ARMAttributeParser` 更新内部特性/VFP 参数；成功后不再把属性段丢弃/只保留首个，而是保留给后续合并。
- `lld/ELF/Driver.cpp` + `Target.h`：`EM_ARM` 链接在 `createSyntheticSections()` 后调用 `mergeARMAttributesSections()`，与 RISC-V 属性合并同位置。
- `lld/ELF/Arch/ARM.cpp`（新增约 940 行）：解析 `SHT_ARM_ATTRIBUTES` 的多个 vendor block 与多个 File subsection，按 ARM ABI / binutils `elf32-arm.c` 的合并规则合并后输出合成 `.ARM.attributes`：
  - `Tag_FP_arch` 使用 VFP version/register 数量 superset 表（例如 `VFPv3-D16` + `VFPv3` → `VFPv3`；`VFPv3` + `NEONv1` 保留两者）；
  - `Tag_Advanced_SIMD_arch` 等取最大值；`Tag_ABI_align_preserved`/`ABI_PCS_RO_data` 取最小值；`align_needed`/`FP_denormal`/`PCS_GOT_use` 按 `0,2,1` 顺序；`Virtualization_use` 位合并；
  - `Tag_CPU_arch` 实现完整 `tag_cpu_arch_combine` 表、`also_compatible_with` 次兼容架构、CPU name/raw name 处理；`Tag_CPU_arch_profile` 实现 `0`/`A`/`R`/`M`/`S` 兼容与冲突诊断；
  - `Tag_ABI_VFP_args` 在 `Tag_ABI_FP_number_model` 之前合并；`DIV_use`、`DSP_extension`、`MPextension_use_legacy`、`enum_size`、`wchar_t`、`FP_16bit_format`、`compatibility`、`conformance`、`nodefaults` 等按 BFD 规则处理；
  - 字符串与未知 tag 保留：未知 tag 仅在所有输入一致时保留，否则丢弃；`aeabi` File 属性按 BFD 顺序输出（`Tag_conformance` 优先、`Tag_nodefaults` 次之、其余按 tag 升序），默认值（0/空串）按 BFD 规则省略；`gnu` vendor 保留首份原样 block，其他未知 vendor 按 BFD/LLVM 语义忽略；
  - 输出 `.ARM.attributes` 为合成 `SyntheticSection`，由 `InStruct::attributes` 持有。
- 未做任何输入排列技巧、未修改最终 ELF、未注入/伪造属性。

**验证矩阵（FACT）**

- 测试对象：真实 Clang 对象（`neon_test.o`、`plain2.o`、`crt1S.o`）以及 `ntoarm-as` 生成的受控对象（`vfp3`、`vfp3d16`、`neon`、`neon2`、不同 `CPU_arch`/profile、VFP args、未知 tag/字符串等）；共 **86 个 `-r` 链接用例**（两两正反排列、受控 4 输入 24 种排列、含 CRT 的真实 4 输入 24 种排列）。
- **与 GNU ld 2.45（XIAZY 镜像 `/opt/bb10-toolchain/bin/arm-unknown-nto-qnx6.5.0eabi-ld`）对比：86/86 用例返回码与 `.ARM.attributes` 字节完全一致**（`rc_mismatch=0`、`attr_mismatch=0`）。
- 与 QNX ld 2.24 对比：84/86 字节一致；仅 `arch_v8m_base + arch_v8m_main` 两个排列不同——QNX ld 2.24 不认识 v8-M arch 17，写出异常 ULEB（`06 ff ff ff ff 0f`）；GNU ld 2.45 与修补 LLD 均正确输出 arch 17 与 CPU name `cortex-m`（且二者一致）。
- 关键用例：`VFPv3-D16 + VFPv3` 双向均输出 `VFPv3`；`VFPv3 + NEONv1` 双向输出 `VFPv3 + NEONv1`；CRT 首位/末位均输出功能属性 `VFPv3 + NEONv1`（CPU name 按 BFD 首输入规则分别为 `7-A` / `cortex-a9`，与 GNU/QNX 逐字节一致）；受控 4 输入 24 排列输出唯一一致；真实 4 输入 24 排列中功能属性一致，CPU name/optimization_goals 按 BFD 首输入规则产生 3 种结果，但每个排列均与 GNU ld 2.45 逐字节一致。
- 冲突诊断（均 `rc=1`，与 GNU/QNX 行为一致）：profile `A/R`、`M/A` 报 `conflicting architecture profiles`；VFP hard/base 报 `uses VFP register arguments ... does not`；CPU arch `v8-M.baseline vs v7` 报 `conflicting CPU architectures`（不是无条件取最大值）。
- 多 vendor 测试：`aeabi + gnu` 输入对象与 GNU ld 2.45 输出 `.ARM.attributes` 逐字节一致；未知 `custom` vendor 被忽略（与 GNU/QNX 一致）。
- 证据：`linker-exp/lld-patched/evidence/attr-merge/`（`cases.json`、`run_lld.sh`、`run_gnu.sh`、`objs/`、`key-outputs/`、`attr-merge-summary.txt`）。

### 16.2 VMRP 手写汇编 PIC 改造（独立副本，FACT）

- 独立副本：`linker-exp/vmrp-pic/src/`（从 `bb10-mrp/vmrp-miyooflip/` 复制；`midi-synth` 同步复制到 `linker-exp/vmrp-pic/midi-synth/`）；生产源码未改。修改 diff：`linker-exp/vmrp-pic/evidence/backend_native_arm.S.diff`。
- 仅修改 `backend_native_arm.S` 两处绝对地址引用，未改 C 源码、未改 `active_backend` 全局可见性/链接语义：
  - `ldr lr, =1f` → `adr lr, 1f`（PC 相对计算 label 1，汇编器解析，无重定位）；
  - `ldr lr, =active_backend` → PC 相对 GOT 加载：
    ```asm
    ldr     lr, .Lactive_backend_got
    .Lactive_backend_got_pc:
    ldr     lr, [pc, lr]
    ldr     lr, [lr]
    ...
    .word active_backend(GOT_PREL)-((.Lactive_backend_got_pc+8)-.Lactive_backend_got)
    ```
    保留 `active_backend` 作为全局可抢占符号，通过 `.got` 中 `R_ARM_GLOB_DAT` 条目解析，而非改为 hidden/static 直接寻址。
- 语义保持：`push {r4-r11,lr}`/`pop {r4-r11,pc}`、`NativeContext` 偏移 `#52/#64/#68/#72`、`stmia lr,{r0-r12}`、`mrs/str cpsr` 均未变；label 1 后仍只使用 `lr` 作为临时寄存器，不破坏 r0-r12 或 guest sp；`adr lr,1f` 与旧 `ldr =1f` 得到相同 label 1 地址。
- 汇编/链接验证：
  - 对象 `.rel.text` 仅剩 `R_ARM_GOT_PREL active_backend`（不再是 `R_ARM_ABS32`）；反汇编 `adr` 生成 `add lr, pc, #24`，GOT 序列生成 `ldr lr,[pc,...]` + `ldr lr,[pc,lr]` + `ldr lr,[lr]`；链接后计算地址精确命中 `.got` 中 `active_backend` 的 `R_ARM_GLOB_DAT` 条目。
  - 用修补 LLD **不传 `-z notext`** 链接成功（`allow_textrel=False`），产物 `linker-exp/vmrp-pic/link-test/vmrp_pic.so` 与固定路径产物均无 `DT_TEXTREL`/`FLAGS TEXTREL`；`.rel.dyn` 仅 `R_ARM_ABS32` 3（数据/非可执行段）、`R_ARM_GLOB_DAT` 23、`R_ARM_RELATIVE` 283，`.rel.plt` `R_ARM_JUMP_SLOT` 188；无任何重定位落在可执行段。
- **QEMU ARM Linux 语义测试**：将修改后的 `backend_native_arm.S` 与手写 harness 编译为静态 ARM ELF，`qemu-arm-static test_vmrp.elf` 返回 `rc=0`；测试验证 host callee-saved `r4-r11` 全部保持、guest `r0-r12` 全部保存到 `active_backend` 上下文、guest `sp` 保存为 `guest_stack_top-32`、`active_backend` GOT 指针正确、通过 label 1 正常返回。证据：`linker-exp/vmrp-pic/qemu-test/`、`linker-exp/vmrp-pic/evidence/qemu-test-result.txt`。

### 16.3 三组件固定路径回归与可复现性（FACT）

固定源码目录（容器内挂载 `$WS -> /repo:ro`）：RetroArch `/repo/ra136-adapt/work/src/retroarch-136-es2-79bfcb19`；nano_j2me `/repo/ra136-adapt/work/src/nano-j2me-src`；VMRP `/repo/ra136-adapt/work/toolchain-compare-20261217/linker-exp/vmrp-pic/src`。固定输出根目录 `linker-exp/lld-patched-fixed/`；修补包装器 `linker-exp/lld-patched/wrapper/bb10_lld_driver.py` 指向修补 LLD。构建命令/日志：`lld-patched-fixed/{ra,nano-fixed,vmrp}/build.log`、`commands.log`。

| 组件 | 结果 | 大小(B) / SHA256 | ARM attributes | ELF/加载检查 |
|---|---|---:|---|---|
| RetroArch | PASS | 2,244,716 / `7995a387ef524b155632ed674adece5792b5119f3293a609272ff1d3e122d659` | `VFPv3` + `NEONv1`（前端 NEON 属性恢复） | PIE、`GNU_RELRO`、NEEDED 13、UND 304、无 TEXTREL、barchecker rc=0 |
| nano_j2me | PASS | 3,636,888 / `fcd6d35849e600c854b2e077acc47956bfa4c96797c5d33ba8fa430627bc9a8a` | `VFPv3-D16`（输入均 D16，正确） | DYN、`GNU_RELRO`、NEEDED 3、SONAME 保留、UND 113、无 TEXTREL、barchecker rc=0 |
| VMRP | PASS | 388,544 / `a42c2f1ddd146e9baca752750fc9505d7e9f076985681c95fafabac51a845a89` | `VFPv3-D16` | DYN、`GNU_RELRO`、NEEDED 3、UND 102、**无 TEXTREL、未传 `-z notext`**、barchecker rc=0 |

- 三组件固定路径构建均未设置 `BB10_LLD_ALLOW_TEXTREL`（`allow_textrel=False`）；VMRP 链接命令无 `-z notext`。
- 可复现性：
  - 同一组对象链接到另一输出目录（`linker-exp/lld-patched-repro/`）：RA、nano、VMRP 三者 SHA256 均与固定路径产物逐字节相同。
  - VMRP 从源码重新编译到另一构建目录（相同源码路径）：产物与固定路径产物 `cmp` rc=0、SHA256 相同（`a42c2f1d…`）。
  - nano 固定路径 fresh CMake 构建产物 SHA256 与重链产物相同（`fcd6d358…`）。
  - RetroArch 仍受 Clang `-frecord-command-line`/`.GCC.command.line` 记录 `-o <输出路径>` 影响：不同输出路径会改变 `griffin.o`/最终 ELF；本轮固定路径产物已记录，跨目录字节一致需固定输出路径或关闭该记录（不改变生产工具链默认）。
- 证据：`linker-exp/lld-patched/evidence/SHA256SUMS.txt`、`barchecker-results.log`、`lld-patched-fixed/`、`lld-patched-repro/`。

### 16.4 动态加载静态审计（FACT）

审计脚本 `linker-exp/lld-patched/evidence/elf_audit.py`，完整输出 `elf-audit-fixed.txt`。三组件固定产物共同结论：

| 项 | RetroArch | nano_j2me | VMRP |
|---|---|---|---|
| ELF 类型/解释器 | `ET_DYN` PIE / `/usr/lib/ldqnx.so.2` | `ET_DYN` 共享库 / 无 INTERP | `ET_DYN` 共享库 / 无 INTERP |
| `GNU_RELRO` | 存在，覆盖 `.data.rel.ro/.dynamic/.got` | 同左 | 同左 |
| `.got.plt` 与 RELRO | 在 RELRO 外（lazy binding 保留） | 在 RELRO 外 | 在 RELRO 外 |
| `TEXTREL`/`BIND_NOW` | 无 / 无（`FLAGS_1 PIE`） | 无 / 无 | 无 / 无 |
| 重定位（`.rel.dyn`） | `R_ARM_RELATIVE` 15,564、`R_ARM_GLOB_DAT` 9、`R_ARM_ABS32` 0 | `R_ARM_RELATIVE` 19,352、`R_ARM_ABS32` 131（数据段）、`R_ARM_GLOB_DAT` 43 | `R_ARM_RELATIVE` 283、`R_ARM_ABS32` 3（数据段）、`R_ARM_GLOB_DAT` 23 |
| `.rel.plt` | `R_ARM_JUMP_SLOT` 295 | `R_ARM_JUMP_SLOT` 474 | `R_ARM_JUMP_SLOT` 188 |
| 可执行段内重定位 | **0** | **0** | **0** |
| hash 样式 | `.hash`（SYSV，`HASH`） | `.hash` | `.hash` |
| `NEEDED` | 13 项（与生产前端一致） | 3 项（socket/m/c） | 3 项（socket/m/c） |
| `SONAME` / UND | 无 / 304 | `nano_j2me_libretro.so` / 113 | 无 / 102 |
| `GNU_STACK` | RW（不可执行） | RW | RW |

- 动态标签无 `DT_TEXTREL`、无 `BIND_NOW`、无 `R_ARM_COPY`、无 TLS 重定位；所有重定位偏移均不在可执行段；`PT_GNU_RELRO` 覆盖 `.data.rel.ro/.dynamic/.got`，`.got.plt` 位于 RELRO 外与 lazy binding 一致。QNX 加载器实际运行时行为仍未设备验证。
- VMRP 的 `active_backend` 在 `.rel.dyn` 中为 `R_ARM_GLOB_DAT`，对应 `.got` 条目位于 RELRO 内；`vmrp_native_arm_call` 通过 `GOT_PREL` PC 相对序列读取该条目，可执行段无动态重定位。
- 证据：`linker-exp/lld-patched/evidence/elf-audit-fixed.txt`。

### 16.5 Linux 主机端 ASan/UBSan 与功能回归（FACT）

本轮未连接 Q10；使用主机原生构建做代码/运行时回归：

1. **nano_j2me sanitized CTest**（独立副本 `linker-exp/host-tests/nano-src`，先用 `--target nj_fixtures` 生成夹具；`-DNJ_SANITIZE=ON -DCMAKE_BUILD_TYPE=Debug`，ASan+UBSan+LSan）：
   - 首次完整运行（生成夹具后）：219 tests，14 failed，5 skipped，ctest 报告 94% passed；日志 `linker-exp/host-tests/nano-sanitize-copy.log`。
   - 将构建出的 `nj2me` 放入实验副本 `build/nj2me` 后，`test_input_effect`、`test_key_codes` 定向重跑 PASS（`nano-sanitize-targeted.log`），剩余 12 个失败均记录在 `host-tests/SUMMARY.txt`：`test_mascot_accel`/`test_monitor_compat` 为测试 harness 未释放 `nj_port_headless_ex` 分配的 LSan 报告；`check_bt` 180s 超时（主机蓝牙环境）；`check_sdl2_savestate` blocked-constructor 快照期望；`check_corpus_size_retry`/`check_flat_wording` 夹具/措辞期望；`test_ttf` 主机 Liberation 字体度量容差；`test_libretro_frontend` 20 项中 19 项通过、仅 `audiodemo` 的 `serialize_writes_state` 失败；`check_libretro_multitouch/determinism/cheat` 为 mock frontend harness 未链接 ASan runtime 导致的预加载错误；`check_libretro_option_docs` 为端口新增的 7 个 core option 未写入文档。未发现新增的库级 ASan/UBSan 内存错误；这些失败与工具链补丁无直接因果关系，但按实测记录，不隐藏。
2. **VMRP Linux host libretro core**（`Makefile.libretro`，Unicorn 后端）：正常构建 `linker-exp/host-tests/vmrp-host/vmrp_libretro.so` 与 ASan/UBSan 构建 `vmrp-host-san/vmrp_libretro.so`；`libretro_harness` 加载 `asm.mrp` 运行 30 帧 rc=0，`frames=30 audio_frames=22050 hash_changes=1 hash=e85466c14bd8d90d`；sanitized harness 在 `ASAN_OPTIONS=detect_leaks=0` 下 rc=0、无 ASan/UBSan 诊断；`detect_leaks=1` 报 40 B 泄漏，调用栈为 unknown module（预编译 Unicorn 第三方库，不在 VMRP C 源码）。日志：`host-tests/vmrp-host*-build.log`、`vmrp-host-san-run.log`。
3. **nano_j2me Linux host libretro core**：使用 `bb10-mrp/build/linux-nano-j2me/libretro/nano_j2me_libretro.so` 与 `libretro_harness` 运行生成的 `loopdemo.jar` 60 帧 rc=0，`hash_changes=31`、最终 `hash=9b8d017173eded63`、`audio_frames=44100`、输出 PPM 230,415 B；日志 `host-tests/nano-host-harness.log`。
4. 未构建 RetroArch Linux 主机版本（本实验只做其 QNX/ARM ELF、barchecker 与静态加载审计）；设备阶段仍暂停。

### 16.6 本轮结论

- §14/§15 的两项主要实验阻塞已在实验范围内解决：**LLD 19.1.7 源码级 ARM attributes 合并**（86/86 与 GNU ld 2.45 逐字节一致）与 **VMRP 独立副本 PIC 改造**（不传 `-z notext`、无 TEXTREL、QEMU 语义测试通过）。
- 三组件固定路径回归、barchecker、ELF/动态加载静态审计、主机端 ASan/UBSan/功能回归均已执行并留存证据；生产 QNX GCC 4.6.3 基线、RC BAR、生产源码和构建脚本均未改变。
- 仍未做设备验证/签名/安装；XIAZY Clang 19 + 修补 LLD 19 仍为**独立候选实验/备用路线**，不是生产工具链；GCC 9 已正式放弃（不再使用/恢复）；未提交 Git。
- 本轮证据路径：`linker-exp/lld-patched/evidence/`（补丁、构建日志、属性矩阵、`elf-audit-fixed.txt`、`SHA256SUMS.txt`、`barchecker-results.log`）、`linker-exp/lld-patched-fixed/`、`linker-exp/lld-patched-repro/`、`linker-exp/vmrp-pic/`（副本、diff、链接与 QEMU 证据）、`linker-exp/host-tests/`（ASan/UBSan 与功能回归日志）。
