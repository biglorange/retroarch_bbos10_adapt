# 历史归档：TASK_STATE（截至 2026-12-24，完整原文）

> **历史归档说明（2026-12-24 文档治理）**：本文件由原根目录 `TASK_STATE.md`（blob `7ecea7aa5da167e7e9c498cbf3ef1f823d79e84b`）完整迁移而来，保留全部历史正文，仅修正相对链接前缀并添加本说明。项目已处于 `PROJECT-CLOSED / MAINTENANCE-ONLY`，根目录不再保留独立的 `TASK_STATE.md`，避免与权威状态文档形成第二份状态/待办记录。**本文仅作历史交接记录，不是当前状态权威来源**；当前权威状态见根目录 [`PROJECT-STATE.md`](../../../PROJECT-STATE.md)，文档导航见 [`docs/INDEX.md`](../../../docs/INDEX.md)。本次迁移经用户明确要求执行。

---

# BB10 / RetroArch 当前工程状态

> **2026-12-24 维护更新：统一日志系统完成并本地合入主线**
>
> - RetroArch 新增 `log_to_file`（默认 false）/`log_dir`（BB10 默认 `<appdata>/logs`）、每次运行唯一缓冲文件名、WARN/ERROR/退出 flush、失败安全回退，保留 `HAVE_FILE_LOGGER --log-file`；Java/MRP 接入 `RETRO_ENVIRONMENT_GET_LOG_INTERFACE`，统一 `[nano_j2me]`/`[VMRP]` 前缀与四等级，清理旧回调并补全生命周期/失败/节流日志。
> - Host 回归：RetroArch ASan/UBSan `run_host_regressions.sh` PASS（logging 42/42 + QNX 43/43 + config 14/14）；Java `test_libretro_log` 15/15 PASS（普通+ASan，`test_libretro_frontend` 全 PASS，全量 CTest 仅 `test_ttf` 已知环境限制与 `test_m3g_parallel` `/tmp` 配额限制）；MRP bridge/log 测试 PASS（普通+ASan）。
> - QNX 构建：RetroArch release、Java libretro、MRP MIDI/no-MIDI 均 PASS（独立输出在 `out/tmp/logging-build/`，未覆盖正式 BAR/cores）。
> - 独立 Reviewer 首轮无 MUST_FIX，3 项 SHOULD_FIX 已修复并复核无 MUST_FIX/SHOULD_FIX。仅本地提交并合并到各仓库主开发分支，未 push、未操作 Q10/BAR。项目保持 `PROJECT-CLOSED / MAINTENANCE-ONLY`，不创建 M13。
> - 详细报告：[`docs/archive/management/UNIFIED-LOGGING-20261224.md`](../../../docs/archive/management/UNIFIED-LOGGING-20261224.md)。

> **2026-12-24 维护更新：LFS64 默认启用 + QNX 前端生命周期修复与 Q10 验证通过**
>
> - `LFS64_STATUS=COMPLETE` / `LFS64_DEFAULT=ON` / `LFS64_PLATFORM=BB10_QNX` / `LFS64_HOST_TEST=PASS` / `LFS64_QNX_BUILD=PASS`；`Q10_GT_2GIB_ROM_TEST=LEGACY_DEFERRED_NOT_REQUIRED`。
> - `QNX_FRONTEND_LIFECYCLE_STATUS=FIXED`；Host/ASan/UBSan/QNX build PASS；`QNX_LIFECYCLE_BUILD_GATE=ENABLED`；Q10 最小人工验证 PASS：Java《植物大战僵尸_240x320_中文版》正常进入且 RetroArch 保持/关闭后可操作，MRP《神兽传说1-前篇》正常进入并可运行且 RetroArch 保持运行（MRP 加载主观较慢约 30s+ 记录为后续观察）；正常退出无新 Navigator 中途退出、无新 crash notification、无新 SIGABRT core。
> - RetroArch `bb10-adapt` 合并提交 `fe9e763e2c9a442e3352ed8d513ee9503e450e1d`（已推送）；根仓库 `main` 构建系统提交 `9e11af8c731a7f039808d3cd52153b4d62dfed52`；文档状态提交见最终报告。
> - SIGABRT 状态：`NOT_REPRODUCED_AFTER_LIFECYCLE_FIX`（保留旧 core 残留 `f98888…`，无本轮新 core）；未宣称所有分配器路径已绝对证明。
> - Q10 run `q10-20261224-1130` 证据：`tests/game-compatibility/reports/runs/q10-20261224-1130/`；测试 BAR：`/tmp/opencode/bb10-qnx-lifecycle-q10-20261224/...`（84,046,614 B / `3c936160…`）；详细报告 `docs/archive/management/QNX-LIFECYCLE-LFS64-MAINTENANCE-20261224.md`。
> - 后续正式开发基线：`projects/retroarch` `bb10-adapt` @ `fe9e763e2…`（M11 + LFS64 默认 + QNX lifecycle 修复）；不再以历史 `bb10-lfs64` 作为基线；项目保持 `PROJECT-CLOSED / MAINTENANCE-ONLY`，不创建 M13。

