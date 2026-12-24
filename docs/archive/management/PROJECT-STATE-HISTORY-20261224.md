# 历史归档：PROJECT-STATE（截至 2026-12-24，完整原文）

> **历史归档说明（2026-12-24 文档治理）**：本文件由原根目录 `PROJECT-STATE.md`（blob `f5c6c83fc05015d791faa13cfa2cefaf8dab061e`）完整迁移而来，保留全部历史正文，仅修正相对链接前缀并添加本说明。**本文仅作历史记录，不是当前项目状态权威来源**；当前权威状态见根目录 [`PROJECT-STATE.md`](../../../PROJECT-STATE.md)，文档导航见 [`docs/INDEX.md`](../../../docs/INDEX.md)。文中旧分支、旧 HEAD、旧节号、旧路径（包括已迁移的 `TASK_STATE.md`、`RELEASE-NOTES-1.3.6.3-ES2.md`、`bb10-mrp/` 等）均为当时历史快照；本次迁移经用户明确要求执行。文中若存在历史链接（如 `ra136-adapt/docs/...`）在当前工作区不可达，属既有历史路径，不代表当前可用文件。

---

# PROJECT-STATE — BB10 RetroArch 1.3.6.3-ES2（PROJECT-CLOSED / MAINTENANCE-ONLY）

> **2026-12-24 维护更新：统一日志链路完成（本地提交/合并，未 push/未上真机）**
>
> - RetroArch 新增 `log_to_file`（默认 false）/`log_dir`（BB10 QNX 默认 `<appdata>/logs`，启动时捕获 cwd 不随 Core `chdir` 漂移）、每次运行唯一 `retroarch-YYYYMMDD-HHMMSS-PID.log`（POSIX `O_EXCL` 原子创建，不覆盖历史记录）、16 KiB 缓冲写入（WARN/ERROR/正常退出 flush）、目录/权限/打开失败安全回退 stderr；保留原 `HAVE_FILE_LOGGER --log-file` 路径。
> - Java/MRP Core 接入 `RETRO_ENVIRONMENT_GET_LOG_INTERFACE`：统一 `[nano_j2me]`/`[VMRP]` 前缀、四等级映射、无接口/空回调安全回退、生命周期与加载/失败日志、旧回调清理、MRP 重复音频警告限频（MRP 回调访问加互斥锁）。保留既有 `br_exit`/`mr_exit` 修复。
> - 验证：RetroArch host ASan/UBSan（日志 42/43 + 配置 14/14）PASS；Java `test_libretro_log` 15/15 PASS（普通+ASan）、`test_libretro_frontend` 全 PASS；MRP bridge/log PASS（普通+ASan）；RetroArch/Java/MRP QNX 构建均 PASS。全量 Java CTest 仅 `test_ttf` 既有系统 FreeType 环境限制与 `test_m3g_parallel` `/tmp` 配额限制未通过（非本次改动归因）。
> - 独立 Reviewer 无剩余 MUST_FIX/SHOULD_FIX；仅本地提交并合并到 `bb10-adapt` / `bb10-clean` / 根 `main`，未 push、未创建 BAR、未操作 Q10。项目状态保持 `PROJECT-CLOSED / MAINTENANCE-ONLY`，不创建 M13。报告：[`docs/archive/management/UNIFIED-LOGGING-20261224.md`](../../../docs/archive/management/UNIFIED-LOGGING-20261224.md)。

> **2026-12-24 维护更新：LFS64 默认启用 + QNX 前端生命周期修复已完成并合入主线**
>
> ```text
> LFS64_STATUS=COMPLETE
> LFS64_DEFAULT=ON
> LFS64_PLATFORM=BB10_QNX
> LFS64_HOST_TEST=PASS
> LFS64_QNX_BUILD=PASS
> Q10_GT_2GIB_ROM_TEST=LEGACY_DEFERRED_NOT_REQUIRED
>
> QNX_FRONTEND_LIFECYCLE_STATUS=FIXED
> QNX_LIFECYCLE_HOST_TEST=PASS
> QNX_LIFECYCLE_ASAN=PASS
> QNX_LIFECYCLE_UBSAN=PASS
> QNX_LIFECYCLE_BUILD_GATE=ENABLED
> QNX_LIFECYCLE_QNX_BUILD=PASS
> QNX_LIFECYCLE_Q10_MANUAL_TEST=PASS
> SIGABRT_STATUS=NOT_REPRODUCED_AFTER_LIFECYCLE_FIX
> ```
>
> - RetroArch 正式 `bb10-adapt` 已合并并推送：`fe9e763e2c9a442e3352ed8d513ee9503e450e1d`（含 M11 `244c8a9ce`、LFS64 默认开启、QNX Screen/Navigator/EGL 生命周期修复和 fail-closed host 回归门禁）；feature 提交 `e36730620` / `7d50b0f6c` / `b8036f152`。
> - 根仓库 `main` 构建系统修复提交：`9e11af8c731a7f039808d3cd52153b4d62dfed52`（本页随后的文档状态更新提交为同一维护更新）；根 `build.sh check/build/release/test` 已接入 LFS64 默认矩阵、显式 source selection、QNX lifecycle ASan/UBSan 门禁。
> - Q10 最小人工验证 PASS（run `q10-20261224-1130`）：Java `植物大战僵尸_240x320_中文版` 正常画面、RetroArch 保持运行且关闭后可继续操作；MRP `神兽传说1-前篇` 正常进入并可运行（主观加载约 30s+ 较慢，记录为后续观察，不阻断生命周期验收）、RetroArch 保持运行；用户正常退出时无新 crash notification、无新 core、无新 SIGABRT；原有旧 core 仅保持为上一轮 `f98888…` 同 hash 残留。
> - 用户数据保持：pre/post 原有 223 个保存/状态文件 0 删除 0 修改；新增 109 个由实际游戏产生的保存文件；`retroarch.cfg` 不变；`content_history.lpl` 按游戏选择更新。
> - 详细报告：[`docs/archive/management/QNX-LIFECYCLE-LFS64-MAINTENANCE-20261224.md`](../../../docs/archive/management/QNX-LIFECYCLE-LFS64-MAINTENANCE-20261224.md)。后续正式开发基线为 `projects/retroarch` `bb10-adapt` @ `fe9e763e2…`；历史 `bb10-lfs64` 仅保留为历史分支，不作为开发基线。
> - 项目状态保持 `PROJECT-CLOSED / MAINTENANCE-ONLY`，不创建 M13；Q10 >2GiB ROM 测试为 `LEGACY_DEFERRED_NOT_REQUIRED`。

> **2026-12-23 最终维护收尾（当前权威摘要 — 最新状态以本摘要及第 27 节为准）**
>
> ```text
> PROJECT-CLOSED / MAINTENANCE-ONLY
>
> M11 BASELINE:
>   FROZEN / COMPLETED
>
> REPOSITORIES:
>   FIVE REPOSITORIES PUBLISHED (PUSH_REPORTED_SUCCESS; REMOTE SERVER NOT RECHECKED)
>   CURRENT BRANCHES AND HEADS VERIFIED LOCALLY
>
> BUILD SYSTEM:
>   BUILD-SYSTEM-CLOSED
>
> BACKUP:
>   HDD PRIMARY BACKUP VERIFIED
>   HDD WORKTREE SUPPLEMENT VERIFIED
>   NFS REMOTE COPY VERIFIED
>   GEOGRAPHIC INDEPENDENCE NOT VERIFIED
>
> EXPERIMENT:
>   jit-armv7
>   ARCHIVED / EXPERIMENTAL / DEFAULT-OFF
>   LOCAL BRANCH
>   NOT QNX/Q10 NATIVE-VALIDATED
>
> DEVICE:
>   NO NEW DEVICE AUTHORIZATION
>
> RELEASE:
>   NO NEW RELEASE AUTHORIZED
>
> NEXT:
>   NO MANDATORY DEVELOPMENT TASK
>   NO M13
> ```
>
> 五仓库当前本地只读核验（未 fetch；`REMOTE_SERVER_NOT_RECHECKED`）：
> - 根管理仓库：`main` / `4dc11d7c124066f33ad32edae45dfada86b7c3cb`，工作区 clean；`origin/main` 本地追踪 ref 一致；push 已有报告。
> - RetroArch：`bb10-adapt` / `a8b8453106559e2cb7d2a90ec064ac44daf5254c`，工作区 clean；push 已有报告；本地不存在 `origin/bb10-adapt` 追踪 ref（仅 `origin/master`、`origin/bb10-lfs64`）。
> - Java：`bb10-clean` / `2f79cf3f75c70908856b3962d2b4b541fc50c589`，工作区 clean；`origin/bb10-clean` 一致；push 已有报告；GitHub default branch 仍为 `main`。
> - MRP：`bb10-clean` / `9b8c2b7a53888f87f3bb6d36d4e3e7e8c6cfb664`，工作区 clean；`origin/bb10-clean` 一致；push 已有报告；GitHub default branch 仍为 `main`。
> - NanoCoat：`main` / `cb8f55be75396915e6fe0ef7b685901efba074f9`，工作区 clean；`origin/main` 一致；push 已有报告；GitHub default branch 为 `main`。
>
> 已报告发布基线 `191faa6…`（根 orphan 初始提交）、Java `a4c7069…`（merge）、MRP `303aa7d…`（D1 差异级提交）、NanoCoat `faa404f…`（README/LICENSE/NOTICE）均保留在当前本地历史中；当前 HEAD 由后续 build-system finalization 提交推进（根 `4dc11d7`、Java `2f79cf3`、MRP `9b8c2b7`、NanoCoat `cb8f55b`），详见第 27 节。第 1–26 节及下方旧摘要为历史时间点快照（如旧 `bb10`/`bb10-lfs64` 分支记录），不代表当前最终基线。
> 本轮仅更新状态文档与文档索引，尚未 commit/push；未操作 Q10、未构建/发布 BAR、未修改备份。

> **历史快照说明**：以下 2026-12-23 分支整理/consolidation 条目记录当时状态，其中旧 HEAD 已由后续 build-system finalization 提交推进；最新权威状态见本页顶部摘要和第 27 节。

> **2026-12-23 分支整理与远端发布（branch-publication）**：
> - 根仓库历史已以 orphan `main` 初始化提交 `191faa6dd9a31ca3606c87516903d74029d2ff58`（tree 与旧 `ab30d86` 完全一致，无 parent）并推送至 `https://github.com/biglorange/retroarch_bbos10_adapt.git`；默认分支 `main`。旧历史仅保留在本地忽略备份 bundle 与本地 `master` ref。
> - Java `projects/java` 以 `bb10-clean` 为主分支，真实 merge `bb10-adapt`（含 M11 `308dc496…`）得到 `a4c70694883f3c2a1343e546a5d881aef7db4b1b` 并推送 `origin/bb10-clean`。
> - MRP `projects/mrp` 以 `bb10-clean` 为主分支，真实 merge `bb10-adapt`（含 M11 `72124d92…` 与 D1 等效代码）得到 `e8109a090f4b4df14d54ba6118f21da3e7b65593` 并推送 `origin/bb10-clean`；D1 分支因父提交含旧 `bb10` `fd7d794`，其 4 个代码文件修改已与 `25dd576` 逐字节相同，未合并旧历史，分支本地保留。
> - **最终收尾（2026-12-23）**：MRP 在 `bb10-clean` 上追加差异级提交 `303aa7d38170fc92745acee6869ea612d060f372`（parent `e8109a0…`），仅恢复 D1 更新后的 `BB10-ADAPTATION.md`（其余 4 个 D1 代码文件已等价包含）；旧 `bb10` 历史未进入。Java/MRP 的 GitHub default branch 仍为 `main`（任务不要求切换），已按要求删除远端 `origin/bb10`（删除前 OID 已由本地 bundle/backup refs 保护）；`upstream` 未动；本地 `bb10` 与 MRP D1 分支保留。
> - NanoCoat `projects/nanocoat` 新增顶层 `README.md`/`LICENSE`/`NOTICE` 并提交 `faa404f4b0fbd78cccdd746319a58cc7a938d48c`；`UPSTREAM.md` 记录 SquirrelJME `nanocoat/` 参考移植（非 GitHub fork，revision 未确定）。已完成远端首次发布并验证：`origin/main` = 本地 `main` = `faa404f4b0fbd78cccdd746319a58cc7a938d48c`，远端仓库 `https://github.com/biglorange/nanocoat-bb10`（本地 `origin` 使用 SSH `git@github.com:biglorange/nanocoat-bb10.git`），工作区 clean。
> - Java 编译兼容目标证据见 `tools/build/env/java-toolchain.json`、`docs/BUILD-AND-VALIDATION.md`、`docs/TOOLCHAIN-REFERENCE.md`：fixture 主 profile `--release 8` → major 52；legacy `-source 8 -target 8` 无 API 锁定；`midp_stubs.py` 编译期 stubs 默认 major 61；product runtime 为 C99 嵌入式 VM；packaging JDK 17 / legacy deploy JDK 8 明确区分。
> - 本次未操作 Q10、未重跑 M8–M11、未触碰保护路径；根仓库当前 `main` 上随后可能追加文档/注册表提交。


> **2026-12-23 根仓库最终整理（consolidation）**：状态
> `ROOT-REPOSITORY-CONSOLIDATED / INDEPENDENT-PROJECTS / TOOLCHAINS-LOCKED / ONE-COMMAND-BUILD / RECOVERABLE`。
> 根管理仓库仅负责文档、注册表、共享 `modules/midi-synth`、公共构建/部署/恢复工具与验证资产；
> `projects/retroarch`、`projects/java`、`projects/mrp`、`projects/nanocoat` 均为独立 Git 仓库，
> 根仓库不跟踪其源码、无 gitlink/submodule；M11 已验证 feature commits 原样保留。
> 所有 BAR 已移至本地 `out/releases/`（不入 Git），M11 正式 BAR 仍为
> 84,046,266 B / SHA256 `9b1063953f5a5c5e0026a8558dc0684bc7b01ee084ad9dcf022da544e2443ddf`。
> 工具链固化于 `tools/build/env/`；一键入口 `./build.sh {check|setup|build|all}`；
> Docker GCC 9 = `ABANDONED_UNAVAILABLE`；Clang/LLD 19 = `RESEARCH_ONLY`。
> MRP D1 五项修改已提交到独立分支 `bb10-d1-midi-decoupling`；外部完整备份与 `/tmp` 恢复演练通过；
> 详见 [`docs/REPOSITORY-MANAGEMENT.md`](../../../docs/REPOSITORY-MANAGEMENT.md)、
> [`docs/BUILD-ENVIRONMENT.md`](../../../docs/BUILD-ENVIRONMENT.md)、
> [`docs/RECOVERY.md`](../../../docs/RECOVERY.md)。未 push、未操作 Q10、未重跑 M8–M11 全套测试。


状态：**PROJECT-CLOSED / MAINTENANCE-ONLY — M11 FINAL VALIDATED BASELINE FROZEN**。本文件是项目最终状态与维护恢复的唯一权威入口。
项目已完成结项归档；不再自动启动新开发阶段；仅在有明确用户授权的新维护任务中操作，不得擅自安排设备写入、基线升级或重新发布。

