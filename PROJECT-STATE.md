# PROJECT-STATE — BB10 RetroArch 1.3.6.3-ES2

**唯一权威当前状态入口。** 新会话或维护任务开始前读本文件；完整历史过程、测试细节与证据在维护报告/归档中，不在本文件重复维护（写入规则见 [`docs/operations/AGENT-POLICY.md`](docs/operations/AGENT-POLICY.md) §15）。

## 1. 当前状态

- 项目状态：**`PROJECT-CLOSED / MAINTENANCE-ONLY`**。
- 最终验证基线：**M11 `FROZEN / COMPLETED`**；M12 最终归档与结项已完成。
- 当前没有自动执行中的开发任务，不创建 M13；仅在用户明确授权的新维护任务中继续。
- 最近维护任务：**2026-12-28 q10ctl Host 截图后处理与 Agent 图片优化 — `PASS WITH ISSUES`**（metadata-driven Host 校验/stride 处理/通道转换/无损 PNG、独立 lossless WebP Agent 副本与参数覆盖/回退、OpenCode `read` 实际收图验证；Q10 新采集/真机端到端按边界未重做 `NOT TESTED`，无 Provider 视觉 token 成本证据 `NOT VERIFIED`；报告见 §1.1，前序 dev BAR 安装记录保留）。
- 最近核验的设备基线记录（2026-12-28 安装后，来源对应报告；本文件不替代实时只读查询）：当前 dev BAR `dev-gbecb35a`（`out/releases/build-20261228-224840/...bar`），app `/apps/.../native/RetroArch` `1922302953/1857176`，native assets cores `vmrp 3772287713/311782`、`nano 1992997825/2961850`；appdata `data/cores` 仍为 2026-12-27 dev 基线 `vmrp 430869504/311782`、`nano 1377884008/2961669`（BAR 安装保留 sandbox 数据）；实际 core options `<appdata>/data/core.dat` `2677866620/747`（SHA256 `9cfe1efe...`），`retroarch.cfg` `671725410/51449`，`retroarch-core-options.cfg` `2923845768/2959`，`content_history.lpl` `2495921414/8330`；376 项用户数据（373 saves + 3 配置/历史文件）安装前后一致。**锁屏配置（用户确认）**：图片解锁 + 自动锁定 2 分钟；有界 `keep-awake` 仅用于明确授权的自动化测试运行期，不修改持久设置。Q10 权限与安全边界唯一权威见 [`docs/operations/Q10-DEVICE-OPERATIONS.md`](docs/operations/Q10-DEVICE-OPERATIONS.md)。

### 1.1 权威维护报告索引