> **2026-12-23 最终维护收尾（当前状态摘要；权威入口 `PROJECT-STATE.md` 顶部摘要与第 27 节）**
>
> - 项目状态：**`PROJECT-CLOSED / MAINTENANCE-ONLY`**；M12 已完成；M11 最终基线 **`FROZEN / COMPLETED`**；不创建 M13，当前无自动执行中的开发任务。
> - 五仓库最终发布状态已整理并本地只读核对（未 fetch；`REMOTE_SERVER_NOT_RECHECKED`）：根 `main` `4dc11d7c…`、RetroArch `bb10-adapt` `a8b84531…`、Java `bb10-clean` `2f79cf3f…`、MRP `bb10-clean` `9b8c2b7a…`、NanoCoat `main` `cb8f55be…`，工作区均 clean；Java/MRP GitHub default branch 仍为 `main`；RetroArch 本地无 `origin/bb10-adapt` 追踪 ref；push 均为既有成功报告，服务器实时状态未重查。旧发布基线 `191faa6…`/`a4c7069…`/`303aa7d…`/`faa404f…` 均保留在当前历史中。
> - 灾备：HDD 主备份（31,455 项 SHA256 PASS）、HDD Worktree 补充备份（11,825 项 PASS；原始 `jit-armv7` 40 状态条目；`experimental-branch-export/` 已核对）及 NFS 远端副本（主 31,455 + 补充 11,825 + 实验导出 7 均 PASS）已完成；五仓库恢复演练与 JIT 原始 Worktree/实验分支恢复演练 PASS；`REMOTE_HOST_VERIFIED_MEDIA_UNKNOWN`，地理隔离与底层物理介质 `NOT_VERIFIED`。
> - JIT 实验分支：`projects/java` 本地 `experiment/20261223/jit-armv7` @ `686bcaa9…`，基于当前 `bb10-clean` HEAD `2f79cf3f…`（5 个线性提交，默认关闭，无构建产物误提交）；**`ARCHIVED / EXPERIMENTAL / DEFAULT-OFF / NOT-FOR-RELEASE`**，QNX/Q10 原生执行 `NOT_TESTED`，历史性能比解释器慢 16–21%；不合并、不推送、不删除、不进入正式 BAR。
> - 本轮维护文档更新已完成（`PROJECT-STATE.md`、`TASK_STATE.md`、`docs/INDEX.md`、`docs/PROJECT-CLOSEOUT.md` 维护后记及最终收尾报告），尚未 commit/push；独立只读 Reviewer 审查结果见 `docs/archive/management/FINAL-MAINTENANCE-CLOSEOUT-20261223.md`。未操作 Q10、未构建/发布 BAR、未修改备份或五仓库源码/分支。
>
> **历史说明**：以下 2026-12-23 分支整理/阶段摘要及第 1–10 节为历史时间点记录；旧分支、旧 HEAD、旧待办/未测项不代表当前状态，最新状态以 `PROJECT-STATE.md` 顶部摘要和第 27 节为准。

> **2026-12-23 分支整理与远端发布结果**：
> - 根仓库：orphan `main` init `191faa6dd9a31ca3606c87516903d74029d2ff58`（tree 与旧 `ab30d86` 一致、无 parent），已推送 `origin` target root repo，默认分支 `main`。
> - Java：`bb10-clean` merge `bb10-adapt` → `a4c70694883f3c2a1343e546a5d881aef7db4b1b`，已推送 `origin/bb10-clean`，M11 `308dc496…` 已包含。
> - MRP：`bb10-clean` merge `bb10-adapt` → `e8109a090f4b4df14d54ba6118f21da3e7b65593`，追加 D1 差异级提交 `303aa7d38170fc92745acee6869ea612d060f372`（仅恢复 `BB10-ADAPTATION.md`，4 个 D1 代码文件已等价包含），已推送 `origin/bb10-clean`；旧 `bb10` 历史未进入；D1 分支本地保留。
> - **最终收尾**：Java/MRP 的 GitHub default branch 保持 `main`（本次明确不切换）；旧 `origin/bb10` 已在备份核验后删除（Java `354476e…`、MRP `fd7d794…`），`origin/main` 未变，`upstream` 未动，本地 `bb10` 分支保留。
> - NanoCoat：新增顶层 `README.md`/`LICENSE`/`NOTICE`，本地 `main` = `faa404f4b0fbd78cccdd746319a58cc7a938d48c`（含 `UPSTREAM.md`、`4e4e716`），已由用户手动成功推送到 `https://github.com/biglorange/nanocoat-bb10`；本地 `origin` 实际为 `git@github.com:biglorange/nanocoat-bb10.git`，`origin/main` 与本地 HEAD 完全一致，远端发布已验证，工作区 clean；上游为 SquirrelJME GitHub 镜像 `nanocoat/` 子目录参考移植，非 fork，revision `unknown / not established`。


> **2026-12-23 最终整理结果**：根仓库整理完成，最终状态
> `ROOT-REPOSITORY-CONSOLIDATED / INDEPENDENT-PROJECTS / TOOLCHAINS-LOCKED / ONE-COMMAND-BUILD / RECOVERABLE`。
> 独立项目：`projects/retroarch`（`bb10-adapt`，保留 M11 `244c8a9c…`）、
> `projects/java`（`bb10-adapt`，保留 M11 `308dc496…`）、
> `projects/mrp`（`bb10-adapt`，保留 M11 `72124d92…`；D1 分支 `bb10-d1-midi-decoupling`；
> 原 `bb10` `fd7d7949…` 保留）、`projects/nanocoat`（独立 Git，`main`，已发布并验证）。
> 本地 BAR/输出在 `out/`（不入 Git）；M11 正式 BAR 仍为 84,046,266 B /
> SHA256 `9b1063953f5a5c5e0026a8558dc0684bc7b01ee084ad9dcf022da544e2443ddf`。
> 工具链清单 `tools/build/env/`、一键构建 `./build.sh`、文档见 `docs/INDEX.md`；
> 外部完整备份 SHA256 `f1023f1114f3996911ffde528a796852e6742737ff36ce8d64774983f886f237`
> 与恢复演练通过；未 push、未操作 Q10、未重跑 M8–M11 全套测试。
> 详细整理结果见 `docs/REPOSITORY-MANAGEMENT.md`、`docs/BUILD-AND-VALIDATION.md` 与 `docs/RECOVERY.md`。


> 权威信息见仓库根目录 `PROJECT-STATE.md`（**`PROJECT-CLOSED / MAINTENANCE-ONLY`**，M11 最终验证基线冻结）。
>
> **2026-12-23 M12 最终结项**：项目状态 **`PROJECT-CLOSED / MAINTENANCE-ONLY`**；最终结项报告 [`docs/PROJECT-CLOSEOUT.md`](../../../docs/PROJECT-CLOSEOUT.md)。M11 为当前最终验证基线；MRP 修复 commit `72124d92d3be2abb53f1d9ff253959f347c0da34`；根仓库 M11 证据 commit `2cde834b7ccdc5ab916e50578d8e4a124a649d7a`；M11 冻结文档 commit `b2a2d0134d555d22e3423c7a9a6379c6a9e021c6`；正式 BAR `ra136-adapt/release/RetroArch-BB10-1.3.6.3-ES2-M11-20261223/final/RetroArch.bar`（84,046,266 B / SHA256 `9b1063953f5a5c5e0026a8558dc0684bc7b01ee084ad9dcf022da544e2443ddf`）。`official_signing = UNAVAILABLE_PERMANENTLY`（BlackBerry 官方签名服务已关闭，不再作为待办或发布阻断项）；当前最终可用发布方式为已验证的 unsigned release-mode sideload（`VALIDATED`）。遗留分类：`wavtest_mahjong` `KNOWN_ISSUE`（不属 M11 范围，不扩大调查）、`>2GiB` `DEFERRED_BY_USER`、MIDI 实际扬声器输出 `NOT_REQUIRED`。未 push；不再自动启动新开发阶段，仅在明确授权的新维护任务中继续。