> 2026-12-21 补充：Java 字体清晰度研究已完成归档（见第 13 节）；不改变 RC 基线状态、
> 既有 O1 关闭记录和暂停判定。研究结论与完整证据索引入口：
> [`ra136-adapt/docs/research/java-font-display/MASTER-REPORT.md`](../../../ra136-adapt/docs/research/java-font-display/MASTER-REPORT.md)。
>
> 2026-12-22 更新：D4 Java 字体清晰度项目已完成并通过 Q10 指定样本验收；D4 源码效果已存在于 nano-j2me 正式 `bb10` 分支，无需再次合入（见 13.5）。
>
> 2026-12-22 审计：全任务状态总览与未完成事项见第 14 节。
>
> 2026-12-22 M4 收尾：Java 字体实验冗余源码快照 `proto/src` 已完成来源审查并按 `REDUNDANT_AFTER_DOCUMENTATION` 物理清理；完整处置记录见 [`JAVA-FONT-PROTO-SNAPSHOT-DISPOSITION.md`](../../../docs/archive/research/java/ra136-adapt/JAVA-FONT-PROTO-SNAPSHOT-DISPOSITION.md)，研究索引见 [`INDEX.md`](../../../docs/archive/research/java/ra136-adapt/INDEX.md)，详见第 15 节。
>
> 2026-12-22 M5 收尾：根管理仓库遗留文档、历史日志和工具链报告已归位到 [`docs/INDEX.md`](../../../docs/INDEX.md) 所列 canonical 路径；后续工程验证路线（Java → MRP → RetroArch 独立验证 → 统一 Q10 验收 → BAR 打包 → 后续代码修改）见第 16 节。
>
> 2026-12-22 阶段 A Java 独立验证：QNX/BB10 Native 与 Libretro 目标构建、ELF/ABI/依赖/导出符号检查和静态审查完成，总状态 **`PASS_WITH_LIMITATIONS`**（Q10 动态验收 `NOT TESTED`）；详细报告 [`JAVA-INDEPENDENT-VALIDATION.md`](../../../docs/validation/java/JAVA-INDEPENDENT-VALIDATION.md)，证据 `artifacts/validation/java/`；见第 17 节。
>
> 2026-12-22 阶段 B MRP 独立验证：QNX/BB10 native ARM/libretro 目标构建与 MIDI 实际编译链接完成，退出回调静态审查通过；总状态 **`PASS_WITH_LIMITATIONS`**（Dynarmic 源缺失 BLOCKED/NOT TESTED，TEXTREL 既有风险，Q10 动态验收 NOT TESTED）；详细报告 [`MRP-INDEPENDENT-VALIDATION.md`](../../../docs/validation/mrp/MRP-INDEPENDENT-VALIDATION.md)，证据 `artifacts/validation/mrp/`；见第 18 节。
>
> 2026-12-22 阶段 C RetroArch 独立验证：QNX/BB10 主程序构建、QNX context/P03、视频/输入/音频、LFS64 基线与 Java/MRP core ABI 静态检查完成；总状态 **`PASS_WITH_LIMITATIONS`**（Q10 全部 `NOT_TESTED`；`release-lfs64` 当前 HEAD 检查逻辑确认 FAIL/需修复，远端 `origin/bb10-lfs64` non-fast-forward 需保持不推送；静态审查发现触摸越界写、trackpad 比较、QSA 失败返回 `(void*)-1`、QNX context 错误释放等高/中风险）；详细报告 [`RETROARCH-INDEPENDENT-VALIDATION.md`](../../../docs/validation/retroarch/RETROARCH-INDEPENDENT-VALIDATION.md)，证据 `artifacts/validation/retroarch/`；见第 19 节。
>
> 2026-12-22 统一 Q10 验收与条件式 BAR 打包：三项目基线已冻结（`BASELINE_FROZEN`，[`UNIFIED-Q10-BASELINE.md`](../../../docs/validation/UNIFIED-Q10-BASELINE.md)）；Q10 实测 Java core/VM、MRP core/内容与 `DT_TEXTREL` 加载、QNX EGL/GLES2、OpenAL、LFS64 >2GiB 偏移 API 通过，用户配置/存档/核心/设备状态保持原样（`USER_DATA_PRESERVED`）。因 touch release 越界确认可达且被测禁止、测试 BAR 安装认证失败、MIDI/br_exit/mr_exit/输入/状态等未完成，整体 **`Q10_BLOCKED` / `BAR_BLOCKED`**，未制作正式 BAR；详见 [`UNIFIED-Q10-ACCEPTANCE.md`](../../../docs/validation/UNIFIED-Q10-ACCEPTANCE.md)、`artifacts/validation/unified-q10/` 与第 20 节。
>
> 2026-12-23 M6 代码修复：在独立 feature worktrees 完成 RetroArch touch/trackpad、QNX context 生命周期、QSA 失败契约、platform_qnx 安全复制、MRP TEXTREL 消除/寄存器类型/audio_frame、Java #65585 缓存与 release-lfs64 脚本历史保护；Host ASan/UBSan 回归、QNX 构建/ELF/符号、脚本矩阵与独立 Reviewer 审查完成，总状态 **`CODE_FIXES_PASS_WITH_LIMITATIONS`**；新候选基线 [`CODE-FIX-CANDIDATE-BASELINE.md`](../../../docs/validation/CODE-FIX-CANDIDATE-BASELINE.md) 与报告 [`BB10-CODE-FIXES-REPORT.md`](../../../docs/validation/code-fixes/BB10-CODE-FIXES-REPORT.md)，证据 `artifacts/validation/code-fixes/`，见第 21 节。本轮未访问 Q10、未生成/安装 BAR、未 commit/push。
>
> 2026-12-23 M7 Git 固化：M6 修复最终复核/复验后已分别提交为 RetroArch `244c8a9ced5f22af911df64dbeb5809280172e4a`、MRP `f9a96f1e8e7bfa2b7696d61e9687e519defd7924`、Java `308dc496ddfda5f1d2504b807ab922289d5aa47a`；根发布脚本提交 `8220879b253e79abc66f5c045d8dd7372cf5148e`。三个 feature worktree 均 clean；最终候选产物位于 `artifacts/validation/code-fixes/finalized/`；旧冻结基线/历史 BAR/Q10 失败报告保持原样；Q10 仍 `Q10_PENDING`，未合并/推送/制作 BAR。详见第 21.1 节。
>
> 2026-12-23 M8 统一 Q10 动态验收：使用 M7 已提交 feature branches + `finalized/` 产物在 Q10 隔离测试目录执行；RetroArch 触摸单/多/满指/重复释放、trackpad 四方向、EGL/GLES2/OpenAL、首次 assets 复制、正常 shutdown/进程清理通过；Java FF 缓存、verbose `#65585` 1 次/12s、内容启动、D4/HD/TTF/letterbox 几何、输入回调、state save/restore、unload/deinit/多次启动通过；LFS64 安全 lseek64 >2GiB 运行时通过，>2GiB 稀疏文件测试因 qnx6 实际分配 2GiB 按存储约束中止/清理记 `BLOCKED`；BAR 认证只读诊断 `BLOCKED`（未重试）；候选 MRP MIDI/no-MIDI 核在 Q10 加载内容即 `SIGSEGV vmrp_native_arm_call+0x50`（两种前端复现，已定位 M7 `backend_native_arm.S` active_backend 解引用缺失）导致 MRP 必需动态项 `FAIL`/`BLOCKED`。整体 **`Q10_FAILED`**，正式 BAR 未释放；用户数据/历史 BAR/保护路径/feature commits 保持；报告与证据 [`M8-UNIFIED-Q10-ACCEPTANCE-REPORT.md`](../../../artifacts/validation/q10/m8-unified-acceptance/M8-UNIFIED-Q10-ACCEPTANCE-REPORT.md)、`artifacts/validation/q10/m8-unified-acceptance/`，详见第 22 节。
>
> 2026-12-23 M9 MRP Native ARM 修复：MRP 生产修复 commit `3bbc842f92bcf2d98d31d701e295b884296b3804`（tree `3dacd57a…`）在 `backend_native_arm.S` 补上 `active_backend` 第二次解引用，最终 feature HEAD `5b0918963a262da80d63433f3cbdbd585e79d5c9`（tree `27dca3d2705375800b44229aec31549ee03c25ad`）仅追加 test runner 安全加固；Host ARM 回归旧 fail rc=139/新 pass rc=0、runner 非空目录 guard rc=2、lowpage 33/33+ASan/UBSan PASS；QNX MIDI/no-MIDI 构建无 TEXTREL（306,731/274,603 B）；Q10 上两候选加载/运行 `gxcb_n` 300 帧 `M9_RC=0`、MIDI PCM 非零/WAV 764,444 B、内容输入触发 `exit()`→`br_exit` 回调并抑制前端 shutdown、3 次独立进程生命周期 PASS；同进程多周期 cycle 2 因既有 `bridgeHashTable` 未清空失败、`br_mr_exit` 未单独动态触发，MRP 状态 **`M9_MRP_FIXED_Q10_PARTIAL`**。独立测试 BAR `com.RetroArch.m9test`（unsigned devMode，barchecker rc=0）单次受控尝试认证通过但设备返回 `Device is not in the Development Mode`，未安装/未重试/设备未改，BAR 状态 **`TEST_BAR_INSTALL_BLOCKED`**；M9 测试根已删除，预/后 378/378 cksum 行一致，M8/M7/历史 BAR/保护路径保持，正式 BAR 未释放。详见 [`M9-REPORT.md`](../../../artifacts/validation/q10/m9-mrp-fix/M9-REPORT.md)、`artifacts/validation/q10/m9-mrp-fix/` 与第 23 节。
>
> 2026-12-23 M11 MRP 生命周期修复与正式 BAR 发布：MRP 生产修复 commit `72124d92d3be2abb53f1d9ff253959f347c0da34`（tree `2c870dd3…`）仅在 `bridge.c` 增加 `bridge_init()` 开头周期状态复位（清 `bridgeHashTable`/旧 guest 指针/`mr_c_function_P`/`pending_sms_result`/`uptime_ms`/`readdirSharedMem`，spinlock destroy/reinit，保留 `exit_callback`）与 Host 3 轮回归测试；Host 修复前 cycle 2 失败/修复后普通+ASan/UBSan PASS；QNX MIDI 307,122 B / `b790764e…`、no-MIDI 274,994 B / `87f0581e…`，无 TEXTREL；Q10 修复前复现、修复后 MIDI/no-MIDI 同进程 3 轮 PASS、`br_mr_exit` 探针 PASS；发布门槛 PASS 后制作唯一正式 BAR `RetroArch-1_3_6_3-ES2-ra136-20261223.bar`（84,046,266 B / SHA256 `9b106395…443ddf`，unsigned release-mode，历史流程，payload M7 RetroArch+M11 MRP MIDI+M7 Java），`barchecker` rc=0；Q10 正式安装 `result::success`、启动/用户正常退出 PASS、已安装核心 3 轮多周期 PASS、用户数据保持、最终 `deploy-136.sh --check result=ok warnings=0`。正式产物归档于新目录 `ra136-adapt/release/RetroArch-BB10-1.3.6.3-ES2-M11-20261223/final/RetroArch.bar` 与 `ra136-adapt/dist/RetroArch-1_3_6_3-ES2-ra136-20261223.bar`；历史 BAR/M7 候选/M8-M10 证据未变；详见 [`M11-REPORT.md`](../../../artifacts/validation/q10/m11-bridge-lifecycle/M11-REPORT.md)、`artifacts/validation/q10/m11-bridge-lifecycle/` 与第 25 节。
>
> 2026-12-23 M11 最终冻结：M11 状态 **`FROZEN / COMPLETED`**。MRP 修复 commit `72124d92d3be2abb53f1d9ff253959f347c0da34`；根仓库证据 commit `2cde834b7ccdc5ab916e50578d8e4a124a649d7a`；正式 BAR 84,046,266 B / SHA256 `9b1063953f5a5c5e0026a8558dc0684bc7b01ee084ad9dcf022da544e2443ddf`（unsigned release-mode sideload，非官方签名分发）；独立 Reviewer PASS；用户数据 `USER_DATA_PRESERVED`；未 push。非阻断限制：`wavtest_mahjong` 内容特定 native ARM fault 未修复（不属 M11 范围）；`>2GiB` 测试按用户要求延期；MIDI 实际扬声器输出不要求验收；正式 BAR 未使用签名密钥/debug token，不能声称完成官方签名分发。
>
> 2026-12-23 M12 最终结项：项目状态 **`PROJECT-CLOSED / MAINTENANCE-ONLY`**；最终结项报告 [`docs/PROJECT-CLOSEOUT.md`](../../../docs/PROJECT-CLOSEOUT.md)。M11 为当前最终验证基线；`official_signing = UNAVAILABLE_PERMANENTLY`（BlackBerry 官方签名服务已关闭，不再作为待办或发布阻断项）；当前最终可用发布方式为已验证的 unsigned release-mode sideload（`VALIDATED`）；未 push。详见第 26 节。

> **第 1–26 节历史说明**：以下各节为不同时间点的历史快照，保留当时的分支/HEAD、设备状态、测试结论与待办记录；其中旧 `bb10`、`bb10-lfs64`、旧 HEAD、历史失败/未测项不得当作当前状态。当前最终五仓库基线、备份、JIT 实验归档与维护策略见顶部摘要及第 27 节。

## 1. 基线（RC）

| 项 | 值 |
|---|---|
| RC BAR | `ra136-adapt/dist/RetroArch-1_3_6_3-ES2-ra136-20261207.bar`，83,994,399 B，sha256 `73a063e79286b79d2c7b430ec2b296126a328afb5a377124a06098221f3730c3` |
| 实装 ELF | `82571bfd2157c3d3f09a02b77d8fe139e7dc4894bed3112260c5cf0381ced94c`，1,841,654 B（`/apps/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/native/RetroArch`） |
| 应用 | `com.RetroArch…3ISxas`，`1.3.6.3` |
| 设备 | Q10，OS `10.3.3.3216`（SR 10.3.3.2137 未能只读确认） |
| Developer Mode | **ENABLED**（有意设置：未签名 BAR 安装所需，不是缺陷） |
| 设备验证 | 2026-12-09 Scoped PASS（见 `docs/archive/research/retroarch/logs/P2-20261209/device-preflight-20261209.md` 第 9 节） |

### 1.1 当前源码与工具链状态（2026-12-22 同步）

- **当前正式 RetroArch 源码**：`projects/retroarch/`，分支 `bb10-lfs64`，HEAD `93adc9c27a333cbacbe120d8de4f9c6a2012e164`。
- **M1-RetroArch 物理迁移**：**COMPLETED**（2026-12-22）。正式源码由 `ra136-adapt/work/src/retroarch-136-es2-79bfcb19` 整体迁移至 `projects/retroarch`；迁移前后 Git 历史、remote、分支与工作区状态保持不变；旧快照 `ra136-adapt/work/src/retroarch-136-es2`、`ra136-adapt/work/src/ra-trace`、patches 和构建输出仍保持原位。本次未执行构建、设备测试或 BAR 操作，未执行 Git commit/push。
- **当前正式 MRP 源码**：`projects/mrp/`，分支 `bb10`，HEAD `fd7d7949999ef942efcd668c05797536e1a4b8e4`；origin `https://github.com/biglorange/vmrp-bb10.git` 与 upstream `https://github.com/aweigit/vmrp-handheld.git` 保持；`br_exit`/`mr_exit` 退出修复保留。
- **当前 MIDI 模块**：`modules/midi-synth/`（完整目录整体迁移，不是独立 Git 仓库，仍由根仓库忽略）。
- **M1-MRP/MIDI（D1+D2）迁移**：**COMPLETED**（2026-12-22）。D1 已完成 MIDI 路径解耦：`frontends/libretro/libretro.c` 改用 `#include "midi_player.h"`，MRP Makefile 通过可覆盖的 `MIDI_DIR`（默认解析到 `modules/midi-synth`）将 `$(MIDI_DIR)/include` 加入 `CPPFLAGS`，MIDI 功能与 `VMRP_ENABLE_MIDI` 保持；D2 已将 MRP 整体迁移至 `projects/mrp`、MIDI 整体迁移至 `modules/midi-synth`。MRP Git 历史、HEAD、分支、remote/upstream、refs 与 index 保持不变。迁移前 NFS 备份 `BB10-<external-backup>` 已通过完整性验证。本次未执行 QNX 构建、Q10 测试或 BAR 操作，未执行 Git commit/push/tag。
- **Java/MRP BB10 整理候选基线（阶段 7/8/8A）**：原始 `projects/java`（`bb10` / `9925f37ddbbb558d2aaa61bdb68a979bc6b1cc8e`）与 `projects/mrp`（`bb10` / `fd7d7949999ef942efcd668c05797536e1a4b8e4`，保留五项 D1 未提交修改）保持原有工作区与分支，尚未切换 canonical 路径/分支；原 `bb10` 分支保留用于历史追溯。独立候选 worktree：Java `$WORKTREES_ROOT/java-bb10-clean`（`bb10-clean` / `16221d753b63a95883bc1190f79a69f948594a97`，6 个逻辑提交）；MRP `$WORKTREES_ROOT/mrp-bb10-clean`（`bb10-clean` / `25dd5762ac8fc41c37d3da5d1531fcccd468f7fe`，5 个逻辑提交）；RetroArch 继续使用 `projects/retroarch`（`bb10-lfs64` / `93adc9c27a333cbacbe120d8de4f9c6a2012e164`），不重建历史。
  - Java Host 验证：Host 构建 **PASS**（371/371）；固定 Pillow 13.0.0 / FreeType 2.14.3 环境完整 Host CTest **PASS**（216 passed / 4 skipped / 0 failed）；系统 FreeType 2.15.0 下为 `215 passed / 4 skipped / 1 failed`，唯一失败 `test_ttf` 为已知环境限制；QNX/Q10 尚未验收。
  - MRP Host 验证：lowpage decode **PASS**（33 项）；三个 Makefile 使用真实 `MIDI_DIR=$PROJECT_ROOT/modules/midi-synth` dry-run **PASS**；QNX/Q10 尚未验收。
- **阶段 9 研究资料归档**：Java `bb10` 的 119 个非保护资料（118 个 `ra136-adapt/**` + `docs/BB10-ADAPTATION.md`）与 MRP `bb10` 的 17 个非保护资料（16 个 `ra136-adapt/**` + `BB10-ADAPTATION.md`）已归档/去重到 `docs/archive/{research,adaptation}/{java,mrp}/` 与 `artifacts/archive/research/{java,mrp}/`，详见 `artifacts/manifests/research-archive-manifest.json`；旧 `bb10` 分支原件保留，`stage-d/` 和所有 `evidence/` 未触碰，临时构建/proto/缓存保留原位（2026-12-22 M4 收尾已按审查结论清理 Java 字体实验目录，见第 15 节；此处保留阶段 9 历史记录）。
- **LFS64 当前状态**：**INTEGRATED — USER CONFIRMED PASS**。LFS64 已集成到当前 RetroArch 正式源码/生产基线，用户已确认通过；不需要重新实验、恢复或单独验证；不属于当前待处理事项；不作为后续构建或发布的额外前置条件。
- **历史边界**：2026-12-10 的 LFS64 实验记录（见第 4 节）描述的是当时的实验状态与发布范围，不代表当前源码基线，也不是待处理工作。2026-12-07 冻结 RC BAR 仍是历史发行物，其原始身份、大小、SHA256 和真机验收记录保持不变；不得声称该历史 RC BAR 自动包含后来集成的 LFS64 基线。

| 工具链 | 定位 | 处理方式 |
|---|---|---|
| QNX/qcc | **唯一主工具链、默认正式构建工具链** | 正常开发和构建使用 |
| XIAZY Clang 19 + LLD 19 | 备用路线 | 仅在 qcc 遇到明确且无法正常解决的问题时，针对具体问题评估 |
| Docker GCC9 | 已正式放弃 | 不恢复、不调查、不使用、不纳入未来计划 |

## 2. 设备与用户数据（2026-12-10 快照）

| 项 | 值 |
|---|---|
| 核心数量 | 20 |
| `saves/` | 206 个文件 / 55 个目录 |
| `system/vmrp/` | 21 个文件 / 12 个目录 |
| `retroarch.cfg` | 51,516 B，cksum `1001670213` |
| 回滚完整性 | 206 个存档文件 cksum 在 LFS64 安装/回滚前后逐一相同 |
| 快照 | `docs/archive/research/retroarch/logs/P2-20261210/DEVICE-STATE-FINAL-20261210.md` |

## 3. 参考构建（公开可重建）

| 项 | 值 |
|---|---|
| 源码 | `libretro/RetroArch` merge `79bfcb19cef9a937dea337bc56dbf23a25bde2a2` + P03 |
| P03 | `gfx/drivers_context/qnx_ctx.c`：`video_monitor_get_fps(video_info, …)`；补丁 sha256 `f1bb1cb5…254` |
| ELF | `32679a573bdaed95b5fecb65b34ddc32c735df4eaab18ecbf94def9447073368`，1,846,805 B |
| 可重复性 | same-environment 3/3（同日、同路径）逐字节相同；跨日期未声明（`__DATE__`） |
| 静态检查 | ELF/架构/ABI 指纹 PASS；UND 符号 315/315 集合相同 |
| 验证 BAR | `adac68d0535e701a73e297054b6815933f0365cce19658f519ecffe244ee9636`（verification-only，未签名） |
| 设备结论 | Scoped PASS（实装 ELF 同上） |
| 原版 2017 溯源 | **不可由公开材料精确重建**（pre-rebase 快照已被 force-push 抹除） |

## 4. LFS64 实验（2026-12-10 历史记录）

> 以下为 2026-12-10 当时实验状态与发布范围的记录，不代表当前源码基线，也不是待处理事项；当前状态见 1.1。原始身份、哈希与结果保留不改。

| 项 | 值 |
|---|---|
| 结论 | **SCOPED PASS / EXPERIMENTAL-LFS64-NOT-RELEASE**（2026-12-10 关闭） |
| 变量 | `-D_FILE_OFFSET_BITS=64`（源码 = `79bfcb19 + P03`） |
| ELF / BAR | `6d939023d1413bbd0eb2ff24c5d3fb6ec6acd00dd6403e82617507509b898073`（1,846,827 B）/ `86fa236ec5d96548c131a920b13cdf48d7dd8b37dc1079420051f778c95dadae` |
| 结果 | A：FAT32 深层目录按名称集合全部正确；B/C：回归与整机重启 PASS |
| 边界 | 不是基线/RC；不声称大文件支持（`ftell` 仍 32 位）；不验证 2017 原版 |
| 文档 | `docs/archive/research/retroarch/logs/P2-20261210/LFS64-EXPERIMENT-20261210.md`、`LFS64-EXPERIMENT-CLOSURE.md` |

## 5. 归档（三份，均已校验）

| 位置 | 内容 |
|---|---|
| `/tmp/opencode/ra-archive-20261209/`、`/tmp/opencode/ra-lfs64-experiment-20261210/`、`/tmp/opencode/device-backup-20261210/` | 本地权威工作副本（+ 同盘 backup 目录） |
| `$BACKUP_ROOT/` | NAS 副本（`ra-archive-20261209`、`ra-lfs64-experiment-20261210`、`device-backup-20261210`） |
| `$ARCHIVE_ROOT/` | OneDrive 同步目录第三份（同上三组，`sha256sum -c` 全 OK） |

设备全量备份：`ra-backup-20261210.tar.gz`，820,422,089 B，sha256
`78e00fa21e12748008c94cd27f2a0fa72b495ad6d96b06e3355aff39a9c80e75`
（范围：`shared/misc/retroarch` 全量，排除 `logs/`；含 `saves/`、`system/vmrp/`）。

老 `$OLD_ARCHIVE_ROOT` 副本已冻结停用，不再写入。

## 6. 构建维护（2026-12-10）

- 构建脚本 `scripts/build-retroarch-136.sh` 的 BUILD-INFO 已改为从实际源码树生成：
  `source_head`、`source_dirty`、`source_status_count`、`source_diff_sha256`、
  `patch_dir_sha256`；`upstream_commit` 现在等于实际 HEAD；旧常量语义保留在
  `fetch_commit_if_cloned`。
- 验证构建（2026-12-10）与冻结 ELF 仅差 `.rodata` 的 `__DATE__` 与派生 build-id；
  **不归档为新身份**。
- `work/build/retroarch-136-off32/RetroArch` 现为验证产物（`f5609a9a…`），
  **权威参考 ELF 是冻结副本** `/tmp/opencode/reference-freeze-20261209/RetroArch`。
- 记录：`docs/archive/research/retroarch/logs/P2-20261210/BUILD-INFO-PROVENANCE-FIX-20261210.md`。
- 删除逻辑（O4）：仅允许清理 `$ROOT/work/build/retroarch-136-{off32,off64}`，
  否则拒绝执行；用 `find -mindepth 1 -delete` 代替 `rm -rf "$_out"`。
  2026-12-10 验证构建 rc=0、0 warning/error，产物哈希与同日早先构建相同
  （`f5609a9a…`，仍不是冻结参考身份）。

## 7. 未决问题（非阻塞）

| # | 问题 | 严重度 | 处置 |
|---|---|---|---|
| O1 | Java 内容字体清晰度低于 1.0.2 独立版 | Low / Cosmetic | **CLOSED — EXPECTED_MODE_DIFFERENCE（静态支持，未运行时量化）**；RC impact: None；无需重编/设备验证；不得归类为 RC 回归。详见 `O1-JAVA-FONT-20261210.md` |
| O2 | Java 首次进入 BGM 静音，需静音开关一次 | 低 | 已登记；需采集初始化前后状态，未归因 |
| O3 | 历史构建产物内的旧 BUILD-INFO 标签（`f6ebcef`） | 信息性 | 不追溯修改；脚本已修，旧产物保留原样 |
| O4 | 脚本删除逻辑与 zsh 分词风险 | 中（工具风险）→ 已处置 | 删除已改为“校验变体路径 + `find -delete`”，并加“必须用 sh 运行”注释；验证构建 rc=0，产物与同日早先构建同哈希 `f5609a9a…`。未加引号展开仍按 POSIX 设计保留（注释说明）。 |
| O5 | Developer Mode 仍开启 | 操作项 | 有意保留；不再安装未签名 BAR 后应关闭并记录 |

