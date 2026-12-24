# 历史归档：BB10 开发工作流（consolidation 前参考）

> **历史归档说明（2026-12-24 文档治理）**：本文件由原 `docs/BB10-DEVELOPMENT-WORKFLOW.md`（blob `d60622077022017331da5f6e1e4122e0777fbc43`）迁移并重命名，完整保留原文。文件记录 consolidation 之前的开发流程、旧路径（如 `ra136-adapt/scripts/`、`bb10-mrp/`、`bb10-nanocoat/`）与旧项目状态（如 `PAUSED`），**仅作历史参考，不是当前操作规范或当前状态依据**。当前状态见根 [`PROJECT-STATE.md`](../../../PROJECT-STATE.md)，文档索引见 [`docs/INDEX.md`](../../../docs/INDEX.md)，构建/验证见 [`docs/BUILD-AND-VALIDATION.md`](../../../docs/BUILD-AND-VALIDATION.md)，Q10 真机操作边界见 [`docs/operations/Q10-DEVICE-OPERATIONS.md`](../../../docs/operations/Q10-DEVICE-OPERATIONS.md)。

---

# BB10 开发、构建、验证与发行工作流

> 文档建立日期：2026-12-22
> 适用范围：BB10（Q10 / OS 10.3）RetroArch 1.3.6.3-ES2 适配项目，包括前端、nano_j2me 核心、VMRP 核心及辅助模块。
> 本文只定义流程与边界；不替代项目状态与操作规则。

## 0. 证据等级

本文使用以下标记，不得混用：

- `[CONFIRMED]`：现存脚本、配置、记录或既有验收结果明确支持；
- `[OBSERVED]`：2026-12-22 只读检查实际观察到；
- `[HISTORICAL]`：历史实验或已完成任务的记录；
- `[RECOMMENDED]`：面向未来开发流程的建议，尚未实现；
- `[UNKNOWN]`：证据不足，尚不能确认。

解释原则：配置存在不等于构建成功；构建成功不等于静态检查通过；静态检查通过不等于 Q10 真机验收通过。

---

## 1. 文档目的与适用范围

本文是 BB10 后续开发、构建、验证和发行的统一工作流程入口 `[RECOMMENDED]`。三份核心文档的职责分工如下 `[CONFIRMED]`：

| 文档 | 角色 | 说明 |
|---|---|---|
| `AGENTS.md` | 操作规则 | 模型/代理规则、任务工作流、证据驱动调试、代码与执行控制、授权与报告要求 |
| `PROJECT-STATE.md` | 当前项目状态 | 暂停/恢复唯一权威入口、RC 基线身份、设备快照、LFS64 状态、归档与未决问题 |
| `docs/BB10-DEVELOPMENT-WORKFLOW.md`（本文） | 开发流程 | 源码仓库职责、工具链矩阵、构建、验证、BAR 打包、发行与 Git 边界 |

冲突处理原则 `[CONFIRMED]`：

1. 项目当前状态（基线、暂停/恢复、已完成项）以 `PROJECT-STATE.md` 为准；
2. 操作约束与授权规则以 `AGENTS.md` 为准；
3. 历史专题文档（`ra136-adapt/README.md`、`KNOWN-ISSUES.md`、`BAR-PACKAGING.md`、`source-inventory.md`）可作技术参考，但其中与 `PROJECT-STATE.md` 或现存脚本不一致的内容不得作为当前状态依据。

---

## 2. 当前项目基线

### 2.1 当前状态

- `[CONFIRMED]` `PROJECT-STATE.md:3,143-146`：状态为 **`PAUSED — RC BASELINE FROZEN — NO PENDING BLOCKERS`**。未获独立批准，不得安排设备写入或基线升级；暂停期间不重建、不重装、不升级基线。
- `[CONFIRMED]` `PROJECT-STATE.md:176-180`：恢复条件仅限：具体用户可见发布/维护需求；新证据实质改变开放问题严重度或归因；明确授权的 O2 调查。

### 2.2 正式源码仓库

| 仓库 | 角色 | 分支 / HEAD（2026-12-22 只读查询） | 工作区状态 |
|---|---|---|---|
| `projects/retroarch/` | RetroArch 前端正式源码副本 | `bb10-lfs64` / `93adc9c27a333cbacbe120d8de4f9c6a2012e164` | 干净 `[OBSERVED]` |
| `projects/java/` | nano_j2me 正式源码副本 | `bb10` / `9925f37ddbbb558d2aaa61bdb68a979bc6b1cc8e` | 干净，ahead 1 `[OBSERVED]` |
| `projects/mrp/` | VMRP 正式源码副本 | `bb10` / `fd7d7949999ef942efcd668c05797536e1a4b8e4` | D1 修改未提交（5 文件）`[OBSERVED]` |
| `modules/midi-synth/` | VMRP MIDI 辅助模块 | 非独立 Git 仓库（无自身 `.git`）`[OBSERVED]` | 位于根仓库忽略目录 `modules/midi-synth/`（`.gitignore` 精确规则） |
| `ra136-adapt/work/src/input_probe/` | 输入诊断核心（非正式产品） | 非独立 Git 仓库（无自身 `.git`）`[OBSERVED]` | 位于根仓库忽略目录 `ra136-adapt/work/` |

候选 BB10 整理基线（阶段 7/8/8A）`[OBSERVED]`：

- `projects/java`、`projects/mrp` 当前正式工作区仍分别保持原始 `bb10` 历史（HEAD `9925f37…` / `fd7d794…`），尚未切换 canonical 路径或分支；原 `bb10` 分支保留用于历史追溯，研究资料原件仍在旧分支中。
- 候选集成 worktree：`$WORKTREES_ROOT/java-bb10-clean`（`bb10-clean` / `16221d75…`，6 个逻辑提交）与 `$WORKTREES_ROOT/mrp-bb10-clean`（`bb10-clean` / `25dd5762…`，5 个逻辑提交）；RetroArch 继续使用 `projects/retroarch`。
- Java Host 验收：Host 构建 **PASS**（371/371）；固定环境 `NJ_PYTHON=$PROJECT_ROOT/ra136-adapt/work/venv/nano-ttf-ft2143/bin/python`（Pillow 13.0.0 / FreeType 2.14.3）完整 CTest **PASS**（216 passed / 4 skipped / 0 failed）；系统 FreeType 2.15.0 下 `test_ttf` 为已知环境限制（215 passed / 4 skipped / 1 failed）。
- MRP 外置 worktree 使用 Makefile 时需显式传入真实 MIDI 路径：`MIDI_DIR=$PROJECT_ROOT/modules/midi-synth`；`bb10-clean` 默认相对路径仅对应 canonical `projects/mrp` 布局。
- 上述候选分支的 QNX 构建、Q10 真机验收和 BAR 操作仍需独立授权；`bb10-clean` 尚未替代原始 `bb10` 工作区。

根管理仓库（2026-12-22 只读查询）`[OBSERVED]`：

- 分支 `master`，HEAD `bd5633d04dec1fb1c6d0c6c86530a4b90acb2380`（2026-12-22 审计只读查询）；
- 工作区不干净：`AGENTS.md`、`PROJECT-STATE.md`、`docs/BB10-DEVELOPMENT-WORKFLOW.md` 有未提交修改（文档审计同步），`bb10-mrp/` 下存在受保护目录的已修改二进制；存在大量未跟踪文档/研究/日志；
- `.gitignore` 忽略 `ra136-adapt/work/`、`ra136-adapt/cores/*.so`、`ra136-adapt/**/*.so`、`ra136-adapt/**/*.bar`、`ra136-adapt/runtime/`、`ra136-adapt/baseline-*/cores/` 等 `[CONFIRMED]`。

### 2.3 当前正式运行基线（RC）

`[CONFIRMED]` `PROJECT-STATE.md:10-19`：