> **2026-12-22 审计更新**：本文件是阶段交接历史记录，当前权威状态以 `PROJECT-STATE.md` 为准。
> - 项目状态：**PAUSED — RC BASELINE FROZEN**；RC BAR `73a063e7…` 冻结，设备已回滚运行 RC ELF `82571bfd…`。
> - LFS64 已集成当前 RetroArch 正式源码/生产基线并由用户确认通过（历史 2026-12-10 实验记录保留）。
> - D4 Java 字体清晰度已完成、Q10 验收通过，源码已存在于 nano-j2me `bb10`（`915cc86e`），无需合入。
> - 工具链：QNX/qcc 唯一主工具链；Clang 19 + LLD 19 备用；Docker GCC9 已正式放弃。
> - 全任务总览见 `PROJECT-STATE.md` 第 14 节。
>
> **2026-12-22 M4 收尾摘要**：Java 字体实验 `proto/src`（1,336 文件 / 36,553,687 B）已完成来源审查并按 `REDUNDANT_AFTER_DOCUMENTATION` 物理清理；处置说明 [`JAVA-FONT-PROTO-SNAPSHOT-DISPOSITION.md`](../../../docs/archive/research/java/ra136-adapt/JAVA-FONT-PROTO-SNAPSHOT-DISPOSITION.md)，研究索引 [`INDEX.md`](../../../docs/archive/research/java/ra136-adapt/INDEX.md)；备份 `BB10-<external-backup>` 已通过 `/tmp` 恢复演练；正式源码以 `projects/java` 与 `java-bb10-clean` 为准；详见 `PROJECT-STATE.md` 第 15 节。
>
> **2026-12-22 M5 根管理仓库收尾摘要**：根管理仓库遗留文档/日志/报告已集中归档，统一索引入口 [`docs/INDEX.md`](../../../docs/INDEX.md)；`TOOLCHAIN-COMPARISON-REPORT.md`、`ra136-adapt/docs/archive/`、`ra136-adapt/logs/` 已移入 `docs/archive/research/...`，脚本 `__pycache__` 已清理；新增备份 `BB10-<external-backup>` 已通过 `/tmp` 恢复演练（55 文件 / 16,025,157 B）；保护区域与正式源码仓库未修改；详见 `PROJECT-STATE.md` 第 16.1 节。
>
> **后续工程验证路线（严格顺序）**：① Java 独立验证（`java-bb10-clean` / `16221d75`：Host PASS；QNX/BB10 构建、依赖、runtime、libretro、字体/显示/输入/状态/释放待验证，形成独立报告，Host PASS 不等于 QNX/Q10 PASS）→ ② MRP 独立验证（`mrp-bb10-clean` / `25dd5762`：lowpage 33/33 与 MIDI dry-run PASS；QNX/native/libretro/MIDI/`br_exit`/`mr_exit`/动态兼容性待验证，外部 worktree 必须显式 `MIDI_DIR=$PROJECT_ROOT/modules/midi-synth`）→ ③ RetroArch 独立验证（`projects/retroarch` `bb10-lfs64` / `93adc9c2`：QNX 构建、视频/输入/音频/存档/状态/LFS64 运行与 `release-lfs64` HEAD 审查、remote 差异安全处理待完成，不重做已关闭 LFS64/N1）→ ④ 统一 Q10 验收（前三项独立完成后冻结分支/HEAD/配置/工具链/依赖/产物 SHA256/报告，同一轮计划，失败项全部记录）→ ⑤ BAR 打包（统一 Q10 通过或例外获批后，确认版本/分支/选项/依赖/资源/签名/文件名/SHA256/安装方式）→ ⑥ 后续代码修改（独立仓库、feature branch/worktree，各自测试后集成，upstream PR 从对应 upstream 基线独立创建，不擅合并/推送，不重开 D4/LFS64/N1/VMRP 调查）。本轮不执行构建/Q10/BAR；完整说明见 `PROJECT-STATE.md` 第 16.2 节。
>
> **2026-12-22 阶段 A Java 独立目标平台验证摘要**：QNX/BB10 Native 与 Libretro 目标构建 **PASS**（QCC 4.6.3，ARMv7le ELF32 EABI5；Native 2,950,777 B，Libretro 2,961,811 B）；ELF/ABI/依赖/导出符号与静态审查 **PASS**（36 warnings/0 errors，无确认新 QNX 缺陷；D4/QNX math guard/HD bpp=2/4 实现保留）；总状态 **`PASS_WITH_LIMITATIONS`**，Q10 动态验收全部 `NOT TESTED`。报告 [`JAVA-INDEPENDENT-VALIDATION.md`](../../../docs/validation/java/JAVA-INDEPENDENT-VALIDATION.md)，证据 `artifacts/validation/java/`，详见 `PROJECT-STATE.md` 第 17 节。
>
> **2026-12-22 阶段 B MRP 独立目标平台验证摘要**：`Makefile.qnx.native` QNX/BB10 native ARM libretro 目标实际构建 **PASS**（306,695 B，SHA256 `35993172…89d14`）；MIDI 真实编译/链接 **PASS**（`midi_player.o`、14 个 `mj_*` 符号，禁用变体通过）；`br_exit`/`mr_exit` 静态审查 **PASS**；Dynarmic 源缺失，`DYNARMIC_LINK_PASS = BLOCKED/NOT TESTED`；TEXTREL 为历史既有风险；总状态 **`PASS_WITH_LIMITATIONS`**，Q10 动态验收 `NOT TESTED`。报告 [`MRP-INDEPENDENT-VALIDATION.md`](../../../docs/validation/mrp/MRP-INDEPENDENT-VALIDATION.md)，证据 `artifacts/validation/mrp/`，详见 `PROJECT-STATE.md` 第 18 节。
>
> **2026-12-22 阶段 C RetroArch 独立目标平台验证摘要**：`pkg/qnx` ES2-Release 单 TU `griffin.c` 经 QCC 4.6.3 实际构建 **PASS**（`RetroArch` 1,846,769 B，SHA256 `239c49df…7342548`，0 errors/0 warnings）；P03 QNX context 修复已进入实际构建；视频/输入/音频驱动编译 **PASS**；LFS64 基线 `LFS64_INTEGRATED_AND_FROZEN_BASELINE_RETAINED`；Java/MRP core 静态 ABI 兼容 **PASS**；`release-lfs64` 脚本当前 HEAD 检查确认 **FAIL/需修复**（正式 HEAD `93adc9c27` 与硬编码 `79bfcb19` 冲突，且清理会覆盖历史 BAR；未运行）；远端 `origin/bb10-lfs64` 与本地同 tree 不同 DAG、non-fast-forward（保持远端不变，不强推）；静态审查 `PASS_WITH_FINDINGS`（触摸释放越界写、trackpad 比较、QSA 失败返回 `(void*)-1`、QNX context 错误释放等）；总状态 **`PASS_WITH_LIMITATIONS`**，Q10 动态验收全部 `NOT_TESTED`。报告 [`RETROARCH-INDEPENDENT-VALIDATION.md`](../../../docs/validation/retroarch/RETROARCH-INDEPENDENT-VALIDATION.md)，证据 `artifacts/validation/retroarch/`，详见 `PROJECT-STATE.md` 第 19 节。
>
> **2026-12-22 统一 Q10 验收摘要**：三项目基线冻结 `BASELINE_FROZEN`（[`UNIFIED-Q10-BASELINE.md`](../../../docs/validation/UNIFIED-Q10-BASELINE.md)）；Q10 实机验证 Java core/VM 内容、MRP core 加载/内容与 **TEXTREL 动态加载兼容**、QNX EGL/GLES2/OpenAL、LFS64 >2GiB 偏移 API；测试候选 BAR barchecker rc=0 但 BarDeploy 认证失败未安装；touch release 越界确认可达且全轮禁止触摸；`MIDI`、`br_exit/mr_exit`、Java 输入/状态等 `NOT_TESTED`；用户配置/存档/核心/设备状态完全保持（`USER_DATA_PRESERVED`）。整体 **`Q10_BLOCKED` / `BAR_BLOCKED`**，未制作/覆盖任何正式或历史 BAR；报告 [`UNIFIED-Q10-ACCEPTANCE.md`](../../../docs/validation/UNIFIED-Q10-ACCEPTANCE.md)，证据 `artifacts/validation/unified-q10/`，详见 `PROJECT-STATE.md` 第 20 节。
>
> **2026-12-23 M6 代码修复摘要**：在三个独立 feature worktree 完成 RetroArch QNX touch/trackpad/context/QSA/platform 修复、MRP TEXTREL 消除（`text_relocs=0`）与类型/audio_frame 修复、Java #65585 三态缓存，以及 release-lfs64 脚本 tree/HEAD/历史 BAR 保护；Host ASan/UBSan 与脚本矩阵/相关 CTest/QNX 构建均通过，独立 Reviewer `PASS_WITH_NOTES` 且 notes 已处理。总体 **`CODE_FIXES_PASS_WITH_LIMITATIONS`**；新候选基线 [`CODE-FIX-CANDIDATE-BASELINE.md`](../../../docs/validation/CODE-FIX-CANDIDATE-BASELINE.md)、报告 [`BB10-CODE-FIXES-REPORT.md`](../../../docs/validation/code-fixes/BB10-CODE-FIXES-REPORT.md)、证据 `artifacts/validation/code-fixes/`，详见 `PROJECT-STATE.md` 第 21 节。本轮未访问 Q10、未操作 BAR、未 commit/push；所有 Q10 动态项保持 `Q10_PENDING`。
>
> **2026-12-23 M7 Git 固化摘要**：M6 修改分项目提交为 RetroArch `244c8a9ced5f22af911df64dbeb5809280172e4a`（tree `66e02ff2…`）、MRP `f9a96f1e8e7bfa2b7696d61e9687e519defd7924`（tree `a7623baf…`）、Java `308dc496ddfda5f1d2504b807ab922289d5aa47a`（tree `8a17ee8d…`），根发布工具提交 `8220879b253e79abc66f5c045d8dd7372cf5148e`；三个 feature worktree 均 clean，最终候选产物位于 `artifacts/validation/code-fixes/finalized/`。四个 Reviewer 无 MUST_FIX，M7 复验通过，Q10 仍 `Q10_PENDING`；下一步以三个已提交 commit + `finalized/` 产物执行下一轮统一 Q10，正式 BAR 暂不制作。详见 `PROJECT-STATE.md` 第 21.1 节。
>
> **2026-12-23 M8 统一 Q10 动态验收摘要**：仅使用 M7 已提交 feature branches + `finalized/` 产物，在 Q10 隔离测试根 `.../data/m8-q10-acceptance-20261223-012739` 执行并清理；未覆盖已安装应用/用户数据/历史 BAR。RetroArch 经由定向 screen event 验证触摸单/多/满 16 指/重复释放、trackpad 四方向、EGL/GLES2/OpenAL、首次 assets 复制、正常 shutdown/RC=0；Java 验证 FF unsupported 缓存 `ff_calls=1`、supported `ff_calls=120`、verbose `#65585` 仅 1 次/12s、内容启动、D4/HD/TTF/letterbox 几何、输入回调 `input_hits=61`、state save/load 两次 roundtrip、unload/deinit/多次启动；LFS64 安全 `lseek64` >2GiB runtime PASS，>2GiB 稀疏文件因 qnx6 实际分配 2GiB 中止/清理记 `BLOCKED`；BAR 认证只读诊断 `BLOCKED`（旧失败 1/5，未重试）；候选 MRP MIDI/no-MIDI 核在 Q10 加载内容即 `SIGSEGV vmrp_native_arm_call+0x50`（自定义前端+RetroArch 两前端复现；M7 `backend_native_arm.S` active_backend 解引用缺失），导致 MRP MIDI/退出/多周期等必需项 `FAIL`/`BLOCKED`。整体 **`Q10_FAILED`**，正式 BAR 未释放；独立 Reviewer 最终 **`PASS_WITH_NOTES`**（无 MUST_FIX；主 Agent 已核实，记录 `M8-REVIEWER-RESULT.md`）。报告 [`M8-UNIFIED-Q10-ACCEPTANCE-REPORT.md`](../../../artifacts/validation/q10/m8-unified-acceptance/M8-UNIFIED-Q10-ACCEPTANCE-REPORT.md)，证据 `artifacts/validation/q10/m8-unified-acceptance/`，详见 `PROJECT-STATE.md` 第 22 节。
>
> **2026-12-23 M9 MRP 修复摘要**：MRP 生产修复 commit `3bbc842f92bcf2d98d31d701e295b884296b3804`（parent `f9a96f1e…`，tree `3dacd57a…`），最终 feature HEAD `5b0918963a262da80d63433f3cbdbd585e79d5c9`（tree `27dca3d2705375800b44229aec31549ee03c25ad`）仅追加 test runner 安全加固；生产修复补上 `backend_native_arm.S` 对 `active_backend` 的第二次解引用；Host 回归旧 asm rc=139/新 asm rc=0、runner guard rc=2、lowpage 33/33+ASan/UBSan PASS；QNX MIDI/no-MIDI 构建无 TEXTREL（306,731/274,603 B）；Q10 候选 SHA 一致，两核 `gxcb_n` 300 帧 `M9_RC=0`，MIDI PCM 非零/WAV 764,444 B，内容输入触发 `br_exit` 并抑制前端 shutdown，独立进程 3 次生命周期 PASS；同进程多周期 cycle 2 因既有 `bridgeHashTable` 未清空失败、`br_mr_exit` 直接动态触发未测，MRP **`M9_MRP_FIXED_Q10_PARTIAL`**。独立测试 BAR `com.RetroArch.m9test`（unsigned devMode，barchecker rc=0）单次受控安装认证通过但设备返回未处于 Development Mode，未安装/未重试/设备未改，BAR **`TEST_BAR_INSTALL_BLOCKED`**；测试根删除，378/378 cksum 行一致，M8/M7/历史 BAR/保护路径保持，正式 BAR 未释放。报告 [`M9-REPORT.md`](../../../artifacts/validation/q10/m9-mrp-fix/M9-REPORT.md)，证据 `artifacts/validation/q10/m9-mrp-fix/`，独立 Reviewer 最终 **`PASS_WITH_NOTES`**（无剩余 MUST_FIX；1 项 runner `rm -rf` MUST_FIX 已由 `5b091896…` 解决）；详见 `PROJECT-STATE.md` 第 23 节。
>
> **2026-12-23 M10 Q10 Developer Mode / 测试 BAR / MRP 后续验证摘要**：官方只读诊断 `dev_mode_enabled:b:true` 确认 Developer Mode **`CONFIRMED_ENABLED`**；固定 M9 测试 BAR（`com.RetroArch.m9test` / `testDev_Arch_m9teste9b1b405` / 1.3.6.9，84,093,936 B / `fe07cdde…75a03`）单次受控安装 `result::success`，**`TEST_BAR_INSTALL_PASS`**；自动 launch 触发首次权限对话框后按用户要求停止自动重试，用户手动允许/点击图标后 GUI 正常显示，用户完成两次正常退出/重启动/退出（PID `223400180`→`224239860`→`224592116`），启动 **`PASS`**；BarDeploy 卸载 `result::success`，测试应用/appdata 均 ABSENT（**`PASS`**）。M10 隔离测试根复验同进程多周期仍 cycle 2 `bridge_insert() failed 0x280004 exists.`/`M9_RC=1`（**`FAIL` / `KNOWN_FAILURE`**，既有 `bridgeHashTable`，未改 `bridge.c`）；安全夹具直接调用 `mr_table[0xD8]`（R0!=0 则 UDF）验证 `br_mr_exit` **`PASS`**：debug 核心 `ext call mr_exit()`/`mythroad exit.`/`game exit requested`/`frontend shutdown suppressed`/`FRONTEND_DONE`/`M10_RC=0`，M9 MIDI 生产候选同样 `FRONTEND_DONE`/`M10_RC=0`；MIDI 可听输出仍 **`NOT_TESTED`**。用户数据 **`USER_DATA_PRESERVED`**：两测试根与临时 shmem 已删，post manifest 484 行、378/378 cksum 与 M9 post 基线一致（仅 DATE/shared misc mtime）；M9 证据 120/120 OK、M8 83/83 OK、候选/历史 BAR/保护路径未变；`.deployData` 未变。正式 BAR **`NOT_RELEASED`**。报告 [`M10-REPORT.md`](../../../artifacts/validation/q10/m10-devmode-bar-mrp-followup/M10-REPORT.md)，证据 `artifacts/validation/q10/m10-devmode-bar-mrp-followup/`；详见 `PROJECT-STATE.md` 第 24 节。
>
> **2026-12-23 M11 MRP 生命周期修复与正式 BAR 发布摘要**：MRP 生产修复 commit `72124d92d3be2abb53f1d9ff253959f347c0da34`（tree `2c870dd3…`）仅在 `bridge.c` 的 `bridge_init()` 开头复位静态桥接状态（`bridgeHashTable`、旧 guest 指针、`mr_c_function_P`、`pending_sms_result`、`uptime_ms`、`readdirSharedMem`、spinlock destroy/reinit，保留 `exit_callback`）并新增 Host 3 轮回归测试；Host 修复前 cycle 2 失败/修复后普通+ASan/UBSan PASS；QNX MIDI 307,122 B / `b790764e…`、no-MIDI 274,994 B / `87f0581e…` 无 TEXTREL；Q10 修复前复现、修复后 MIDI/no-MIDI 同进程 3 轮 PASS、`br_mr_exit` 探针 PASS；发布门槛 PASS 后制作唯一正式 BAR 84,046,266 B / SHA256 `9b1063953f5a5c5e0026a8558dc0684bc7b01ee084ad9dcf022da544e2443ddf`（unsigned release-mode，payload M7 RetroArch+M11 MRP MIDI+M7 Java），`barchecker` rc=0；Q10 正式安装 `result::success`、启动/用户正常退出 PASS、已安装核心 3 轮多周期 PASS、用户数据保持、最终 `deploy-136.sh --check result=ok warnings=0`；正式产物归档新目录 `ra136-adapt/release/RetroArch-BB10-1.3.6.3-ES2-M11-20261223/final/RetroArch.bar` 与 `ra136-adapt/dist/RetroArch-1_3_6_3-ES2-ra136-20261223.bar`；历史 BAR/M7 候选/M8-M10 证据未变；详见 `artifacts/validation/q10/m11-bridge-lifecycle/M11-REPORT.md` 与 `PROJECT-STATE.md` 第 25 节。
>
> **2026-12-23 M11 最终冻结摘要**：M11 状态 **`FROZEN / COMPLETED`**。MRP 同进程多周期问题已修复（commit `72124d92d3be2abb53f1d9ff253959f347c0da34`，tree `2c870dd3…`）；Host/QNX/Q10 快速验证均 PASS；正式 BAR 已完成 release-mode sideload 安装和 Q10 运行验证（84,046,266 B / SHA256 `9b1063953f5a5c5e0026a8558dc0684bc7b01ee084ad9dcf022da544e2443ddf`，`com.RetroArch` / `gYABgCVlRf6IPt9rEjoC-3ISxas` / `1.3.6.3`，`Application-Development-Mode: false`，unsigned release-mode sideload，非官方签名分发）；根仓库证据 commit `2cde834b7ccdc5ab916e50578d8e4a124a649d7a`；独立 Reviewer PASS，用户数据 `USER_DATA_PRESERVED`；未 push。非阻断限制：`wavtest_mahjong` 内容特定 native ARM fault 未修复（不属 M11 范围）；`>2GiB` 测试按用户要求延期；MIDI 实际扬声器输出不要求验收；正式 BAR 未使用签名密钥/debug token。
>
> **下一步顺序**：M11 已冻结并完成本地提交；当前版本进入冻结状态，不自行启动 M12 或其他新任务；历史 BAR/证据保持原样，不 push。