| 日期 | 报告 | 结果/主题 |
|---|---|---|
| 2026-12-28 | [`Q10-HOST-SCREENSHOT-IMAGE-OPTIMIZATION-20261228.md`](docs/archive/management/Q10-HOST-SCREENSHOT-IMAGE-OPTIMIZATION-20261228.md) | `PASS WITH ISSUES`：q10ctl 1.10 Host 截图 metadata 校验/转换、lossless 原图 + Agent WebP 优化、OpenCode `read` 实际收图；设备重采/token 成本未测 |
| 2026-12-28 | [`Q10-DEV-BAR-INSTALL-20261228.md`](docs/archive/management/Q10-DEV-BAR-INSTALL-20261228.md) | `PASS`：当前源码 dev BAR 构建、Q10 安装前备份、安装与核验，无源码修改 |
| 2026-12-27 | [`Q10-JAVA-PRESENT-COMPATIBILITY-STABILITY-20261227.md`](docs/archive/management/Q10-JAVA-PRESENT-COMPATIBILITY-STABILITY-20261227.md) | `PASS WITH ISSUES`：Java 优化后生产核心跨标题兼容性/长 soak/生产核心验收，无源码修改 |
| 2026-12-27 | [`Q10-JAVA-PERFORMANCE-OPTIMIZATION-20261227.md`](docs/archive/management/Q10-JAVA-PERFORMANCE-OPTIMIZATION-20261227.md) | `PASS WITH ISSUES`：Java HD RGB565 转换/直接 Canvas 呈递优化，Flash CPU 82.4%→40.8% 单核，像素一致 |
| 2026-12-27 | [`Q10-JAVA-CPU-PROFILE-JIT-20261227.md`](docs/archive/management/Q10-JAVA-CPU-PROFILE-JIT-20261227.md) | `PASS WITH ISSUES`：Java CPU profile 与 ARMv7 JIT 评估，JIT 维持归档/默认关闭 |
| 2026-12-27 | [`Q10-BENCHMARK-PERFORMANCE-20261227.md`](docs/archive/management/Q10-BENCHMARK-PERFORMANCE-20261227.md) | `PASS WITH ISSUES`：Q10 基准性能/实际游玩/优化评估，无源码修改 |
| 2026-12-26 | [`Q10-REMOTE-AUTOMATION-KEEP-AWAKE-20261226.md`](docs/archive/management/Q10-REMOTE-AUTOMATION-KEEP-AWAKE-20261226.md) | `PASS`（工具）：`q10ctl` 1.9 `session`、后台 keep-awake、live 指标 |
| 2026-12-26 | [`Q10-KEEP-AWAKE-SECURITY-TIMER-RESET-20261226.md`](docs/archive/management/Q10-KEEP-AWAKE-SECURITY-TIMER-RESET-20261226.md) | `PASS`：`q10ctl` 1.8 有界 keep-awake，停止后恢复自动锁屏 |
| 2026-12-26 | [`Q10-PHASE3-INPUT-STATE-RELIABILITY-20261226.md`](docs/archive/management/Q10-PHASE3-INPUT-STATE-RELIABILITY-20261226.md) | `PASS WITH ISSUES`：触摸引擎/swipe/drag/multitouch、退出菜单归一化、无凭据上滑解锁；密码锁屏自动输入 `BLOCKED — MANUAL INPUT REQUIRED` |
| 2026-12-26 | [`Q10-PHASE2-POLICY-INPUT-COMPATIBILITY-20261226.md`](docs/archive/management/Q10-PHASE2-POLICY-INPUT-COMPATIBILITY-20261226.md) | `PASS WITH ISSUES`：Q10 权限整合、游戏输入兼容性、pointer/touch 修复 |
| 2026-12-26 | [`Q10-PHASE1-DIRECT-LAUNCH-TOUCH-AUTOMATION-20261226.md`](docs/archive/management/Q10-PHASE1-DIRECT-LAUNCH-TOUCH-AUTOMATION-20261226.md) | `PASS WITH ISSUES`：直接启动/触摸 click/异常恢复 |
| 2026-12-26 | [`Q10-PHASE0-AUTOMATION-PREREQUISITES-20261226.md`](docs/archive/management/Q10-PHASE0-AUTOMATION-PREREQUISITES-20261226.md) | `PASS WITH ISSUES`：游戏自动化前置验证、root 截图/key 修复 |
| 2026-12-26 | [`Q10-NATIVE-SCREENSHOT-OPTIMIZATION-20261226.md`](docs/archive/management/Q10-NATIVE-SCREENSHOT-OPTIMIZATION-20261226.md) | `COMPLETED`：原生截图可行性/PathTrust 结论、raw BGRA 流式截图优化 |
| 2026-12-26 | [`Q10-ROOT-CAPTURE-INPUT-INTEGRATION-20261226.md`](docs/archive/management/Q10-ROOT-CAPTURE-INPUT-INTEGRATION-20261226.md) | `COMPLETED`：root libscreen 截图/按键集成 |
| 2026-12-26 | [`MRP-AUTO-EXIT-20261226.md`](docs/archive/management/MRP-AUTO-EXIT-20261226.md) | `COMPLETED`：MRP 主动退出发送 shutdown |
| 2026-12-26 | [`QNX-LIBRETRO-LOGGING-REVIEW-20261226.md`](docs/archive/management/QNX-LIBRETRO-LOGGING-REVIEW-20261226.md) | `COMPLETED`：Java live logger 回调保留修复 |
| 2026-12-25/26 | [`MRP-STALE-PIXELS-INVESTIGATION-20261225.md`](docs/archive/management/MRP-STALE-PIXELS-INVESTIGATION-20261225.md) | `ROOT CAUSE IDENTIFIED / GAME-EXTENSION DEFECT / CLOSED FOR INVESTIGATION` |
| 2026-12-25 | [`MAINTENANCE-PROTECTION-20261225.md`](docs/archive/management/MAINTENANCE-PROTECTION-20261225.md) | `COMPLETED`：维护成果总保护/源码基线整理 |
| 2026-12-25 | [`Q10-CORE-STARTUP-CRASH-20261225.md`](docs/archive/management/Q10-CORE-STARTUP-CRASH-20261225.md) | `COMPLETED`：启动核心闪退修复 |
| 2026-12-25 | [`Q10-UNIFIED-LOG-CHAIN-20261225.md`](docs/archive/management/Q10-UNIFIED-LOG-CHAIN-20261225.md) | `COMPLETED`：统一日志链路修复 |
| 2026-12-25 | [`Q10-RUNTIME-PERF-CAPTURE-20261225.md`](docs/archive/management/Q10-RUNTIME-PERF-CAPTURE-20261225.md) | `COMPLETED`：`live`/`finalize` 运行时性能采集机制 |
| 2026-12-24 | [`QNX-LIFECYCLE-LFS64-MAINTENANCE-20261224.md`](docs/archive/management/QNX-LIFECYCLE-LFS64-MAINTENANCE-20261224.md) / [`UNIFIED-LOGGING-20261224.md`](docs/archive/management/UNIFIED-LOGGING-20261224.md) / [`AGENT-GOVERNANCE-20261224.md`](docs/archive/management/AGENT-GOVERNANCE-20261224.md) / [`OPENCODE-AGENT-OPTIMIZATION-20261224.md`](docs/archive/management/OPENCODE-AGENT-OPTIMIZATION-20261224.md) / [`Q10CTL-MAINTENANCE-20261224.md`](docs/archive/management/Q10CTL-MAINTENANCE-20261224.md) / [`Q10CTL-DEVICE-VALIDATION-20261224.md`](docs/archive/management/Q10CTL-DEVICE-VALIDATION-20261224.md) / [`DEVELOPMENT-GOVERNANCE-20261224.md`](docs/archive/management/DEVELOPMENT-GOVERNANCE-20261224.md) | 均 `COMPLETED`（各报告记录维护时真机未测项） |
| 2026-12-23 | [`FINAL-MAINTENANCE-CLOSEOUT-20261223.md`](docs/archive/management/FINAL-MAINTENANCE-CLOSEOUT-20261223.md) | M12 最终维护收尾（历史） |
| 2026-12-27 | [`DOCUMENTATION-GOVERNANCE-20261227.md`](docs/archive/management/DOCUMENTATION-GOVERNANCE-20261227.md) | 本次专项文档治理 v2.2 报告（唯一正式报告，状态以报告内为准） |