| 项 | 值 |
|---|---|
| RC BAR | `ra136-adapt/dist/RetroArch-1_3_6_3-ES2-ra136-20261207.bar`，83,994,399 B，sha256 `73a063e79286b79d2c7b430ec2b296126a328afb5a377124a06098221f3730c3` |
| 实装 ELF | `82571bfd2157c3d3f09a02b77d8fe139e7dc4894bed3112260c5cf0381ced94c`，1,841,654 B（`/apps/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/native/RetroArch`） |
| 应用 | `com.RetroArch…3ISxas`，版本 `1.3.6.3` |
| 设备 | Q10，OS `10.3.3.3216`（SR 10.3.3.2137 未能只读确认） |
| Developer Mode | **ENABLED**（有意设置，不是缺陷） |
| 设备验证 | 2026-12-09 Scoped PASS |
| 参考构建 | `libretro/RetroArch` merge `79bfcb19…` + P03；参考 ELF `32679a57…` 1,846,805 B；same-environment 3/3 可重复；验证 BAR `adac68d0…` 仅验证用未签名 |
| 原版 2017 溯源 | 不可由公开材料精确重建（pre-rebase 快照已被 force-push 抹除） |

当前正式核心（`ra136-adapt/cores/`，与 `dist/SHA256SUMS-20261207.txt` 一致）`[CONFIRMED]` `[OBSERVED]`：

| 核心 | 大小 | SHA256 | 对应构建目录 |
|---|---:|---|---|
| `cores/vmrp_libretro_qnx.so` | 306,639 B | `93f7635a…`（cksum `2524938555`） | `work/build/vmrp-release2/` |
| `cores/nano_j2me_libretro_qnx.so` | 2,895,899 B | `98872a93…`（cksum `2370928065`） | `work/build/nano-letterbox/` |

### 2.4 冻结发行物与基线快照

`[CONFIRMED]`：

| 目录/文件 | 角色 |
|---|---|
| `ra136-adapt/release/RetroArch-BB10-1.3.6.3-ES2/final/` | 最终冻结发行物归档（`RetroArch.bar`、`SHA256SUMS`、`packaging-audit.txt`、`TEST-REPORT.md`、部署脚本与说明）。`RetroArch.bar` 与 `dist/` 的 RC BAR sha256 相同（`73a063e7…`） |
| `ra136-adapt/dist/` | RC 分发/候选产物目录：原始 stock BAR、正式 RC BAR、已知不可用的 `-dev-mode-bad.bar`、`SHA256SUMS-20261207.txt`、`INSTALL-20261207.md`、`RELEASE-NOTES-20261207.md` |
| `ra136-adapt/baseline-20261207/` | 退出修复前的冻结基线快照（含原版前端、`MHeiM.ttf`、cores、config、脚本、`SHA256SUMS`） |
| `ra136-adapt/baseline-20261207-rc1/` | RC1 真机验证冻结基线（cores、config、补丁、README、`SHA256SUMS`） |
| `ra136-adapt/work/build/*` | 构建产物/实验/诊断变体，不等同于正式产物或冻结基线 |

### 2.5 已完成并冻结的项目

- `[CONFIRMED]` **D4 字体项目**：`COMPLETED — Q10 VALIDATED — SOURCE ALREADY PRESENT IN NANO-J2ME BB10`。D4 采用 opt-in 125% 线性覆盖率增益，已通过 Q10 指定样本真机验收；源码效果已存在于 nano-j2me 正式 `bb10` 分支（源码引入提交 `915cc86e2d5854f35c0fd10d5191f8d76959bc86`，核验 HEAD `354476e13875f42e61653a34dd2be374fb2529de`（D4 核验时历史快照；当前 nano-j2me `bb10` HEAD 已推进至 `9925f37ddbbb558d2aaa61bdb68a979bc6b1cc8e`，`354476e` 为其祖先，当前工作区干净）；三个源码文件与 D4 版本逐字节一致），无需再次 cherry-pick、merge 或修改源码。根管理仓库提交 `f57df27c84790ae5549d3261978eb840b185118a` 是含嵌套源码与文档/证据的混合提交，不是 nano-j2me 提交，不得整体移植。D4 保持冻结，不再重新研究；本次仅静态 Git/源码核验，未执行 `fetch`、未重新构建或操作 Q10。其详细原始证据位于受保护目录 `ra136-adapt/docs/research/java-font-display/stage-d/`，本次未读取，执行时以“不得进入/修改”为硬约束。
- `[CONFIRMED]` **VMRP 退出修复**：必须保留 `br_exit` / `mr_exit` callback 路径，不得回退到 `exit(0)` / `exit(1)`（`AGENTS.md:212-213`，`ra136-adapt/KNOWN-ISSUES.md:58-79`）。`[HISTORICAL]` 2026-12-07 真机验证通过：退出后 RA 保持运行，黑屏 + 提示，可经菜单 Close Content 重新加载；不发送 SHUTDOWN。
- `[CONFIRMED]` **LFS64**：已集成到当前 RetroArch 正式源码/生产基线（`projects/retroarch/`，分支 `bb10-lfs64`，HEAD `93adc9c27a333cbacbe120d8de4f9c6a2012e164`），用户已确认通过，不需要重新开展实验或单独验证，也不作为构建或发布的前置条件。`PROJECT-STATE.md` 第 1.1 节已同步记录该状态；2026-12-10 实验记录（第 4 节）仅作为历史保留。2026-12-07 冻结 RC BAR 是历史发行物，其原始身份、大小、SHA256 和验收记录不变，不得声称该历史 BAR 自动包含后来集成的 LFS64 基线。本文不将 LFS64 列为待确认事项或“待恢复功能”。
- `[CONFIRMED]` **Java 字体清晰度研究（O1）**：`CLOSED — EXPECTED_MODE_DIFFERENCE（静态支持，未运行时量化）`，RC impact: None，不归类为 RC 回归（`PROJECT-STATE.md:104,199-209`）。
- `[CONFIRMED]` **Java 首次进入 BGM 静音（O2）**：低严重度，Deferred，未归因，未授权重建或设备调查（`PROJECT-STATE.md:105,162-164`）。
- `[CONFIRMED]` **Docker GCC9**：已确认不可用并正式放弃，不再纳入开发流程（见第 4 节）。

### 2.6 受保护范围（不得进入、读取内部或修改）

`[CONFIRMED]` 本阶段保护范围：

- `bb10-mrp/`、`bb10-nanocoat/`
- `ra136-adapt/docs/research/java-font-display/stage-d/`
- 所有 `evidence/`、`q10-root/`、`Games/Java/`
- `.upstream-git/`、`.opencode/`、`.git/`（含各子仓库 `.git/`）
- 所有冻结基线与正式发行物（`baseline-*`、`release/`、已发布 `dist/` 产物）
- 外部 detached worktree `$EXTERNAL_WORKTREE`
- D4 字体项目及其证据

普通构建脚本中对受保护路径的引用可以阅读，但不得据此进入受保护目录执行构建或测试。`bb10-mrp/` 中的原始 `vmrp-miyooflip` 与 `third_party/nano-j2me-src` 不得直接修改；适配修改应在 `projects/` 下的对应项目仓库进行（当前 Java 已迁移至 `projects/java`，RetroArch 已迁移至 `projects/retroarch`，MRP 已迁移至 `projects/mrp`）`[CONFIRMED]` `ra136-adapt/source-inventory.md:20-21,42-43`。

---

## 3. 子仓库职责与修改边界