> 用途：阶段交接。每次阶段结束更新；新会话先读本文件，不要重新探索已完成阶段。
> 最后更新：2026-12-23（最终维护收尾完成；PROJECT-CLOSED / MAINTENANCE-ONLY；M11 FROZEN / COMPLETED；M12 及 M10/M9/M8/M7 记录保留；文档改动未 commit/push）

## 1. 历史目标快照（2026-12-22 审计同步；最新状态见顶部摘要）

- 项目状态：**PAUSED — RC BASELINE FROZEN**；发布沿用 2026-12-07 RC 制品，未获授权不重建/不升级基线。
- 当前权威状态、全任务总览和未完成事项以 `PROJECT-STATE.md` 为准。
- 已完成并关闭：D4（源码已存在于 nano-j2me `bb10`，无需合入）、LFS64 源码基线整合（用户确认通过）、VMRP 退出修复、O1 关闭。
- 历史阶段（2026-12-09）的 FAT32 readdir64 服务端/设备验证记录保留于第 3/5/10 节；LFS64 历史实验记录见 `PROJECT-STATE.md` 第 4 节，不代表当前待办。
- 历史目标记录（2026-12-09）：Phase 2 功能验收 PASS，RC ACCEPTED；音频专项已归档；FAT32 readdir64 服务端/设备验证记录见下文章节。

