# BB10 project documentation index

仓库入口：`https://github.com/biglorange/retroarch_bbos10_adapt`。

当前项目状态唯一权威来源：[`../PROJECT-STATE.md`](../PROJECT-STATE.md)（`PROJECT-CLOSED / MAINTENANCE-ONLY`，M11 `FROZEN / COMPLETED`，不创建 M13）。历史文档只作参考，不代表当前状态。

## 入口与当前状态

- [`../README.md`](../README.md) — 项目介绍、组件、快速开始与导航。
- [`../PROJECT-STATE.md`](../PROJECT-STATE.md) — **唯一权威当前状态**（当前维护源码基线、2026-12-24/25/26/27 维护事实、正式 BAR、遗留分类、授权边界、历史入口）。
- [`../AGENTS.md`](../AGENTS.md) — Agent 必读入口与操作规则摘要。
- [`operations/AGENT-POLICY.md`](operations/AGENT-POLICY.md) — 跨任务治理与工作流细则（任务生命周期、文档治理/权威分工、版本引用、运行时参数、缺失软件与工具处理、临时文件、设备性能采集通用规则 §14、Agent 协作与独立审查、上下文/检查点、Token 成本、证据式调试、验证与报告）。Q10 操作/权限规则只链接 `Q10-DEVICE-OPERATIONS.md`。
- [`operations/Q10-DEVICE-OPERATIONS.md`](operations/Q10-DEVICE-OPERATIONS.md) — **Q10 真机操作/权限/能力唯一权威（涉及 Q10 前强制阅读）**：任务授权与权限分级（任务授权内常规只读/有界测试自动化不再逐条要求开发者/root 权限；敏感写操作需任务明确点名；锁屏/凭据/真实系统确认人工交接）、已验证的 root libscreen 截图（标准路径、不触发系统 Allow）、直接启动、键盘/触摸注入、工具矩阵与真实限制、无凭据上滑解锁与密码锁屏自动输入 `BLOCKED — MANUAL INPUT REQUIRED` 的区分、设备当前图片解锁/自动锁定 2 分钟配置、有界 `keep-awake`（前台/Host 后台持续保持/停止/状态）与自动 keep-awake 的 `session` 测试会话能力及后续防锁定优化边界、数据备份恢复、限次/异常停止、Q10 运行时性能采集规范 §10。
- [`../tools/deploy/README-q10ctl.md`](../tools/deploy/README-q10ctl.md) — `q10ctl` 1.9 CLI/实现/验证细节（十四命令：`status`/`live`/`finalize`/`screenshot`/`key`/`click`/`swipe`/`drag`/`multitouch`/`keep-awake`/`session`/`launch`/`capture`/`collect-logs`；root libscreen 截图/按键/安全触摸引擎/有界 `SCREEN_PROPERTY_IDLE_MODE=KEEP_AWAKE` 窗口、Host 后台保持/停止/状态、自动 keep-awake 的有界 `session`（设备状态、中断清理、归档与可选 live 指标），白名单一次性启动请求与父目录符号链接拒绝，审计/归档/退出码，实时增量过滤与测试后完整日志校验归档，历史真机验证记录）。权限与安全规则以 `Q10-DEVICE-OPERATIONS.md` 为准。

## 当前项目文档（结构与构建）

- [`PROJECT-STRUCTURE.md`](PROJECT-STRUCTURE.md) — 根/独立项目仓库布局与边界。
- [`BUILD-AND-VALIDATION.md`](BUILD-AND-VALIDATION.md) — 一键构建、构建顺序、BAR 打包、验证入口。
- [`BUILD-ENVIRONMENT.md`](BUILD-ENVIRONMENT.md) — 锁定工具链、环境变量、setup/check（被工具链清单引用，路径固定）。
- [`TOOLCHAIN-REFERENCE.md`](TOOLCHAIN-REFERENCE.md) — `tools/build/env/toolchain-manifest.json` 人类可读视图。
- [`REPOSITORY-MANAGEMENT.md`](REPOSITORY-MANAGEMENT.md) — 根与独立仓库模型、分支、远端、备份。
- [`RECOVERY.md`](RECOVERY.md) — 恢复流程与外部备份/远端处理（被工具链清单引用，路径固定）。
- [`PROJECT-CLOSEOUT.md`](PROJECT-CLOSEOUT.md) — M12 最终结项报告（历史快照；当前状态以 `../PROJECT-STATE.md` 为准；含 12-23/12-24 维护后记）。