| 仓库 | 职责 | 当前分支/基线 | 依赖 | 修改入口 | 验证方式 |
|---|---|---|---|---|---|
| `projects/retroarch/` | RetroArch 前端（QNX/BB10 平台、输入、视频上下文、libretro 前端） | `bb10-lfs64` / `93adc9c…` | QNX/BBNDK 系统库：EGL/GLESv2、screen、freetype、socket、asound、OpenAL、png、z、bps、packageinfo 等；补丁来自 `ra136-adapt/patches/` | 前端源码 + `ra136-adapt/patches/retroarch-136-es2-79bfcb19/`（当前 P03） | QNX/qcc 构建 + ELF/ABI 静态检查 + （授权后）Q10 真机回归 |
| `projects/java/` | J2ME/MIDP 运行时 libretro 核心（C99，CMake/Ninja） | `bb10` / `9925f37…` | QNX 下链接 `socket`、`m`、libc；可选 zlib 等；不依赖 VMRP/midi-synth | `src/port/libretro/`、`src/`、`cmake/`、`CMakeLists.txt` | Host CMake/CTest + `nj_fixtures`；QNX 交叉构建；Q10 真机验收需授权 |
| `projects/mrp/` | Mythroad/MRP 模拟器 libretro 核心（native ARM 后端） | `bb10` / `fd7d794…` | `modules/midi-synth`（默认 `VMRP_ENABLE_MIDI=1`，`MIDI_DIR` 默认解析到 `modules/midi-synth` 且可外部覆盖）；QNX 链接 `socket`、`m`、libc；保留 `br_exit`/`mr_exit` 退出修复 | `frontends/libretro/libretro.c`、`backend_native_arm.*`、`compat_qnx.c`、`Makefile.qnx.native` | QNX/qcc 构建 + 依赖/符号检查 + （授权后）Q10 真机回归；仓库内无自动测试目标 |
| `modules/midi-synth/` | 独立 SMF MIDI 播放/合成模块（VMRP 辅助依赖） | 非独立 Git 仓库，受根仓库忽略 | 仅 `-lm`；不依赖 libretro/VMRP | `include/`、`src/`、`Makefile` | `make`、`make test`（`python3 tests/regress.py`）、`make san`（ASan+UBSan） |
| `ra136-adapt/work/src/input_probe/` | BB10/QNX 一次性输入诊断核心（非正式产品） | 非独立 Git 仓库，受根仓库忽略 | 仅复用 VMRP `frontends/libretro/libretro.h` 头文件，不链接 VMRP | `input_probe.c`、`Makefile.qnx` | 加载到 RetroArch 后读取 `<save>/input_probe.csv`；不进入正式发行物 |

依赖关系 `[CONFIRMED]`：

- `projects/mrp` → `modules/midi-synth`：`Makefile.qnx.native` 默认编译 `$(MIDI_DIR)/src/midi_player.c`，并在启用 MIDI 时通过 `CPPFLAGS` 加入 `-I$(MIDI_DIR)/include`（供 `libretro.c` 的 `#include "midi_player.h"` 使用）；可通过 `VMRP_ENABLE_MIDI=0` 关闭（`projects/mrp/Makefile.qnx.native:12-20,31-33`；`modules/midi-synth/README.md:126-127`）。修改 MIDI 逻辑时必须同时回归 VMRP 构建与播放。
- `input_probe` → `vmrp-miyooflip`：仅头文件依赖。
- `nano-j2me-src` 与 VMRP/midi-synth/input_probe 无构建期依赖；三者在运行时由 RetroArch 通过 libretro ABI 动态加载。
- 适配管理层 `ra136-adapt/` 负责脚本、配置、补丁、cores、发行物与归档，不承担源码修改。

Git 边界 `[OBSERVED]`：

- 三个核心仓库均为独立 Git 仓库，各自独立提交；根管理仓库不追踪 `ra136-adapt/work/` 下内容（`.gitignore`）。
- `modules/midi-synth` 与 `ra136-adapt/work/src/input_probe` 当前没有独立 Git 仓库且位于根仓库忽略目录；其版本管理方式 `[UNKNOWN]`，修改前需先明确归属与授权。
- 不得在根仓库使用 `git add -A` 混合提交子仓库或无关工作区内容。
- 冻结发行物、受保护原始项目目录（`bb10-mrp/`、`bb10-nanocoat/`）不得当作普通开发目录。

---

## 4. 工具链矩阵

| 工具链 | 定位 | 适用范围 | 当前策略 | 证据强度 |
|---|---|---|---|---|
| QNX/qcc（BBNDK 10.3.1，QNX 7.1，GCC 4.6.3） | **唯一主工具链** | BB10 正式开发及构建 | 默认使用；所有默认构建流程、示例命令均以 QNX/qcc 为准 | **强**：现存生产脚本直接调用 `qcc -Vgcc_ntoarmv7le` 或经 `bb10-env.sh`/`bb10-qnx.cmake` 提供；有实际构建记录与产物（`build-retroarch-136.sh`、`build-nano-136.sh`、`Makefile.qnx.native`、`docs/archive/research/toolchain-comparison/TOOLCHAIN-COMPARISON-REPORT.md:75-84`） |
| XIAZY Clang 19 + LLD 19 | 备用技术路线 | 仅当 qcc 遇到明确且无法通过正常方式解决的问题时，针对具体问题评估 | **不作为默认构建工具链**；不写入默认生产命令；不自动视为正式构建验收 | **有限**：有离线编译/链接、barchecker（PIE+RELRO）、ELF/ABI 差分、主机 ASan/UBSan 等实验记录（归档文档 `docs/archive/research/toolchain-comparison/TOOLCHAIN-COMPARISON-REPORT.md`）；**无 Q10 设备加载/运行/性能证据**；依赖实验包装器与实验性 LLD 修补 |
| Docker GCC9 | 已放弃 | 不适用 | 已确认不可用并正式放弃；不再使用、不恢复、不纳入后续计划 | 已确认不可用（历史结论）；本文不提供 GCC9 命令 |

说明：

- 目标 ABI/架构（生产）`[CONFIRMED]`：ARMv7le、ELF32 little-endian ARM EABI5、softfp；前端 PIE（ET_DYN），核心为 ET_DYN 共享库。
- `bb10-nanocoat/toolchain/bb10-env.sh` 与 `bb10-qnx.cmake` 为受保护文件，具体环境变量/搜索路径 `[UNKNOWN]`，仅确认生产脚本依赖其提供 `qcc`/sysroot。
- Clang 19 备用路线要点见第 5.4 节；GCC9 不出现在任何命令或可选工具链模板中。

---

## 5. 主程序（RetroArch）构建流程

### 5.1 正式源码与构建脚本

- `[CONFIRMED]` 源码副本：`projects/retroarch/`（上游 `libretro/RetroArch` merge `79bfcb19cef9a937dea337bc56dbf23a25bde2a2` + P03）；脚本 `release-lfs64` 变体默认读取此目录 `[CONFIRMED]` `build-retroarch-136.sh:31-32,74-79`。
- `[CONFIRMED]` `off32`/`off64` 变体默认读取旧快照 `work/src/retroarch-136-es2`（ShiftyAxel 快照 `f6ebceb…`），补丁目录 `patches/retroarch-136-es2/` `[CONFIRMED]` `build-retroarch-136.sh:31,77-78,90-92`。参考构建（RC 溯源）使用 `/tmp/opencode/ra-base-79bfcb19`（HEAD `79bfcb19…`，P03 未提交，diff 哈希 `f1bb1cb5…254`）`[CONFIRMED]` `PROJECT-STATE.md:44-49,128-129`。
- `[CONFIRMED]` 前端补丁：
  - `patches/retroarch-136-es2-79bfcb19/0001-P03-qnx-ctx-video-monitor-get-fps.patch`：`gfx/drivers_context/qnx_ctx.c` 的 `video_monitor_get_fps` 增加 `video_info` 参数；
  - legacy 补丁 `0001-qnx-build-fixes.patch`（`qnx_input.c` 相对包含路径、`jsonsax.c` 的 `index/rindex`）与 `0002-qnx-platform-parity.patch`（BB10 沙盒路径、DPI 查询）。
- `[CONFIRMED]` 仓库内 `pkg/qnx/.cproject` 是 Eclipse/QCC 工程描述（armle-v7、`-marm -mcpu=cortex-a9 -mfpu=neon`、`-pie`、EGL/GLESv2/freetype/screen 等），但存在旧 `src/` 布局引用，且仓库无 QNX Makefile；**实际 BB10 构建以 `ra136-adapt/scripts/build-retroarch-136.sh` 为准**。`pkg/qnx/bar-descriptor.xml` 声明 `platformArchitecture=armle-v7`、版本 `1.3.6 build 3`；`version.h` 为 `1.4.0`，版本差异属已知待确认项（见第 11 节）。

### 5.2 命令（来自现存脚本与项目状态，本阶段未执行）

