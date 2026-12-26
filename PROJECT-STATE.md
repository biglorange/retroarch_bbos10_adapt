# PROJECT-STATE — BB10 RetroArch 1.3.6.3-ES2

**唯一权威当前状态入口。** 每次新会话或维护任务开始前先读本文件；完整历史记录与证据在维护报告/归档中，不在本文件重复维护。

## 1. 当前状态

- 项目状态：**`PROJECT-CLOSED / MAINTENANCE-ONLY`**。
- 最终验证基线：**M11 `FROZEN / COMPLETED`**；M12 最终归档与结项已完成。
- 当前没有自动执行中的开发任务，不创建 M13；仅在用户明确授权的新维护任务中继续。
- **最近维护任务（`PASS WITH ISSUES`，2026-12-26，Q10 真机 `POLICY CONSOLIDATED; MRP INPUT VERIFIED; JAVA KEYBOARD + LOGGER + POINTER PATH VERIFIED; JAVA GAME-LEVEL TOUCH LIMITED`）**：**Q10 规范/权限整合与 Phase 2 游戏输入兼容性验证**。
  - Part 1（已完成，提交 `4d3a700`）：整合精简 `AGENTS.md`/`AGENT-POLICY.md`/`Q10-DEVICE-OPERATIONS.md`/`README-q10ctl.md`/`INDEX.md`；确立任务授权内权限分级（常规只读/有界测试自动化无需逐条开发者/root 权限，敏感写操作需任务明确点名，真实系统安全确认/锁屏/凭据人工交接）；root libscreen 截图标准路径不触发/不需要系统 Allow；直接启动成为已授权测试的标准启动方式；`q10ctl` 1.6 元数据更新；保留数据备份恢复、审计、限次与异常停止。独立 Reviewer 首轮 `NEEDS FIXES`（1 MUST_FIX + 2 SHOULD_FIX）修复后 `ACCEPTED WITH NOTES`。
  - Part 2（已完成）：`projects/retroarch` 提交 `bad00947c` 修复 QNX 指针输入（实现 `RETRO_DEVICE_ID_POINTER_COUNT`、按 `touch_map` 取逻辑指针索引、`MTOUCH_MOVE` 扫描全部 slot）；Host ASan/UBSan 回归 PASS，Reviewer `ACCEPTED WITH NOTES`（OPTIONAL 测试已采纳）。新建/安装 dev BAR `out/releases/build-20261226-134618/RetroArch-BB10-1.3.6.3-ES2-dev-g4d3a700-20261226-134618.bar`（84,053,482 B / SHA256 `d4dcea12...`；app `3575219213/1857130`，appdata cores `vmrp 4109155288/311782`、`nano 220144093/2961669`）。真机：MRP《神兽传说》直接启动、方向 `w/z/a/d`、确认 `return`/`k`、取消 `y`、软左 `q` 系统菜单、`shift`/F1、触摸点击；Java《植物大战僵尸》《贪吃蛇3》《Pac-Man》启动、方向、确认、取消/软键、数字键、RetroArch 热键与 Java live logger 持久日志确认；`multitouchdemo.jar` fixture 验证 Java 指针计数/坐标（`MPT events=2`，准星 `(360,360)`）。用户数据已恢复/校验（saves 375 文件、`gsscs` 146 文件、`content_history.lpl` `1424324192/8330`、cfg/options 未变），删除本任务新建测试存档与临时 fixture jar，无 RetroArch/请求/临时文件，camera 12、PPS `state:c:none`。测试 `test-q10ctl.py` 165/0、`selfcheck.sh` 59/0/1 skipped、`./build.sh check` PASS、`./build.sh test` `HOST_GATES_PASS`/`QNX_HOST_REGRESSIONS_PASS`/`BASIC_TESTS 19/0`。详见 [`docs/archive/management/Q10-PHASE2-POLICY-INPUT-COMPATIBILITY-20261226.md`](docs/archive/management/Q10-PHASE2-POLICY-INPUT-COMPATIBILITY-20261226.md)。Java 游戏级触摸（PvZ 商店点击无可见变化）、多指/拖动注入、其他内容等未测/受限项见报告。