## 近期维护与历史归档

- [`archive/management/Q10-JAVA-PRESENT-COMPATIBILITY-STABILITY-20261227.md`](archive/management/Q10-JAVA-PRESENT-COMPATIBILITY-STABILITY-20261227.md) — 2026-12-27 Q10 Java 优化后生产核心跨标题兼容性、长期稳定性与生产核心验收：治理文档本地提交 `deb330a`；生产核心由干净 `e27957c4` 重建（`1992997825/2961850`，SHA `a8dd0a13...`）；Host 完整 ctest 174 项（170 pass/4 skip）、117 场景/873 帧基线—优化逐字节一致、直接呈递策略 60/60、RGB565 公式 100,081 样本一致；Q10 真机 10 个夹具模式与 6 组旋转/letterbox/尺寸变体基线与优化生产核心 16/16 图片对原始像素/PNG 逐字节一致；Pac-Man/Snake3/PvZ/Galaga 四标题真实画面/输入/0 error/完整退出；FlashDemo 与 Pac-Man 3 分钟/14.3 分钟 soak 无崩溃/泄漏/错误；FlashDemo CPU 92.8%→53.4% 单核；设备数据 375 项/86 目录/核心/`data/core.dat` 恢复一致、`keep_awakes=0`；失败尝试、既有 Host CanvasItem save-state 挂起与环境限制完整记录；最终 `PASS WITH ISSUES`（生产核心验收 `PASS`）。
- [`archive/management/Q10-JAVA-PERFORMANCE-OPTIMIZATION-20261227.md`](archive/management/Q10-JAVA-PERFORMANCE-OPTIMIZATION-20261227.md) — 2026-12-27 Q10 Java 核心（nano_j2me）性能优化：诊断细分纠正 `lr_display_hd` 为 480×640 ARGB8888→RGB565 转换/letterbox/blit（Pac-Man 基线 `HD_CONV 754.4 ms/2s ≈ 6.3 ms/帧`）、定位 `nj_midp_present` Canvas→screen 镜像展开 `GFX_IMAGE 457.3 ms/2s`；实现 32 位/ARM NEON 行转换、去每帧全幅 `memset`、`hd_present_any_surface=1` 启用全屏不透明 Canvas 直接呈递，QNX ARM 目标启用 `-mfpu=neon`；确定性 FlashDemo 诊断 CPU `85.7%→42.6%`、生产核心 `82.4%→40.8%` 单核（-50.5% 相对、60fps/0 error），静态 PatternDemo 真机截图 PNG 逐字节一致；paint/调度/锁/前端 present 拷贝已细分与评估；设备/用户数据恢复 375 项一致、86 目录、基线核心恢复；失败/异常与限制完整记录。
- [`archive/management/Q10-JAVA-CPU-PROFILE-JIT-20261227.md`](archive/management/Q10-JAVA-CPU-PROFILE-JIT-20261227.md) — 2026-12-26/27 Q10 Java 核心（nano_j2me）CPU Profile 与 ARMv7 JIT 实验实现评估：当前正式 `bb10-clean` profile v2 真机稳态 `60 fps`/`busy 78%`/`vm 16.8 ms`/`GC 0/s`，直接测得 `lr_display_hd` 2× 软件缩放约 `6.50 ms/帧 ≈ 390 ms/s`（~39% 单核、~50% VM busy）；线程采样按 `pidin` 采集窗 41.831 s 计 VM 线程 `76.35%`、前端主线程 `14.44%` 单核；同 JIT 分支 `686bcaa9` 的 QNX JIT 对照（`owned=1`、`executed=563,295`、`bytecodes=6,354,398`、`faults=0`、`commit_failures=0`）实际执行但无端到端收益，维持解释器默认/JIT 归档；优化建议首选评估 HD 缩放下沉/优化（上限约 390 ms/s，需实测净收益与像素验证）及细诊断 VM 残差；设备/数据恢复 375 项一致、基线 dev BAR/cores 恢复；失败会话/限制如实记录。
- [`archive/management/Q10-BENCHMARK-PERFORMANCE-20261227.md`](archive/management/Q10-BENCHMARK-PERFORMANCE-20261227.md) — 2026-12-26/27 Q10 基准性能测试、实际游玩验证与优化评估：`q10ctl` 1.9 session/背景 keep-awake/完整日志归档；MRP《神兽传说》/VMRP、Java《Pac-Man》/nano_j2me、FCEUmm《魂斗罗》三场景 CPU/内存/monitor Hz/日志结果，失败尝试与限制记录，3 个实际游玩 session 截图与输入响应观察，数据恢复 375 项一致，以及建议开启受限诊断+优化评估（未实施优化）。
- [`archive/management/Q10-REMOTE-AUTOMATION-KEEP-AWAKE-20261226.md`](archive/management/Q10-REMOTE-AUTOMATION-KEEP-AWAKE-20261226.md) — 2026-12-26 Q10 远程自动化控制调整：`q10ctl` 1.9 `keep-awake --background/--status/--stop` Host 主动持续保持与有界 helper 生命周期、`session` 自动 keep-awake/设备状态/中断清理/结果归档与可选低频 live 设备/进程指标、严格独立清理校验、真机 smoke 与 267/0 离线测试记录（基准性能测试见后续报告）。
- [`archive/management/Q10-KEEP-AWAKE-SECURITY-TIMER-RESET-20261226.md`](archive/management/Q10-KEEP-AWAKE-SECURITY-TIMER-RESET-20261226.md) — 2026-12-26 Q10 Security Timer Reset 有界运行期保持唤醒：`q10ctl` 1.8 `keep-awake`（root libscreen 透明 16×16 `SCREEN_PROPERTY_IDLE_MODE=KEEP_AWAKE` 窗口、默认 1800 s/最大 14400 s、心跳/PPID/信号自动清理与 `KEEP_AWAKES` 基线校验，无设备文件/PPS/持久配置修改）；真机验证运行 >3 分钟不自动锁屏、RetroArch 启动/运行/退出兼容、停止后 `KEEP_AWAKES=0` 且约 2 分钟自动锁屏恢复；`test-q10ctl.py` 234/0（含 fake-libscreen helper 生命周期、严格基线校验、进程级 SIGINT/SIGTERM 子进程清理测试）、数据恢复（saves 372 + 3 配置/历史文件）与独立审查记录。
- [`archive/management/Q10-PHASE3-INPUT-STATE-RELIABILITY-20261226.md`](archive/management/Q10-PHASE3-INPUT-STATE-RELIABILITY-20261226.md) — 2026-12-26 Q10 Automation Phase 3 — 输入自动化与运行时状态可靠性：`q10ctl` 1.7 共享有界触摸引擎/`swipe`/`drag`/`multitouch` 与真机 fixture 验证；QNX keymap Tab/Escape/Minus/Equals 补齐与回调验证；Java 按钮默认表现对齐；MRP/Java/FCEUmm 退出/关闭内容菜单归一化到主菜单；代表性 MRP/Java 游戏兼容性（含《愤怒的小鸟》游戏级 ARM fault 与 Java 触摸边界）；无凭据上滑解锁验证（2 个锁屏事件各 1 次成功，规范固化每锁屏事件最多 2 次，仅限无凭据上滑锁屏）；用户授权的密码锁屏自动输入验证 1 次完整提交失败、未到达密码输入路径，结论 **`BLOCKED — MANUAL INPUT REQUIRED`**（非越权、密码未泄露、未重试）；设备当前配置（用户确认）：图片解锁 + 自动锁定 1 小时；新 dev BAR `build-20261226-161156` 安装、数据恢复 375 项（372 saves + 3 配置/历史文件）一致、测试/构建/审查记录。
- [`archive/management/Q10-PHASE2-POLICY-INPUT-COMPATIBILITY-20261226.md`](archive/management/Q10-PHASE2-POLICY-INPUT-COMPATIBILITY-20261226.md) — 2026-12-26 Q10 规范/权限整合与 Phase 2 游戏输入兼容性验证：权限分级（任务授权内常规只读/有界自动化无需逐条开发者/root 门槛；敏感写操作需任务点名；锁屏/凭据/真实系统确认人工交接）、root 截图无需 Allow、直接启动标准路径；MRP《神兽传说》与 Java（植物大战僵尸/贪吃蛇3/Pac-Man）方向/确认/取消/功能键真机映射；QNX pointer count/touch_map/MOVE 修复 `bad00947c` 与 `multitouchdemo` 真机验证；新 dev BAR `build-20261226-134618` 安装与运行时验证、Java live logger 真机确认；用户数据恢复与最终状态；测试 165/0、selfcheck 59/0/1 skipped、build check/test PASS 与独立审查记录（Java 游戏级触摸受限/未测项）。
- [`archive/management/PROJECT-STATE-HISTORY-20261224.md`](archive/management/PROJECT-STATE-HISTORY-20261224.md) — 原根 `PROJECT-STATE.md` 完整历史原文归档（2026-12-24 前全部维护/阶段记录；非当前权威状态）。
- [`archive/management/TASK_STATE-HISTORY-20261224.md`](archive/management/TASK_STATE-HISTORY-20261224.md) — 原根 `TASK_STATE.md` 完整历史交接记录归档（根目录已不再保留独立 TASK_STATE）。
- [`archive/management/FINAL-MAINTENANCE-CLOSEOUT-20261223.md`](archive/management/FINAL-MAINTENANCE-CLOSEOUT-20261223.md) — 2026-12-23 最终维护收尾报告：四仓库发布基线、JIT 实验审计、灾备入口、变更/安全审计。
- [`archive/management/QNX-LIFECYCLE-LFS64-MAINTENANCE-20261224.md`](archive/management/QNX-LIFECYCLE-LFS64-MAINTENANCE-20261224.md) — 2026-12-24 维护：LFS64 默认开启、QNX 前端生命周期修复与回归门禁、Q10 最小人工验证。
- [`archive/management/UNIFIED-LOGGING-20261224.md`](archive/management/UNIFIED-LOGGING-20261224.md) — 2026-12-24 维护补丁：RetroArch 文件日志 + Java/MRP `GET_LOG_INTERFACE` 统一日志、Host/QNX 验证与本地提交。
- [`archive/management/DEVELOPMENT-GOVERNANCE-20261224.md`](archive/management/DEVELOPMENT-GOVERNANCE-20261224.md) — 2026-12-24 跨仓库治理规范：任务生命周期、文档治理、版本引用/参数配置规则、子仓库规则继承、q10ctl 只读盘点与下一项任务计划。
- [`archive/management/Q10CTL-MAINTENANCE-20261224.md`](archive/management/Q10CTL-MAINTENANCE-20261224.md) — 2026-12-24 Q10CTL 维护：当前 1.3.6.3 profile、动态 core 期望、日志只读发现、`DEVICE_TMP` 清理、显式 BAR 校验、build-cycle run 关联、离线测试与审查记录（维护时 Q10 真机 `NOT TESTED`）。
- [`archive/management/Q10CTL-DEVICE-VALIDATION-20261224.md`](archive/management/Q10CTL-DEVICE-VALIDATION-20261224.md) — 2026-12-24 Q10CTL 1.3.6.3 真机只读验收（`PASS WITH ISSUES — DEVICE VALIDATION COMPLETED`）：设备/应用识别、core 期望值与不一致检测、日志缺失处理、未验证场景及无设备副作用证据。
- [`archive/management/Q10-RUNTIME-PERF-CAPTURE-20261225.md`](archive/management/Q10-RUNTIME-PERF-CAPTURE-20261225.md) — 2026-12-25 前序 Q10 运行时性能采集机制维护：`q10ctl live`/`finalize`、统一日志 dev BAR 构建核验与安装、真机 live/轮转/归档校验、MRP 贴图错误观察记录与游戏阶段日志限制。
- [`archive/management/Q10-UNIFIED-LOG-CHAIN-20261225.md`](archive/management/Q10-UNIFIED-LOG-CHAIN-20261225.md) — 2026-12-25 Q10 RetroArch 统一日志链路缺失修复：主根因（内容重入重置日志 + blocked config load 跳过重配置）与 MRP probe 回调清空次根因、最小修复、Host/Q10 回归、同一日志完整生命周期证据与独立 Reviewer 记录。
- [`archive/management/Q10-CORE-STARTUP-CRASH-20261225.md`](archive/management/Q10-CORE-STARTUP-CRASH-20261225.md) — 2026-12-25 Q10 启动核心闪退专项修复：既有 core dump/调用链根因（MRP 错误 no-game 能力 → 启动核心入口/失败路径 → NULL QNX 输入数据）、MRP/RetroArch 空指针与空内容列表最小加固、Host 回归、新 BAR/Q10 人工验证（启动核心不可见、正常游戏运行/退出）与 Reviewer 记录。
- [`archive/management/MAINTENANCE-PROTECTION-20261225.md`](archive/management/MAINTENANCE-PROTECTION-20261225.md) — 2026-12-25 维护成果总保护与源码基线整理：两次维护报告/验证证据核验、新独立恢复备份与旧备份复核、28 工作区文件恢复校验、根/RetroArch/MRP/Java 未提交修改归属清单（M11 基线、前序修改、两次维护修改）及无修改/无提交/无清理边界确认。
- [`archive/management/QNX-LIBRETRO-LOGGING-REVIEW-20261226.md`](archive/management/QNX-LIBRETRO-LOGGING-REVIEW-20261226.md) — 2026-12-26 QNX Libretro Logging Backend 兼容性审查：确认 Java live-probe 回调丢失缺陷与最小修复、真实双阶段探测回归、Host/ASan/QNX 构建与 MRP/RetroArch 复核、mGBA bridge 对照及残余风险（Q10 真机 `NOT TESTED`）。
- [`archive/management/MRP-AUTO-EXIT-20261226.md`](archive/management/MRP-AUTO-EXIT-20261226.md) — 2026-12-26 MRP 游戏主动退出自动返回 RetroArch 主菜单：根因（未发送 `RETRO_ENVIRONMENT_SHUTDOWN`）、RetroArch 标准内容关闭生命周期/QNX 前端核对、最小 MRP 修复、标志复位/重复退出/手动关闭/重新加载回归、QNX MIDI/no-MIDI 构建与 Reviewer 记录（Q10 真机留待下一次设备维护顺带验证）。
- [`archive/management/Q10-ROOT-CAPTURE-INPUT-INTEGRATION-20261226.md`](archive/management/Q10-ROOT-CAPTURE-INPUT-INTEGRATION-20261226.md) — 2026-12-26 多仓库/worktree 集成、统一 dev 版本准备与 Q10 root 截图/按键能力：根/MRP/RetroArch 本地集成提交、JIT 实验分支保留不合并评估、q10ctl 1.3 `screenshot`/`key`（libscreen 权限/API/非破坏性真机验证与审计、用户追加授权截图方式比较：root libscreen 单命令直接 Host PNG vs 模拟 volume-up+volume-down 未触发系统截图，结论 root 更便捷可靠、步骤与设备副作用更少，系统完整链路耗时未测）、policy 人工 Allow 边界保持、离线/构建/回归与独立审查记录。
- [`archive/management/Q10-PHASE0-AUTOMATION-PREREQUISITES-20261226.md`](archive/management/Q10-PHASE0-AUTOMATION-PREREQUISITES-20261226.md) — 2026-12-26 Q10 Phase 0 游戏自动化前置验证：备份并安装最新 dev BAR `dev-g6435714` 与最新 cores；游戏内 root 截图、`q10ctl key` 修复（KEY_CAP/CAP_VALID 缺失导致 RetroArch 意外退出）及 `shift`/F1/`backspace` 真机验证；截图 BGRA 字节序修复（红/蓝交换）；`live`+`finalize` 完整 MRP 游戏/退出日志归档；MRP 自动退出到空 Quick Menu（backspace 到 Main Menu）记录；用户数据恢复与清理；测试 144/0、Phase 1 条件性 GO 与 Reviewer 记录。
- [`archive/management/Q10-PHASE1-DIRECT-LAUNCH-TOUCH-AUTOMATION-20261226.md`](archive/management/Q10-PHASE1-DIRECT-LAUNCH-TOUCH-AUTOMATION-20261226.md) — 2026-12-26 Q10 Phase 1 直接启动、通用触摸点击与异常恢复：Phase 0 本地提交；RetroArch 一次性 `q10-launch-request`（白名单/父目录符号链接拒绝）与 `q10ctl` 通用 `launch`/`click`（无单游戏特化）；真机直接加载《神兽传说》+`gsscs`、键盘 `shift`/F1、触摸确认游戏声音提示、SIGKILL 后再次启动恢复；锁屏人工解锁交接；最终加固 dev BAR 安装、用户数据恢复与清理；测试 165/0、selfcheck 59/0/1 skipped、build check/test PASS；Reviewer 首轮 3 SHOULD_FIX 修复后定向 `ACCEPTED WITH NOTES`；策略/文档更新与未测项。
- [`archive/management/Q10-NATIVE-SCREENSHOT-OPTIMIZATION-20261226.md`](archive/management/Q10-NATIVE-SCREENSHOT-OPTIMIZATION-20261226.md) — 2026-12-26 Q10 原生截图可行性与截图性能优化：QNX PathTrust 直接 ELF 失败根因与 root 验证、原生 `.so` 可行但需临时文件/运行时标记且无稳定收益（不生产化）、`q10ctl` 1.4 设备 raw RGBA stride 流式 + Host 裁剪/转换/PNG + 分阶段 `timings`、重启后 `on -A allow,setuid,all,inherit` helper bootstrap、7 次真机性能（4.42–10.42 s vs 旧 12.8–14.0 s）与像素/归档校验、临时文件清理与授权重启清除 PathTrust 证据、测试 142/0 及独立审查记录（`ACCEPTED WITH NOTES`）。
- [`archive/management/MRP-STALE-PIXELS-INVESTIGATION-20261225.md`](archive/management/MRP-STALE-PIXELS-INVESTIGATION-20261225.md) — 2026-12-25/26 MRP 底部状态栏异常只读调查（已结案）：初版记录口述印象、host/guest 刷新与 `video_buffer` 分析；2026-12-26 通过 Q10 截图/文件同一性、host 复现与 guest 写入/脏矩形追踪确认根因为游戏扩展自身地图/对象绘制路径缺少 `240×256` 视口裁剪，blitter 仅按 `240×320` 整屏裁剪导致 tile/对象覆盖状态栏背景；归类为游戏扩展绘制逻辑缺陷，不归类为 MRP 平台通用渲染缺陷，未修源码/设备，状态 `ROOT CAUSE IDENTIFIED / GAME-EXTENSION DEFECT / CLOSED FOR INVESTIGATION`。
- [`archive/management/AGENT-GOVERNANCE-20261224.md`](archive/management/AGENT-GOVERNANCE-20261224.md) — 2026-12-24 Agent 治理维护：单 Agent/最小委派、独立只读 Reviewer 门槛与流程、上下文检查点/压缩恢复、总 Token 成本控制、OpenCode V2 项目级 Reviewer 配置验证与独立审查记录。
- [`archive/management/OPENCODE-AGENT-OPTIMIZATION-20261224.md`](archive/management/OPENCODE-AGENT-OPTIMIZATION-20261224.md) — 2026-12-24 OpenCode Agent 优化：v2.6.7 配置/模型/权限/Compaction 源码与运行验证、Explore/Reviewer 只读配置与提示词、压缩参数选择、Token/成本观测、全局旧字段迁移与独立审查记录。
- [`archive/management/BB10-DEVELOPMENT-WORKFLOW-HISTORICAL.md`](archive/management/BB10-DEVELOPMENT-WORKFLOW-HISTORICAL.md) — consolidation 前开发工作流历史参考（旧路径/旧状态，不作当前规范）。
- [`archive/management/MIGRATION_HANDOFF.md`](archive/management/MIGRATION_HANDOFF.md) — 2026-12-06 迁移阶段交接历史记录。
- [`archive/management/COST-PLAN-20261208.md`](archive/management/COST-PLAN-20261208.md)、[`archive/management/LOCAL-ENVIRONMENT-CHANGES.md`](archive/management/LOCAL-ENVIRONMENT-CHANGES.md) — 历史成本计划与本机环境变更记录。
- [`archive/releases/RELEASE-NOTES-1.3.6.3-ES2.md`](archive/releases/RELEASE-NOTES-1.3.6.3-ES2.md) — 2026-12-07/10 历史 RC 用户版发布说明（非当前 M11 正式 BAR 的发布说明）。
- [`archive/agents/`](archive/agents/) — 历史 AGENTS 版本/候选/审查记录。
- [`archive/research/`](archive/research/) — 研究资料与历史日志（Java 字体、工具链对比、RetroArch 日志等）。