`[CONFIRMED]` 脚本用法：`build-retroarch-136.sh <off32|off64|release-lfs64|both> [--src DIR]`，必须用 POSIX `sh`/`bash` 运行，不能使用 zsh `[CONFIRMED]` `build-retroarch-136.sh:23-26`。

参考构建命令（来自 `PROJECT-STATE.md:130-131`，仅在获授权构建时使用）：

```sh
SKIP_PATCHES=1 ra136-adapt/scripts/build-retroarch-136.sh off32 --src /tmp/opencode/ra-base-79bfcb19
```

脚本自身参数形式：

```sh
sh ra136-adapt/scripts/build-retroarch-136.sh <off32|off64|release-lfs64|both> [--src DIR]
```

`[RECOMMENDED]` 任何实际构建前须确认：`PROJECT-STATE.md` 允许该工作项、已获得构建授权、不会覆盖冻结产物；默认只做只读检查。

### 5.3 工具链、关键参数与产物

`[CONFIRMED]` `build-retroarch-136.sh:171-314`：

- 环境：`. "$WS/bb10-nanocoat/toolchain/bb10-env.sh"`（受保护，内部 `[UNKNOWN]`）；`CC=qcc`，`TARGET=-Vgcc_ntoarmv7le`。
- 编译参数要点：`-O2 -fstack-protector-strong -mfloat-abi=softfp -mfpu=vfpv3-d16 -mthumb -mlittle-endian -fPIE -frecord-gcc-switches -marm -mcpu=cortex-a9 -mfpu=neon -std=gnu99`；`-Wall -Wno-switch -Wno-parentheses -Wno-unused`；大量 `HAVE_*` 宏（BB10、EGL、GLESv2、GLSL、FREETYPE、NEON、NETWORKING、`_FORTIFY_SOURCE=2` 等）；include `$QNX_TARGET/usr/include/freetype2`、`$QNX_TARGET/../target-override/usr/include`、`$SRC/libretro-common/include`。
- 编译单元：`griffin/griffin.c` 单 TU，另编译 3 个 NEON 汇编对象（`float_to_s16_neon.S`、`s16_to_float_neon.S`、`sinc_resampler_neon.S`）。
- 链接：`qcc -Vgcc_ntoarmv7le -fPIE -pie` + `-lbps -lpackageinfo -lsocket -lasound -lOpenAL -lpng -lc -lz -lscreen -lEGL -lGLESv2 -lfreetype -lm`。
- 变体与输出：

| 变体 | 输出目录 | 说明 |
|---|---|---|
| `off32` | `ra136-adapt/work/build/retroarch-136-off32/` | 不含 `-D_FILE_OFFSET_BITS=64`；输出 `RetroArch`、`griffin.o`、汇编 `.o`、`build.log`、`BUILD-INFO.txt` |
| `off64` | `ra136-adapt/work/build/retroarch-136-off64/` | 追加 `-D_FILE_OFFSET_BITS=64` |
| `release-lfs64` | `ra136-adapt/work/build/release-lfs64/` | 使用 `79bfcb19` 源码 + P03，追加 `-D_FILE_OFFSET_BITS=64`；该目录为脚本独立输出目录；LFS64 已集成正式基线的状态见 2.5 |

- 输出隔离：清理仅限上述白名单目录，使用 `find -mindepth 1 -delete`；不写入 `bb10-mrp/` 或 `bb10-nanocoat/`。
- `BUILD-INFO.txt` 记录：`source_head`、`source_dirty`、`source_status_count`、`source_diff_sha256`、`patch_dir_sha256`、`upstream_commit` 等 `[CONFIRMED]` `PROJECT-STATE.md:86-91`。
- `-D_FILE_OFFSET_BITS=64` 机制：QNX 据此推导 `__OFF_BITS__=64`，使 `readdir/stat/lseek/fopen/open` 等映射到 `*64` 符号 `[CONFIRMED]` `build-retroarch-136.sh:231-235`。

### 5.4 构建失败记录要求与 Clang 备用路线

- `[RECOMMENDED]` 构建失败时必须保存：完整命令与参数、源 HEAD/脏状态与 diff 哈希、补丁目录哈希、工具链版本、`build.log`（写入 `/tmp`，只回过滤后的错误行与尾部）、产物/失败阶段（编译/链接/打包）、是否影响现有基线。遵循 `AGENTS.md` 工具输出与证据驱动调试规则；禁止猜测-补丁-部署循环。
- `[CONFIRMED]` Clang 19 + LLD 19 备用路线仅根据现有实验资料整理，不是默认生产构建，不在本文提供默认生产命令：
  - 环境与适配：实验镜像中 `clang 19.1.7`，使用实验包装器剥离 `-Vgcc_ntoarmv7le`、补充 `-lc`、链接库顺序与 QNX sysroot；GNU ld 2.45 armnto 不支持 PIE/RELRO，需改用 LLD 19 并采用 `-m armelf_linux_eabi`、`-pie`、`-z relro`、QNX 解释器 `/usr/lib/ldqnx.so.2`、`crt1S.o` 等。
  - 实验性修补：LLD 19.1.7 的 `.ARM.attributes` 仅保留首个输入段，实验在独立 LLD 源码副本实现属性合并；VMRP 手写汇编的 TEXTREL 在独立副本改为 `adr`/`GOT_PREL`；均未修改生产源码。
  - 结果：三组件可在实验环境编译链接并通过 `blackberry-barchecker`（PIE+RELRO）与静态审计；RetroArch 约 2.24 MB 与生产 1.85 MB 不等价；Clang 记录输出路径导致可复现性路径敏感；VMRP 风险最高。
  - 限制：**无 Q10 设备加载/运行/性能验证**；不能视为正式构建验收；不同 runtime helper（compiler-rt vs QNX libgcc/libc）禁止直接混用；仅在 qcc 出现明确且无法正常解决的问题时针对具体问题评估。
  - 证据来源：归档文档 `docs/archive/research/toolchain-comparison/TOOLCHAIN-COMPARISON-REPORT.md`（工具链对比报告）与 `ra136-adapt/work/toolchain-compare-20261217/` 实验文档/脚本；原始 `evidence/` 未读取 `[UNKNOWN]` 部分细节。

---

## 6. 核心库构建流程

### 6.1 nano_j2me

- `[CONFIRMED]` 正式源码：`projects/java/`（CMake ≥3.16，C99，项目版本 0.6.1）。
- `[CONFIRMED]` 正式脚本：`ra136-adapt/scripts/build-nano-136.sh`：
  - 加载 `bb10-env.sh`，使用工具链文件 `../bb10-nanocoat/toolchain/bb10-qnx.cmake`（受保护，内部 `[UNKNOWN]`）；
  - 构建目录 `ra136-adapt/work/build/nano-letterbox`；
  - CMake/Ninja 参数：`-G Ninja -DCMAKE_BUILD_TYPE=Release -DNJ_BUILD_TESTS=OFF -DNJ_BUILD_SDL2=OFF -DNJ_BUILD_CLI=OFF -DNJ_BUILD_LIBRETRO=ON -DNJ_LIBRETRO_NO_SHUTDOWN=OFF -DNJ_BUILD_POSIX_NETWORK=OFF -DNJ_BUILD_WEB=OFF -DNJ_BUILD_EMBEDDED_PORTS=OFF -DNJ_LIBRETRO_LETTERBOX=enabled`；
  - 构建目标 `nano_j2me_libretro`，输出 `work/build/nano-letterbox/libretro/nano_j2me_libretro.so`；
  - **脚本末尾直接复制到 `ra136-adapt/cores/nano_j2me_libretro_qnx.so`** `[CONFIRMED]` `build-nano-136.sh:33-35`。因此该脚本会改动正式 cores 目录；在冻结期间或未获提升授权时不得运行。