## 8. 下一步排序（暂停期间不自动执行）

1. ~~发布说明与证据整理~~：用户版见 `RELEASE-NOTES-1.3.6.3-ES2.md`（2026-12-10）。
2. ~~脚本危险操作修复（O4）~~：已完成最小修复（校验路径 + `find -delete` + `sh` 运行说明），
   并跑过一次验证构建；更大范围的参数处理重构未做，如需要另行立项。
3. Java 两项观察（O1/O2）：各自独立复现实验，不触碰冻结基线。
4. ~~LFS64 基线升级评估（2026-12-10 历史记录，非当前待办）~~：LFS64 已集成到当前正式源码/生产基线并获用户确认通过（见 1.1），不再需要重新实验、恢复或单独验证，也不作为构建或发布前置条件。以下为当时记录，仅作历史保留：
   - 3/3 同环境可重复构建（LFS64 自身的，不复用 reference 的 3/3）；
   - 静态 ABI 检查（架构、INTERP、依赖、导入符号、目录接口、无意外 ABI 变化）；
   - 完整文档（源码、补丁、编译参数、环境、哈希、测试流程与结果、回滚）；
   - 风险签字（对冻结 RC 的回归、重启、内容与存档完整性，且明确批准）。

**禁止复用**（历史记录）：reference 构建的 3/3、315/315、ELF 指纹与设备 PASS 不能作为
LFS64 候选资格的证据；LFS64 已有结果只能作为历史证据，若未来另立新的 LFS64 候选，需另行独立复现。

## 9. 重新进入项目的步骤

1. 阅读本文件 + `TASK_STATE.md`；
2. 源树：`/tmp/opencode/ra-base-79bfcb19`（HEAD `79bfcb19…`，P03 未提交，diff 哈希
   `f1bb1cb5…254`）；
3. 构建：`SKIP_PATCHES=1 ra136-adapt/scripts/build-retroarch-136.sh off32 --src /tmp/opencode/ra-base-79bfcb19`
   （产物落到 `ra136-adapt/work/build/retroarch-136-off32`；权威参考 ELF 不在此目录）；
4. 校验：`sha256sum /tmp/opencode/reference-freeze-20261209/RetroArch`
   → `32679a57…`；
5. 设备基线：Q10 / OS `10.3.3.3216` / 实装 ELF `82571bfd…` / Developer Mode ON；
6. 任何设备写入前：确认三项归档可读，并取得显式授权。

## 10. 提交记录（摘）

`29a39fb` 参考构建复现/溯源/设备验证文档；`6664654` RC 回滚与归档；`ad82fb5` 归档迁移；
`bcb63fb` 存档保护；`2bbd7d6` LFS64 实验启动；`5b36f07` A/B/C 结果；
`7128098`（关闭文档）；`8f3a183` 设备快照；`9e901f8` BUILD-INFO 修复；`cf1a3d9` work-dir 标注。

## 11. 暂停判定

**PAUSED — RC BASELINE FROZEN — NO PENDING BLOCKERS。** 不重建、不重装、不升级基线，
直至有独立批准的工作项。唯一已完成的收尾交付物：`RELEASE-NOTES-1.3.6.3-ES2.md`。

## 12. 暂停记录追加（2026-12-10，O1 关闭后）

Status: **PAUSED — RC BASELINE FROZEN**

Closed

- Reference build: scoped reproducibility PASS.
- LFS64: CLOSED / EXPERIMENTAL-LFS64-NOT-RELEASE (2026-12-10 historical record; current baseline status: INTEGRATED — USER CONFIRMED PASS, see 1.1).
- O1 Java font clarity: CLOSED / EXPECTED_MODE_DIFFERENCE.
- Build provenance and cleanup maintenance: completed and verified.
- Archive copies and documentation: checksum-verified.

Remaining observations

- O2: Java BGM silent on first entry until mute/unmute.
  Severity: Low. Attribution: Unknown. Disposition: Deferred.
  No rebuild or device investigation authorized.
- O3: Historical BUILD-INFO label in old artifacts.
  Informational only. No retroactive archive modification planned.
- O5: Developer Mode enabled.
  Intentional operational state. Not a defect or pending remediation.

Next action

None. Remain paused.
Do not rebuild, reinstall, deploy, modify device configuration, or conduct
additional device tests without an explicit new investigation decision.

Resume conditions

1. A concrete user-facing release or maintenance requirement.
2. New evidence materially changes the severity or attribution of an open issue.
3. An explicitly authorized O2 investigation.

Resume entry point

If O2 is authorized, begin with read-only inspection of the existing
nano-j2me audio lifecycle implementation and historical evidence.
Do not request device interaction or rebuild initially.

Baseline protection

The installed RC remains authoritative. The frozen reference ELF and verified
archives must not be replaced by experimental artifacts.

## 13. Java 字体清晰度专项（2026-12-21 研究归档）

完整研究总结：[`MASTER-REPORT.md`](../../../ra136-adapt/docs/research/java-font-display/MASTER-REPORT.md)
文档索引：[`README.md`](../../../ra136-adapt/docs/research/java-font-display/README.md)
证据清单：[`evidence/ARCHIVE-MANIFEST.md`](../../../ra136-adapt/docs/research/java-font-display/evidence/ARCHIVE-MANIFEST.md)、[`evidence/SHA256SUMS`](../../../ra136-adapt/docs/research/java-font-display/evidence/SHA256SUMS)

### 13.1 当前生产与实验状态

- **原始 1×**：生产性能基准；Q10 XCB 约 69% 单核 CPU。保持原 RC/生产核心不变。
- **固定 2×**：字体清晰度验证通过（Q10 XCB 肉眼观察明显更清晰，Host 指标通过）；但 Q10 性能代价明显（XCB 约 102% 单核 CPU、NFS 3D 明显卡顿，固定 2× 3D 性能 NOT PASS）。仅保留为实验/清晰度参考基准，不作默认方案。
- **A-1**：Host 字形路径约 59%–62% 改善，69/69 像素一致；Q10 Stage B PerfStaticText 逐像素一致，但整体 CPU 无可测量改善、无明显回退；XCB 菜单 0.8314% 差异仍 UNRESOLVED；NFS 3D NOT TESTED；设备恢复/清理 PASS。**冻结**。
- **A-1 + `may_alias`**：QNX GCC 4.6.3 快速函数内部 `memcpy@plt` 调用消失，Host 69/69 一致，QEMU Cortex-A9/A15 加速比 2.29×–5.09×；但 Q10 最小化 profiling 未证明整体收益（单轮有效数据，glyph 路径无独立计时，video 为回调墙钟时间，present/blit 未有效统计），也未观察到明确回退；设备恢复 PASS。**冻结**。
- **C1**：输出链原型完成（指针交换、移除每帧清屏、`lr_blit` 惰性刷新），69/69 逐像素一致，`test_libretro_frontend` 46 项检查 PASS；Host 节约约 0.45–0.49 ms/frame（约为固定 2× Host 静态预算 8%–9%），**有限收益，已冻结，不再继续固定 2× 局部优化**。
- **C2**：初版绘制顺序/覆盖/M3G 统计工具完成；夹具同帧后续非文字覆盖多为 0–0.9%（A1Stress 约 6.5%），M3G+文字 118/119 帧同时出现，读回/碰撞/存档采样为 0；缺少透明图片、旋转、真实游戏混合样本，**真实游戏样本覆盖不足**，不批准 Overlay 原型。
- **Q10 设备状态**：本轮研究归档未连接或操作 Q10；历史测试设备核心/配置/历史记录已恢复校验；原核心 cksum `2370928065 / 2,895,899`，SHA256 `98872a93e1ec13924e9d5b90bdba690f2a0c770a66b6a47b8628fc30930fe7dd`。
- **技术解释补充**：新根因研究修正了 O1 对“字体选项无影响”的技术解释（RA 1.3.6 读取 `data/core.dat` 且 legacy 选项格式错位；实际 TTF 与 builtin 画面不同），但不改变既有 O1 “CLOSED / EXPECTED_MODE_DIFFERENCE、RC 无回归、无需重编”的历史归档状态。

### 13.2 当前战略方向

1. **不再继续固定 2× 局部性能优化**（C1 作为已验证有限收益原型冻结，不默认启用）。
2. **不重新打开 A-1 / `may_alias`**；两者保持冻结，不再围绕其进行局部性能打磨。
3. 在独立副本中开展一轮**有明确指标、有限范围的原生 1× 字体栅格化研究**：先定义小字号覆盖率、对比度/梯度、边缘 ramp、字重/笔画连续性、240×320 及放大 720×720 可读性、像素/布局回归和无非必要全画面绘制成本的停止阈值；不盲目调 TTF 参数。
4. 补充 **C2 真实游戏样本**，重点是图片、精灵、透明混合、旋转图片和 M3G 与文字的先后顺序、遮挡关系，以及 `getRGB`/`getPixels`/Sprite collision/save-state 调用频率。
5. 根据 C2 测量结果再决定有序分层合成是否值得进入原型；任何原型必须明确保持 MIDP 绘制顺序、裁剪、alpha、遮挡、M3G/视频交互和逻辑读回/存档语义；禁止简单顶层文字 Overlay。
6. **保持原始 1× 为性能基准**；固定 2× + A-1 仅作清晰度参考。任何清晰度改进若要求整个游戏持续增加大量绘制工作，不得直接进入默认方案。

### 13.3 权限边界

- 正式源码合入：**未授权**。
- 注：D4 源码效果已存在于 nano-j2me `bb10`（见 13.5），无需再次合入；上述“未授权”适用于其他 Java 字体研究路线的正式源码合入。
- 修改固定 2×、A-1、`may_alias` 冻结源码/产物：**未授权**。
- Q10 设备操作/连接/写入：**当前未授权**；如未来需要真机验证新方案，单独申请授权。
- BAR 构建、安装与发布：**未授权**。
- Git commit / push / tag：**未授权**。
- 修改 `TASK_STATE.md` 或创建 `SESSION-BOOTSTRAP.md`：本归档任务未执行。

### 13.4 下一步入口

1. 阅读 [`MASTER-REPORT.md`](../../../ra136-adapt/docs/research/java-font-display/MASTER-REPORT.md) 第 14 节，确认当前决策、证据边界和未解决问题。
2. 设计原生 1× 字体栅格化有限实验（离线独立副本，不改正式源码/设备）。
3. 补采 C2 真实游戏样本，再评估有序分层合成可行性。
4. 任何正式合入、设备验证、BAR 或 Git 操作都需另行明确授权。

### 13.5 D4 最终状态与源码整合核验（2026-12-22）

- **项目状态**：`COMPLETED — Q10 VALIDATED — SOURCE ALREADY PRESENT IN NANO-J2ME BB10`。
- **D4 算法**：125% 线性覆盖率增益；仅当 `cov > 0u && cov < 255u` 时执行 `cov = (cov * 5u + 2u) / 4u;`，结果超过 255 时截断为 255；不改变 glyph box、advance、metrics。
- **开关与适用范围**：`struct nj_ttf` 增加 `coverage_boost`（默认 0）；原始 `nj_ttf` API 默认不启用；`nj_fontset_use_ttf()` 为 MIDP TTF fontset 启用，仅对指定 MIDP TTF fontset 路径生效。
- **Q10 验收**：D4 已通过 Q10 指定样本真机验收（PASSED，引用既有验收记录；本轮文档同步未重新执行 Q10 验收）。
- **根管理仓库提交**：`f57df27c84790ae5549d3261978eb840b185118a`（`master`，主题 `fix(font): add opt-in 125% coverage gain for MIDP TTF (D4)`）是混合提交，包含三个 nano-j2me 嵌套源码文件以及 D4 文档和验收证据；它不是 nano-j2me 独立仓库提交，不得整体移植。此前验收文档提交 `c06804c80286e3a17d570dde97a51f9100206b71` 亦属根管理仓库且为 docs-only 提交。
- **nano-j2me 正式源码分支**：`bb10`，核验 HEAD `354476e13875f42e61653a34dd2be374fb2529de`（工作区干净）；对应源码引入提交 `915cc86e2d5854f35c0fd10d5191f8d76959bc86`（主题 `Add BB10/Q10 adaptations and archive Java font clarity research`）是当前 HEAD 的祖先，引入 D4 对应的 21 行源码修改。`354476e` 是 D4 核验时的历史快照；当前 nano-j2me `bb10` HEAD 已推进至 `9925f37`，`354476e` 为其祖先，当前工作区干净。D4 已完成关闭，无需重新合入或验收。
- **三个源码文件逐字节一致**：D4 版本与 nano-j2me HEAD 的 blob 完全相同：
  - `src/gfx/nj_font_ttf.c`：`84da5c13e4c7f9867490f20aab6b1b4ffea06bfd`
  - `src/gfx/nj_ttf.c`：`7fe1c8e034901c2fcba15d085caf755e2a3c0fcc`
  - `src/gfx/nj_ttf.h`：`9b2fa24e7f671c242480828451fac4604227321a`
- **功能核验**：`nj_ttf` 的 `coverage_boost` 字段、`ttf_raster()` 的 125% 覆盖率增益公式、`nj_ttf_enable_coverage_boost()` 实现及头文件声明、`nj_fontset_use_ttf()` 对每个 TTF face 的启用调用均存在；原始 `nj_ttf` API 默认关闭行为保留；未发现三个文件之外的必需源码依赖。
- **结论**：D4 源码效果已完整存在，不需要再次 cherry-pick、merge 或修改源码；D4 源码合入事项关闭。本次仅静态 Git/源码核验，未执行 `fetch`，不能声称服务器远程 `origin/bb10` 已同步核实；未重新构建、打包或操作 Q10。后续构建/发布属于独立流程，不能混同于源码合入。

## 14. 全任务状态总览（2026-12-22 审计）

> 本节为根管理仓库可访问范围内的统一任务状态索引；历史细节和原始证据保留在各专题文档中。独立源码仓库状态为本地只读核验结果，未执行 `fetch`。

### 14.1 项目与任务状态矩阵

| Task ID | 任务 | 所属仓库 | 当前状态 | 冻结/边界 | 已完成内容 | 剩余/阻塞事项 | 主要证据 |
|---|---|---|---|---|---|---|---|
| RA-BASE | RetroArch 1.3.6.3-ES2 RC 基线 | 根仓库 / 独立 `retroarch-136-es2-79bfcb19` | `PAUSED` / RC 基线 `FROZEN` | 未授权不得升级、替换或安装 | 2026-12-07 RC BAR `73a063e7…` 83,994,399 B；Q10 OS 10.3.3.3216；2026-12-09 Scoped PASS；设备回滚后运行 RC ELF `82571bfd…`（1,841,654 B）；当前正式基线状态为 `PAUSED — RC BASELINE FROZEN` | 当前 `PAUSED`；未授权的新构建、升级、替换、发布或设备写入；恢复开发需满足本文件第 11 节恢复条件并获明确授权 | `PROJECT-STATE.md` 第 1、2、11 节；`RELEASE-NOTES-1.3.6.3-ES2.md` |
| RA-REF | RetroArch 参考构建/溯源 | 根仓库 / 独立 `retroarch-136-es2-79bfcb19` | `COMPLETED`（参考构建与 Scoped PASS） | 冻结参考 ELF/归档不得替换 | `79bfcb19 + P03`，ELF `32679a57…` 1,846,805 B，同环境 3/3 一致，静态检查 315/315；设备 Scoped PASS；原版 2017 溯源 UNKNOWN/不可精确重建 | 无 | `PROJECT-STATE.md` 第 3、9 节；`docs/archive/research/retroarch/logs/`（历史记录） |
| LFS64 | LFS64 / `-D_FILE_OFFSET_BITS=64` | 根仓库 / `retroarch-136-es2-79bfcb19` (`bb10-lfs64`) | `INTEGRATED — USER CONFIRMED PASS` | 历史 2026-12-10 实验记录保留；不作为待恢复/待验证事项 | 已集成当前正式源码/生产基线；用户确认通过；历史实验 `SCOPED PASS` 记录保留 | 无；后续构建/发布属于独立流程 | `PROJECT-STATE.md` 1.1、第 4 节；`docs/BB10-DEVELOPMENT-WORKFLOW.md` 2.5 |
| TOOL-QCC | QNX/qcc 主工具链 | 根仓库 / 独立源码仓库 | `CONFIRMED`（唯一主工具链） | 正式构建默认使用 | QNX/qcc（BBNDK 10.3.1，GCC 4.6.3）为唯一主工具链；生产脚本与历史构建记录支持 | 无 | `docs/BB10-DEVELOPMENT-WORKFLOW.md` 第 4 节；`docs/archive/research/toolchain-comparison/TOOLCHAIN-COMPARISON-REPORT.md` |
| TOOL-CLANG | XIAZY Clang 19 + LLD 19 | 根仓库实验目录 | `DEFERRED` / 备用路线 | 非默认生产工具链；无 Q10 设备证据 | 离线编译/链接、barchecker、静态/ABI 差异、LLD 属性合并与 VMRP PIC 实验、主机测试记录已留存 | 仅在 qcc 明确无法正常解决问题时按具体问题评估；不得直接作为正式构建验收 | `docs/archive/research/toolchain-comparison/TOOLCHAIN-COMPARISON-REPORT.md`；`docs/BB10-DEVELOPMENT-WORKFLOW.md` 5.4 |
| TOOL-GCC9 | Docker GCC9 | 根仓库实验目录 | `ABANDONED`（已正式放弃） | 不恢复、不调查、不使用、不纳入未来计划 | 历史不可用/构建失败记录保留 | 无；不再列为待处理 | `docs/archive/research/toolchain-comparison/TOOLCHAIN-COMPARISON-REPORT.md`；`docs/BB10-DEVELOPMENT-WORKFLOW.md` 第 4 节 |
| NANO-SRC | nano_j2me 正式源码 | 独立 `nano-j2me-src`（`bb10`） | 当前源码同步/整合 `COMPLETED`；Host CTest `PASSED WITH 4 SKIPPED`（专用 TTF 环境） | 独立仓库，修改/提交需单独授权；当前工作区干净，暂存区为空，相对 `origin/bb10` ahead 1，未 push、未 tag | 分支 `bb10`，HEAD `9925f37ddbbb558d2aaa61bdb68a979bc6b1cc8e`（`test: fix host CTest paths and document TTF baseline`）；工作区干净；`cmake/tests/Midlets.cmake`、`cmake/tests/Integration.cmake`、`docs/BB10-ADAPTATION.md` 三个文件的修改已包含在 `9925f37` 中，不再是未提交修改；Host build PASS；QNX cross-build 历史记录 PASS（非本轮重新执行）；四个 CLI 路径测试（`test_input_effect`、`test_key_codes`、`check_corpus_size_retry`、`check_flat_wording`）PASS；三个字体测试均实际运行，`test_hd_font`/`test_vm_font_data` PASS，`test_ttf` 在专用 TTF 环境（`ra136-adapt/work/venv/nano-ttf-ft2143`：Python 3.14.10 / Pillow 13.0.0 / FreeType 2.14.3）PASS（884/884）；完整 Host CTest 220 registered / 216 passed / 4 skipped / 0 failed / 0 not run；系统 FreeType 2.15.0 下 `test_ttf` 已知失败（U+0038@16px ratio 1.1018），阈值未改 | 0.6.1 同步版本 Q10 验证 `NOT TESTED`；BAR 打包 `NOT PERFORMED`；系统 FreeType 2.15.0 兼容性限制保留记录；属后续独立验证/构建工作，不否定源码同步完成 | `projects/java/docs/BB10-ADAPTATION.md`；本文件 2.2 |
| D4 | Java 字体清晰度 D4 | 根仓库 + 独立 `nano-j2me-src` | `COMPLETED`；Q10 `PASSED`；源码已存在于 `bb10` | 已冻结并关闭；不得重新合入/重做验收 | 125% 线性覆盖率增益（opt-in，仅 MIDP TTF fontset）；Q10 指定样本验收通过；三源码文件与 D4 版本逐字节一致；源码引入提交 `915cc86e…` | 无；D4 源码合入待办已关闭 | 本文件 13.5；`MASTER-REPORT.md` 14.3；`docs/BB10-DEVELOPMENT-WORKFLOW.md` 2.5 |
| VMRP-SRC | VMRP/MRP 正式源码与退出修复 | 独立 `projects/mrp`（`bb10`） | 当前源码基线/退出修复 `COMPLETED`；D1+D2 迁移 `COMPLETED` | 保留 `br_exit`/`mr_exit` 修复，不得回退 `exit(0)`/`exit(1)` | 分支 `bb10`，HEAD `fd7d7949999ef942efcd668c05797536e1a4b8e4`；D1 修改未提交（5 文件）；native ARM 后端；`modules/midi-synth` 默认集成；`br_exit`/`mr_exit` 退出回调修复存在 | 311,359 B 产物（SHA256 `efa5ed4fcdb350bdfcf0f63c2bcd2bcafaebc2c87d2796dd52313a76a2929f36`）来自受保护副本 `bb10-mrp/vmrp-miyooflip` 的 `-O2` 构建（构建日志与 DWARF `comp_dir` 支持），缺少 `br_exit`/`mr_exit` 退出回调修复，不是当前正式源码仓库 `projects/mrp`（`fd7d794`）的构建结果；306,639 B 历史生产核心（SHA256 `93f7635a868e3140d3186c1bae3af724d558b8e58ec90970836faba22eab82b4`，cksum `2524938555`）含退出回调修复，有历史生产记录与退出修复验证证据；二者分类 `DIFFERENT SOURCE`。仍 `UNKNOWN`：`vmrp-release2` 精确历史构建命令、B 构建时完整源码快照、受保护副本 A 的精确 commit；无自动测试目标 | `projects/mrp/BB10-ADAPTATION.md`；`docs/archive/research/toolchain-comparison/TOOLCHAIN-COMPARISON-REPORT.md` §5.1；本文件第 2、6 节 |
| MIDI | midi-synth 辅助模块 | `modules/midi-synth`（无独立 Git，根仓库忽略） | `COMPLETED`（v1 host 验证记录；D2 迁移 `COMPLETED`） | 作为 VMRP 依赖保留；修改需回归 VMRP | 独立 Makefile、`make test`/`make san` 历史 PASS；VMRP 默认编译 `midi_player.c`；完整目录已迁移 | 版本管理边界待定（无独立 Git）；不阻塞当前 RC | `modules/midi-synth/README.md` |
| PROBE | input_probe 诊断核心 | 根仓库忽略目录（无独立 Git） | `COMPLETED`（诊断工具） | 不进入正式 cores/BAR/发行物 | 已用于键位诊断并留有结果 | 是否清理/保留为后续可选决策，不属于 RC 未完成 | `ra136-adapt/work/src/input_probe/`；`docs/archive/research/retroarch/ra136-adapt-docs/PHASE2-PLAN.md` |
| JAVA-FONT | Java 字体清晰度研究（除 D4 外路线） | 根仓库研究目录 | 固定 2× / A-1 / `may_alias` / C1 `FROZEN`；C2 `IN_PROGRESS`/样本不足；原生 1× `PLANNED`/`NOT_AUTHORIZED` | 不重新打开已冻结路线；正式合入未授权 | 固定 2×、A-1、`may_alias`、C1 历史结论与证据；O1 `CLOSED — EXPECTED_MODE_DIFFERENCE`；Q10 历史验收记录 | C2 真实游戏样本覆盖不足；原生 1× 栅格化研究未执行；未来研究/设备需单独授权 | `MASTER-REPORT.md`；`java-font-display/README.md`；本文件第 13 节 |
| AUDIO-KI | KI-JAVA-001 / KI-JAVA-002 音频观察 | 根仓库 / nano_j2me | Issue status: `OBSERVED / OPEN`；Handling status: `DEFERRED`；Archive status: 已归档；RC blocking: NO | 未授权重建或设备调查 | 复现/日志/夹具调查已归档；无核心/BAR 改动；不阻塞 RC | KI-JAVA-001：AC 约 1.5–2 分钟 BGM 丢失、SFX 正常，需 AC 自身换曲序列证据；KI-JAVA-002：Metal Slug 4 全程静音，需 Metal Slug 自身 start/stop 序列证据；均未归因、未修复 | `ra136-adapt/KNOWN-ISSUES.md` 第 14 节；`TASK_STATE.md` 历史记录 |
| O2 | Java 首次进入 BGM 静音 | 根仓库 / nano_j2me | `DEFERRED`（未归因） | 未授权重建或设备调查 | 已登记观察项 | 需采集初始化前后状态；非当前阻塞 | 本文件第 7 节；`RELEASE-NOTES-1.3.6.3-ES2.md` |
| O3 | 历史 BUILD-INFO 标签 | 根仓库历史产物 | `CLOSED`（信息性） | 不追溯修改旧产物 | 构建脚本已修，旧产物保留 | 无 | 本文件第 7 节 |
| O4 | 脚本删除逻辑/zsh 分词风险 | 根仓库脚本 | `COMPLETED`（最小修复） | 保留 `sh` 运行说明 | 白名单路径 + `find -delete`；验证构建 rc=0；未做大范围参数重构 | 更大参数重构如需要另行立项（非必需） | 本文件第 6、7 节 |
| O5 | Developer Mode 仍开启 | 设备操作项 | `DEFERRED`（有意保留） | 不再安装未签名 BAR 后应关闭并记录 | 已登记 | 待设备操作授权 | 本文件第 7 节 |
| BUILD-REL | 构建、BAR 打包与发布 | 根仓库 `ra136-adapt/` | `PAUSED` / 未授权新发布 | 冻结基线不得改写；默认仅 `--check` | 现有脚本与历史 RC 打包/验收记录；`docs/BB10-DEVELOPMENT-WORKFLOW.md` 已固定流程 | 新构建、提升 cores、更新 baseline/dist/release、安装/设备写入均需单独授权 | 本文件第 11 节；`docs/BB10-DEVELOPMENT-WORKFLOW.md` 第 8 节 |
| REPO-AUDIT | 仓库盘点/归档/迁移整理（第 0–22 批盘点；阶段 0–6 整理工作） | 根仓库 | `COMPLETED`（文档与提交层面） | 阶段 3 仅分析未物理迁移；历史两个任务短暂违规写入 `/tmp` 后删除并复核的事件记录保留 | 第 0–22 批只读盘点；阶段 0–6 仓库整理工作：阶段 1 备份；阶段 2A–2F 身份核验；阶段 3 映射与依赖分析（未执行物理迁移）；阶段 4A–4C 归档 19 文档/17 引用修正；阶段 5 工作流文档；阶段 6 状态同步与本地提交 `bd5633d…` | 阶段 2A–2F 中 UNKNOWN 项仍需保留；研究文档未跟踪待独立归档；不得声称已异盘灾备或已物理迁移 | `docs/BB10-DEVELOPMENT-WORKFLOW.md`；本文件第 5、6 节；用户审计基准（2026-12-22） |
| BACKUP | 外部备份与保护 | 根仓库外 `$HOME_BACKUP_ROOT` | `COMPLETED`（同盘备份） | 同一 home partition，不是异盘/离线灾备；老 `$OLD_ARCHIVE_ROOT` 副本冻结停用 | 备份目录存在（2026-12-21）；历史三份归档与设备备份校验记录保留 | 异盘/离线灾备未建立（如需要另行任务） | 本文件第 5 节；`docs/archive/management/`（历史） |