## Architecture and technical references

- [`architecture/BAR-PACKAGING.md`](architecture/BAR-PACKAGING.md) — 打包/部署技术参考（历史）
- [`architecture/KNOWN-ISSUES.md`](architecture/KNOWN-ISSUES.md) — 历史已知问题与限制
- [`architecture/source-inventory.md`](architecture/source-inventory.md) — 历史源码清单与边界
- [`architecture/README.md`](architecture/README.md) — 历史 ra136-adapt README
- [`architecture/TOOL-OUTPUT.md`](architecture/TOOL-OUTPUT.md) — 工具输出策略参考

## Validation reports

- [`validation/java/JAVA-INDEPENDENT-VALIDATION.md`](validation/java/JAVA-INDEPENDENT-VALIDATION.md)
- [`validation/mrp/MRP-INDEPENDENT-VALIDATION.md`](validation/mrp/MRP-INDEPENDENT-VALIDATION.md)
- [`validation/retroarch/RETROARCH-INDEPENDENT-VALIDATION.md`](validation/retroarch/RETROARCH-INDEPENDENT-VALIDATION.md)
- [`validation/UNIFIED-Q10-BASELINE.md`](validation/UNIFIED-Q10-BASELINE.md)
- [`validation/UNIFIED-Q10-ACCEPTANCE.md`](validation/UNIFIED-Q10-ACCEPTANCE.md)
- [`validation/code-fixes/BB10-CODE-FIXES-REPORT.md`](validation/code-fixes/BB10-CODE-FIXES-REPORT.md)
- [`validation/CODE-FIX-CANDIDATE-BASELINE.md`](validation/CODE-FIX-CANDIDATE-BASELINE.md)
- M8–M11 evidence:
  - [`../artifacts/validation/q10/m8-unified-acceptance/M8-UNIFIED-Q10-ACCEPTANCE-REPORT.md`](../artifacts/validation/q10/m8-unified-acceptance/M8-UNIFIED-Q10-ACCEPTANCE-REPORT.md)
  - [`../artifacts/validation/q10/m9-mrp-fix/M9-REPORT.md`](../artifacts/validation/q10/m9-mrp-fix/M9-REPORT.md)
  - [`../artifacts/validation/q10/m10-devmode-bar-mrp-followup/M10-REPORT.md`](../artifacts/validation/q10/m10-devmode-bar-mrp-followup/M10-REPORT.md)
  - [`../artifacts/validation/q10/m11-bridge-lifecycle/M11-REPORT.md`](../artifacts/validation/q10/m11-bridge-lifecycle/M11-REPORT.md)