- `[CONFIRMED]` CMake 目标要点：`cmake/NjRunners.cmake:124-209`，PIC、输出名 `nano_j2me_libretro`（无 `lib` 前缀）、`-Wall -Wextra -Werror=format -fvisibility=hidden`，链接 `nj2me`、QNX `socket`、`Threads::Threads`，UNIX 下 `-Wl,--as-needed -Wl,--no-undefined`；交叉编译默认 `NJ_THREADED_DISPATCH=0`。
- `[CONFIRMED]` 依赖：`libsocket.so.3`、`libm.so.2`、`libc.so.3`（`source-inventory.md:33-35`）；libretro API version 1；`core_options_version = "2.0"` 并保留 legacy 回退。
- `[CONFIRMED]` Host 验证命令（来自 `nano-j2me-src/README.md:133-156` 与 `docs/BB10-ADAPTATION.md:38-74`，本次未执行）：
  ```sh
  cmake -S . -B build -G Ninja
  cmake --build build
  cmake --build build --target nj_fixtures
  ctest --test-dir build --output-on-failure
  ```
  BB10 同步分支推荐 host 配置含 `-DNJ_BUILD_LIBRETRO=ON -DNJ_BUILD_CLI=ON -DNJ_BUILD_SDL2=OFF -DNJ_BUILD_EMBEDDED_PORTS=OFF -DNJ_BUILD_WEB=OFF -DNJ_LIBRETRO_LETTERBOX=enabled`；`docs/BB10-ADAPTATION.md:66-74` 记录 2026-12-21 Host ctest 171/173（2 个 CLI-harness 测试未通过，路径相关失败；未被标记为预期失败）、QNX 交叉构建 PASS、Q10 安装/运行 NOT TESTED、BAR 打包/安装 NOT PERFORMED `[HISTORICAL]`。
- `[CONFIRMED]` 当前已知限制：`build-nano-136.sh` 不设置 `-D_FILE_OFFSET_BITS=64`、不清理旧构建目录、不设置 `NJ_LIBRETRO_PROFILE_TIMING`（默认 OFF）；nano 不使用 `midi-synth`（内置 `NJ_ENABLE_MIDI`）。

### 6.2 VMRP

- `[CONFIRMED]` 正式源码：`projects/mrp/`（`bb10` 分支）。当前 QNX 正式路径为 native ARM 后端 `Makefile.qnx.native`（`BB10-ADAPTATION.md:9-10`，`source-inventory.md:9-12`）。
- `[CONFIRMED]` `Makefile.qnx.native` 要点：
  - `CC ?= qcc`，`QNX_FLAGS := -Vgcc_ntoarmv7le -D_QNX_SOURCE`；
    - 注意：GNU Make 自带默认变量 `CC=cc`，`CC ?= qcc` 不一定采用 qcc；实际构建必须显式传入 `CC=qcc`；
  - `CFLAGS ?= -O2 -g -Wall -Wextra`，追加 `-std=gnu99 -fPIC -DNETWORK_SUPPORT -DVMRP -DVMRP_LIBRETRO -DVMRP_ENABLE_NATIVE_ARM`；
  - 源：`network.c fileLib.c vmrp.c utils.c rbtree.c bridge.c memory.c cJSON.c guest_memory.c arm_runtime.c backend_native_arm.c compat_qnx.c frontends/libretro/libretro.c` + `backend_native_arm.S`；
  - MIDI：默认 `VMRP_ENABLE_MIDI ?= 1`，`MIDI_DIR` 默认解析到 `modules/midi-synth` 且保留外部覆盖，编译 `$(MIDI_DIR)/src/midi_player.c` 并在启用时通过 `CPPFLAGS` 加 `-I$(MIDI_DIR)/include`；
  - 链接：`-shared`，`-lsocket -lm`；
  - 默认输出目录 `/tmp/opencode/vmrp-qnx-native`，产物 `vmrp_libretro_qnx.so`。
  - 直接调用示例（仅文档示例，不代表已执行或已验证；须从仓库根目录执行并另行授权；不自动复制到 `cores/`）：
    ```sh
    make -C projects/mrp \
      -f Makefile.qnx.native \
      CC=qcc \
      BUILD_DIR=/tmp/opencode/vmrp-qnx-native
    ```
    （`BUILD_DIR` 应替换为实际获准的独立输出目录，且不得指向冻结基线或正式发行目录；执行前必须加载正确的 QNX 环境并具备对应 sysroot。）
- `[UNKNOWN]` 当前没有找到从 `projects/mrp` 一键构建并提升到 `cores/` 的专用生产脚本；历史正式产物对应 `work/build/vmrp-release2/vmrp_libretro_qnx.so`（306,639 B，`93f7635a…`）`[CONFIRMED]`，但 `vmrp-release2` 的确切生成命令未保存/未确认。`build-cores-off64.sh` 仅构建 off64 实验变体（见 6.3）。
- `[CONFIRMED]` **VMRP 311,359 B 实验产物来源（2026-12-22 核验）**：311,359 B / SHA256 `efa5ed4fcdb350bdfcf0f63c2bcd2bcafaebc2c87d2796dd52313a76a2929f36` 来自另一受保护源码副本 `bb10-mrp/vmrp-miyooflip` 的 `-O2` 构建（构建日志与 DWARF `comp_dir` 支持），缺少 `br_exit`/`mr_exit` 回调修复；不是当前正式源码仓库 `projects/mrp`（`bb10` / `fd7d794`）的构建结果。306,639 B 历史生产核心（`93f7635a…`，cksum `2524938555`）含退出回调修复并有生产记录支持；二者分类 `DIFFERENT SOURCE`。仍 `UNKNOWN` 的仅为 `vmrp-release2` 精确历史构建命令、构建时完整源码快照与受保护副本的精确 commit。
- `[CONFIRMED]` 仓库内无自动测试目标；存在 host 单元测试 `tests/lowpage_decode_test.c` 但未接入 Makefile。修改后至少需：QNX native 交叉编译成功、依赖/符号检查（`libsocket.so.3`、`libm.so.2`、`libc.so.3`）、（授权后）Q10 真机回归。
- `[CONFIRMED]` `Makefile.qnx`（Unicorn 后端）依赖 `../third_party/unicorn-src` 与 `../build/qnx-unicorn-static`，在当前 `projects/mrp` 布局下不存在；不是当前 QNX 正式路径。
- `[CONFIRMED]` 必须保留 `br_exit`/`mr_exit` 退出修复路径，不得回退为 `exit(0)`/`exit(1)`。

### 6.3 off64 构建与 ABI 检查（实验/验证用途）

- `[CONFIRMED]` `ra136-adapt/scripts/build-cores-off64.sh [vmrp|nano|both]`（默认 `both`）：
  - VMRP 源码路径为 `bb10-mrp/vmrp-miyooflip`（受保护目录，仅脚本读取），`CC="qcc -D_FILE_OFFSET_BITS=64"`，输出 `work/build/vmrp-off64/`；
  - nano 源码路径为 `bb10-mrp/third_party/nano-j2me-src`（受保护目录），`CMAKE_C_FLAGS` 加 `-D_FILE_OFFSET_BITS=64`，输出 `work/build/nano-off64/`；
  - 注意其源码路径与 `work/src/` 副本不同；2026-12-22 核验已确认该受保护副本的 `-O2` 产物 311,359 B 与正式生产核心 306,639 B 分类为 `DIFFERENT SOURCE`，产物不复制到 `cores/`。
- `[CONFIRMED]` `ra136-adapt/scripts/check-offbits-abi.sh <BEFORE> <AFTER>`：只读分析，使用 `ntoarm-readelf --dyn-syms` 检查 `readdir/readdir_r/stat/lstat/fstat/lseek/open/fopen/fstatvfs/statvfs` 是否切换到 `*64` 符号，并打印导入符号 delta；不验证运行时行为。

### 6.4 辅助模块

- `[CONFIRMED]` `midi-synth`：独立 `Makefile`（`CC ?= cc`，`-O2 -g -std=c99 -Wall -Wextra -Wshadow -Wpointer-arith`，`-lm`）；`make` 构建 `midi_render`/`state_test`，`make test` 运行 `python3 tests/regress.py`，`make san` 构建 ASan+UBSan 版本。VMRP 默认直接编译其 `src/midi_player.c`，因此修改后必须同时验证 `midi-synth` 自身测试与 VMRP 构建/真机音频。
- `[CONFIRMED]` `input_probe`：诊断核心，`Makefile.qnx` 使用 `qcc -Vgcc_ntoarmv7le -D_QNX_SOURCE -std=gnu99 -O2 -fPIC`，输出 `input_probe_libretro_qnx.so`；仅用于诊断，不进入正式 cores/BAR/发行物。