- 完整文档导航： [`docs/INDEX.md`](docs/INDEX.md)。更早历史原文：[`PROJECT-STATE-HISTORY-20261224.md`](docs/archive/management/PROJECT-STATE-HISTORY-20261224.md)、[`TASK_STATE-HISTORY-20261224.md`](docs/archive/management/TASK_STATE-HISTORY-20261224.md)。

## 2. 当前维护源码基线（分支级状态）

> 最近本机工作区核验日期：2026-12-27（未自动 fetch 远端）。本表只记录维护分支与状态，不追踪普通文档/治理提交后的实时 Git HEAD；精确验证/维护提交与产物身份见对应报告和证据。任务执行时必须实际读取 `git -C projects/<name>` 状态，不以本表代替。

| 项目 | 当前维护分支 | 状态 |
|---|---|---|
| RetroArch | `projects/retroarch` `bb10-adapt` | 含 M11 + LFS64 默认开启 + QNX 生命周期/输入/核心空内容保护 + 统一日志 + one-shot 启动请求 + QNX 指针计数/触摸映射修复 + QNX keymap `Tab/Escape/Minus/Equals`（`510de80ed`）+ dummy core 退出主菜单归一化（`c18ac95df`，工作区干净，未 push） |
| Java / nano_j2me | `projects/java` `bb10-clean` | 含统一日志合并 + core-info 探测 live Java 日志回调保留修复 + 按钮默认文档/输入描述对齐（`53e4e95f`）+ libretro HD RGB565 NEON/标量转换与直接 Canvas 呈递优化（`e27957c4`）；本地提交 `e27957c4`（工作区干净，领先 `origin/bb10-clean` 7，未 push；GitHub 默认分支仍为 `main`） |
| MRP / VMRP | `projects/mrp` `bb10-clean` | 含统一日志合并 + `no_game=false` 启动核心修复 + 主动退出请求 frontend shutdown 修复；本地提交 `bf66fce`（工作区干净，领先 `origin/bb10-clean`，未 push；GitHub 默认分支仍为 `main`） |

- 各子项目为独立 Git 仓库；根仓库不跟踪 `projects/*` 源码、不使用 submodule/gitlink、不固定子项目 commit。
- M11 最终验证身份、正式 BAR payload 来源与历史保留分支见 [`docs/PROJECT-CLOSEOUT.md`](docs/PROJECT-CLOSEOUT.md)、[`docs/archive/management/PROJECT-STATE-HISTORY-20261224.md`](docs/archive/management/PROJECT-STATE-HISTORY-20261224.md) 与 `docs/validation/` 历史证据。
- 历史遗留分支、JIT 实验分支和旧验证 feature 分支按既有归档保留，不得据此重新启动开发。