## 2. 环境

- 设备：BlackBerry Q10（BB10）。
- 1.3.6 包 ID：`com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas`
- 旧 1.0.2 包 ID：`com.emulator.RetroArch.gYABgGbiAsHyL2aFoZigjT1w8pA`
- 连接：`plink` / `pscp`，key `q10-root/keys/id_rsa.ppk`
- Host key：`SHA256:OiFtjdurVikFuGGihdplNqdJhjxvKFQSNNigSVB0szU`
- 主机探测：`169.254.0.1` / `192.168.123.108` / `100.74.248.99`
- 工具链：`bb10-nanocoat/toolchain/bb10-env.sh`、`bb10-qnx.cmake`
- 核心：VMRP（`vmrp_libretro_qnx.so`）、nano_j2me（`nano_j2me_libretro_qnx.so`）

## 3. 历史已完成（2026-12-09 阶段已实机验证记录）

- 1.3.6 前端可加载 VMRP / nano_j2me；中文路径已验证。
- VMRP 退出闪退/语音助手：`br_exit` / `mr_exit` 回调修复；不发送 SHUTDOWN。
- 键位：FC START、热键冲突、VMRP 软键别名清理已完成。
- 兼容性 batch 1+2：9 样本，无崩溃/卡死/退出失败；详见
  `logs/P2-20261208/compat-batch1-result.md` / `compat-batch2-result.md`。
