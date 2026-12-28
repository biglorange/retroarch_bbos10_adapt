# BB10 project documentation index

仓库入口：`https://github.com/biglorange/retroarch_bbos10_adapt`。

当前项目状态唯一权威来源：[`../PROJECT-STATE.md`](../PROJECT-STATE.md)（`PROJECT-CLOSED / MAINTENANCE-ONLY`，M11 `FROZEN / COMPLETED`，不创建 M13）。历史文档只作参考，不代表当前状态。

**加载属性说明**：本文件是导航工具，路径明确时不必为形式全文读取。`必读` 指根仓库任务 L0 默认读取；`条件` 指按任务/操作满足时读取；`L2` 指深入排障/调查时按需读取；`按需` 指需要参考时读取。加载层级与长期治理规则见 [`../AGENTS.md`](../AGENTS.md) 与 [`operations/AGENT-POLICY.md`](operations/AGENT-POLICY.md) §15。本索引不复制政策、技术说明或历史过程。

## 入口与当前状态

| 路径 | 用途 | 场景 | 加载 |
|---|---|---|---|
| [`../README.md`](../README.md) | 项目介绍、组件、快速开始与导航 | 初次了解/外部入口 | 按需 |
| [`../PROJECT-STATE.md`](../PROJECT-STATE.md) | **唯一权威当前状态**（状态、基线、M11 正式 BAR、遗留分类、授权摘要、报告索引） | 所有根仓库任务 | 必读 |
| [`../AGENTS.md`](../AGENTS.md) | Agent 入口、L0/L1/L2 加载表与核心硬约束 | 所有根仓库任务 | 必读 |
| [`operations/AGENT-POLICY.md`](operations/AGENT-POLICY.md) | 长期治理唯一权威：L0 Universal Core、证据/验证/审查、任务生命周期、文档治理与上下文恢复 §15、版本/配置/缺工具/临时文件/通用性能采集 §14 | 所有根仓库任务（L0）+ 按章节 L1 | 必读（L0 章节）+ 按章节 |

## 操作与工具规范（L1 / 条件加载）

| 路径 | 用途 | 场景 | 加载 |
|---|---|---|---|
| [`operations/Q10-DEVICE-OPERATIONS.md`](operations/Q10-DEVICE-OPERATIONS.md) | **Q10 真机操作/权限/安全/数据保护/停止交接唯一权威**；含 §0 条件加载矩阵与 §10 Q10 运行时性能采集专项 | 任何 Q10 真机操作前按 §0 加载适用章节；Q10 源码任务不默认加载 | 条件（按 §0 章节） |
| [`../tools/deploy/README-q10ctl.md`](../tools/deploy/README-q10ctl.md) | `q10ctl` 1.10 CLI 技术手册（命令、参数、状态机、实现、退出码、当前验证结论） | 使用/排障 `q10ctl` 时按功能标题读取 | 条件（按功能章节） |

## 当前项目文档（结构与构建）

| 路径 | 用途 | 场景 | 加载 |
|---|---|---|---|
| [`PROJECT-STRUCTURE.md`](PROJECT-STRUCTURE.md) | 根/独立项目仓库布局与边界 | 仓库结构/边界确认 | 按需 |
| [`BUILD-AND-VALIDATION.md`](BUILD-AND-VALIDATION.md) | 一键构建、构建顺序、BAR 打包、验证入口 | 构建/验证任务 | 条件 |
| [`BUILD-ENVIRONMENT.md`](BUILD-ENVIRONMENT.md) | 锁定工具链、环境变量、setup/check（被工具链清单引用，路径固定） | 工具链/构建环境 | 条件 |
| [`TOOLCHAIN-REFERENCE.md`](TOOLCHAIN-REFERENCE.md) | `tools/build/env/toolchain-manifest.json` 人类可读视图 | 工具链参考 | 按需 |
| [`REPOSITORY-MANAGEMENT.md`](REPOSITORY-MANAGEMENT.md) | 根与独立仓库模型、分支、远端、备份 | Git/仓库维护 | 条件 |
| [`RECOVERY.md`](RECOVERY.md) | 恢复流程与外部备份/远端处理（被工具链清单引用，路径固定） | 恢复/灾备 | 条件 |
| [`PROJECT-CLOSEOUT.md`](PROJECT-CLOSEOUT.md) | M12 最终结项报告（历史快照；当前状态以 `../PROJECT-STATE.md` 为准） | 历史结项参考 | L2 |