- Java/MRP/RetroArch/unified/code-fix evidence directories: `artifacts/validation/`.
- Validated M11 cores manifest: [`../artifacts/manifests/cores.json`](../artifacts/manifests/cores.json).
- Research archive manifest: [`../artifacts/manifests/research-archive-manifest.json`](../artifacts/manifests/research-archive-manifest.json).
- Integration manifest: [`../artifacts/manifests/integration-manifest.json`](../artifacts/manifests/integration-manifest.json).
- Local BAR manifest (not committed): `out/manifests/bars.json`; local build manifests: `out/manifests/build-*.json`.

## Research and historical archive

- [`archive/research/java/ra136-adapt/INDEX.md`](archive/research/java/ra136-adapt/INDEX.md) — Java font clarity research index.
- [`archive/research/java/ra136-adapt/JAVA-FONT-PROTO-SNAPSHOT-DISPOSITION.md`](archive/research/java/ra136-adapt/JAVA-FONT-PROTO-SNAPSHOT-DISPOSITION.md)
- [`archive/research/mrp/ra136-adapt/JAVA-VS-MRP-FONT-PIPELINE.md`](archive/research/mrp/ra136-adapt/JAVA-VS-MRP-FONT-PIPELINE.md)
- [`archive/research/retroarch/logs/INDEX.md`](archive/research/retroarch/logs/INDEX.md)
- [`archive/research/retroarch/p2-20261209/content-load-hang-20261209.md`](archive/research/retroarch/p2-20261209/content-load-hang-20261209.md)
- [`archive/research/retroarch/p2-20261209/source-provenance-20261209.md`](archive/research/retroarch/p2-20261209/source-provenance-20261209.md)
- [`archive/research/toolchain-comparison/TOOLCHAIN-COMPARISON-REPORT.md`](archive/research/toolchain-comparison/TOOLCHAIN-COMPARISON-REPORT.md)
- [`archive/adaptation/java/BB10-ADAPTATION.md`](archive/adaptation/java/BB10-ADAPTATION.md)
- [`archive/adaptation/mrp/BB10-ADAPTATION.md`](archive/adaptation/mrp/BB10-ADAPTATION.md)
- Research artifacts: `artifacts/archive/research/`, `artifacts/archive/toolchain-comparison/`.