- D2 输出治理：`deploy-136.sh` 摘要化、`build_cycle.sh` 日志上限/保留、
  `q10ctl` 截断；`selfcheck` 18 passed / 0 failed / 1 skipped。
- 音频专项归档：`logs/P2-20261208/audio-investigation-archive.md`。
  KI-JAVA-001/002 均为 OBSERVED/OPEN，无核心/BAR 改动。
- FAT32 readdir64（2026-12-09，服务端）：前端用 `-D_FILE_OFFSET_BITS=64`
  重建成功，导入符号由 `readdir/stat/lseek/open/fopen` 变为 `*64`；
  FUSE 大 offset 目录复现 32 位漏项、64 位正常；VMRP/nano 同 flag 重建
  ABI 验证通过（未部署）。见 `logs/P2-20261209/`。

## 4. 阶段状态（2026-12-09 历史记录）

- 发布物仍是现有 RC 制品：本轮不重建 BAR、不改核心二进制。
- 已部署核心与 `ra136-adapt/cores/` 一致：VMRP 306,639 B / cksum
  `2524938555`；nano_j2me 2,895,899 B / cksum `2370928065`。
- `bb10-mrp/dist/` 仍是旧核心（VMRP 300,204 B / `2536367622`），与部署源不一致；
  dist 二进制故意不纳入 git，`build_cycle.sh build` 需 `SYNC_RA136=1` 才同步。