## 近期维护与历史归档

维护报告保存任务过程、证据、测试结果、审查与结论；状态文件不复制其内容。按需读取对应报告，不默认全文加载全部归档。

| 路径 | 用途/主题 | 状态 | 加载 |
|---|---|---|---|
| [`archive/management/Q10-HOST-SCREENSHOT-IMAGE-OPTIMIZATION-20261228.md`](archive/management/Q10-HOST-SCREENSHOT-IMAGE-OPTIMIZATION-20261228.md) | q10ctl Host 截图 metadata 校验/转换、无损原图与 Agent lossless WebP 优化、OpenCode `read` 收图 | `PASS WITH ISSUES` | 条件/L2 |
| [`archive/management/Q10-DEV-BAR-INSTALL-20261228.md`](archive/management/Q10-DEV-BAR-INSTALL-20261228.md) | 当前源码 dev BAR 构建、Q10 安装前备份、安装与核验 | `PASS` | 条件 |
| [`archive/management/DOCUMENTATION-GOVERNANCE-20261227.md`](archive/management/DOCUMENTATION-GOVERNANCE-20261227.md) | 2026-12-27 专项文档治理 v2.2：审计矩阵、调整映射、前后度量、L0/L1/L2 与验收 | 本次治理唯一正式报告 | 按需 |
| [`archive/management/Q10-JAVA-PRESENT-COMPATIBILITY-STABILITY-20261227.md`](archive/management/Q10-JAVA-PRESENT-COMPATIBILITY-STABILITY-20261227.md) | Q10 Java 优化后生产核心跨标题兼容性、长 soak、生产核心验收 | `PASS WITH ISSUES` | 条件 |
| [`archive/management/Q10-JAVA-PERFORMANCE-OPTIMIZATION-20261227.md`](archive/management/Q10-JAVA-PERFORMANCE-OPTIMIZATION-20261227.md) | Q10 Java 核心 HD 转换/直接 Canvas 呈现优化 | `PASS WITH ISSUES` | 条件 |
| [`archive/management/Q10-JAVA-CPU-PROFILE-JIT-20261227.md`](archive/management/Q10-JAVA-CPU-PROFILE-JIT-20261227.md) | Q10 Java CPU profile 与 ARMv7 JIT 评估 | `PASS WITH ISSUES` | L2 |
| [`archive/management/Q10-BENCHMARK-PERFORMANCE-20261227.md`](archive/management/Q10-BENCHMARK-PERFORMANCE-20261227.md) | Q10 基准性能、实际游玩与优化评估 | `PASS WITH ISSUES` | 条件 |
| [`archive/management/Q10-REMOTE-AUTOMATION-KEEP-AWAKE-20261226.md`](archive/management/Q10-REMOTE-AUTOMATION-KEEP-AWAKE-20261226.md) | `q10ctl` 1.9 `session`、后台 keep-awake、live 指标 | `PASS`（工具） | 条件 |
| [`archive/management/Q10-KEEP-AWAKE-SECURITY-TIMER-RESET-20261226.md`](archive/management/Q10-KEEP-AWAKE-SECURITY-TIMER-RESET-20261226.md) | `q10ctl` 1.8 有界运行期 keep-awake | `PASS` | 条件 |
| [`archive/management/Q10-PHASE3-INPUT-STATE-RELIABILITY-20261226.md`](archive/management/Q10-PHASE3-INPUT-STATE-RELIABILITY-20261226.md) | 触摸引擎/swipe/drag/multitouch、退出菜单归一化、无凭据上滑解锁与密码锁屏结论、输入兼容性记录 | `PASS WITH ISSUES` | 条件/L2 |
| [`archive/management/Q10-PHASE2-POLICY-INPUT-COMPATIBILITY-20261226.md`](archive/management/Q10-PHASE2-POLICY-INPUT-COMPATIBILITY-20261226.md) | Q10 权限整合、游戏输入兼容性、pointer/touch 修复 | `PASS WITH ISSUES` | 条件/L2 |
| [`archive/management/Q10-PHASE1-DIRECT-LAUNCH-TOUCH-AUTOMATION-20261226.md`](archive/management/Q10-PHASE1-DIRECT-LAUNCH-TOUCH-AUTOMATION-20261226.md) | 直接启动、通用触摸 click、异常恢复 | `PASS WITH ISSUES` | 条件 |
| [`archive/management/Q10-PHASE0-AUTOMATION-PREREQUISITES-20261226.md`](archive/management/Q10-PHASE0-AUTOMATION-PREREQUISITES-20261226.md) | 游戏自动化前置验证、root 截图/key 修复 | `PASS WITH ISSUES` | 条件 |
| [`archive/management/Q10-NATIVE-SCREENSHOT-OPTIMIZATION-20261226.md`](archive/management/Q10-NATIVE-SCREENSHOT-OPTIMIZATION-20261226.md) | 原生截图可行性/PathTrust 研究、raw BGRA 流式截图优化 | `COMPLETED` | L2 |
| [`archive/management/Q10-ROOT-CAPTURE-INPUT-INTEGRATION-20261226.md`](archive/management/Q10-ROOT-CAPTURE-INPUT-INTEGRATION-20261226.md) | root libscreen 截图/按键集成与截图方式比较 | `COMPLETED` | L2 |
| [`archive/management/MRP-AUTO-EXIT-20261226.md`](archive/management/MRP-AUTO-EXIT-20261226.md) | MRP 主动退出自动返回主菜单修复 | `COMPLETED` | 条件 |
| [`archive/management/QNX-LIBRETRO-LOGGING-REVIEW-20261226.md`](archive/management/QNX-LIBRETRO-LOGGING-REVIEW-20261226.md) | Java live-probe 回调保留修复 | `COMPLETED` | 条件 |
| [`archive/management/MRP-STALE-PIXELS-INVESTIGATION-20261225.md`](archive/management/MRP-STALE-PIXELS-INVESTIGATION-20261225.md) | MRP 状态栏贴图异常只读调查 | `GAME-EXTENSION DEFECT / CLOSED` | L2 |
| [`archive/management/MAINTENANCE-PROTECTION-20261225.md`](archive/management/MAINTENANCE-PROTECTION-20261225.md) | 维护成果总保护与源码基线整理 | `COMPLETED` | L2 |
| [`archive/management/Q10-CORE-STARTUP-CRASH-20261225.md`](archive/management/Q10-CORE-STARTUP-CRASH-20261225.md) | Q10 启动核心闪退修复 | `COMPLETED` | L2 |
| [`archive/management/Q10-UNIFIED-LOG-CHAIN-20261225.md`](archive/management/Q10-UNIFIED-LOG-CHAIN-20261225.md) | Q10 统一日志链路修复 | `COMPLETED` | L2 |
| [`archive/management/Q10-RUNTIME-PERF-CAPTURE-20261225.md`](archive/management/Q10-RUNTIME-PERF-CAPTURE-20261225.md) | `q10ctl live`/`finalize` 运行时性能采集机制 | `COMPLETED` | 条件/L2 |
| [`archive/management/QNX-LIFECYCLE-LFS64-MAINTENANCE-20261224.md`](archive/management/QNX-LIFECYCLE-LFS64-MAINTENANCE-20261224.md) | LFS64 默认开启、QNX 前端生命周期修复 | `COMPLETED` | L2 |
| [`archive/management/UNIFIED-LOGGING-20261224.md`](archive/management/UNIFIED-LOGGING-20261224.md) | RetroArch 文件日志 + Java/MRP 统一日志 | `COMPLETED` | L2 |
| [`archive/management/DEVELOPMENT-GOVERNANCE-20261224.md`](archive/management/DEVELOPMENT-GOVERNANCE-20261224.md) | 跨仓库治理规范历史记录 | `COMPLETED` | L2 |
| [`archive/management/Q10CTL-MAINTENANCE-20261224.md`](archive/management/Q10CTL-MAINTENANCE-20261224.md) | Q10CTL 维护（profile、core 期望、日志发现等） | `COMPLETED` | L2 |
| [`archive/management/Q10CTL-DEVICE-VALIDATION-20261224.md`](archive/management/Q10CTL-DEVICE-VALIDATION-20261224.md) | Q10CTL 1.3.6.3 真机只读验收 | `PASS WITH ISSUES` | L2 |
| [`archive/management/AGENT-GOVERNANCE-20261224.md`](archive/management/AGENT-GOVERNANCE-20261224.md) | Agent 治理历史记录 | `COMPLETED` | L2 |
| [`archive/management/OPENCODE-AGENT-OPTIMIZATION-20261224.md`](archive/management/OPENCODE-AGENT-OPTIMIZATION-20261224.md) | OpenCode Agent 优化历史记录 | `COMPLETED` | L2 |
| [`archive/management/PROJECT-STATE-HISTORY-20261224.md`](archive/management/PROJECT-STATE-HISTORY-20261224.md) | 原根 `PROJECT-STATE.md` 完整历史原文 | 历史归档 | L2 |
| [`archive/management/TASK_STATE-HISTORY-20261224.md`](archive/management/TASK_STATE-HISTORY-20261224.md) | 原根 `TASK_STATE.md` 完整历史交接记录 | 历史归档 | L2 |
| [`archive/management/FINAL-MAINTENANCE-CLOSEOUT-20261223.md`](archive/management/FINAL-MAINTENANCE-CLOSEOUT-20261223.md) | 2026-12-23 最终维护收尾 | 历史归档 | L2 |
| [`archive/management/BB10-DEVELOPMENT-WORKFLOW-HISTORICAL.md`](archive/management/BB10-DEVELOPMENT-WORKFLOW-HISTORICAL.md) | consolidation 前开发工作流历史参考 | 历史归档 | L2 |
| [`archive/management/MIGRATION_HANDOFF.md`](archive/management/MIGRATION_HANDOFF.md) | 2026-12-06 迁移阶段交接历史记录 | 历史归档 | L2 |
| [`archive/management/COST-PLAN-20261208.md`](archive/management/COST-PLAN-20261208.md) / [`LOCAL-ENVIRONMENT-CHANGES.md`](archive/management/LOCAL-ENVIRONMENT-CHANGES.md) | 历史成本计划与本机环境变更记录 | 历史归档 | L2 |
| [`archive/releases/RELEASE-NOTES-1.3.6.3-ES2.md`](archive/releases/RELEASE-NOTES-1.3.6.3-ES2.md) | 2026-12-07/10 历史 RC 用户版发布说明 | 历史归档 | L2 |
| [`archive/agents/`](archive/agents/) | 历史 AGENTS 版本/候选/审查记录 | 历史归档 | L2 |
| [`archive/research/`](archive/research/) | 研究资料与历史日志 | 历史归档 | L2 |

## Architecture and technical references

| 路径 | 用途 | 加载 |
|---|---|---|
| [`architecture/BAR-PACKAGING.md`](architecture/BAR-PACKAGING.md) | 打包/部署技术参考（历史） | L2 |
| [`architecture/KNOWN-ISSUES.md`](architecture/KNOWN-ISSUES.md) | 历史已知问题与限制 | L2 |
| [`architecture/source-inventory.md`](architecture/source-inventory.md) | 历史源码清单与边界 | L2 |
| [`architecture/README.md`](architecture/README.md) | 历史 ra136-adapt README | L2 |
| [`architecture/TOOL-OUTPUT.md`](architecture/TOOL-OUTPUT.md) | 工具输出策略参考 | L2 |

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