## 3. 已核实长期技术事实

- **LFS64 与 QNX 前端生命周期**：`LFS64_STATUS=COMPLETE` / `LFS64_DEFAULT=ON` / `LFS64_PLATFORM=BB10_QNX`；`QNX_FRONTEND_LIFECYCLE_STATUS=FIXED`；`SIGABRT_STATUS=NOT_REPRODUCED_AFTER_LIFECYCLE_FIX`（不宣称所有分配器路径已证明安全）。
- **统一日志**：RetroArch 提供 `log_to_file`（默认 `false`）/`log_dir`（BB10 QNX 默认 `<appdata>/logs`）与每次运行独立日志文件；MRP/Java Core 接入 `GET_LOG_INTERFACE`；Q10 运行时日志归档遵循 `Q10-DEVICE-OPERATIONS.md` §10。
- **MRP 自动退出**：MRP Core 在退出最终黑帧后单次发送 `RETRO_ENVIRONMENT_SHUTDOWN`；Q10 真机 Phase 3 已由 `projects/retroarch` `c18ac95df` 归一化 dummy core 菜单栈，MRP/Java 核心退出及其他核心关闭内容均直达主菜单（不再落空 Quick Menu）。
- **MRP 底部状态栏贴图异常**：**`ROOT CAUSE IDENTIFIED / GAME-EXTENSION DEFECT / CLOSED FOR INVESTIGATION`**；游戏扩展自身绘制缺少 `240×256` 视口裁剪，非 MRP 平台通用渲染缺陷，未修源码（报告 [`MRP-STALE-PIXELS-INVESTIGATION-20261225.md`](docs/archive/management/MRP-STALE-PIXELS-INVESTIGATION-20261225.md)）。
- **Q10 工具能力摘要**：`q10ctl` 1.10 提供 `status`/`capture`/`collect-logs`/`live`/`finalize`/`screenshot`/`key`/`click`/`swipe`/`drag`/`multitouch`/`keep-awake`/`session`/`launch` 十四个命令；root libscreen 截图不触发/不需要系统 Allow；Host 按真实元数据校验宽高/stride/格式/通道顺序并去除行 padding、保留 lossless 全分辨率 PNG，默认另生成独立 lossless WebP Agent 副本（参数可配、失败回退原图），`agent_image.path`/`file_uri` 供 Agent 通过 OpenCode `read` 显式读取（OpenCode 不自动拦截附件）；直接启动已验证；输入注入审计、限次、工具实现游戏无关；`keep-awake` 为有界运行期保持唤醒（含 Host `--background/--status/--stop`），`session` 自动保持唤醒/设备状态/中断清理/归档；无凭据上滑锁屏允许有限解锁（每锁屏事件最多 2 次），密码锁屏自动解锁为 `BLOCKED — MANUAL INPUT REQUIRED`。完整边界见 [`Q10-DEVICE-OPERATIONS.md`](docs/operations/Q10-DEVICE-OPERATIONS.md) 与 [`README-q10ctl.md`](tools/deploy/README-q10ctl.md)。
- `Q10_GT_2GIB_ROM_TEST=LEGACY_DEFERRED_NOT_REQUIRED`。

## 4. 正式发布基线（M11，唯一正式 BAR）

- 本地正式 BAR：`out/releases/m11-20261223/RetroArch.bar`（84,046,266 B，SHA256 `9b1063953f5a5c5e0026a8558dc0684bc7b01ee084ad9dcf022da544e2443ddf`）。
- `com.RetroArch`（Package-Id `gYABgCVlRf6IPt9rEjoC-3ISxas`，完整应用 ID `com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas`），version `1.3.6.3`，`Application-Development-Mode: false`。
- 发布方式：已验证的 **unsigned release-mode sideload**；BlackBerry 官方签名服务永久不可用（`OFFICIAL_SIGNING_UNAVAILABLE_PERMANENTLY`），不再作为待办或阻断项，也不得重新调查签名服务/修改证书密钥。
- 该正式 BAR 的 payload 来自 M11 验证提交，**不是当前维护分支 HEAD 的构建产物**；维护/开发 dev BAR 不是正式 BAR，不得覆盖或重新发布正式 BAR，除非用户明确授权。
- 正式 BAR/历史 BAR/验证证据受保护，不覆盖、不删除、不重新发布除非用户明确授权。