- **Q10 设备当前状态（2026-12-26 Phase 2 结束）**：已安装 dev BAR `out/releases/build-20261226-134618/RetroArch-BB10-1.3.6.3-ES2-dev-g4d3a700-20261226-134618.bar`（84,053,482 B / SHA256 `d4dcea12...`；app `3575219213/1857130`；appdata cores `vmrp 4109155288/311782`、`nano 220144093/2961669`）；RetroArch 未运行；无启动请求/临时文件；camera 12；PPS `state:c:none`；`retroarch.cfg` `671725410/51449`、`retroarch-core-options.cfg` `2923845768/2959`、`content_history.lpl` 恢复 `1424324192/8330`；saves 375 文件（含 `gsscs` 146 文件）与测试前备份完全一致。
- **近期维护任务摘要（细节/证据/截图见各报告）**：
  - 2026-12-26 **Q10 规范/权限整合与 Phase 2 游戏输入兼容性验证** — **`PASS WITH ISSUES`**（见上方最新任务；Part 1 `4d3a700`、RetroArch `bad00947c`、新 dev BAR `build-20261226-134618`；报告链接见上）。
  - 2026-12-26 **Q10 Phase 1 直接启动、通用触摸点击与异常恢复** — **`PASS WITH ISSUES`**（直接启动加载《神兽传说》+`gsscs`、键盘 `shift`/F1、`click` 确认游戏声音提示、SIGKILL 后再次启动恢复；自动锁屏人工解锁交接；最终加固 BAR 安装，加固版运行时启动当时 `NOT TESTED`；测试 165/0、selfcheck 59/0/1、build check/test PASS；Reviewer 修复后 `ACCEPTED WITH NOTES`）。报告：[`docs/archive/management/Q10-PHASE1-DIRECT-LAUNCH-TOUCH-AUTOMATION-20261226.md`](docs/archive/management/Q10-PHASE1-DIRECT-LAUNCH-TOUCH-AUTOMATION-20261226.md)。
  - 2026-12-26 **Q10 Phase 0 游戏自动化前置验证** — **`PASS WITH ISSUES`**（安装 dev BAR、游戏内 root 截图、修复 `q10ctl key` CAP/SYM 与截图 BGRA 红蓝交换、MRP 自动退出落点为空 Quick Menu 需 backspace 的记录、`live`/`finalize` 完整归档、用户数据恢复与清理；测试 144/0；Reviewer 修复后 `ACCEPTED WITH NOTES`）。报告：[`docs/archive/management/Q10-PHASE0-AUTOMATION-PREREQUISITES-20261226.md`](docs/archive/management/Q10-PHASE0-AUTOMATION-PREREQUISITES-20261226.md)。
  - 2026-12-26 **Q10 原生截图可行性与截图性能优化** — **`COMPLETED`**（PathTrust 根因、原生 `.so` 不采用；`q10ctl` 1.4 raw BGRA 流式 + Host PNG，7 次真机性能 4.42–10.42 s、像素/归档校验；重启清除临时 PathTrust；`q10ctl key` 更新后当时未重跑）。报告：[`docs/archive/management/Q10-NATIVE-SCREENSHOT-OPTIMIZATION-20261226.md`](docs/archive/management/Q10-NATIVE-SCREENSHOT-OPTIMIZATION-20261226.md)。
  - 2026-12-26 **多仓库/worktree 集成、统一版本准备与 Q10 root 截图/按键能力** — **`COMPLETED`**（`q10ctl` 1.3 root libscreen `screenshot`/`key`；系统 `volume-up+volume-down` 注入未触发系统截图；真机 720×720 截图/输入/清理；测试 138/0；Reviewer 两轮 `ACCEPTED WITH NOTES`）。报告：[`docs/archive/management/Q10-ROOT-CAPTURE-INPUT-INTEGRATION-20261226.md`](docs/archive/management/Q10-ROOT-CAPTURE-INPUT-INTEGRATION-20261226.md)。
  - 2026-12-26 **MRP 主动退出自动返回主菜单修复** — **`COMPLETED`**（MRP 最终黑帧后单次 `RETRO_ENVIRONMENT_SHUTDOWN`；Host/ASan/QNX 构建 PASS；真机随后在 Phase 0 验证并记录为空 Quick Menu 落点）。报告：[`docs/archive/management/MRP-AUTO-EXIT-20261226.md`](docs/archive/management/MRP-AUTO-EXIT-20261226.md)。
  - 2026-12-26 **QNX Libretro Logging Backend 审查与 Java live-probe 回调保留修复** — **`COMPLETED`**（Java live logger 双阶段探测保留修复，Host/ASan/QNX 构建 PASS；真机当时 `NOT TESTED`，2026-12-26 Phase 2 已确认 Java live logger 写入设备持久日志）。报告：[`docs/archive/management/QNX-LIBRETRO-LOGGING-REVIEW-20261226.md`](docs/archive/management/QNX-LIBRETRO-LOGGING-REVIEW-20261226.md)。
  - 2026-12-25 **维护成果总保护与源码基线整理** — **`COMPLETED`**（185 项证据核验、独立恢复备份、归属清单；未改源码/未操作 Q10）。报告：[`docs/archive/management/MAINTENANCE-PROTECTION-20261225.md`](docs/archive/management/MAINTENANCE-PROTECTION-20261225.md)。
  - 2026-12-25 **Q10 启动核心闪退修复** — **`COMPLETED`**（MRP `no_game=false` + QNX 输入/空内容列表空指针防护；Host/QNX/真机 PASS，主菜单不再显示“启动核心”，《神兽传说》正常加载/运行/退出无新 core dump）。报告：[`docs/archive/management/Q10-CORE-STARTUP-CRASH-20261225.md`](docs/archive/management/Q10-CORE-STARTUP-CRASH-20261225.md)。
  - 2026-12-25 **Q10 统一日志链路修复** — **`COMPLETED`**（内容重入保留活动 logger + MRP probe 回调生命周期修复；同一日志含菜单/核心/内容/VMRP 退出完整生命周期）。报告：[`docs/archive/management/Q10-UNIFIED-LOG-CHAIN-20261225.md`](docs/archive/management/Q10-UNIFIED-LOG-CHAIN-20261225.md)。
  - 2026-12-25 **Q10 运行时性能采集机制** — **`COMPLETED`**（`q10ctl` 1.2 `live`/`finalize` 两阶段采集与真机归档；后续日志缺口已由统一日志链路修复）。报告：[`docs/archive/management/Q10-RUNTIME-PERF-CAPTURE-20261225.md`](docs/archive/management/Q10-RUNTIME-PERF-CAPTURE-20261225.md)。
  - 2026-12-24 维护：**QNX 生命周期/LFS64**（[`QNX-LIFECYCLE-LFS64-MAINTENANCE-20261224.md`](docs/archive/management/QNX-LIFECYCLE-LFS64-MAINTENANCE-20261224.md)）、**统一日志**（[`UNIFIED-LOGGING-20261224.md`](docs/archive/management/UNIFIED-LOGGING-20261224.md)）、**Agent 治理/OpenCode 优化**（[`AGENT-GOVERNANCE-20261224.md`](docs/archive/management/AGENT-GOVERNANCE-20261224.md)、[`OPENCODE-AGENT-OPTIMIZATION-20261224.md`](docs/archive/management/OPENCODE-AGENT-OPTIMIZATION-20261224.md)）、**Q10CTL 维护/真机只读验收**（[`Q10CTL-MAINTENANCE-20261224.md`](docs/archive/management/Q10CTL-MAINTENANCE-20261224.md)、[`Q10CTL-DEVICE-VALIDATION-20261224.md`](docs/archive/management/Q10CTL-DEVICE-VALIDATION-20261224.md)）— 均 **`COMPLETED`**（维护时真机未测项见各报告）。