---

## 7. 产物验证流程

按产物类型定义验证项；具体命令须在获授权后执行。当前存在的自动化仅覆盖部分项目，其余为 `[RECOMMENDED]`。

| 产物类型 | 验证项目 | 现有依据/工具 | 状态 |
|---|---|---|---|
| 前端 ELF（`RetroArch`） | 文件身份、大小、SHA256；ELF 架构/ABI（ARMv7le、ELF32、EABI5、PIE/ET_DYN）；`DT_NEEDED`；关键符号/UND 符号集合；与参考 ELF 差异；构建溯源（BUILD-INFO） | `PROJECT-STATE.md:44-55` 记录参考构建静态检查 ELF/架构/ABI 指纹 PASS、UND 符号 315/315 一致；`sha256sum` | 历史记录 `[CONFIRMED]`；无统一自动脚本 `[UNKNOWN]` |
| ARM32/QNX 核心 SO | 文件身份、大小、SHA256/cksum；ELF 架构/ABI；`DT_NEEDED`（`libsocket.so.3`、`libm.so.2`、`libc.so.3`）；`retro_api_version()=1`；关键功能路径（如 VMRP `br_exit`/`mr_exit` 保留）；与正式 cores 差异 | `source-inventory.md:12-41`；`check-offbits-abi.sh`（仅 off64 符号 ABI）；历史构建记录 | 部分 `[CONFIRMED]`；通用自动检查脚本 `[UNKNOWN]` |
| BAR | 归档内 `native/assets/cores/{vmrp,nano}_libretro_qnx.so`、`native/assets/info/*.info`；manifest 资产数/摘要匹配；ELF 标记 `Qnx/Elf`；签名文件已移除；`Application-Development-Mode: false`；无诊断残留（`input_probe`、`rms-diag`、日志、core dump、`.bak`/`.tmp`）；安装与回滚 | `dist/RELEASE-NOTES-20261207.md:29-35`、`packaging-audit.txt`、`dist/INSTALL-20261207.md`、`repack-bar-136.py`、`repack-bar-frontend.py` | 历史 RC 审计记录 `[CONFIRMED]`；无独立自动校验脚本 `[UNKNOWN]` |
| 核心 info | 文件名与核心匹配；`core_options_version` 与 legacy 回退声明；内容与对应核心一致 | `cores/*.info`、`source-inventory.md:36-41` | 人工检查 `[CONFIRMED]` |
| 配置与运行时资源 | `config/retroarch-1.3.6.cfg`、per-core cfg、`runtime/cfunction.ext`、`runtime/mythroad/`、字体 `MHeiM.ttf`；部署时逐键合并而非整份覆盖；权限/属主修正 | `deploy-136.sh`、`BAR-PACKAGING.md:116-129`、`KNOWN-ISSUES.md:157-187` | 脚本存在 `[CONFIRMED]` |

验证分级（不得混写为单一 PASS）`[CONFIRMED]` `AGENTS.md:389-401`：

1. **构建通过**：编译、链接成功并产出预期路径文件；
2. **静态检查通过**：架构/ABI、依赖、符号、哈希、manifest 等检查通过；
3. **Q10 真机验收通过**：安装/运行/回归/回滚经授权在真机验证通过；
4. 未执行项必须标 `NOT TESTED` / `NOT VERIFIED` / `BLOCKED`。

`[RECOMMENDED]` 每次候选产物验收至少记录：产物路径、大小、SHA256（可选 cksum/MD5）、来源构建目录与 `BUILD-INFO.txt`、源 HEAD 与脏状态、工具链与参数、静态检查结果、真机测试记录、验收人/日期、是否获准提升。

---

## 8. BAR 打包和发行流程

### 8.1 默认流程（QNX/qcc）

```text
QNX/qcc 正式源码构建
  ↓
独立构建产物（work/build/...）
  ↓
候选产物（记录大小/SHA256/BUILD-INFO/来源）
  ↓
产物验收（静态检查；必要时授权后 Q10 真机验收）
  ↓
单独授权提升到正式核心目录 ra136-adapt/cores/
  ↓
BAR 打包（repack-bar-136.py / repack-bar-frontend.py）
  ↓
BAR 校验（manifest/ELF 标记/哈希/release-mode/无残留）
  ↓
单独授权更新发行目录（dist/、release/、baseline-*）
  ↓
需要时单独授权 Q10 安装及真机验证（install-bar-136.sh / deploy-136.sh）
```

步骤状态表 `[CONFIRMED]`：

| 步骤 | 现有脚本 | 验证依据 | 是否需要新增流程/授权 |
|---|---|---|---|
| QNX/qcc 构建 | `build-retroarch-136.sh`、`build-nano-136.sh`、`Makefile.qnx.native` | 有构建脚本与历史记录 | 运行构建需授权；`build-nano-136.sh` 会直接覆盖 `cores/`，冻结期禁止运行 |
| 独立构建产物 | 上述脚本输出到 `work/build/...` | `[CONFIRMED]` | 不得覆盖 `bb10-mrp/dist/` |
| 候选产物记录 | 部分由脚本生成 `BUILD-INFO.txt` | `[CONFIRMED]` 脚本字段 | `[RECOMMENDED]` 统一记录模板/检查表 |
| 产物验收 | `check-offbits-abi.sh`（仅 off64）；人工/历史审计 | 历史 RC 审计记录 | 无统一自动门禁 `[UNKNOWN]`；`[RECOMMENDED]` 建立 |
| 提升到 `cores/` | 无专用脚本；当前 `build-nano-136.sh` 直接复制 nano，VMRP 手动 | `source-inventory.md:62-79` | **必须单独授权**；冻结期间禁止 |
| BAR 打包 | `repack-bar-136.py`（核心+info+字体）；`repack-bar-frontend.py`（替换前端 ELF） | 脚本实现 `[CONFIRMED]` | 会生成新 BAR；需授权与输出路径确认 |
| BAR 校验 | 无单一脚本；历史靠 `barchecker`/审计记录 | 历史记录 | `[RECOMMENDED]` 固化校验清单 |
| 更新 `dist/`、`release/`、`baseline-*` | 无专用脚本 | 冻结记录 | **必须单独授权**；不得覆盖冻结发行物 |
| 设备安装/部署 | `install-bar-136.sh`、`deploy-136.sh` | 脚本实现 `[CONFIRMED]` | 默认只读 `--check`；`--apply`/安装/写入/重启**必须显式授权** |

### 8.2 打包脚本行为要点

- `[CONFIRMED]` `ra136-adapt/scripts/repack-bar-136.py`：
  - 参数：`--cores`（默认 `ROOT/cores`）、`--info`（默认同 cores）、`--extra-info`（默认 `ROOT/config/info`）、`--font`（默认 `ROOT/baseline-20261207/MHeiM.ttf`）、输入 BAR、输出 BAR；
  - 校验并写入 `native/assets/cores/{vmrp,nano}_libretro_qnx.so`、`native/assets/info/{vmrp,nano}_libretro.info`，额外复制 `fceu_next`/`snes9x_next` info，复制字体到 `native/assets/assets/glui/font.ttf` 与 `native/assets/assets/fonts/MHeiM.ttf`；
  - 删除 `META-INF/{AUTHOR.EC,AUTHOR.SF,RDK.EC,RDK.SF}`，重建 `MANIFEST.MF`（SHA-512、ELF 标记 `Qnx/Elf`、强制 `Application-Development-Mode: false`），不修改 `bar-descriptor.xml`，不签名；
  - 注意 `BAR-PACKAGING.md:46-60` 的旧描述（“只替换/新增 4 个文件”“设置 dev mode true”）已与现存脚本不一致，以脚本为准。