### 14.2 当前真正未完成/未授权事项（摘要）

1. **项目整体 PAUSED**：无已授权当前开发/构建/发布/设备任务；恢复需满足第 11 节恢复条件并获明确授权。
2. **D4**：无剩余源码合入待办（已关闭）。
3. **LFS64**：无待恢复/待重新验证事项；历史实验与 RC 身份区分保持不变。
4. **其他 Java 字体研究**：C2 真实游戏样本补充、原生 1× 栅格化研究属于未来可选/未授权工作；固定 2×、A-1、`may_alias`、C1 保持冻结。
5. **音频/观察项**：KI-JAVA-001、KI-JAVA-002 为 `OBSERVED / OPEN`、`DEFERRED`（已归档，不阻塞 RC）；O2 为 `DEFERRED`（未归因）；O5 为 `DEFERRED`（有意保留）；均未授权调查或设备操作。
6. **nano_j2me 0.6.1 同步版本**：Host CTest 已在专用 TTF 环境 `PASSED WITH 4 SKIPPED`（220 registered / 216 passed / 4 skipped / 0 failed / 0 not run；专用环境 `ra136-adapt/work/venv/nano-ttf-ft2143`：Python 3.14.10 / Pillow 13.0.0 / FreeType 2.14.3；系统 FreeType 2.15.0 下 `test_ttf` 已知失败，阈值未改）。Q10 安装/运行与 BAR 打包/安装仍未执行（NOT TESTED / NOT PERFORMED），属于独立验证/构建授权事项，不否定源码同步完成。
7. **VMRP 源码与历史生产核心对应关系**：311,359 B 与 306,639 B 已确认分类 `DIFFERENT SOURCE`；311,359 B 来自另一源码树（受保护副本 `bb10-mrp/vmrp-miyooflip`），不代表正式源码 `fd7d794`；306,639 B 是有生产证据支持的历史核心；正式源码基线和退出修复已经核验。精确历史构建命令和构建时源码快照仍 `UNKNOWN`；本次不构建新核心。
8. **仓库整理遗留**：2A–2F 部分 UNKNOWN、异盘灾备（如需要）均未执行；2026-12-22 M5 已完成根管理仓库遗留文档/日志/报告归位与统一索引（见第 16.1 节），原有未跟踪研究资料与归档状态以第 15、16 节为准；其余历史 UNKNOWN 不属于 D4 或 RC 当前阻塞。
9. **工具链**：Clang 19 + LLD 19 仅备用路线且无设备验证；Docker GCC9 已放弃，不再列入未完成事项。

### 14.3 保护边界

- 本轮只做文档状态审计与最小同步；未修改源码、构建脚本、配置、设备、冻结基线或发行物。
- `bb10-mrp/`、`bb10-nanocoat/`、`ra136-adapt/docs/research/java-font-display/stage-d/`、所有 `evidence/`、`q10-root/`、`Games/Java/`、`.upstream-git/`、`.opencode/`、`.git/` 内部与外部 detached worktree 均未读取/修改。
- 未执行 Git staging、commit、push、fetch、pull 或任何构建/测试/设备操作；原有未提交修改与未跟踪资料保留。

## 15. Java 字体实验资料收尾（2026-12-22 M4）

- **最终处置结论**：`REDUNDANT_AFTER_DOCUMENTATION`。完整 canonical 说明见 [`JAVA-FONT-PROTO-SNAPSHOT-DISPOSITION.md`](../../../docs/archive/research/java/ra136-adapt/JAVA-FONT-PROTO-SNAPSHOT-DISPOSITION.md)，研究归档索引见 [`INDEX.md`](../../../docs/archive/research/java/ra136-adapt/INDEX.md)。
- **历史来源**：Java 原仓库 tag `v0.5.65`（annotated tag 对象 `a2d0f1971b2ea027e8ab57c11257358eaa8ff170`，commit `4087b4370c12b3bff0d4c8ba6a7fa47ca3c6c6cb`）；归档 patch `docs/archive/research/java/ra136-adapt/experiments/java-font/proto/hd-prototype.patch`（12,745 B，SHA256 `6cb6744c62d26805d147b24535dd8c49ce080ae9e336acf0714f6f1ad7f02148`）。patch 基于 `v0.5.65 + BB10/原型修改` 的派生树，不是 vanilla `v0.5.65`；其全部正式功能已由 `java-bb10-clean`（HEAD `16221d753b63a95883bc1190f79a69f948594a97`）覆盖或改进，`NJ_HD_PROTO_LOGICAL_PPM` 为废弃实验诊断，prototype bpp=4 缺陷已在 clean 修复；D4 TTF coverage boost 已由 `f825081e` 进入 clean。
- **本轮物理整理**：
  - 删除 `ra136-adapt/experiments/java-font/proto/src/`（1,336 文件 / 36,553,687 B）；
  - 删除生成构建目录 `java-font/build/`（202 文件 / 31,451,516 B）与 `java-font/proto/build/`（99 文件 / 16,384,368 B）；
  - 删除生成二进制 `tools/font_metrics`、`tools/libretro_harness`、`impl/tools/harness_impl`、`proto/tools_test_frontend`（4 文件 / 1,211,552 B）及 Python 缓存 2 文件 / 60,903 B；
  - 归档原型日志 `proto/build.log`、`proto/configure.log` 至 `docs/archive/research/java/ra136-adapt/experiments/java-font/proto/`（2 文件 / 7,541 B）；
  - 归档历史 fixture `fixtures/system/nano_j2me/font.ttf` 至 `artifacts/archive/research/java/ra136-adapt/experiments/java-font/fixtures/system/nano_j2me/font.ttf`（1 文件 / 7,673,868 B，SHA256 `57133c311b1d525394d759b99d71d102d7a3160fac4d1cc96ff77958babf72ca`）；
  - 保护的 `ra136-adapt/experiments/java-font/impl/evidence/` 保留原位，未修改、未移动。
- **备份与恢复验证**：NFS `$NFS_BACKUP_SOURCE` 下 `BB10-<external-backup>`；`ra136-adapt-experiments.tar` 96,675,840 B，SHA256 `f4a486795f53a53d0162b9e054ebde068192fb2655b6c84d30a5d346d1929745`；`/tmp` 实际恢复演练 1,646 非保护文件 / 93,343,535 B，逐文件 SHA256、权限、空目录全部一致，`errors=0`，备份 `SHA256SUMS` 校验通过。
- **文档与 manifest**：`artifacts/manifests/research-archive-manifest.json` 新增 5 项至 267 项（新增处置说明、索引、2 个日志、fixture；原 262 项保持不变），`retained_in_place` 更新为 0；`TASK_STATE.md` 增加简短摘要。
- **正式源码依据与边界**：后续开发/构建仅以 `projects/java` 当前正式源码与 `$WORKTREES_ROOT/java-bb10-clean`（`bb10-clean`）为准；`proto/src` 不再作为源码基线。本轮未修改正式源码仓库、保护区、分支、tag 或 refs；未执行 Git commit/tag/push；根仓库原有 13 项未提交修改保持原样。

## 16. 根管理仓库遗留整改与后续工程验证路线（2026-12-22 M5）

### 16.1 根管理仓库整改结果

- **根管理仓库遗留整改完成**：统一文档/归档入口为 [`docs/INDEX.md`](../../../docs/INDEX.md)；正式源码仓库保持 `projects/java`、`projects/mrp`、`projects/retroarch`，MIDI 保持 `modules/midi-synth`，均未修改。
- **本轮归档移动**：
  - 根目录 `TOOLCHAIN-COMPARISON-REPORT.md` → `docs/archive/research/toolchain-comparison/TOOLCHAIN-COMPARISON-REPORT.md`；
  - `ra136-adapt/docs/archive/` 5 个历史文档 → `docs/archive/research/retroarch/ra136-adapt-docs/`；
  - `ra136-adapt/logs/` 48 个历史日志与 `INDEX.md` → `docs/archive/research/retroarch/logs/`（含既有 raw slog 忽略文件；受保护 evidence 未进入）。
  - `ra136-adapt/scripts/__pycache__/repack-bar-136.cpython-314.pyc` 已清理（生成缓存）。
- **保留的 legacy 活动资料**：`ra136-adapt/scripts/`（构建/部署/打包活动脚本）、`config/`、`patches/`、`tests/`、`baseline-20261207*/`、`cores/`、`dist/`、`release/`、`runtime/`、`work/`（构建/toolchain 实验工作区）、`README.md`、`KNOWN-ISSUES.md`、`BAR-PACKAGING.md`、`source-inventory.md`、`TOOL-OUTPUT.md` 保留原位；未破坏现有构建/打包脚本路径。
- **保护目录与 legacy 参考**：`bb10-mrp/`、`bb10-nanocoat/`、`q10-root/`、`Games/Java/`、`.upstream-git/`、`.opencode/`、`ra136-adapt/docs/research/java-font-display/stage-d/`、所有 `evidence/`、外部 detached worktree 全部保持原样；`SquirrelJME/` 保留为 legacy 参考/实验目录，不作为当前正式源码仓库。
- **备份与恢复**：本轮新增最小 NFS 备份 `$BACKUP_ROOT/BB10-<external-backup>`；`management-sources.tar` 16,138,240 B，SHA256 `24614d570f1ecfb988fd448b06db5b0cce696ab81012f106b8e02f32b66e0140`；`/tmp` 恢复演练 55 文件 / 16,025,157 B / 7 目录，逐文件 SHA256 55/55 OK、权限/目录一致、errors=0；备份 `SHA256SUMS` 24/24 OK。原 M4 成功备份 `BB10-<external-backup>` 保留不覆盖。
- **Manifest 与索引**：`artifacts/manifests/research-archive-manifest.json` 按原 schema 追加本轮归档条目并校验全部路径/大小/SHA256；`retained_in_place` 仍为 `[]`（保护 evidence 由既有 `excluded_protected` 记录，不纳入归档统计）；`docs/archive/research/java/ra136-adapt/INDEX.md` 保留为 Java 主题索引，新增 `docs/INDEX.md` 为总入口。
- **Git 边界**：本轮未执行 add/commit/tag/push/fetch/pull/reset/checkout/restore/clean；根仓库原有 13 项未提交修改保留（其中 README、RELEASE-NOTES、docs workflow 及运行状态文档只做路径/索引/状态同步），新增 M5 文档与归档变化保留工作区；正式源码仓库 HEAD/branch/status 未变化。

### 16.2 后续工程验证路线（严格顺序，不得颠倒）

以下路线是项目后续正式顺序；本轮不执行构建、Q10 或 BAR 操作。

#### 阶段 A — Java 独立验证

- 正式仓库：`projects/java`；clean worktree：`$WORKTREES_ROOT/java-bb10-clean`（`bb10-clean` / `16221d753b63a95883bc1190f79a69f948594a97`）。
- 已完成：Host build 371/371 PASS；固定环境 CTest 216 PASS / 4 SKIP / 0 FAIL；`check_libretro_option_docs` PASS。
- 待完成：QNX/BB10 实际目标平台构建；核实目标平台依赖和工具链；检查 BB10 native runtime；验证 libretro 运行；检查字体、显示、输入、状态恢复和资源释放；形成独立 Java 验证报告；明确通过项、失败项及动态测试缺口。
- 验收边界：不得将 Host PASS 描述成 QNX 或 Q10 PASS。
- 2026-12-22 阶段 A 执行结果：QNX/BB10 Native 与 Libretro 目标构建 PASS，工具链/ELF/ABI/依赖/导出符号/静态审查 PASS，总状态 `PASS_WITH_LIMITATIONS`；Q10 动态验收仍 `NOT TESTED`，详见第 17 节与 [`JAVA-INDEPENDENT-VALIDATION.md`](../../../docs/validation/java/JAVA-INDEPENDENT-VALIDATION.md)。

#### 阶段 B — MRP 独立验证

- 正式仓库：`projects/mrp`；clean worktree：`$WORKTREES_ROOT/mrp-bb10-clean`（`bb10-clean` / `25dd5762ac8fc41c37d3da5d1531fcccd468f7fe`）。
- 已完成：lowpage regression test 33/33 PASS；三套 Makefile 的 MIDI 路径 dry-run 检查；`MIDI_DIR` 逻辑检查。
- 待完成：QNX 实际构建；Native frontend 构建验证；Libretro 构建验证；MIDI 模块链接与运行；`br_exit` / `mr_exit` 退出行为验证；检查动态内存、低地址和运行时兼容性；形成独立 MRP 验证报告。
- 强制约束：外部 worktree 构建必须显式传入 `MIDI_DIR=$PROJECT_ROOT/modules/midi-synth`，不得假设可自动推导。
- 2026-12-22 阶段 B 执行结果：`Makefile.qnx.native` QNX/BB10 native ARM libretro 目标构建 PASS（306,695 B，SHA256 `35993172…89d14`），MIDI 编译/链接 PASS，`br_exit`/`mr_exit` 静态审查 PASS；Dynarmic 子模块源缺失（BLOCKED/NOT TESTED），TEXTREL 为历史既有风险；总状态 `PASS_WITH_LIMITATIONS`，Q10 动态验收 `NOT TESTED`。详见 [`MRP-INDEPENDENT-VALIDATION.md`](../../../docs/validation/mrp/MRP-INDEPENDENT-VALIDATION.md) 与第 18 节。

#### 阶段 C — RetroArch 独立验证

- 正式仓库：`projects/retroarch`，分支 `bb10-lfs64`，HEAD `93adc9c27a333cbacbe120d8de4f9c6a2012e164`。
- 待完成：QNX/BB10 目标平台构建；视频驱动和 QNX context 验证；输入、音频、存档、状态恢复验证；LFS64 相关运行兼容性验证；`release-lfs64` HEAD 检查逻辑审查和修复方案；确认 remote branch 差异的安全处理方案（不强推）；形成独立 RetroArch 验证报告。
- 边界：不得重新进行已通过的 LFS64 研究，不要把 N1 纳入本阶段。
- 2026-12-22 阶段 C 执行结果：`pkg/qnx` ES2-Release 单 TU griffin 构建经 `qcc` 完成，产物 `RetroArch` 1,846,769 B / SHA256 `239c49df…7342548`（0 errors/0 warnings）；P03 进入实际构建；LFS64 基线保持；Java/MRP core 静态 ABI 兼容；静态审查 `PASS_WITH_FINDINGS`；`release-lfs64` 脚本检查逻辑确认 FAIL/需修复，远端 `origin/bb10-lfs64` 保持不改、不强推；总状态 `PASS_WITH_LIMITATIONS`，Q10 全部 `NOT_TESTED`。详见 [`RETROARCH-INDEPENDENT-VALIDATION.md`](../../../docs/validation/retroarch/RETROARCH-INDEPENDENT-VALIDATION.md) 与第 19 节。