- 历史状态与阶段记录：[`docs/archive/management/PROJECT-STATE-HISTORY-20261224.md`](docs/archive/management/PROJECT-STATE-HISTORY-20261224.md)、[`docs/archive/management/TASK_STATE-HISTORY-20261224.md`](docs/archive/management/TASK_STATE-HISTORY-20261224.md)。
- 文档导航：[`docs/INDEX.md`](docs/INDEX.md)。

## 2. 当前维护源码基线（分支级状态）

> 最近本机工作区核验日期：2026-12-26（未自动 fetch 远端）。本表只记录维护分支与状态，不追踪普通文档/治理提交后的实时 Git HEAD；精确验证/维护提交与产物身份见对应报告和证据。任务执行时必须实际读取 `git -C projects/<name>` 状态，不以本表代替。

| 项目 | 当前维护分支 | 状态 |
|---|---|---|
| RetroArch | `projects/retroarch` `bb10-adapt` | 含 M11 + LFS64 默认开启 + QNX 生命周期/输入/核心空内容保护 + 统一日志 + one-shot 启动请求 + QNX 指针计数/触摸映射修复（`bad00947c`，工作区干净，未 push） |
| Java / nano_j2me | `projects/java` `bb10-clean` | 含统一日志合并 + core-info 探测 live Java 日志回调保留修复；本地提交 `186afcc1`（工作区干净，领先 `origin/bb10-clean`，未 push；GitHub 默认分支仍为 `main`） |
| MRP / VMRP | `projects/mrp` `bb10-clean` | 含统一日志合并 + `no_game=false` 启动核心修复 + 主动退出请求 frontend shutdown 修复；本地提交 `bf66fce`（工作区干净，领先 `origin/bb10-clean`，未 push；GitHub 默认分支仍为 `main`） |