- `[CONFIRMED]` `ra136-adapt/scripts/repack-bar-frontend.py`：替换 BAR 内 `native/RetroArch`（要求前端 ≥500,000 B，`chmod 0555`），删除签名文件，调用受保护 `bb10-mrp/tools/repack_bar.py` 重建 manifest 后强制 `Application-Development-Mode: false`；内部实现 `[UNKNOWN]`（受保护文件未读取）。
- `[CONFIRMED]` BAR 更新不等于 appdata 更新：1.3.6 从 appdata `data/cores`、`data/info` 扫描核心，安装 BAR 不会刷新已有 `data/cores`；整包分发后仍需 `deploy-136.sh --apply` 或卸载重装（`BAR-PACKAGING.md:74-85`）。
- `[CONFIRMED]` 部署脚本：
  - `deploy-136.sh`：默认 `--check` 只读；`--apply` 写设备前创建 `.ra136-adapt-backup-<stamp>` 备份并逐键合并 `/accounts/1000/shared/misc/retroarch/retroarch.cfg`，安装 cores/info 到 appdata `data/`，安装 per-core cfg、runtime（`cfunction.ext`、`mythroad/`）与字体，修正属主/权限；`--restore <backup-dir>` 回滚；所有设备写入需显式授权。
  - `install-bar-136.sh`：经 BBNDK `blackberry-deploy` 安装 BAR，需 `Q10_PASSWORD`、Java 8、`BarDeploy.jar` 及 TLSv1 兼容设置；默认 BAR 为正式 RC BAR；安装需授权。
  - `migrate-content-136.sh`：默认 `--check`；`--apply` 复制 SD 卡 `ROMS/{Mrp,J2ME,Java}` 到 `shared/misc/retroarch/content/{Mrp,J2ME,Java}` 并修正权限，不删除原件；需授权。

### 8.3 提升与发行授权边界

`[CONFIRMED]` 与 `[RECOMMENDED]` 综合：

- 将 `work/build/<variant>` 提升到 `ra136-adapt/cores/` 前必须：产物来源明确（脚本/参数/源 HEAD/补丁）、大小与 SHA256 记录、静态 ABI/依赖检查通过、相关回归（含真机，若该变更影响设备行为）通过、获得单独提升授权；不得把未验收的实验或诊断变体（如 off64、诊断构建）当作正式核心。
- 更新 `baseline-*`、`dist/`、`release/` 前必须：获得单独发布/基线授权；同步更新 `SHA256SUMS` 与发布说明；确保 `dist/` 与 `release/` 的同一 BAR 哈希一致；不得覆盖已冻结发行物（新版本应新建归档/目录并保留旧版追溯）。
- 冻结期间默认禁止：构建、提升、重打包、安装、设备写入、基线升级。`deploy-136.sh --check` 为默认可用的只读检查（仍需遵守当前任务授权）。
- 回滚与追溯方式 `[CONFIRMED]`：`baseline-20261207/`（修复前）、`baseline-20261207-rc1/`（RC1）、`release/.../final/`（最终冻结）保存历史快照；`deploy-136.sh --restore <backup-dir>` 回滚设备配置/核心/运行时；重装同 RC BAR 可回滚应用（配置与存档不在 BAR 内）；通过 `SHA256SUMS`、`packaging-audit.txt`、`TEST-REPORT.md`、`BUILD-INFO.txt` 追溯。

Clang 19 备用路线不改变默认发行流程；其产物不得进入正式 `cores/`/BAR/发行目录，除非另行完整验收与授权（当前无设备证据）。

---

## 9. Git 管理规则

`[CONFIRMED]`：

- 根管理仓库与三个核心子仓库各自独立管理；根仓库 `.gitignore` 忽略 `ra136-adapt/work/` 及部分二进制/产物。
- 当前根仓库 `master` 工作区存在用户未提交修改与未跟踪文件，必须保留，不得覆盖、回退或整理；`bb10-mrp/` 下修改属于受保护目录，不得触碰。
- 不自动 `git commit` / `git push`；不自动 staging；只读检查不构成写操作授权。
- 不把子仓库源码变更与根仓库文档变更混在一次提交；不在根仓库使用 `git add -A`；每个提交必须明确路径范围。
- 修改前检查分支、HEAD、工作树与暂存区；不得覆盖用户改动。

`[RECOMMENDED]` 推荐流程：

```text
源码修改
  ↓
源码仓库只读状态检查（GIT_OPTIONAL_LOCKS=0 git --no-optional-locks status --short --branch）
  ↓
修改和本地验证
  ↓
子仓库独立审查（diff 审查、范围检查）
  ↓
子仓库独立 staging（仅明确路径）
  ↓
子仓库独立 commit（需明确授权）
  ↓
必要时更新根仓库引用或文档（单独授权与提交）
```

只读 Git 查询允许形式 `[CONFIRMED]`：

```sh
GIT_OPTIONAL_LOCKS=0 git -C <repo> --no-optional-locks status --short --branch
GIT_OPTIONAL_LOCKS=0 git -C <repo> --no-optional-locks rev-parse HEAD
GIT_OPTIONAL_LOCKS=0 git -C <repo> --no-optional-locks branch --show-current
```

不得进入 `.git/` 目录内部，不执行索引写入。`modules/midi-synth` 与 `ra136-adapt/work/src/input_probe` 无独立 Git 边界且被根仓库忽略，其版本化方式需另行决定 `[UNKNOWN]`。

---

## 10. 开发任务标准模板

后续任务启动时复制填写；Docker GCC9 不在可选工具链中。

```markdown
# 任务：<简短标题>

## 目标
<一句话目标 + 验收标准>

## 目标仓库
- [ ] projects/retroarch
- [ ] projects/java
- [ ] projects/mrp
- [ ] modules/midi-synth（说明归属）
- [ ] ra136-adapt/work/src/input_probe（仅诊断）
- [ ] 根仓库文档/脚本（说明路径）

## 基线
- 基线 commit：<子仓库 HEAD / 根仓库 HEAD>
- 当前工作区状态（查询日期）：<clean/dirty 摘要>
- 当前项目状态确认：已阅读 PROJECT-STATE.md（暂停/恢复条件是否满足）

## 修改范围（允许）
- <明确文件/目录列表>

## 明确排除范围
- bb10-mrp/、bb10-nanocoat/
- ra136-adapt/docs/research/java-font-display/stage-d/、D4 项目及所有 evidence/
- q10-root/、Games/Java/、.upstream-git/、.opencode/、.git/
- 冻结基线 baseline-*、release/、已发布 dist/ 产物
- 外部 worktree $EXTERNAL_WORKTREE
- <其他>

## 工具链
- 主工具链：QNX/qcc（唯一默认）
- 是否需要评估备用 Clang 19 + LLD 19 路线：<是/否>；理由：<仅在 qcc 明确无法正常解决问题时>

## 构建目标
- 变体/目标：<off32 / off64 / release-lfs64 / nano_j2me_libretro / vmrp_libretro_qnx.so / 无>
- 允许执行的构建命令：<明确列出；未授权则填“无”>
- 输出目录：<work/build/...>

## 验证指标
- 构建通过：<目标产物路径>
- 静态检查：<架构/ABI、依赖、符号、大小、SHA256、manifest 等>
- 真机验收：<是否需要 Q10；需要则另行授权>
- 回归范围：<受影响功能>

## 产物保存位置
- 候选产物：<work/build/...>
- 是否允许提升到 cores/：<否（默认）/是（需单独授权）>

## 是否需要设备
- <否 / 是，需单独授权；默认仅 --check>

## Git 授权
- 允许 staging：<否（默认）/是，仅路径 ...>
- 允许 commit：<否（默认）/是>
- 允许 push：<否（默认）/是>

## 报告要求
- 修改文件、根因/因果说明、构建结果、实际测试结果、未测试项、Git 状态、剩余风险
```

---

## 11. 已知风险与待确认事项

### 11.1 仍为 UNKNOWN 的事项

`[CONFIRMED]` / `[UNKNOWN]`（仅记录，不重启已完成技术项目）：