#### 阶段 D — 统一 Q10 验收

- 前置条件：必须完成 Java、MRP、RetroArch 各自独立验证。
- 验收前冻结三份候选源码的 branch、HEAD、build configuration、toolchain、依赖、构建产物 SHA256、测试报告。
- 使用同一轮、可追踪的 Q10 验收计划；按各项目实际功能检查：安装和启动、原生运行、画面和输入、音频、文件访问、存档和状态恢复、退出和资源释放、项目间依赖、运行稳定性、已知问题回归。
- 判定约束：不能用一个项目的通过结果替代另一个项目；所有失败项必须记录，整体存在失败时不得标记 PASS。

#### 阶段 E — BAR 打包

- 前置条件：只有统一 Q10 验收通过，或所有已知例外得到明确批准并记录后，才能进行正式 BAR 打包。
- 打包前确认：版本号、分支和 HEAD、构建选项、依赖、资源文件、签名方式、产物文件名、SHA256、目标设备安装方式。
- 要求：保留可复现构建记录和最终产物校验；验收失败时不得提前把 BAR 标成正式发行版本。

#### 阶段 F — 后续代码修改

- 前置条件：统一 Q10 验收和 BAR 打包完成之后。
- 原则：Java、MRP、RetroArch 继续保持独立 Git 仓库；使用独立 feature branches/worktrees；完成项目自己的测试后再集成；upstream PR 仍从对应 upstream 基线独立创建，不将 BB10 integration branch 直接当作 upstream PR branch；不擅自合并或推送；每次修改有明确目的、测试和结果；不重新打开已经关闭的 D4、LFS64、N1、VMRP 历史调查。
- 本轮边界：不在根管理仓库整理阶段提前修改源代码或执行 Q10/BAR 操作。

## 18. MRP 独立目标平台验证结果（阶段 B，2026-12-22）

- **状态**：`PASS_WITH_LIMITATIONS`（QNX Native/libretro 与 MIDI 构建通过；Dynarmic 源缺失且当前 QNX 目标不使用；Q10 动态验收未执行；TEXTREL 为历史既有风险）。
- **源码基线**：`mrp-bb10-clean` / `bb10-clean` / `25dd5762ac8fc41c37d3da5d1531fcccd468f7fe`，dirty=0；原 `projects/mrp` `bb10` / `fd7d794…` 五项 D1 修改未动；`modules/midi-synth` 未修改。
- **QNX 工具链**：沿用 BBNDK 10.3.1/QNX 7.1，QCC 4.6.3 `gcc_ntoarmv7le`；`QNX_TOOLCHAIN_READY`。
- **Makefile 角色**：`Makefile.qnx.native` 为当前正式 QNX/BB10 native ARM 后端 libretro 目标；`Makefile.qnx` 为依赖缺失 Unicorn 静态库的 legacy 路径（仅对象编译后链接失败，非正式路径）；`Makefile.libretro` 为 Linux Unicorn host 路径，非 QNX 目标。
- **Native/Libretro 构建**：`make -C mrp-bb10-clean -f Makefile.qnx.native CC=qcc BUILD_DIR=/tmp/bb10-mrp-validation/qnx-native MIDI_DIR=$PROJECT_ROOT/modules/midi-synth -j8 all` rc=0；产物 `vmrp_libretro_qnx.so`，306,695 B，SHA256 `35993172f3c021a1f412792d6be5acb1491ba60f17282e150ea4f86701889d14`；`NATIVE_BUILD_PASS`、`LIBRETRO_BUILD_PASS`、`ARTIFACT_CHECK_PASS`（带 TEXTREL 既有 finding）。
- **MIDI**：构建日志确认显式 `-I.../modules/midi-synth/include` 与 `.../modules/midi-synth/src/midi_player.c` 编译为 `midi_player.o`（35,584 B）并进入最终链接；导出 14 个 `mj_*` 符号；`VMRP_ENABLE_MIDI=0` 变体构建通过且无 MIDI 对象/符号；`MIDI_LINK_PASS`。
- **Dynarmic**：`third_party/dynarmic` 为 gitlink `e77b1ba0…`，目录为空且无 `.gitmodules`；未 fetch/init；当前 QNX native Makefile 不含 Dynarmic；`DYNARMIC_LINK_PASS = BLOCKED/NOT TESTED`。
- **退出路径**：`br_exit`/`mr_exit` 通过 `bridge_set_exit_callback`/`retro_init` 注册 host callback，libretro 路径不调用进程 `exit()`，`mr_exit` 返回 `MR_SUCCESS`；无静态重复退出/锁/UAF 确认问题；`EXIT_PATH_REVIEW_PASS`（动态 Q10 待测）。
- **静态发现/风险**：新产物含 `DT_TEXTREL`（2 个 `.text` 重定位：`active_backend` R_ARM_ABS32 与本地标签 R_ARM_RELATIVE，来自 `backend_native_arm.S` literal pool）；历史生产 core 同样存在相同重定位/TEXTREL；另有 `backend_native_arm.c` 寄存器指针类型 GCC 警告、`libretro.c:907-908` 重复 `++audio_frame;`（仅 debug trace）等非阻塞发现；`STATIC_REVIEW_PASS` 带 findings。
- **证据**：canonical 报告 [`MRP-INDEPENDENT-VALIDATION.md`](../../../docs/validation/mrp/MRP-INDEPENDENT-VALIDATION.md)；构建产物/日志/ELF/符号/dry-run/Reviewer 结果位于 `artifacts/validation/mrp/`；`/tmp/bb10-mrp-validation/` 保留构建目录。
- **后续顺序**：阶段 B 已完成，下一步进入 **RetroArch 独立验证（阶段 C）**；Java/MRP/RetroArch 三项目独立验证完成后统一冻结并执行 Q10 验收，再进入 BAR 打包与后续代码修改。Q10 core 加载/运行、`br_exit`/`mr_exit` 动态行为、MIDI 音频、文件/存档、输入/显示、线程/稳定性、TEXTREL 加载兼容性均仍 `NOT TESTED`。

## 19. RetroArch 独立目标平台验证结果（阶段 C，2026-12-22）

- **状态**：`PASS_WITH_LIMITATIONS`（QNX/BB10 主程序构建、QNX context/P03、视频/输入/音频驱动编译、LFS64 基线、Java/MRP core 静态 ABI 与 ELF 检查通过；Q10 动态验收全部 `NOT_TESTED`；静态审查带 findings；`release-lfs64` 脚本当前检查逻辑确认 FAIL/需修复）。
- **源码基线**：`projects/retroarch` / `bb10-lfs64` / `93adc9c27a333cbacbe120d8de4f9c6a2012e164`，tree `4c1d83dca1d92c4f39b9198f06579d4aab0b8ba3`，dirty=0/staged=0；父提交 `79bfcb19`；P03 仅修改 `gfx/drivers_context/qnx_ctx.c` +1/-1；无 `.gitmodules`/gitlink；`git archive` 快照 3193 files 全部 hash 校验一致。
- **QNX 工具链与构建入口**：沿用 BBNDK 10.3.1/QNX 7.1，QCC 4.6.3 `-Vgcc_ntoarmv7le`；`QNX_TOOLCHAIN_READY`。正式 QNX 构建入口为 `pkg/qnx` Momentics ES2-Release 单 TU `griffin.c`（`configure`/`Makefile` 非 QNX 目标），flags 与历史 release-lfs64 `.GCC.command.line` 及 legacy build script 一致；未修改 `ra136-adapt` 脚本或历史产物。
- **主程序构建**：输出 `RetroArch` 1,846,769 B，SHA256 `239c49dfac160764a9278c884a68d176187b2d38d2dbb7f3e5680c2377342548`；ELF32 ARM EABI5 soft-float DYN PIE，interpreter `/usr/lib/ldqnx.so.2`，13 个 NEEDED 均在 sysroot；0 errors / 0 warnings（build log 0 bytes）；`RETROARCH_BUILD_PASS`。
- **P03 QNX context**：`gfx_ctx_qnx_update_window_title` 符号与反汇编/预处理证据确认 `video_monitor_get_fps(video_info, ...)` 进入实际构建；`QNX_CONTEXT_BUILD_PASS`。
- **视频/输入/音频**：`video_gl` + `gfx_ctx_qnx`（EGL/GLES2）、`input_qnx` + `qnx_joypad`、`audio_alsa`（QSA）+ `audio_openal`（release cfg 选择 openal）实际编译链接；`VIDEO_DRIVER_BUILD_PASS`、`INPUT_DRIVER_BUILD_PASS`、`AUDIO_DRIVER_BUILD_PASS`（静态范围）。
- **LFS64**：`-D_FILE_OFFSET_BITS=64`、`off_t=8`/`long=4`、`fopen64/open64/lseek64/stat64/readdir64` 与历史 release-lfs64 一致，NEEDED 一致；`LFS64_INTEGRATED_AND_FROZEN_BASELINE_RETAINED`；既有 `fseek/ftell` 32-bit `long` 路径仅作已知边界/Q10 大文件项，不重新开启研究。
- **Java/MRP core ABI**：RetroArch、Java core、MRP core 均 ELF32 ARM EABI5 soft-float DYN；两个 core 的 25 个 `retro_*` 导出一致并覆盖 `dynamic.c` 加载接口；Java/MRP NEEDED 仅 `libsocket.so.3/libm.so.2/libc.so.3`；RetroArch 有 `dylib_load`/`dlopen`；MRP 既有 `DT_TEXTREL` 保留为 Q10 风险；`JAVA_CORE_ABI_COMPATIBLE`/`MRP_CORE_ABI_COMPATIBLE` 仅静态 PASS。
- **`release-lfs64` HEAD 检查审查**：脚本 `ra136-adapt/scripts/build-retroarch-136.sh` `:82-88, :94-121, :146-169` 硬编码 `79bfcb19` 且要求 P03 为未提交工作树 diff，对正式 `bb10-lfs64` HEAD `93adc9c27` 必然在 `:109-111` 失败；`:113-121`/`:157-169` 使用 `git diff` 不含 staged、不检查 branch/detached/tree；`:247-249` 会删除历史 release-lfs64 目录及历史 BAR `fd222763…`；`:101-106` 缺源时写 Git refs，`:149` 可能改源树，无 auto push/tag。本轮未运行；`RELEASE_HEAD_REVIEW_PASS`（审查完成，脚本检查本身 FAIL/需后续修复）。
- **远端 DAG**：本地 `93adc9c27` tree `4c1d83dd…` 与 `origin/bb10-lfs64` `9e8edbef3` tree 相同，但 merge-base 为 `f6ebcebfe`，本地独有 94 commits、远端独有 1 commit，互不为祖先；直接 push 为 non-fast-forward；保持远端不变，未来需明确授权后新远端分支或经批准迁移，不强推；`REMOTE_HISTORY_REVIEW_PASS`。
- **静态审查 findings（不阻塞构建但需跟踪/Q10）**：`qnx_input.c:437-455` touch release 越界索引/写入（高）；`qnx_input.c:182-222` trackpad 数组地址比较导致方向逻辑错误（中）；`alsa_qsa.c:48-163` 错误返回 `(void*)-1` 且泄漏、`audio_driver.c:373-392` 可能解引用（条件性高）；`qnx_ctx.c:267-271` 错误路径把 `gl_t*` 传给期望 `qnx_ctx_data_t*` 的 destroy 并可能双重释放（高），正常销毁不清理 screen window/context（中/低）；`platform_qnx.c:65-72,140-153` 路径/`system` 拼接风险（低/中）。`STATIC_REVIEW_PASS = PASS_WITH_FINDINGS`。
- **独立 Reviewer**：只读子 Agent 复核结论 `PASS_WITH_LIMITATIONS`（构建/静态范围）；确认上述静态 findings 与 release 脚本缺陷；其 PASS 不替代主 Agent 实际构建、ELF 检查与哈希验证；归档 `artifacts/validation/retroarch/checks/REVIEWER-RESULT.md`。
- **证据**：canonical 报告 [`RETROARCH-INDEPENDENT-VALIDATION.md`](../../../docs/validation/retroarch/RETROARCH-INDEPENDENT-VALIDATION.md)；产物/构建日志/检查证据位于 `artifacts/validation/retroarch/`（`SHA256SUMS.txt` 校验通过）；临时构建目录 `/tmp/bb10-retroarch-validation/`。
- **后续路线**：Java/MRP/RetroArch 三项独立验证已完成，下一步统一冻结三项目候选分支/HEAD/配置/工具链/产物并生成统一 Q10 验收计划，执行 Q10 验收后决定 BAR 打包，再进入后续代码修改；release 脚本缺陷与高风险静态 findings 作为后续独立修复/发布工具整改和 Q10 重点跟踪项，未获授权前不修改正式源码。


## 20. 统一 Q10 验收与条件式 BAR 打包结果（2026-12-22）

- **总体状态**：**`Q10_BLOCKED` / `BAR_BLOCKED`**；未制作、未签名、未安装正式 BAR；测试候选 BAR 保留为 `CANDIDATE_NOT_FOR_RELEASE`。
- **冻结基线**：`docs/validation/UNIFIED-Q10-BASELINE.md` + `artifacts/validation/unified-q10/baseline/`；Java `bb10-clean`/`16221d75…`、MRP `bb10-clean`/`25dd5762…`、RetroArch `bb10-lfs64`/`93adc9c27…`；所有候选产物 SHA256 复核一致；`BASELINE_FROZEN`、`Q10_DEVICE_READY` PASS。
- **测试 BAR**：`RetroArch-BB10-UNIFIED-Q10-CANDIDATE-20261222.bar` 84,044,990 B / SHA256 `0d6f4379…295cd2`，`blackberry-barchecker` rc=0；因 BarDeploy 认证失败（1/5，旧密码与当前设备不符，未重试）未安装，Q10-01 `BLOCKED`；未修改设备既有 RetroArch 1.3.6 BAR（与本地备份 `73a063e7…` 一致）。
- **Q10 实际设备运行**：通过应用专用测试目录隔离启动冻结候选（不修改已安装应用/用户配置/saves/states/system/core）：
  - RetroArch：QNX EGL 1.4 / OpenGL ES 2.0 Adreno 225 / 720x720 GL surface、OpenAL 11×1024 buffers、qnx joypad/键盘枚举；多次启动运行；候选正常 GUI 退出/输入注入未完成。
  - Java：`nano_j2me_libretro_qnx.so` 实际加载，`Xcb_49tj.jar`/`two_player_closed.jar`/`bench.jar` 内容启动，VM/进程持续运行；letterbox/font/screen 选项读取；无崩溃；verbose 日志有大量 `Environ UNSUPPORTED (#65585)` 观察项；输入/状态保存恢复/像素截图未完成。
  - MRP：含 MIDI core 实际加载，QNX 加载器接受 `DT_TEXTREL` 并运行 `gxcb_n.mrp`/`wavtest_mixed2.mrp`（`startVmrp/loadCode/start_dsm` 成功，约 5 分钟运行/35s CPU，map_size ~59MB）；`MRP_TEXTREL_RUNTIME_PASS`。MIDI 实际 load/start/stop/audible 与 `br_exit`/`mr_exit` 动态触发 `NOT_TESTED`。
  - LFS64：`stat64/open64/lseek64/read` 在 `2,147,495,993` 偏移实测通过；`ftell` 32-bit `long` 溢出（负值）确认已知边界；文件系统不支持稀疏写出，测试实际占用 2GiB 后已删除并恢复磁盘。
  - 稳定性：5 次启动、MRP 连续约 5 分钟，短时 smoke PASS；长期稳定性 `NOT_TESTED`。
- **用户数据完整性**：测试前后 APP/CFG/CORES/INFO/SAVES(219)/STATES/SAVEDIRS/CONTENT 全部一致；`USER_DATA_PRESERVED` PASS；测试目录和临时截图已清理；df 恢复 5.6G used/7.5G avail。
- **阻塞项**：QNX touch release 越界（`qnx_input.c:437-455`）经主 Agent + 独立 Reviewer 复核确认单指正常抬起可达，本轮全轮禁止触摸，功能 `BLOCKED_PENDING_FIX`，阻塞正式 BAR；`release-lfs64` 脚本 HEAD/历史 BAR 清理缺陷未修复且未运行；测试 BAR 未安装；MIDI/退出/输入/状态/正常 GUI 退出/长期稳定性等未完成。
- **证据**：canonical 报告 [`UNIFIED-Q10-ACCEPTANCE.md`](../../../docs/validation/UNIFIED-Q10-ACCEPTANCE.md)；证据 `artifacts/validation/unified-q10/`（`baseline/`、`installation/`、`java/`、`mrp/`、`lfs64/`、`device-logs/`、`checks/`、`SHA256SUMS.txt`）。
- **后续路线**：进入后续独立代码修复阶段（需授权修改正式源码）处理 touch OOB、`release-lfs64` 脚本、QNX context 错误清理、QSA 失败契约、platform_qnx 路径加固及 MRP/Java 清单；修复后新建候选基线并重新执行统一 Q10/发行门槛；不重新启用已关闭 D4/LFS64/N1/VMRP 调查。

## 21. M6 代码修复与新候选基线（2026-12-23）

- **总体状态**：**`CODE_FIXES_PASS_WITH_LIMITATIONS`**；新候选基线 `CANDIDATE_BASELINE_READY` / Q10 `Q10_PENDING`。本轮未访问 Q10、未制作/安装/签名 BAR、未执行 Git commit/push/ref 修改。
- **备份与恢复**：NFS `BB10-<external-backup>`（36 文件，manifest SHA256 `d47128a5…97889153e`）；`/tmp` 实际恢复 36/36、mismatches=0，`RESTORE_VERIFIED`；旧备份/失败备份未触碰。
- **独立 worktrees/branches**（未提交修复）：
  - RetroArch `$WORKTREES_ROOT/retroarch-fixes`，`fix/bb10-retroarch-qnx-hardening`，diff `9914c5a3…`；新增 `tests/qnx/**`。
  - MRP `$WORKTREES_ROOT/mrp-fixes`，`fix/bb10-mrp-qnx-pic`，diff `3d84c074…`。
  - Java `$WORKTREES_ROOT/java-fixes`，`fix/bb10-java-libretro-environment`，diff `6a40f0bc…`。
  - 根脚本 `ra136-adapt/scripts/build-retroarch-136.sh` diff `cb435978…`；新增 `ra136-adapt/tests/code-fixes/test-build-retroarch-136.sh`。
- **修复要点**：RetroArch touch release OOB/map 校验/满表保护、trackpad 分轴比较、QNX context 本实例资源/失败回滚、QSA 返回 NULL + 释放、platform_qnx POSIX 安全递归复制/路径截断/symlink 防越界；MRP `backend_native_arm.S` 数据槽 PC-relative 访问实现 `text_relocs=0` 无 `DT_TEXTREL`，`backend_native_arm.c` 寄存器类型匹配，删除重复 `++audio_frame`；Java `GET_FASTFORWARDING` 拒绝三态缓存；release 脚本按 tree/HEAD/规范化 P03 校验并取消清理历史输出，改为时间戳 sibling。
- **验证**：RetroArch Host ASan/UBSan 4/4 PASS；MRP lowpage 33/33 PASS；Java Host 目标构建 + mock FF supported/unsupported PASS（calls=77/1）+ 相关 CTest 5/5 PASS + option docs PASS（全量 279-target 重建因 /tmp 空间限制未完成，失败日志保留）；QNX RetroArch 0 warn/0 err、MRP MIDI 68 warn/0 err 无 TEXTREL/无 MIDI 变体通过、Java 36 warn/0 err；脚本矩阵 17/17 PASS、真实 `--check` 通过。
- **候选产物**：`artifacts/validation/code-fixes/`：RetroArch `e51ac8c0…`（1,847,219 B）、MRP MIDI `7644141e…`（306,740 B）、MRP noMIDI `35340f31…`（274,612 B）、Java QNX `d8056bd9…`（2,957,635 B）；完整 manifest/哈希见 `candidate-manifest.json`、`SHA256SUMS.txt`。
- **独立 Reviewer**：`PASS_WITH_NOTES`/`PASS`；notes 已处理（路径截断/目标 symlink/zero write、脚本 ignored/--check 只读/原子输出目录、QSA free 安全复核），记录 `artifacts/validation/code-fixes/checks/REVIEWER-RESULT.md`。
- **完整性**：原始仓库/clean worktrees/`projects/mrp` 5 项 D1 均未改；10 个保护路径 `protected_changed=0`；历史 BAR `fd222763…`/`73a063e7…` 未变；旧基线与 Q10 证据未覆盖。
- **下一步**：评审接受 [`CODE-FIX-CANDIDATE-BASELINE.md`](../../../docs/validation/CODE-FIX-CANDIDATE-BASELINE.md) 与 [`BB10-CODE-FIXES-REPORT.md`](../../../docs/validation/code-fixes/BB10-CODE-FIXES-REPORT.md)，获设备授权后按新候选基线及 `Q10-MIDI-EXIT-TEST-PLAN.md` 执行下一次统一 Q10；未获授权前不集成/不提交/不制作 BAR。