- 最近只读检查：2026-12-08 13:54，`deploy-136.sh --check` exit 0。

## 5. 历史已知问题 / 未解决（2026-12-09 阶段记录）

- **FAT32 + 32 位 readdir（设备验证 PASS）**：修复参数为
  `-D_FILE_OFFSET_BITS=64`；前端与核心的 ABI 前后对比、FUSE 行为复现已完成。
  已请 ChatGPT 复核（`logs/P2-20261209/chatgpt-consult-20261209.md`）：
  libc `EOVERFLOW` 有 QNX 官方文档支持，但 `fs-dos.so` 的 `d_offset` 编码
  未证实，需设备侧探针实测。
  设备验证已通过（2026-12-09）；仍缺 BB10 navigator 侧键事件
  （`libbps` 的 `navigator_event_get_syskey_key`）的调用点，公开仓库无此代码，
  上设备前需确认或补回。
  见 `logs/P2-20261209/FAT32-READDIR64-SUMMARY.md` 与
  `device-verification-20261209.md`。
- `KI-JAVA-001`：AC 约 1.5–2 分钟 BGM 丢失，SFX 正常；循环 MIDI 夹具未复现，
  剩余 AC 自身换曲序列；已归档，OBSERVED/OPEN。
- `KI-JAVA-002`：Metal Slug 4 全静音；通用 MIDI/单 Player/双 Player 交接已验证；
  剩余 Metal Slug 自身 start/stop 序列；已归档，OBSERVED/OPEN。
- Java `B` 慢动作：NOT VERIFIED，不当作 RC 缺陷。
- nano_j2me 退出路径未单独验证（`NJ_LIBRETRO_NO_SHUTDOWN` 保持现状）。
- VMRP SEND/接听语义、Enter/Select 映射待确认；`H` reset 热键暂不处理。
- 详见 `ra136-adapt/KNOWN-ISSUES.md`，日志索引 `docs/archive/research/retroarch/logs/INDEX.md`。

## 6. 关键文件

- `ra136-adapt/KNOWN-ISSUES.md`（readdir 见第 1 节）
- `ra136-adapt/BAR-PACKAGING.md`（第 7 节：FAT32 / 32 位 readdir）
- `docs/archive/research/retroarch/ra136-adapt-docs/CHINESE-PATH-FIX.md`（第 2/8 节：前端源码证据、readdir64）
- `docs/archive/research/retroarch/ra136-adapt-docs/PHASE2-PLAN.md`（第 3 节：FAT32 暂缓）
- `ra136-adapt/source-inventory.md`（源码边界）
- `docs/archive/research/retroarch/logs/P2-20261208/audio-investigation-archive.md`
- `docs/archive/research/retroarch/logs/P2-20261209/FAT32-READDIR64-SUMMARY.md` / `-EVIDENCE.md`
- `ra136-adapt/scripts/build-retroarch-136.sh`（前端 off32/off64 重建）
- `ra136-adapt/scripts/check-offbits-abi.sh`（ABI 前后对比）
- `ra136-adapt/scripts/build-cores-off64.sh`（核心 64 位评估构建）
- `ra136-adapt/patches/retroarch-136-es2/`（构建使能补丁）
- `ra136-adapt/tests/offbits-fuse/`（行为复现 + 目标侧 ABI probe）
- `docs/archive/research/retroarch/ra136-adapt-docs/NEXT-TASK-READDIR64.md`（任务提示词）
- `bb10-mrp/tools/build_cycle.sh` / `selfcheck.sh`
- `ra136-adapt/scripts/deploy-136.sh`

## 7. 历史下一步记录（2026-12-22 审计；当前无强制开发任务，见顶部摘要）

- 当前项目 PAUSED；无已授权的当前开发/构建/发布任务。
- 当前未完成/延期事项以 `PROJECT-STATE.md` 第 14 节为准（C2/原生 1× 研究未授权、音频观察、O2/O5、nano 0.6.1 同步版 Q10 未测、VMRP 311,359 B 实验产物与 306,639 B 历史生产核心已确认 `DIFFERENT SOURCE`（311,359 B 来自另一源码树，不是当前正式源码 `fd7d794` 的构建结果；正式源码退出回调修复已核验；历史精确构建命令和完整源码快照仍 `UNKNOWN`）、整理遗留等）。
- nano-j2me 当前 `bb10` HEAD `9925f37ddbbb558d2aaa61bdb68a979bc6b1cc8e`，工作区干净、暂存区为空、相对 `origin/bb10` ahead 1、未 push、未 tag；原先记录的 `cmake/tests/Midlets.cmake`、`cmake/tests/Integration.cmake`、`docs/BB10-ADAPTATION.md` 三个未提交修改已包含在 `9925f37` 中。NANO-0.6.1 Host CTest 已在专用 TTF 环境 `PASSED WITH 4 SKIPPED`（220 registered / 216 passed / 4 skipped / 0 failed / 0 not run；环境 `ra136-adapt/work/venv/nano-ttf-ft2143`：Python 3.14.10 / Pillow 13.0.0 / FreeType 2.14.3）；系统 FreeType 2.15.0 下 `test_ttf` 已知失败（ratio 1.1018），Q10 与 BAR 仍未执行。
- LFS64 已集成当前正式源码基线并由用户确认通过，不再作为待恢复/待验证事项；D4 已关闭，无需合入。
- 任何新开发、构建、BAR 打包、安装或设备操作需单独授权。

### 7.1 历史下一步记录（2026-12-09，保留原文）

1. FAT32 readdir64 设备验证 PASS（第三版前端已装、SD 三个目录正常列出）。
2. 待办：从 SD 卡直接启动 MRP/JAR 复验；确认音量键外的 syskey 特性。
3. 待授权：用该前端重建发布 BAR（本轮未做）；决定是否补回
   `navigator_event_get_syskey_key` 调用点。