- 各子项目为独立 Git 仓库；根仓库不跟踪 `projects/*` 源码、不使用 submodule/gitlink、不固定子项目 commit。
- M11 最终验证身份、正式 BAR payload 来源与历史保留分支见 [`docs/PROJECT-CLOSEOUT.md`](docs/PROJECT-CLOSEOUT.md)、[`docs/archive/management/PROJECT-STATE-HISTORY-20261224.md`](docs/archive/management/PROJECT-STATE-HISTORY-20261224.md) 与 `docs/validation/` 历史证据。
- 历史遗留分支、JIT 实验分支和旧验证 feature 分支按既有归档保留，不得据此重新启动开发。

## 3. 已核实长期技术事实

- **LFS64 与 QNX 前端生命周期**：`LFS64_STATUS=COMPLETE` / `LFS64_DEFAULT=ON` / `LFS64_PLATFORM=BB10_QNX`；`QNX_FRONTEND_LIFECYCLE_STATUS=FIXED`；`SIGABRT_STATUS=NOT_REPRODUCED_AFTER_LIFECYCLE_FIX`（不宣称所有分配器路径已证明安全）。
- **统一日志**：RetroArch 提供 `log_to_file`（默认 `false`）/`log_dir`（BB10 QNX 默认 `<appdata>/logs`）与每次运行独立日志文件；MRP/Java Core 接入 `GET_LOG_INTERFACE`；Q10 运行时日志归档遵循 `Q10-DEVICE-OPERATIONS.md` §10。
- **MRP 自动退出**：MRP Core 在退出最终黑帧后单次发送 `RETRO_ENVIRONMENT_SHUTDOWN`；Q10 真机落点为空 `快捷菜单 (VMRP 1.0)`（一次 `backspace` 回主菜单），该状态机归一化仍为未处理项。
- **MRP 底部状态栏贴图异常**：**`ROOT CAUSE IDENTIFIED / GAME-EXTENSION DEFECT / CLOSED FOR INVESTIGATION`**；游戏扩展自身绘制缺少 `240×256` 视口裁剪，非 MRP 平台通用渲染缺陷，未修源码。报告：[`docs/archive/management/MRP-STALE-PIXELS-INVESTIGATION-20261225.md`](docs/archive/management/MRP-STALE-PIXELS-INVESTIGATION-20261225.md)。
- **Q10 工具**：`q10ctl` 1.7 提供 `status`/`capture`/`collect-logs`/`live`/`finalize`/`screenshot`/`key`/`click`/`swipe`/`drag`/`multitouch`/`launch` 十二个命令（`click`/`swipe`/`drag`/`multitouch` 共享有界 pointer 事件引擎）；root libscreen 截图不触发/不需要系统 Allow；直接启动已验证；输入注入与启动均审计、限次、工具实现游戏无关。操作权限与安全边界见 [`docs/operations/Q10-DEVICE-OPERATIONS.md`](docs/operations/Q10-DEVICE-OPERATIONS.md)。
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

## 6. 授权与操作边界