### 21.1 M7 最终复核与 Git 固化（2026-12-23）

- **总体状态**：Git 固化完成（`COMMITTED_AND_VERIFIED`），代码修复状态保持 **`CODE_FIXES_PASS_WITH_LIMITATIONS`**，Q10 `Q10_PENDING`，正式 BAR 未放行。
- **独立 Review + M7 复验**：四个 Reviewer 均无 `MUST_FIX`（Java 1 项非阻塞 SHOULD_FIX：支持路径测试仅断言调用次数 >0，已记录未扩大修改）；RetroArch Host 4/4、脚本矩阵 17/17、真实 `--check` PASS；MRP lowpage 33/33、QNX MIDI/no-MIDI 构建无 TEXTREL；Java QNX 构建/相关 CTest 5/5/FF supported+unsupported PASS；XFS Host 全量 371/371 targets 构建 PASS，全量 CTest 138 PASS/31 FAIL/4 SKIP（缺失生成 fixtures/环境差异，不伪称全绿）。
- **Feature commits**：
  - RetroArch `fix/bb10-retroarch-qnx-hardening`：base `93adc9c27a333cbacbe120d8de4f9c6a2012e164` → `244c8a9ced5f22af911df64dbeb5809280172e4a`，tree `66e02ff2051337892780928b37f97e50666afdaf`，24 文件，clean。
  - MRP `fix/bb10-mrp-qnx-pic`：base `25dd5762ac8fc41c37d3da5d1531fcccd468f7fe` → `f9a96f1e8e7bfa2b7696d61e9687e519defd7924`，tree `a7623baf1b18eced04cca84a48a4aeaac30bb6ee`，3 文件，clean。
  - Java `fix/bb10-java-libretro-environment`：base `16221d753b63a95883bc1190f79a69f948594a97` → `308dc496ddfda5f1d2504b807ab922289d5aa47a`，tree `8a17ee8dde6b7b72a2ad597102bfb7840d969fc9`，4 文件，clean。
  - 根发布工具：`master` / base `738cda076c730873ed54744e4413adf3d53ff90d` → `8220879b253e79abc66f5c045d8dd7372cf5148e`，tree `6fe768e15bfdee5e41249679a63db6e92db97a0a`，仅脚本与回归测试。
- **最终候选产物**：`artifacts/validation/code-fixes/finalized/`：RetroArch `22526f3e…`（1,847,285 B）、MRP MIDI `220a0749…`（306,740 B）、MRP no-MIDI `29116297…`（274,612 B）、Java QNX `d8056bd9…`（2,957,635 B）；旧 M6 候选产物保留未覆盖。
- **完整性**：原 `projects/java`、`projects/mrp`（5 项 D1）、`projects/retroarch`、clean worktrees、MIDI 模块、Dynarmic 未改；历史 BAR `fd222763…`/`73a063e7…` 未变；保护目录 `protected_changed=0`；无 push/fetch/merge/rebase/tag；根仓库其他未提交内容未混入 commit。
- **文档/证据**：报告 [`BB10-CODE-FIXES-REPORT.md`](../../../docs/validation/code-fixes/BB10-CODE-FIXES-REPORT.md)、候选基线 [`CODE-FIX-CANDIDATE-BASELINE.md`](../../../docs/validation/CODE-FIX-CANDIDATE-BASELINE.md)、清单 `artifacts/validation/code-fixes/candidate-manifest.json`、M7 Reviewer 记录 `finalized/checks/M7-REVIEWER-RESULTS.md`。

## 22. M8 统一 Q10 动态验收结果（2026-12-23）

- **总体状态**：**`Q10_FAILED`**；正式 BAR：**`NOT_RELEASED`**（M8 未创建/签名/安装/发布 BAR）。旧冻结基线与 Q10 旧失败记录保持原样。
- **候选输入（仅 M7 已提交 feature branches + finalized 产物）**：
  - RetroArch `fix/bb10-retroarch-qnx-hardening` / `244c8a9ced5f22af911df64dbeb5809280172e4a`；候选 ELF 1,847,285 B，SHA256 `22526f3e148f6678c1ff8be0bcfe34011f19772791ea7881df35d353b44b703f`。
  - MRP `fix/bb10-mrp-qnx-pic` / `f9a96f1e8e7bfa2b7696d61e9687e519defd7924`；MIDI 核 306,765 B / `220a0749f2e1e6be9aa4663615dfdb9c01f1ac4d9ea7f5a2900fa38fc3fb9c58`；no-MIDI 核 274,637 B / `291162978116fd7e7e2347f9134bbac49667734286104935dc88404310f51e3e`（以实际 finalized 文件 stat 为准；M7 报告文字 306,740/274,612 B 差异已记录，未改产物）。
  - Java `fix/bb10-java-libretro-environment` / `308dc496ddfda5f1d2504b807ab922289d5aa47a`；候选核 2,957,635 B，SHA256 `d8056bd96303ba73f1cf8eeed61b743f1e463909bead3276dc6b6c448973c4fa`。
- **Q10 设备/隔离执行**：`BLACKBERRY-3959` / QNX 8.0.0 / OS `10.3.3.3216` / armle；隔离测试根 `.../data/m8-q10-acceptance-20261223-012739`（测试后删除）；通过 QNX `on -u` 应用 UID 运行候选，未覆盖已安装应用/用户配置/cores/saves/states/content_history；屏幕解锁仅通过既有 PPS 控制消息，非持久配置修改。
- **RetroArch Q10 动态（PASS，覆盖范围）**：EGL 1.4/GLES2/Adreno 225/OpenAL 11×1024 buffers、首次 assets 复制与第二次跳过、`RETRO_ENVIRONMENT_SHUTDOWN` 正常退出 RC=0 与无进程残留、单指 down/move/up+重复/未知释放、多指非末尾释放/重复释放、满 16 指+17 指忽略+slot 复用、trackpad 四方向 LEFT/RIGHT/UP/DOWN；`release-lfs64 --check` Host/static PASS（非 Q10 PASS）。限制：OpenAL 仅验证初始化/音频回调路径，未录音实际输出；多指指针显示沿用既有 slot 索引；隔离配置 `load_dummy_on_core_shutdown=false` 仅用于确定性退出。
- **Java Q10 动态（PASS，覆盖范围）**：GET_FASTFORWARDING unsupported 缓存 `ff_calls=1`; supported `ff_calls=120/120 帧`；verbose RetroArch + Xcb 运行 12s，`Environ UNSUPPORTED (#65585)` 仅 **1** 次/301 行（旧基线约 3,215 次）；内容启动 `running X`、字体 `font.ttf`、D4/HD/letterbox 几何 `640x640`/`ENV_SYSTEM_AV_INFO`、`Video @1920x1920`；输入回调 `input_hits=61`；state size 44,347,456 B save/load 两次 roundtrip ok；unload/deinit 与 6 次独立前端启动均 RC=0/`FRONTEND_DONE`。限制：未做像素级截图；输入仅验证回调送达，未证明游戏画面响应；state 验证 API/roundtrip，启动画面 hash 相同。
- **MRP Q10 动态（FAIL，阻断项）**：候选 MIDI 核（gxcb_n/wavtest_mixed2 两内容、独立自定义 libretro 前端）及候选 RetroArch 前端（gxcb_n，8s 内退出）均在 `vmrp_native_arm_call+0x50` **SIGSEGV**（ip offset 0xdcd0/0xd3e8，ref=0，RC=139）；候选 no-MIDI 核同一位置 SIGSEGV。根因（高置信度，静态+动态）：M7 `f9a96f1e` 的 `backend_native_arm.S` TEXTREL 修复将 `ldr lr, =active_backend; ldr lr,[lr]` 改为槽 PC-relative 地址加载但只做一次解引用；`R_ARM_ABS32 0x14688 -> active_backend` 槽内容是变量地址而非 `NativeBackend *`，随后 `stmia`/`str` 写入 `.bss`，`ldr sp,[lr,#68]` 得 0，返回时 `pop {r4-r11,pc}` 触发 `ref=0` 崩溃。MIDI start/stop/resume/unload/多周期/实际声音、`br_exit`/`mr_exit`（也无安全合成夹具）、多次 load/unload/deinit 均因 load 崩溃 `BLOCKED`/`NOT_TESTED`；未声称 audible MIDI PASS。未在 M8 内修改 M7 提交/候选产物。
- **LFS64**：安全运行时检查 PASS（`off_t=8`，`lseek` 到 `2147483649`、`errno=0`，`stat`/`readdir` 正常，文件删除后存储恢复）；>2GiB ftruncate 测试因 qnx6 实际分配 2,147,483,649 B 临时文件并按“不填满存储”约束中止/删除，记 `BLOCKED`（M8 临时文件仅存于隔离测试根，已清理，无用户数据影响）。候选 RetroArch 导入 `stat64/open64/lstat64/lseek64/readdir64/fopen64` 且无 TEXTREL（Host/static）。
- **BAR 认证（只读诊断，BLOCKED）**：`install-bar-136.sh` 需 `Q10_PASSWORD`；既往测试 BAR 安装日志 `Authentication failed. There have been 1 of 5 failed attempts`；当前 `Q10_PASSWORD` 未提供，未重试/未安装/未改 BAR/应用；需用户提供当前设备密码或授权凭据更新后再单独测试。历史 BAR SHA256 `fd222763…`/`73a063e7…` 未变；设备现有 BAR/应用未变。
- **设备完整性**：预/后 manifest cksum 全部一致，diff 仅时间戳与 `/accounts/1000/shared` 根目录 mtime（M8 临时目录创建/移走）；测试根删除（`CLEANED_RC=0`）；无 M8 进程；存储恢复 5.7G used/7.4G avail（测试前 5.8G/7.3G）；已安装 ELF cksum `3321294276 1841654` 保持。
- **主机/Git**：M7 feature worktrees 仍 clean 且提交/tree 不变；finalized 候选 SHA/大小、finalized `SHA256SUMS.txt`（30 项）、历史 BAR、受保护路径扫描均 PASS；根仓库测试阶段 HEAD/tree/index/config 未变，无 feature branch 改动；M8 仅新增 `artifacts/validation/q10/m8-unified-acceptance/` 证据/报告及 M8 状态文档更新。
- **独立 Reviewer**：最终 **`PASS_WITH_NOTES`**（无 MUST_FIX；1 项 SHOULD_FIX 已收窄 MRP 机制表述；主 Agent 已核实 manifest 484 行/仅 2 行差异/378 校验行一致、Java 6 次启动 RC=0、未跟踪新增均在 M8 证据目录、BAR 原因保持假设/未知）。记录 `artifacts/validation/q10/m8-unified-acceptance/M8-REVIEWER-RESULT.md`，矩阵 `M8-REVIEW-01` 已回填 `PASS`。
- **证据**：报告 [`M8-UNIFIED-Q10-ACCEPTANCE-REPORT.md`](../../../artifacts/validation/q10/m8-unified-acceptance/M8-UNIFIED-Q10-ACCEPTANCE-REPORT.md)；矩阵 `checks/m8-matrix.json` / `checks/m8-matrix.md`；设备预/后 manifest 与 diff、RetroArch/MRP/Java/LFS64/BAR 日志、MRP 根因静态分析 `mrp/root-cause-static.txt`、工具源码 `tools/`、`checks/`、`SHA256SUMS.txt` 均位于 `artifacts/validation/q10/m8-unified-acceptance/`。
- **后续路线**：需另获授权修复 MRP `backend_native_arm.S` active_backend 解引用缺陷并重新构建候选；补齐 MRP MIDI 实际音频/退出夹具/多周期、BAR 认证凭据、>2GiB 安全存储方案；正式 BAR 继续不放行。不修改 M7 提交、旧 Q10 失败记录或历史 BAR。

## 23. M9 MRP Native ARM `active_backend` 修复与 Q10 复验（2026-12-23）

- **总体状态**：MRP **`M9_MRP_FIXED_Q10_PARTIAL`**；BAR **`TEST_BAR_INSTALL_BLOCKED`**；正式 BAR **`NOT_RELEASED`**。M8 报告/证据、历史 BAR、M7 RetroArch/Java 提交与旧失败记录保持未改；未执行 push/fetch/merge/rebase/cherry-pick/tag。
- **根因与修复**：M8 已定位 M7 `f9a96f1e` 的 `backend_native_arm.S` 只把 `active_backend` 数据槽内容（`&active_backend`，`R_ARM_ABS32`）加载一次，未再解引用为 `NativeBackend *`，导致 `.bss` 破坏与返回 `pop` SIGSEGV。M9 MRP 生产修复 commit `3bbc842f92bcf2d98d31d701e295b884296b3804`（tree `3dacd57a2becba2e6bb35c4f8c2542785579995d`，相对 `f9a96f1e`）仅在槽加载后再加一条 `ldr lr, [lr]`，并新增 ARM 汇编级回归测试/runner；最终 feature HEAD `5b0918963a262da80d63433f3cbdbd585e79d5c9`（tree `27dca3d2705375800b44229aec31549ee03c25ad`）仅追加 test runner 安全加固（拒绝非空/符号链接/非目录 build path、移除对 caller path 的 rm -rf、默认 mktemp）；未改 `bridge.c`、MIDI 或其他 MRP 源码。M9 feature worktree clean。
- **Host/QNX 构建**：
  - Host：旧 M7 asm 测试 SIGSEGV rc=139；修复 asm PASS rc=0（QCC 汇编+`ld.lld`+`qemu-arm-static`）；lowpage 33/33 PASS；ASan/UBSan PASS。
  - QNX：MIDI 候选 306,731 B / SHA256 `d2f97b76dfeb9579dfff5af9f2e888b07c4c5b99c19c2125b77f8bf788b61987`（68 warnings/0 errors）；no-MIDI 候选 274,603 B / `53f72c76a931635637408922f9d3fcd19d4be10c5cf7488a00dd298482e4d555`（68 warnings/0 errors）；均 `text_reloc_sections=0`、`text_relocs=0`、无 `DT_TEXTREL`；`vmrp_native_arm_call` 在 `dcb8/dcbc`（MIDI）与 `d3d0/d3d4`（no-MIDI）均有两条 `ldr lr,[lr]`；25 `retro_*`，MIDI 14 `mj_*`/no-MIDI 0；从提交 tree 重建字节一致。M9 候选位于 `artifacts/validation/q10/m9-mrp-fix/candidates/`。
- **Q10 动态（隔离测试根 `.../data/m9-mrp-fix-20261223-083737`，设备经用户提供 Tailscale `100.74.248.99` 连接，测试后仅删除该根）**：
  - 候选设备 SHA256 与 host 完全一致；MIDI/no-MIDI + `gxcb_n.mrp` 各 300 帧 `initVmrp/loadCode/bridge_ext_init/start_dsm` 成功、`FRONTEND_DONE`、`M9_RC=0`、无 SIGSEGV；候选 RetroArch+M9 MIDI+`gxcb_n` 8s 存活（`ALIVE_AFTER_8s=YES`、测试 SIGKILL `RA_RC=137`），日志加载/启动成功。
  - `wavtest_love/mixed1/mixed2` 360 帧与 600 帧脚本输入（`input_hits=63`）均 `FRONTEND_DONE`/`M9_RC=0`；这些内容 `audio_nonzero=0`；`wavtest_mahjong` 在内容特定 PC `002BB542` 发生 native ARM fault（非 M9 trampoline 崩溃，未在本次修复）。
  - `m9_midi_probe`：直接 `mj_*` START nonzero 88,194/88,200 peak 7,854、STOP zero、RESUME nonzero 88,196、UNLOAD zero；集成 core `CORE_MIDI_PLAY_PCM` nonzero 132,292/132,300、STOP/STOP2 zero、REPLAY nonzero；WAV 764,444 B。仅 PCM/导出证据，未录音可听输出；日志中 `VMRP: MIDI ...` 文本乱码为既有 `log_msg` varargs 问题。
  - 退出：`wavtest_love` 输入触发 guest `ext call exit()`→`mythroad exit.`→`VMRP: game exit requested`/`game ended; frontend shutdown suppressed`，`M9_RC=0`（`br_exit` 路径）；`br_mr_exit` 共享 `br_exit` 但未单独动态触发（`NOT_TESTED`）。
  - 生命周期：3 次独立进程均 `active_backend 0→non-null→0/cleared=1`、`LIFECYCLE_DONE`/`M9_RC=0`；同进程 `--cycles 3` 在 cycle 2 触发既有 `bridge_insert() failed 0x280004 exists.`（`bridgeHashTable` 未在 init 间清空，非 M9 改动，未授权改 `bridge.c`），记限制/FAIL；MRP 状态因此为 `M9_MRP_FIXED_Q10_PARTIAL`。
- **测试 BAR 与认证诊断**：唯一开发包 `com.RetroArch.m9test` / `testDev_Arch_m9teste9b1b405` / `1.3.6.9`，BAR 84,093,936 B / SHA256 `fe07cdde2708ea365ecc479c08d7bf392a988e12ef113a1b7685516e67a75a03`（payload M7 RetroArch/Java + M9 MRP MIDI），`barchecker` rc=0，signer verify 报 not RDK/AUTHOR signed，unsigned devMode，不纳入 Git/不标正式。密码仅经 `SafeDeploy.java` 单次 `Q10_PASSWORD` 环境注入并强制 memory cookie store；单次安装尝试认证成功并发送 `INSTALL`，设备返回 `Device is not in the Development Mode. Switch to Development Mode from Security settings on the device.`；未安装、未重试、未切换 Developer Mode/证书/安全配置；`m9test` appdata/app 保持 ABSENT；主机 `.deployData` 前后 SHA256 一致；未持久化/记录密码。BAR 状态 **`TEST_BAR_INSTALL_BLOCKED`**。既往 M8 `Authentication failed 1/5` 对应当前凭据已确认可用的认证阶段历史失败（不伪称历史具体密码值已知）。
- **设备/主机完整性**：测试根清理 `CLEANED_RC=0`、无残留进程；预/后 manifest 各 484 行、378/378 cksum 行一致（diff 仅日期、CONTENT shell 路径前缀、存储统计）；已安装 ELF cksum `3321294276 1841654` 与设备 BAR 未变；M8 证据 `SHA256SUMS` 83/83 OK；M7 finalized/历史 BAR SHA256 未变；RetroArch/Java worktree 不变，MRP worktree clean `5b091896`；保护路径 newer=0；`>2GiB` 测试 `DEFERRED_BY_USER`。根仓库 M9 证据/文档精确暂存 M9 路径提交（不混入用户已有未提交内容）；独立 Reviewer 最终 **`PASS_WITH_NOTES`**（无剩余 MUST_FIX；1 项 runner `rm -rf` MUST_FIX 已由 `5b091896…` 解决；主 Agent 已核实 manifest/凭据/JSON 项，记录 `M9-REVIEWER-RESULT.md`）。
- **证据/文档**：报告 [`M9-REPORT.md`](../../../artifacts/validation/q10/m9-mrp-fix/M9-REPORT.md)，矩阵 `M9-TEST-MATRIX.md`/`checks/m9-matrix.json`，根因 `M9-ROOT-CAUSE-AND-FIX.md`，环境 `M9-DEVICE-ENVIRONMENT.md`，预/后快照 `M9-PRE-TEST-SNAPSHOT.md`/`M9-POST-TEST-INTEGRITY.md`，BAR `M9-BAR-AUTH-DIAGNOSIS.md`，结果 `M9-RESULT-MANIFEST.json`，Reviewer `M9-REVIEWER-RESULT.md`，校验 `SHA256SUMS.txt`；均位于 `artifacts/validation/q10/m9-mrp-fix/`。
- **下一步（未执行）**：如需同进程多周期，需另获授权修复 `bridge.c` 全局桥接表/清理；如需直接动态验证 `br_mr_exit`，补安全夹具；如需测试 BAR 安装，需用户明确授权开启 Development Mode 后重试或提供合法已签名测试包/调试令牌；正式 BAR 仍需后续验收/批准，不修改历史/M8/正式 BAR，不 push。