## External backup and experiment entry points (outside Git; not tracked files)

- HDD primary backup README: [`/home/orange/old_hdd/BB10-DR-BACKUP-20261223-200951-archlinux-146231ac/README.md`](/home/orange/old_hdd/BB10-DR-BACKUP-20261223-200951-archlinux-146231ac/README.md) — verified main backup report/manifest/restore drill entry.
- HDD Worktree supplement README: [`/home/orange/old_hdd/BB10-WORKTREE-SUPPLEMENT-20261223-204953-archlinux-1e7a6b6e/README.md`](/home/orange/old_hdd/BB10-WORKTREE-SUPPLEMENT-20261223-204953-archlinux-1e7a6b6e/README.md) — raw six-worktree supplement; experiment export at `experimental-branch-export/`.
- NFS remote copy README: [`/home/orange/data_new_whonnock/98_download/04_BBOS/BB10-DR-REMOTE-20261223-205420-archlinux-d5d3fb3e/README.md`](/home/orange/data_new_whonnock/98_download/04_BBOS/BB10-DR-REMOTE-20261223-205420-archlinux-d5d3fb3e/README.md) — remote host verified; media/geographic independence not verified.
- JIT experiment branch export README: [`/home/orange/old_hdd/BB10-WORKTREE-SUPPLEMENT-20261223-204953-archlinux-1e7a6b6e/experimental-branch-export/README.md`](/home/orange/old_hdd/BB10-WORKTREE-SUPPLEMENT-20261223-204953-archlinux-1e7a6b6e/experimental-branch-export/README.md) — `ARCHIVED / EXPERIMENTAL / DEFAULT-OFF`; branch `experiment/20261223/jit-armv7` (exact commit in external backup README/manifest); restore guide at supplement `recovery/EXPERIMENT-BRANCH-RESTORE-GUIDE.md`. In-repo source is local branch in `projects/java` (not checked out by default).

## Protected / local only (not committed)

- Protected untouched paths: `q10-root/`, `Games/`, `.upstream-git/`, `.opencode/`, `ra136-adapt/docs/research/java-font-display/stage-d/` (and retained evidence directories).
- Local-only: `out/` (BARs/build outputs/archive), `toolchain/`, `.venv/`, `.env.local`, `.deployData`.
- Old unprotected directory content archived locally in `out/archive/legacy/`.