## 5. 遗留事项与最终分类（不得重开调查）

| 事项 | 分类 |
|---|---|
| `wavtest_mahjong` 内容特定 native ARM fault | `KNOWN_ISSUE / OUT_OF_SCOPE` |
| >2 GiB 文件/ROM 测试 | `DEFERRED_BY_USER` / `LEGACY_DEFERRED_NOT_REQUIRED` |
| MIDI 实际扬声器输出 | `NOT_REQUIRED` |
| BlackBerry 官方签名 | `UNAVAILABLE_PERMANENTLY` |
| Docker GCC 9 | `ABANDONED_UNAVAILABLE`（不得重试） |
| XIAZY Clang 19 + LLD 19 | `RESEARCH_ONLY` |
| JIT ARMv7 实验分支 | `ARCHIVED / EXPERIMENTAL / DEFAULT-OFF / NOT-FOR-RELEASE` |
| NFS 远端副本 | 主机已验证，地理隔离/物理介质 `NOT_VERIFIED` |

其他历史遗留分类见归档状态文件与 M12 结项报告，除非用户明确重新授权，不执行相关调查。

## 6. 授权与操作边界（摘要）

- 默认保持 `PROJECT-CLOSED / MAINTENANCE-ONLY`；不自动创建新阶段/M13，不自动升级源码基线，不自动制作/发布 BAR。
- **Q10 真机操作唯一权威为 [`docs/operations/Q10-DEVICE-OPERATIONS.md`](docs/operations/Q10-DEVICE-OPERATIONS.md)**：当前任务须明确授权 Q10 真机工作及范围，规范不构成常设授权。授权后按权限分级执行：常规只读/有界测试自动化（只读查询、root 截图、launch、key/click/swipe/drag/multitouch、测试期应用启停、测试数据备份恢复与校验、有界 keep-awake/session）在授权范围内可直接执行；BAR 安装/卸载、`deploy-136.sh --apply/--restore`、`migrate-content-136.sh --apply`、设备配置/系统安全/权限修改、重启、测试范围外永久修改用户数据等敏感写操作须当前任务明确点名；需要密码/凭据的锁屏、未知界面、真实系统安全确认、凭据/绕过安全机制等停止并人工交接。完整内容/权限/限次/数据保护要求只以 Q10 规范为准。
- 所有 Q10 操作前置安全章节必须按 Q10 规范 §0 在操作前加载；测试数据先备份后恢复校验；工具实现保持游戏无关；禁止无界循环与通用无界 UI 自动化。
- `deploy-136.sh --check` 为默认只读；不使用 `Q10_SKIP_RUNNING_CHECK=1` 绕过保护。
- Git `commit`/`push`/`fetch`/`merge`/`rebase`/`tag` 等均须当前任务明确授权；未经授权不得 push、强推、改远端或创建 Tag。
- 保护路径（不修改、不迁移）：`q10-root/`、`Games/`、`.upstream-git/`、`.opencode/`、受保护 `ra136-adapt` 子树。
- 独立 `projects/*` 源码：根文档/构建任务不得代改；仅在当前任务明确授权且遵守该子仓库规则（含 `.noai` 等禁止性约束）时，由该子仓库端到端修改与提交。

## 7. 历史、结项与证据入口

- 完整历史状态归档：[`PROJECT-STATE-HISTORY-20261224.md`](docs/archive/management/PROJECT-STATE-HISTORY-20261224.md)
- 历史阶段交接归档（原 `TASK_STATE.md`）：[`TASK_STATE-HISTORY-20261224.md`](docs/archive/management/TASK_STATE-HISTORY-20261224.md)
- M12 最终结项报告（历史）：[`docs/PROJECT-CLOSEOUT.md`](docs/PROJECT-CLOSEOUT.md)（当前状态以本文件为准）
- 2026-12-23 最终维护收尾：[`FINAL-MAINTENANCE-CLOSEOUT-20261223.md`](docs/archive/management/FINAL-MAINTENANCE-CLOSEOUT-20261223.md)
- 完整维护报告列表与说明：[`docs/INDEX.md`](docs/INDEX.md) “近期维护与历史归档”与上方 §1.1。
- 验证证据：`artifacts/validation/`（M8–M11 等）；已验证核心：`artifacts/cores/`。
- 历史 RC 用户版发布说明：[`docs/archive/releases/RELEASE-NOTES-1.3.6.3-ES2.md`](docs/archive/releases/RELEASE-NOTES-1.3.6.3-ES2.md)