## 24. M10 Q10 Developer Mode 确认与测试 BAR/MRP 后续验证（2026-12-23）

- **总体状态**：Developer Mode **`CONFIRMED_ENABLED`**；测试 BAR **`TEST_BAR_INSTALL_PASS`**；测试 BAR 启动 **`PASS`**；测试 BAR 卸载 **`PASS`**；MRP 同进程多周期 **`FAIL` / `KNOWN_FAILURE`**；`br_mr_exit` 直接动态 **`PASS`**；MIDI 可听输出 **`NOT_TESTED`**；用户数据 **`USER_DATA_PRESERVED`**；M9 候选/证据 **`PASS` / `UNCHANGED`**；正式 BAR **`NOT_RELEASED`**。未修改生产源码/`bridge.c`/RetroArch/Java/MRP 源码，未重新打包/签名/修改 BAR；未执行 push/fetch/merge/rebase/cherry-pick/tag。
- **输入基线**：根 `master` / HEAD `16c6d08a212a7a4b4c533abd618e6c7347ba155f` / tree `948f3c17412383603bf4b6e97ca9260c36d226de`（pre-existing dirty 61 modified / 1105 untracked 保持）；M9 MRP 候选 MIDI `d2f97b76…`（306,731 B）/ no-MIDI `53f72c76…`（274,603 B）；固定 M9 测试 BAR `RetroArch-BB10-M9-MRP-TEST-20261223.bar`（84,093,936 B / SHA256 `fe07cdde2708ea365ecc479c08d7bf392a988e12ef113a1b7685516e67a75a03`，未改，不纳入 Git）；MRP worktree clean `5b0918963a262da80d63433f3cbdbd585e79d5c9`（tree `27dca3d2…`）；M7 RetroArch `244c8a9c…`、Java `308dc496…` 未变。
- **Developer Mode 确认**：官方只读 `blackberry-deploy -listDeviceInfo`（`pre/deploy-diag.log`）返回 `[n]@devmode`、`dev_mode_enabled:b:true`、`dev_mode_expiration::10d`、`dev_mode_waiting:b:true`、`debug_token_installed:b:false`、`debug_token_validation_error::no debug token found`；安装/卸载服务响应 `Info: Development mode: on`；设备实际启动日志 `dev_mode: yes`。未创建/重置 debug token，未改设备证书/key/Developer Mode/密码。
- **测试 BAR 安装/启动/卸载**：唯一受控单次安装 `logs/bar-install-attempt.log`：`actual_dname::com.RetroArch.m9test.testDev_Arch_m9teste9b1b405`、`actual_id::testDev_Arch_m9teste9b1b405`、`actual_version::1.3.6.9`、`result::success`（无重试）；安装 payload 校验 `RetroArch` 1,847,285 B cksum `1976603840 1847285`、`vmrp_libretro_qnx.so` 306,731 B、`nano_j2me_libretro_qnx.so` 2,957,635 B；正式应用 ELF 未变。自动 launch 触发首次权限对话框（`perms-1`/`perms-2`），按用户要求停止重复自动 UI launch；用户手动允许权限并点击图标后 GUI 正常显示（应用日志 EGL 1.4/Adreno 225/OpenGL ES 2.0/OpenAL 11 buffers/freetype），navigator 记录三次正常启动/停止 PID `223400180`→`224239860`→`224592116`（用户完成两次正常退出/重启动/退出）；卸载 `result::success`，`/apps/com.RetroArch.m9test*` 与 appdata `com.RetroArch.m9test*` 均 ABSENT；无截图（D4 manual-Allow 约束）。密码仅单次 `Q10_PASSWORD` 环境变量注入 `M10Deploy.java`（memory cookie store/反射），未写 `.deployData`/日志/argv/Git/manifest；`.deployData` 30 B/mtime `1797953214`/SHA256 `ce673593…acaa` 前后一致。
- **MRP 同进程多周期（FAIL/KNOWN_FAILURE）**：M10 隔离测试根 `.../data/m10-followup-20261223-1031`，M9 MIDI 候选 `d2f97b76…` + `wavtest_love.mrp` `8b5148bb…`，`--cycles 2`：cycle 1 `active_backend 0→109d9a28→0`/`cleared=1`、`RUN frames=120 video_frames=120 audio_frames=88200`；cycle 2 命中既有 `bridge_insert() failed 0x280004 exists.`，`M9_RC=1`。根因为 `bridge.c` 静态 `bridgeHashTable` 在 `freeVmrp()/bridge_init()` 间未清空（既有实现，未授权/未修改）。未改 M9 证据/候选。
- **`br_mr_exit` 直接动态（PASS）**：在隔离测试根用 `fixtures/m10_mr_exit_probe_cfunction.ext`（332,164 B / `a7685e3a…c3221`，由未修改 `ra136-adapt/runtime/cfunction.ext` `8f85e3cf…` 复制，在入口 `0x80008` 直接 `blx mr_table[0xD8]`，R0!=MR_SUCCESS 则 `udf #0`；`tools/build_mr_exit_probe.py` 重建逐字节一致）：debug 核心 `tools/m9_debug_vmrp.so`（`d1a3ebeb…b121`，M9 源码 `5b091896…` `-DDEBUG` 构建）+ `wavtest_love.mrp` 记录 `ext call mr_exit()`/`mythroad exit.`/`VMRP: game exit requested`/`game ended; frontend shutdown suppressed`/`RUN_END frames=120`/`FRONTEND_DONE`/`M10_RC=0`；M9 MIDI 生产候选 `d2f97b76…` + `gxcb_n.mrp`（`0347f9dd…`）同样 `VMRP: game exit requested`/`FRONTEND_DONE`/`M10_RC=0`。未修改生产源码/`bridge.c`/内容/BAR；无内存破坏/任意地址跳转。
- **MIDI 可听输出**：**`NOT_TESTED`**；沿用 M9 PCM/WAV 证据（非零 PCM、WAV 764,444 B），本轮未录音/未验证扬声器输出。
- **设备清理/完整性**：仅删除两个 M10 测试根（`m10-followup-20261223-1031`、`m10-mr-exit-prod-20261223-1110`）与 `/dev/shmem/m10-slog-1025.txt`；`post/cleanup.txt` 确认测试根/shmem ABSENT、`m9test` app/appdata ABSENT、无测试进程；`post/post-manifest.txt` 484 行，378/378 cksum 行与 M9 post 基线一致（`post/checksum-diff-vs-m9post.txt` 0 行；`post/m9post-vs-m10post-diff.txt` 仅 DATE 与 shared/misc 目录 mtime）；正式应用 ELF cksum `3321294276 1841654` 与设备 BAR cksum `3095863513 83994399` 未变。
- **主机/M9 完整性**：根 HEAD/tree/index/config 未变；M9 `SHA256SUMS` 120/120 OK（`c4813f72…`），M8 83/83 OK（`aba05e00…`）；M9/M7 候选、历史 BAR、worktrees 未变；保护路径 newer=0；未执行 push/fetch/merge/rebase/cherry-pick/tag；根仓库仅新增 M10 证据并更新 M10 文档，不混入既有 dirty 内容。独立 Reviewer 结论/notes 见 `artifacts/validation/q10/m10-devmode-bar-mrp-followup/M10-REVIEWER-RESULT.md`。
- **证据/文档**：报告 [`artifacts/validation/q10/m10-devmode-bar-mrp-followup/M10-REPORT.md`](../../../artifacts/validation/q10/m10-devmode-bar-mrp-followup/M10-REPORT.md)；矩阵 `M10-TEST-MATRIX.md`/`checks/m10-matrix.json`；环境 `M10-DEVICE-ENVIRONMENT.md`；预/后快照 `M10-PRE-TEST-SNAPSHOT.md`/`M10-POST-TEST-INTEGRITY.md`；BAR `M10-BAR-INSTALL-RESULT.md`；多周期 `M10-MRP-MULTICYCLE-RESULT.md`；`br_mr_exit` `M10-BR-MR-EXIT-RESULT.md`；结果 `M10-RESULT-MANIFEST.json`；Reviewer `M10-REVIEWER-RESULT.md`；校验 `SHA256SUMS.txt`；均在 `artifacts/validation/q10/m10-devmode-bar-mrp-followup/`。
- **限制/后续**：同进程多周期若需修复需另获授权修改 `bridge.c` 并重新构建/验收；MIDI 可听输出待录音验证；测试 BAR 启动依赖首次权限手动交互且未加载内容；正式 BAR 仍需后续验收/批准，不修改历史/M7/M8/M9/正式 BAR，不 push。

## 25. M11 MRP 同进程多周期修复与正式 BAR 发布（2026-12-23，FROZEN / COMPLETED）

- **总体状态**：**`FROZEN / COMPLETED`**；MRP 修复 **`PASS`**（Host/QNX/Q10）；正式 BAR **`RELEASED`**（unsigned release-mode sideload，非官方签名分发；Q10 安装/启动/正常退出/已安装核心多周期/用户数据验证 PASS）；MIDI 可听输出 **`NOT_TESTED`**（用户明确不要求）；`>2GiB` 测试 **`DEFERRED_BY_USER`**。历史 BAR/M7 候选/M8-M10 证据/保护路径未变；未 push/fetch/merge/rebase/cherry-pick/tag。
- **冻结记录**：MRP 修复 commit `72124d92d3be2abb53f1d9ff253959f347c0da34`（tree `2c870dd3…`，parent `5b091896…`）；根仓库证据 commit `2cde834b7ccdc5ab916e50578d8e4a124a649d7a`；本轮冻结文档提交见最终报告；当前版本进入冻结状态，不启动 M12 或新任务。
- **非阻断限制**：`wavtest_mahjong` 内容特定 native ARM fault 未修复，不属于 M11 修复范围；大于 2GiB 文件测试按用户要求延期；MIDI 实际扬声器输出不要求验收；正式 BAR 为 unsigned release-mode sideload（未使用签名密钥/debug token），只能认定设备端 release-mode 安装和运行验证通过，不能声称完成官方签名分发。
- **根因与修复**：`freeVmrp()` 销毁 runtime/guest arena 后未清理 `bridge.c` 静态状态，第二次 `initVmrp()`/`bridge_init()` 在相同 guest 地址 `0x280004` 插入未清空的 `bridgeHashTable` 导致 `bridge_insert() failed 0x280004 exists.` 并退出；旧 `mr_c_function_P` 等指针也指向已销毁 arena。修复仅在 `bridge.c` 新增 `reset_bridge_cycle_state()` 于 `bridge_init()` 开头复位 `bridgeHashTable`、`mr_table`、`mr_c_function_P`、`dsm_require_funcs`、`mr_c_event`、`dsm_event`、`mr_start_dsm_param`、`mr_extHelper_addr`、`readdirSharedMem`、`uptime_ms`、`pending_sms_result`、`bridgeRuntime`，并 destroy/reinit spinlock，保留 `exit_callback`；MRP 提交 `72124d92d3be2abb53f1d9ff253959f347c0da34`（tree `2c870dd3…`，parent `5b091896…`）仅改 `bridge.c` + 新增 Host 生命周期测试/runner；worktree clean。
- **Host/QNX/Q10 M11-C**：Host 旧代码 cycle 2 `bridge_insert() failed 0x280004 exists.` rc=1；修复后 3 轮普通+ASan/UBSan PASS。QNX MIDI 307,122 B / SHA256 `b790764ebb38ac40fe3cf62b949955687dd3c3c49250ba3f39e105118cdea4f5`、no-MIDI 274,994 B / `87f0581e24302553dd608c690813c3faaad18902896e8f322a644b6dfbd34255`，68 warnings/0 errors，`text_relocs=0`、无 `DT_TEXTREL`、25 `retro_*`/14/0 `mj_*`、trampoline 双 `ldr lr,[lr]`，已提交树同路径重建字节一致。Q10 修复前 M9 候选复现 cycle 2 失败；修复后 MIDI/no-MIDI 同进程 `--cycles 3` 均 `LIFECYCLE_DONE`/RC=0；`br_mr_exit` 夹具探针 PASS；测试根已删。
- **正式 BAR**：发布门槛复核 PASS（RetroArch `244c8a9c…`/`22526f3e…`、Java `308dc496…`/`d8056bd9…` 候选未变，无剩余阻断）。新唯一正式 BAR `RetroArch-1_3_6_3-ES2-ra136-20261223.bar` 84,046,266 B / SHA256 `9b1063953f5a5c5e0026a8558dc0684bc7b01ee084ad9dcf022da544e2443ddf`；`com.RetroArch` / `gYABgCVlRf6IPt9rEjoC-3ISxas` / `1.3.6.3`；`Application-Development-Mode: false`，unsigned release-mode（历史正式流程，无签名密钥/debug token）；payload M7 RetroArch `22526f3e…`、M11 MRP MIDI `b790764e…`、M7 Java `d8056bd9…`；2987 entries，manifest 资产 SHA-512 全部匹配，`barchecker` rc=0，signer verify not RDK/AUTHOR signed。产物归档新目录 `ra136-adapt/release/RetroArch-BB10-1.3.6.3-ES2-M11-20261223/final/RetroArch.bar` 与 `ra136-adapt/dist/RetroArch-1_3_6_3-ES2-ra136-20261223.bar`；新 MRP/Java 核心提升到 `ra136-adapt/cores/`（旧核心哈希记录于证据）。
- **Q10 正式验证**：`dev_mode_enabled:b:true`；单次 `-installApp`（无 `-devMode`）`result::success`；安装后 app payload cksum：RetroArch `1976603840 1847285`、MRP `2095846700 307122`、Java `1050676609 2957635`；`deploy-136.sh --apply` 成功（备份 `/accounts/1000/shared/misc/retroarch/.ra136-adapt-backup-20261223-115902-1398364`），最终 `--check result=ok warnings=0`；launch PID 49352908，用户确认 GUI 并正常退出；已安装 appdata MRP 核心隔离测试根 `--cycles 3` PASS；无残留进程；测试根已删。用户数据 `USER_DATA_PRESERVED`：SAVES 219/219、STATES 1/1、SAVEDIRS 71/71、INFO 132/132 与 pre/M10 基线一致；content/saves/states 近 90 分钟无修改；config 仅 deploy managed-key 合并与正常退出保存（备份保留）；`.deployData` 未变；临时密码文件已删除。
- **证据/文档**：报告 [`M11-REPORT.md`](../../../artifacts/validation/q10/m11-bridge-lifecycle/M11-REPORT.md)，矩阵 `M11-TEST-MATRIX.md`/`checks/m11-matrix.json`，Host/Q10/BAR/部署/完整性日志与 `M11-RESULT-MANIFEST.json`、`M11-REVIEWER-RESULT.md`、`SHA256SUMS.txt` 均位于 `artifacts/validation/q10/m11-bridge-lifecycle/`；根文档更新本文件第 25 节、`TASK_STATE.md` M11 摘要、`docs/INDEX.md`、`docs/validation/CODE-FIX-CANDIDATE-BASELINE.md` 第 10 节。独立 Reviewer 最终 **`PASS`**（无 MUST_FIX；notes 已处理：预 manifest CONTENT 截断说明、barchecker rc 记录、BAR hash 由主 Agent 复核）。

## 26. M12 最终归档与结项（2026-12-23，PROJECT-CLOSED / MAINTENANCE-ONLY）

- **项目最终状态**：**`PROJECT-CLOSED / MAINTENANCE-ONLY`**。M11 为当前最终验证基线；不再自动启动新开发阶段，不重新执行历史验证；仅在用户明确授权的新维护任务中继续。最终结项报告见 [`docs/PROJECT-CLOSEOUT.md`](../../../docs/PROJECT-CLOSEOUT.md)。
- **最终源码基线**：RetroArch 正式仓库 `projects/retroarch` `bb10-lfs64` / `93adc9c27a333cbacbe120d8de4f9c6a2012e164`，最终验证 feature `fix/bb10-retroarch-qnx-hardening` / `244c8a9ced5f22af911df64dbeb5809280172e4a`（未合入正式分支，未擅自 merge）；Java 正式仓库 `projects/java` `bb10` / `9925f37ddbbb558d2aaa61bdb68a979bc6b1cc8e`，最终验证 feature `fix/bb10-java-libretro-environment` / `308dc496ddfda5f1d2504b807ab922289d5aa47a`（未合入正式分支）；MRP 正式仓库 `projects/mrp` `bb10` / `fd7d7949999ef942efcd668c05797536e1a4b8e4`（保留既有 5 项未提交 D1 修改），M11 修复位于已验证 feature `fix/bb10-mrp-qnx-pic` / `72124d92d3be2abb53f1d9ff253959f347c0da34`（parent `5b091896…`，不在 `bb10` 祖先链中，未擅自 merge/rebase）。
- **正式 BAR 与归档核对**：`ra136-adapt/release/RetroArch-BB10-1.3.6.3-ES2-M11-20261223/final/RetroArch.bar` 与分发副本 `ra136-adapt/dist/RetroArch-1_3_6_3-ES2-ra136-20261223.bar` 均为 84,046,266 B / SHA256 `9b1063953f5a5c5e0026a8558dc0684bc7b01ee084ad9dcf022da544e2443ddf`；`com.RetroArch` / `gYABgCVlRf6IPt9rEjoC-3ISxas` / `1.3.6.3`；`Application-Development-Mode: false`。`ra136-adapt/cores/` MRP `b790764e…`（307,122 B）、Java `d8056bd9…`（2,957,635 B）与 M11 manifest 一致；M8/M9/M10/M11 证据 `SHA256SUMS` 校验通过；无缺失或哈希不一致。
- **提交**：MRP `72124d92d3be2abb53f1d9ff253959f347c0da34`；根仓库 M11 证据 `2cde834b7ccdc5ab916e50578d8e4a124a649d7a`；M11 冻结文档 `b2a2d0134d555d22e3423c7a9a6379c6a9e021c6`；M12 结项文档提交见最终报告；未 push/fetch/merge/rebase/cherry-pick/tag。
- **官方签名**：`official_signing = UNAVAILABLE_PERMANENTLY`（BlackBerry 官方签名服务已关闭）；不再作为待办或发布阻断项；不调查签名服务/凭据/替代服务，不修改证书或密钥。当前最终可用发布方式为已验证的 unsigned release-mode sideload（`VALIDATED`）；不得描述为官方签名包，也不否定已完成 Q10 正式安装/运行验证。
- **遗留分类**：`wavtest_mahjong` 内容特定 native ARM fault = `KNOWN_ISSUE`（未修复，不属 M11 范围，本轮不扩大调查，将来仅明确重新授权后处理）；`>2GiB` 文件测试 = `DEFERRED_BY_USER`；MIDI 实际扬声器输出 = `NOT_REQUIRED`；其他历史遗留保持 `PROJECT-STATE.md` 第 7/14.2 节与 `ra136-adapt/KNOWN-ISSUES.md` 既有归档分类，不重开调查。

## 27. 2026-12-23 最终发布、灾备和实验分支收尾

- **章节定位**：本节是 2026-12-23 最终维护收尾的权威记录；顶部摘要与本节的当前基线优先于第 1–26 节历史快照。本轮仅只读核验 Git、既有备份报告/manifest/路径并更新状态文档；未执行 `add/commit/push/fetch/pull/merge/rebase/checkout/switch/restore/clean/tag/gc/prune`，未修改任何源码/构建脚本/配置，未操作 Q10，未构建或发布 BAR，未写入/删除备份。本轮文档改动尚未 commit/push。
- **发布基线核对方式**：本地只读检查当前分支、HEAD、工作区、本地 remote-tracking refs、提交图与祖先关系；**未 fetch，因此没有重新核验 GitHub 服务器实时状态**。已有推送记录标为 `PUSH_REPORTED_SUCCESS`，本地核验标为 `LOCAL_HEAD_VERIFIED`、`LOCAL_REMOTE_TRACKING_REF_MATCHED` / 未匹配或 ref 缺失，服务器状态统一为 `REMOTE_SERVER_NOT_RECHECKED`。

### A. 五仓库最终发布状态