4. 设备当前运行的是验证前端（cksum `925758116`），回滚包为
   `dist/RetroArch-1_3_6_3-ES2-ra136-20261207.bar`。
5. 核心的 64 位重建仅作评估，除非设备上确认“游戏内枚举 SD 目录”也有问题，
   否则不替换核心。
6. 前端参考构建（2026-12-09）：`79bfcb19 + P03`，同日同路径两次（含第三次重建）
   均得 SHA256 `32679a57…`、1,846,805 B；ELF/ABI 与 315/315 导入符号 PASS。
   原版二进制（`82571bfd…`）**非字节相同**，其源码快照在公开引用中不可得，
   溯源阶段已冻结。口径与禁止声称见
   `docs/archive/research/retroarch/logs/P2-20261209/reference-build-claims-20261209.md`；
   设备验证/安装仍需单独授权。
7. 参考构建设备验证（2026-12-09）：已授权安装并完成验证，结论 **Scoped PASS**。
   BAR `adac68d0…` / 内部 ELF `32679a57…`；三道门禁全部 PASS；安装后与**整机重启后**
   两次读回 SHA256 均与冻结产物一致。启动/菜单、核心枚举（20，实载 fceumm）、
   内容运行（MRP 3/4、Java 正常）、音频、输入、存档读取、2 次应用重启 + 1 次整机重启
   均 PASS。已知限制：FAT32 深层目录列举失败（off32 有意复现）、
   `007_James_Bond.mrp` 单内容闪退（原因未定位）。
   设备当前运行该参考构建；回滚包 `dist/…20261207.bar`；归档在
   `/tmp/opencode/ra-archive-20261209/`（含第二份备份与 SHA256SUMS）。
   详见 `docs/archive/research/retroarch/logs/P2-20261209/device-preflight-20261209.md`。

## 8. 禁止回退 / 硬约束

- 未获授权不重建 BAR、不改 `deploy-136.sh`、不改核心二进制。
- 不把 VMRP 退出修复回退为 `exit(0)` / `exit(1)`。
- 不从 `ra136-adapt/` 直接修改 `bb10-mrp/` 或 `bb10-nanocoat/`。
- `deploy-136.sh --apply`、BAR 安装、任何设备写入必须显式授权；默认 `--check`。
- 保留 ABI / libretro API 兼容性；不随意改编译器参数。
- 修改 `deploy-136.sh` / `build_cycle.sh` / `q10ctl` 输出或日志逻辑后，必须跑
  `bb10-mrp/tools/selfcheck.sh`，`fail=0` 才可提交。

## 9. 成本 / 上下文备注

- 源码与文档已入库，本地无 remote；`bb10-mrp/dist/` 陈旧二进制故意不提交。
- 当前 Go 月度额度 28%（周期 12/3–1/3）；目标日均 ≤ 2.8%。
- 普通任务 50–100k，模块级 ≤ 150k；超过先 compact 或新开。

## 10. 阶段收尾：参考构建复现与设备验证（2026-12-09）

- 审计提交：`29a39fb`（仅文档）。
- 参考构建身份：`79bfcb19` + P03；ELF
  `32679a573bdaed95b5fecb65b34ddc32c735df4eaab18ecbf94def9447073368`（1,846,805 B）；
  同日同路径 3/3 逐字节一致；静态 ELF/ABI 指纹与 315/315 未定义符号集合 PASS。
- 设备验证：**Scoped PASS**（实装 SHA256 同上；启动/菜单、浅层浏览、20 核枚举
  （实载 `fceumm`）、MRP 3/4 + Java 内容、音频、输入、存档读取、2 次应用重启 +
  1 次整机重启、重启后 SHA256 复核均通过）。
- 已知限制（仅参考构建观测）：FAT32 深层目录列举失败（off32 有意复现）、
  `007_James_Bond.mrp` 加载即退出（原因未定位）。未用 RC 复测，不得归为原版缺陷。
- RC 回滚：**完成**。设备已装回 `73a063e7…` RC BAR，读回 ELF
  `82571bfd…`（1,841,654 B，等于原版），应用可启动；配置/历史由应用正常回写。
- 归档：`/tmp/opencode/ra-archive-20261209/`（+ 同盘备份）与异盘副本
  `$BACKUP_ROOT/ra-archive-20261209/`（NAS 192.168.123.7，
  `sha256sum -c` 全部 OK，17 个文件）。二进制不入 git。
- 原版历史溯源：冻结为“公开材料下不可精确重建”；不随设备结果改变。

8. LFS64 目录兼容实验（2026-12-10，历史实验记录；当前源码基线已集成 LFS64 并由用户确认通过，见 `PROJECT-STATE.md` 1.1）：**已关闭，Scoped PASS**
   （`EXPERIMENTAL-LFS64-NOT-RELEASE`，为当时发布范围记录）。独立 worktree `79bfcb19 + P03`，
   唯一变量 `-D_FILE_OFFSET_BITS=64`；实验 ELF `6d939023…`、BAR `86fa236e…`。
   A：FAT32 深层目录名称集合全部正确；B：20 核/核心/MRP/Java/音频/存档/两次重启
   回归 PASS；C：整机重启后 PASS。两个未归因观察（Java 字体清晰度、BGM 需静音开关）
   排除在结论外。设备已回滚 RC（读回 `82571bfd…`），存档 206/55 与
   `system/vmrp` 21/12 逐项一致。未见基线升级授权。
   文档：`docs/archive/research/retroarch/logs/P2-20261210/`（实验记录 + 关闭文档）；归档在 NAS
   `04_BBOS/ra-lfs64-experiment-20261210/` 与 `04_BBOS/device-backup-20261210/`。

9. 构建元数据修正（2026-12-10）：`build-retroarch-136.sh` 的 BUILD-INFO 改为从实际
   源码树生成（`source_head`、`source_dirty`、`source_status_count`、
   `source_diff_sha256`、`patch_dir_sha256`；`fetch_commit_if_cloned` 保留旧常量语义）。
   验证构建 rc=0，新产物与冻结 ELF 仅差 `.rodata` 的 `__DATE__` 与派生 build-id；
   不归档为新身份、不替换冻结产物。第三份归档已复制到
   `$ARCHIVE_ROOT/` 并校验通过。