1. **`work/build/BUILD-INFO.txt` 历史记录不一致**：该文件记录 VMRP 306,621 B / SHA256 `fa93cd481acfae7ed15e945177c2c16f5fc23be9fd9731d9019a98df5733a1af` / cksum `3651638319`（已核实对应 `work/build/vmrp-v4b/` 与 `baseline-20261207-rc1/cores/`，有 2026-12-07 历史设备记录支持；该早期产物已被最终正式核心取代），nano MD5 `c0188241…`（对应 `baseline`/`rc1` 或旧 `nano`），而当前正式 `cores/` 为 VMRP 306,639 B / `93f7635a…`（`vmrp-release2`）与 nano `98872a93…`（`nano-letterbox`）。`BUILD-INFO.txt` 为被忽略的历史文件，未被 Git 跟踪，无 Git 历史；其写的 `Output: work/build/vmrp` 与目前该路径下的 305,478 B 文件不符，属于过时路径记录。306,621 B 并非虚构，也不是当前正式 `cores/` 核心；不得用该记录判断当前核心身份。`PROJECT-STATE.md:84-98` 记录 2026-12-10 已将 BUILD-INFO 改为从实际源码树生成，但根 `work/build/BUILD-INFO.txt` 仍与正式 cores 不对应。影响：候选产物溯源不可直接依赖该文件，属于**发布/构建溯源风险**，需在下次正式构建前修正记录方式（不重新构建历史产物，不修改该历史文件）。
2. **`work/build/release-lfs64/` 产物的准确历史身份**：存在 `RetroArch-1_3_6_3-ES2-LFS64-ra136-20261216.bar`（83,996,200 B，`fd222763…`）与 `RetroArch`（1,846,925 B，SHA256 `0aac9090…`），`BUILD-INFO.txt` 标 `LOCAL-BUILD-PASS / DEVICE-VALIDATION-PENDING`。其源码基线为 `79bfcb19` + P03（P03 SHA256 `f1bb1cb5823ac2b04b45be2f9dee01e9991f7293827d946d3130c505c83f9254`），编译变量 `-D_FILE_OFFSET_BITS=64`；与 2026-12-10 LFS64 实验（ELF 1,846,827 B / `6d939023…`，BAR 83,996,158 B / `86fa236e…`）属于同一工作线，但两次产物的 ELF/BAR 哈希及大小不同，不能称为同一构建产物。2026-12-16 release-lfs64 仍为 `DEVICE-VALIDATION-PENDING`，不得把 2026-12-10 的设备验证结论继承给它；逐项产物与验证对应关系 `[UNKNOWN]`。属历史归档问题，不影响 LFS64 已集成正式基线的结论。
3. **VMRP 源码与当前生产核心的对应关系**：正式 `cores/vmrp_libretro_qnx.so` 对应 `work/build/vmrp-release2/`（306,639 B / `93f7635a…` / cksum `2524938555`），含 `br_exit`/`mr_exit` 退出回调修复，有历史生产记录支持；但该目录的确切构建命令/构建时完整源码快照未记录 `[UNKNOWN]`。311,359 B 实验产物来自受保护副本 `bb10-mrp/vmrp-miyooflip` 的 `-O2` 构建（构建日志与 DWARF `comp_dir` 支持），缺少退出回调修复，不是当前正式源码仓库 `projects/mrp`（`bb10` / `fd7d794`）的构建结果；二者已确认分类 `DIFFERENT SOURCE`，受保护副本精确 commit 仍 `[UNKNOWN]`。影响：**构建可复现性风险**，下次构建前必须确认源码基线与补丁/参数；不得因此重启已完成调查。
4. **nano 与 VMRP 不同构建变体**：`baseline`/`rc1`/`cores` 的 nano 与 VMRP 分别来自不同构建目录；历史多个变体（`vmrp-v4b`、`vmrp-release2`、`nano-letterbox` 等）并存于 `work/build/`。属历史归档事实，不得把实验变体当正式产物。
5. **嵌套文档副本**：`nano-j2me-src/ra136-adapt/` 与 `projects/mrp/ra136-adapt/` 内含 `JAVA-FONT-*.md`、`docs/research/java-font-display/...` 副本，且部分文件与根 `ra136-adapt/` 版本字节不同（如 `JAVA-FONT-ROOT-CAUSE.md` 42619 B vs 42592 B）。以根 `PROJECT-STATE.md` 指向的入口为准；副本不具当前规则效力。
6. **旧源码快照来源**：`off32/off64` 默认源 `work/src/retroarch-136-es2`（ShiftyAxel `f6ebceb…`）为旧快照；原版 2017 前端不可由公开材料精确重建（`PROJECT-STATE.md:55`）。前端 `version.h` 写 `1.4.0`，`pkg/qnx/bar-descriptor.xml` 写 `1.3.6 build 3`；`pkg/qnx/.cproject` 引用旧 `src/` 布局，不能直接作为当前构建入口。
7. **旧配置与设备路径**：`ra136-adapt/README.md`、`BAR-PACKAGING.md` 部分旧描述把配置写在 appdata `data/`、输入映射写旧键值、回滚路径写 `data/.ra136-adapt-backup-*`；实际 `deploy-136.sh` 与 `KNOWN-ISSUES.md:124-126,157-187` 显示配置在 `/accounts/1000/shared/misc/retroarch/` 并逐键合并，备份在 `$CONFIG_DIR/.ra136-adapt-backup-*`，输入映射以 `config/retroarch-1.3.6.cfg` 与脚本为准。`README.md:265-268`、`source-inventory.md:11-12` 与 `docs/archive/research/toolchain-comparison/TOOLCHAIN-COMPARISON-REPORT.md` 对 VMRP/nano 大小记录也不一致。属文档同步问题。
8. **其他**：
   - `bb10-nanocoat/toolchain/bb10-env.sh`、`bb10-qnx.cmake`、`bb10-mrp/tools/repack_bar.py` 内部实现受保护未读取；
   - `modules/midi-synth/README.md:130` 引用 `../docs/MRP_MIDI_AUDIO.md` 实际不存在；
   - `projects/mrp` 的 `Makefile.qnx`（Unicorn）依赖目录在当前布局不存在；
   - 无统一候选产物验收/提升检查表脚本；
   - `TASK_STATE.md` 被引用但未在本阶段范围核验；
   - D4 冻结的详细内容位于受保护目录，未读取。

### 11.2 会阻止构建/发布的问题 vs 仅历史归档问题

| 类别 | 事项 |
|---|---|
| 可能阻止构建/发布（需先解决或明确授权） | VMRP 正式核心精确构建命令/源码快照 `[UNKNOWN]`（311,359 B 与 306,639 B 已分类 `DIFFERENT SOURCE`）；BUILD-INFO 溯源不一致；`build-nano-136.sh` 直接覆盖 `cores/` 的风险；缺少统一验收门禁；`bb10-nanocoat` 工具链内部配置 `[UNKNOWN]` |
| 仅历史归档/文档同步问题（不阻止当前冻结基线使用） | `release-lfs64` 历史产物索引；嵌套文档副本差异；旧源码快照/旧 `.cproject` 布局；旧 README/BAR-PACKAGING 路径描述；核心大小历史记录不一致；缺失的 `MRP_MIDI_AUDIO.md`；`tests/lowpage_decode_test.c` 未接入 Makefile |

不要为追求文档完整而重新开启已完成技术项目（D4、Java 字体研究、LFS64 已确认集成结论、VMRP 退出修复等）。

---

## 12. 文档维护规则

`[RECOMMENDED]`：

- 每次正式源码基线变化（子仓库 HEAD 变更、新补丁、新构建变体提升）后，更新本文第 2、5、6 节的版本记录与来源；
- 每次主工具链发生变化后更新第 4 节工具链矩阵；
- 每次 Clang 19 + LLD 19 备用路线验证结论变化后更新第 5.4 节及其证据强度（不得在无设备证据时提升为正式验收）；
- 每次正式产物更新后更新第 2.3、7、8 节的产物来源、大小、SHA256 与校验信息；
- 项目状态（暂停/恢复、基线、开放问题）变化由 `PROJECT-STATE.md` 管理，本文只引用不复制；
- 操作规则、授权与调试纪律由 `AGENTS.md` 管理，本文不复制大量规则；
- Docker GCC9 不重新纳入工具链矩阵或待确认事项；
- 修改本文需遵循当前任务授权与保护范围约束，不得借更新文档修改现有源码、脚本、基线或发行物。