| 仓库 | 当前 BB10 基准分支 | 当前 HEAD | 工作区 | 远端发布/本地追踪状态 | GitHub 默认分支 |
|---|---|---|---|---|---|
| 根管理仓库 `.` | `main` | `4dc11d7c124066f33ad32edae45dfada86b7c3cb` | clean（staged 0 / unstaged 0 / untracked 0） | `LOCAL_HEAD_VERIFIED`；`origin/main` = `4dc11d7…`（`LOCAL_REMOTE_TRACKING_REF_MATCHED`）；`PUSH_REPORTED_SUCCESS`；`REMOTE_SERVER_NOT_RECHECKED` | `main` |
| RetroArch `projects/retroarch` | `bb10-adapt` | `a8b8453106559e2cb7d2a90ec064ac44daf5254c` | clean | `LOCAL_HEAD_VERIFIED`；`PUSH_REPORTED_SUCCESS`（既有发布记录）；本地无 `origin/bb10-adapt` 追踪 ref（仅有 `origin/master`、`origin/bb10-lfs64`），故 `LOCAL_REMOTE_TRACKING_REF_MATCHED` 不成立；`REMOTE_SERVER_NOT_RECHECKED` | 未记录/`UNKNOWN`（`projects/repositories.json` 为 `null`，本轮未重查远端） |
| Java `projects/java` | `bb10-clean` | `2f79cf3f75c70908856b3962d2b4b541fc50c589` | clean | `LOCAL_HEAD_VERIFIED`；`origin/bb10-clean` = `2f79cf3…`（`LOCAL_REMOTE_TRACKING_REF_MATCHED`）；`PUSH_REPORTED_SUCCESS`；`REMOTE_SERVER_NOT_RECHECKED` | `main`（`fc787db9561b955bd0946bfe950a9aaf1f4e1b72`，与 BB10 开发基准不同概念） |
| MRP `projects/mrp` | `bb10-clean` | `9b8c2b7a53888f87f3bb6d36d4e3e7e8c6cfb664` | clean | `LOCAL_HEAD_VERIFIED`；`origin/bb10-clean` = `9b8c2b7…`（`LOCAL_REMOTE_TRACKING_REF_MATCHED`）；`PUSH_REPORTED_SUCCESS`；`REMOTE_SERVER_NOT_RECHECKED` | `main`（`952ddb8a3a037a5fcef78e4c84b24fbb7022628c`，与 BB10 开发基准不同概念） |
| NanoCoat `projects/nanocoat` | `main` | `cb8f55be75396915e6fe0ef7b685901efba074f9` | clean | `LOCAL_HEAD_VERIFIED`；`origin/main` = `cb8f55b…`（`LOCAL_REMOTE_TRACKING_REF_MATCHED`）；`PUSH_REPORTED_SUCCESS`；`REMOTE_SERVER_NOT_RECHECKED` | `main` |

- **已报告基线与当前 HEAD 关系**：根 orphan `main` 初始提交 `191faa6dd9a31ca3606c87516903d74029d2ff58`、Java merge `a4c70694883f3c2a1343e546a5d881aef7db4b1b`、MRP D1 差异级提交 `303aa7d38170fc92745acee6869ea612d060f372`、NanoCoat `faa404f4b0fbd78cccdd746319a58cc7a938d48c` 都已核对为当前 HEAD 的祖先（RetroArch 已报告基线 `a8b84531…` 与当前 `bb10-adapt` HEAD 相同）。后续 build-system finalization 提交分别为根 `4dc11d7`、Java `2f79cf3`（`build(bb10): remove verified commit build gate`，仅改 `bb10-adapt/scripts/build-nano-136.sh`）、MRP `9b8c2b7`（`build(bb10): remove M11 source baseline gate`，仅改 `tools/build_qnx.sh`）、NanoCoat `cb8f55b`（`build(bb10): fix standalone NanoCoat build paths`，改 `scripts/build-core.sh`、`scripts/build-java-mrp.sh`）。
- **RetroArch 基准分支判定**：`bb10-adapt` 包含 M11 验证提交 `244c8a9ced5f22af911df64dbeb5809280172e4a`（祖先关系已本地验证）并包含 `bb10-lfs64` 的 `93adc9c27a333cbacbe120d8de4f9c6a2012e164`；`bb10-adapt` 相对 M11 提交仅新增 `bb10-adapt/` 适配脚本/补丁/测试等路径；`bb10-lfs64` 是不含 M11 修复的历史基础分支；`fix/bb10-retroarch-qnx-hardening` 是 M11 验证 feature 分支；`master` 为旧上游基线。故当前正式 BB10 开发基准为 `bb10-adapt`，不是 `bb10-lfs64`。`origin/bb10-lfs64`（`9e8edbef…`）为历史远端分叉 ref，与本地 `bb10-lfs64` 非 fast-forward，保持不推送。`CANONICAL_BRANCH_UNRESOLVED` 不适用。
- **Java/MRP 默认分支说明**：`bb10-clean` 是 BB10 开发基准分支；GitHub 默认分支仍为 `main`（Java `fc787db…`、MRP `952ddb8…`），二者概念不同。默认分支尚未切换不是发布失败；本轮不切换、不 push。
- **旧历史/实验 refs 保留**：Java 本地保留 `bb10`（`9925f37ddbbb558d2aaa61bdb68a979bc6b1cc8e`）、`bb10-adapt`（`6283d07ad3d771e9bc54b7449a3436a331baa8cc`）、M11 feature `fix/bb10-java-libretro-environment`（`308dc496ddfda5f1d2504b807ab922289d5aa47a`）以及本地实验分支 `experiment/20261223/jit-armv7`；旧远端 `origin/bb10` 已按既往记录删除（`bb10 [origin/bb10: gone]`），`upstream` 未动。MRP 本地保留 `bb10`（`fd7d7949999ef942efcd668c05797536e1a4b8e4`）、`bb10-adapt`（`13172414869e4ffe3ab88cf6683be2daa7b40a4f`）、D1 分支 `bb10-d1-midi-decoupling`（`580588121b3d3624a1b0d8d2c8c4e9b37a56c18d`）、M11 feature `fix/bb10-mrp-qnx-pic`（`72124d92d3be2abb53f1d9ff253959f347c0da34`）；旧远端 `origin/bb10` 已删除（`bb10 [origin/bb10: gone]`），`upstream` 未动。未发现未预期分支或 HEAD 偏移；未执行 fetch 故远端实时 refs 未核验。

### B. 根仓库 orphan main 与旧历史保留

- 根仓库当前 `main` 为 `4dc11d7c124066f33ad32edae45dfada86b7c3cb`；历史链为 `191faa6`（Initial import，orphan 初始提交）→ `f7c9eb4` → `be9b2a7` → `3209a88` → `4dc11d7`。`191faa6dd9a31ca3606c87516903d74029d2ff58` 经核对**无 parent**，其 tree `de7b9012af6d08b57b065e8c4833319ea0089982` 与旧 `master` 提交 `ab30d86442bd0e4748e621da870f8421067dc96d` 的 tree 完全相同。
- GitHub 发布使用的 orphan `main` 以 `191faa6` 为初始提交；本地旧历史保留在 `master` ref（当前 `ab30d86`）以及本地忽略目录中的 bundle：`/home/orange/Work/00_Code/01_BB10/out/archive/git-backups-consolidation-20261223-161555/root-all.bundle`（路径及可读性/heads 已核对：包含 `refs/heads/master` `ab30d86`、`HEAD` 和 `worktrees/jit-armv7/HEAD` `8f404c3b…`）。灾备主备份 `git-bundles/root.bundle` 同时包含 `refs/heads/main` `4dc11d7…`、`refs/heads/master` `ab30d86`、`refs/remotes/origin/main` 及 worktree HEAD。未执行任何修改旧 refs/对象的操作。

### C. Java 和 MRP 分支发布与 D1 关系

- **Java**：`bb10-clean` HEAD `2f79cf3f75c70908856b3962d2b4b541fc50c589` 的 parent 为 merge commit `a4c70694883f3c2a1343e546a5d881aef7db4b1b`（parents `16221d753b63a95883bc1190f79a69f948594a97` 与 `6283d07ad3d771e9bc54b7449a3436a331baa8cc`，即 `bb10-adapt`）；M11 提交 `308dc496ddfda5f1d2504b807ab922289d5aa47a` 是 `bb10-clean` 的祖先（经 `bb10-adapt` 合入）；`main` 为上游 `fc787db…`（release 0.6.1）。build gate removal 提交 `2f79cf3` 仅改构建脚本 `bb10-adapt/scripts/build-nano-136.sh`，不改变 M11/Java 源码验证基线。
- **MRP**：`bb10-clean` HEAD `9b8c2b7a53888f87f3bb6d36d4e3e7e8c6cfb664` 的 parent 为 `303aa7d38170fc92745acee6869ea612d060f372`（parent `e8109a090f4b4df14d54ba6118f21da3e7b65593`；仅新增/恢复 `BB10-ADAPTATION.md` 17 行）；`e8109a0` 为 merge commit（parents `25dd5762ac8fc41c37d3da5d1531fcccd468f7fe` 与 `13172414869e4ffe3ab88cf6683be2daa7b40a4f`，含 M11 `72124d92…` 与 D1 等效内容）。D1 分支 `bb10-d1-midi-decoupling`（`580588121b3d3624a1b0d8d2c8c4e9b37a56c18d`）parent 为旧 `bb10` `fd7d794…`，未被合并，旧 `bb10` 历史未进入 `bb10-clean`；其四个代码文件修改（`Makefile.libretro`、`Makefile.qnx`、`Makefile.qnx.native`、`frontends/libretro/libretro.c`）与 `25dd576` 等价，文档差异由 `303aa7d` 恢复。build gate removal 提交 `9b8c2b7` 仅改 `tools/build_qnx.sh`。D1 分支与旧 `bb10` 分支均本地保留，`origin/bb10` 已删除，`upstream` 未动。

### D. NanoCoat 发布

- `main` HEAD `cb8f55be75396915e6fe0ef7b685901efba074f9`；其 parent `faa404f4b0fbd78cccdd746319a58cc7a938d48c` 确实新增顶层 `README.md`、`LICENSE`、`NOTICE`（提交 diff 核对：3 文件 +422 行）；`UPSTREAM.md`（提交 `4e4e716`）准确说明来源于 SquirrelJME 的 `nanocoat/` 子目录、是参考移植/平台适配而非 GitHub fork、上游 revision `unknown / not established`；当前 HEAD `cb8f55b` 仅修复独立 NanoCoat 构建路径（`scripts/build-core.sh`、`scripts/build-java-mrp.sh`）；工作区 clean，`origin/main` 本地追踪 ref 一致，`origin` 为 `git@github.com:biglorange/nanocoat-bb10.git`，默认分支 `main`。

### E. 灾备最终状态

- **HDD 主备份**：`/home/orange/old_hdd/BB10-DR-BACKUP-20261223-200951-archlinux-146231ac`。既有验收：31,455 项 SHA256 全部 PASS，5 个仓库 Git bundle 验证/恢复通过，M11 正式 BAR 哈希匹配（84,046,266 B / SHA256 `9b1063953f5a5c5e0026a8558dc0684bc7b01ee084ad9dcf022da544e2443ddf`），完整恢复演练 PASS；README `README.md`、报告 `FINAL-REPORT.md`、清单 `manifest/SHA256SUMS`/`manifest/backup-manifest.json`、恢复报告 `restore-drill/restore-report.md`、恢复指南 `recovery/RESTORE-GUIDE.md`/`RECOVERY-CHECKLIST.md` 均存在可读。限制：商业 BBNDK/Gradle 未复制（许可证约束），工具链重装/恢复 `NOT_TESTED`；同主机独立物理盘，不是异地灾备。
- **HDD Worktree 补充备份**：`/home/orange/old_hdd/BB10-WORKTREE-SUPPLEMENT-20261223-204953-archlinux-1e7a6b6e`。既有验收：6 个外部 Worktree 原始状态全部保存，11,825 项 SHA256 PASS（11,825 文件 / 1,150,229,972 B / 7 symlinks；源文件 11,764 / 916,048,266 B）；原始 `jit-armv7` 40 个状态条目（26 modified tracked + 14 untracked）可恢复，原始内容与整理后实验分支明确区分。清单/README/恢复报告就绪（`README.md`、`FINAL-REPORT.md`、`manifest/SHA256SUMS`、`restore-drill/RESTORE-DRILL-REPORT.md`、`recovery/WORKTREE-RESTORE-GUIDE.md`、`recovery/EXPERIMENT-BRANCH-RESTORE-GUIDE.md`）。
- **实验分支导出实际位置**：位于上述补充备份下的 `/home/orange/old_hdd/BB10-WORKTREE-SUPPLEMENT-20261223-204953-archlinux-1e7a6b6e/experimental-branch-export/`。已存在并核对：`README.md`、`git-bundles/java-experimental.bundle`（22,771,192 B / SHA256 `3fd7c3c7298f9b3e0a319d2b553a515b98b67d351ec51807410cfb1722d8f653`）、`manifest/branches.json`、`manifest/commits.json`、`manifest/filtered-files.json`、`manifest/java-experimental.list-heads.txt`、`manifest/java-experimental.verify.txt`、`manifest/SHA256SUMS`；共 7 个计费文件 / 22,809,876 B（另含 677 B 的 `manifest/SHA256SUMS` 本身）。导出目录内 `recovery/` 为空；实际恢复指南在补充备份的 `recovery/EXPERIMENT-BRANCH-RESTORE-GUIDE.md`（`experimental-branch-export/recovery/EXPERIMENT-BRANCH-RESTORE-GUIDE.md` 记为 `PATH_NOT_FOUND`，不以同名文件冒充）。
- **NFS 远端副本**：挂载来源 `192.168.123.12:/disk`，实际挂载点 `/home/orange/data_new_whonnock`，远端目录 `/home/orange/data_new_whonnock/98_download/04_BBOS/BB10-DR-REMOTE-20261223-205420-archlinux-d5d3fb3e`。既有验收：`primary-backup/` 31,455 文件 / 3,298,186,816 B、SHA256 全部通过；`worktree-supplement/` 11,825 文件 / 1,150,229,972 B、全部通过；`experimental-branches/` 7 文件 / 22,809,876 B、全部通过；5+6+实验 bundle 验证通过；远端 README、FINAL-REPORT、`manifest/remote-copy.json`、`manifest/SHA256SUMS`、`restore-drill/RESTORE-DRILL-REPORT.md`、`experimental-branches/README.md` 与清单均存在。独立性：**`REMOTE_HOST_VERIFIED_MEDIA_UNKNOWN`**（已确认独立远端主机；底层物理介质未知；地理位置/异地机房未验证，`geographic_independence = NOT_VERIFIED`，不得宣称已完成地理隔离灾备）。
- **恢复演练核对**：主备份报告确认五仓库 bundle 恢复、fsck、SHA256 与工作快照恢复 PASS；补充备份报告确认原始 `jit-armv7` Worktree 恢复 PASS（40 status、3,896 files/3 symlinks、0 mismatch）及 JIT 实验分支 bundle 恢复 PASS（5 commits、fsck clean、24 changed paths、无 `.so/.o/.a/.elf/.pyc`）。本轮未重新恢复 3GB 主备份、未重算数万条 SHA256，仅核对已有报告/清单/路径可读。
- **正式 BAR 路径核对**：当前本地实际存在的 M11 正式 BAR 为 `/home/orange/Work/00_Code/01_BB10/out/releases/m11-20261223/RetroArch.bar`（84,046,266 B / SHA256 `9b1063953f5a5c5e0026a8558dc0684bc7b01ee084ad9dcf022da544e2443ddf`），与 HDD 主备份 `release-artifacts/bars/m11-20261223/RetroArch.bar` 及 NFS `primary-backup/release-artifacts/bars/m11-20261223/RetroArch.bar` 哈希一致。历史 M11/M12 文档记录的 `ra136-adapt/release/RetroArch-BB10-1.3.6.3-ES2-M11-20261223/final/RetroArch.bar` 与 `ra136-adapt/dist/RetroArch-1_3_6_3-ES2-ra136-20261223.bar` 在当前工作区为 `PATH_NOT_FOUND`（consolidation 后产物已移至 `out/releases/`）；不得据此声称路径仍存在，历史验收事实与备份副本不变。

### F. JIT 实验分支

- **位置与 HEAD**：`projects/java` 本地分支 `experiment/20261223/jit-armv7`，HEAD `686bcaa901b15091d38835a9e659fba2efc97407`（与已知一致，分支本地存在，未推送）。五个逻辑提交线性衔接、全部位于该分支历史：`9f6179d48a6f983340e78cbef6831d912f559387`（ARMv7-A JIT 后端）→ `988131811ea1b3b0c9dd080d911c73bdbe793218`（QNX executable memory 与 JIT probe）→ `9081966c8692d32a4868b35601539f0b09201a4a`（ARMv7 encoder tests 与 QNX memory probe）→ `c08945eba05c92cc96dad4e08f4bb8363a50dd31`（opt-in ARMv7 JIT build options）→ `686bcaa901b15091d38835a9e659fba2efc97407`（JIT 研究文档）；无 merge commit。
- **与 `bb10-clean` 的实际 Git 关系**：创建时基准 `2f79cf3f75c70908856b3962d2b4b541fc50c589` 经核对**就是当前本地 `bb10-clean` HEAD**；任务此前引用的“最新已报告基线” `a4c70694883f3c2a1343e546a5d881aef7db4b1b` 是 `2f79cf3` 的 parent，也是当前 `bb10-clean` 与 JIT 分支的共同祖先。merge-base = `2f79cf3f75c70908856b3962d2b4b541fc50c589`；`bb10-clean` vs JIT 的 ahead/behind = `0 / 5`（JIT 领先 5，落后 0）；当前 `bb10-clean` 相对创建基准无新增提交（`2f79cf3..bb10-clean` 为空）；相对 `a4c7069` 仅多出 build gate removal 提交 `2f79cf3`（仅 `bb10-adapt/scripts/build-nano-136.sh`）。双方相对创建基准的修改路径交集为空，无重叠/重复实现或已证实语义冲突；M11 Java `308dc496…` 已是创建基准的祖先；未执行 rebase/merge/cherry-pick，未验证实际合并兼容性。
- **内容与默认关闭**：该分支 24 个变更路径，无 `.so/.o/.a/.elf/.pyc` 被提交；CMake `NJ_ENABLE_JIT` 默认 0、`NJ_ENABLE_JIT_ARM` 默认 0，`nj_config.h` `NJ_JIT_ARM` 默认 0、`NJ_JIT_ARM_CALL_EXITS` 默认 0，`build-nano-136.sh` 默认 `JIT=0` 并显式传 `-DNJ_ENABLE_JIT_ARM=0 -DNJ_ENABLE_JIT=0 -DNJ_ENABLE_ENGINE=0`；默认关闭有效。文档如实记录 QNX/Q10 原生执行与完整回归未验证；Host 构建/编码测试结果 `test_jit_armv7` 110239 assertions / 49 compiled / 0 native executions；历史 Q10 benchmark 显示 JIT 比解释器慢约 16–21%，仍以解释器为默认引擎。分类 **`ARCHIVED / EXPERIMENTAL / DEFAULT-OFF / NOT-FOR-RELEASE`**；`QNX/Q10 JIT 原生执行 = NOT_TESTED`。
- **归档决策**：该分支可从本地独立恢复（本地分支 + 补充备份 export bundle + 恢复演练 PASS）；基于当前 `bb10-clean` head 的祖先，与新基准无明显差异/冲突；值得继续本地归档保留，当前没有 merge 必要、不推送到远端、不删除、不进入正式 BAR；无新证据不启动 QNX/Q10 原生验证。

### G. 最终维护策略与分类

- 当前项目没有必须继续完成的开发任务；不创建 M13；不自动安排任何设备操作；不自动升级源码基线；不自动制作或发布 BAR；未来任何代码、构建、设备、备份或 Git 远端操作必须有明确用户授权。
- 已关闭事项保持关闭，不得重新列为待办：M11 最终验收、M12 项目结项、D4 Java 字体清晰度、LFS64 集成与用户确认、MRP 同进程多周期生命周期修复、五仓库发布系统整理、五仓库构建系统和基础发布流程、原始 Worktree 补充备份、NFS 远端副本、JIT 实验性分支整理与本地归档。
- 历史限制/实验状态最终分类：`wavtest_mahjong` 内容特定 native ARM fault = `KNOWN_ISSUE / OUT_OF_SCOPE`；大于 2GiB 测试 = `DEFERRED_BY_USER`；MIDI 实际扬声器输出 = `NOT_REQUIRED`；官方 BlackBerry 签名服务 = `UNAVAILABLE_PERMANENTLY`（不得重新调查）；Docker GCC9 = `ABANDONED_UNAVAILABLE`（不得重试）；Clang 19 + LLD 19 = `RESEARCH_ONLY`；JIT ARMv7 = `ARCHIVED / EXPERIMENTAL / DEFAULT-OFF`；QNX/Q10 JIT 原生执行 = `NOT_TESTED`；NFS 地理隔离 = `NOT_VERIFIED`；NFS 底层物理介质 = `NOT_VERIFIED`。`NOT_TESTED` 不自动生成待办，仅在用户未来明确授权后处理。