- 默认保持 `PROJECT-CLOSED / MAINTENANCE-ONLY`；不自动创建新阶段/M13，不自动升级源码基线，不自动制作/发布 BAR。
- **Q10 真机操作唯一权威为 [`docs/operations/Q10-DEVICE-OPERATIONS.md`](docs/operations/Q10-DEVICE-OPERATIONS.md)**：当前任务须明确授权 Q10 真机工作及范围，规范不构成常设授权。授权后按权限分级执行：
  - 常规只读与有界测试自动化（`q10ctl` 只读/截图/启动/输入、测试期应用启停、测试数据备份恢复）在任务授权范围内执行，不再逐条要求开发者/root 权限或手工确认；root libscreen 截图是标准路径，不触发/不需要系统 Allow；直接启动（`launch`）是已验证的标准启动方式。
  - BAR 安装（`install-bar-136.sh` 仅安装；卸载另行确认）、`deploy-136.sh --apply/--restore`、`migrate-content-136.sh --apply`、设备配置/系统安全/权限修改、重启、测试范围外的永久用户数据修改等敏感写操作须当前任务明确点名授权；严重依赖 `Q10_PASSWORD` 的操作按 legacy BarDeploy 限制执行且不记录密码。
  - 始终保留：测试前备份/测试后恢复校验用户数据；输入/启动审计；启动方法每失败场景最多 2 次（第二次须有新证据/修复）、自动异常恢复最多 2 轮、无新证据不重复；锁屏/凭据/真实系统安全确认/未知界面停止并人工交接；工具实现游戏无关、禁止单游戏硬编码；禁止无界循环与通用无界 UI 自动化。
- `deploy-136.sh --check` 为默认只读；不使用 `Q10_SKIP_RUNNING_CHECK=1` 绕过保护。
- Git `commit`/`push`/`fetch`/`merge`/`rebase`/`tag` 等均须当前任务明确授权；未经授权不得 push、强推、改远端或创建 Tag。
- 保护路径（不修改、不迁移）：`q10-root/`、`Games/`、`.upstream-git/`、`.opencode/`、受保护 `ra136-adapt` 子树。
- 独立 `projects/*` 源码：根文档/构建任务不得代改；仅在当前任务明确授权且遵守该子仓库规则（含 `.noai` 等禁止性约束）时，由该子仓库端到端修改与提交。

## 7. 历史、结项与证据入口

- 完整历史状态归档：[`docs/archive/management/PROJECT-STATE-HISTORY-20261224.md`](docs/archive/management/PROJECT-STATE-HISTORY-20261224.md)
- 历史阶段交接归档（原 `TASK_STATE.md`）：[`docs/archive/management/TASK_STATE-HISTORY-20261224.md`](docs/archive/management/TASK_STATE-HISTORY-20261224.md)
- M12 最终结项报告（历史）：[`docs/PROJECT-CLOSEOUT.md`](docs/PROJECT-CLOSEOUT.md)（当前状态以本文件为准）
- 2026-12-23 最终维护收尾：[`docs/archive/management/FINAL-MAINTENANCE-CLOSEOUT-20261223.md`](docs/archive/management/FINAL-MAINTENANCE-CLOSEOUT-20261223.md)
- 2026-12-24–26 维护报告：[`docs/INDEX.md`](docs/INDEX.md) “近期维护与历史归档”登记；包括 QNX-LIFECYCLE-LFS64-MAINTENANCE-20261224、UNIFIED-LOGGING-20261224、AGENT-GOVERNANCE-20261224、OPENCODE-AGENT-OPTIMIZATION-20261224、Q10CTL-MAINTENANCE-20261224、Q10CTL-DEVICE-VALIDATION-20261224、Q10-RUNTIME-PERF-CAPTURE-20261225、Q10-UNIFIED-LOG-CHAIN-20261225、Q10-CORE-STARTUP-CRASH-20261225、MAINTENANCE-PROTECTION-20261225、QNX-LIBRETRO-LOGGING-REVIEW-20261226、MRP-AUTO-EXIT-20261226、Q10-ROOT-CAPTURE-INPUT-INTEGRATION-20261226、Q10-NATIVE-SCREENSHOT-OPTIMIZATION-20261226、Q10-PHASE0-AUTOMATION-PREREQUISITES-20261226、Q10-PHASE1-DIRECT-LAUNCH-TOUCH-AUTOMATION-20261226、Q10-PHASE2-POLICY-INPUT-COMPATIBILITY-20261226。
- 验证证据：`artifacts/validation/`（M8–M11 等）；已验证核心：`artifacts/cores/`。
- 历史 RC 用户版发布说明：[`docs/archive/releases/RELEASE-NOTES-1.3.6.3-ES2.md`](docs/archive/releases/RELEASE-NOTES-1.3.6.3-ES2.md)
