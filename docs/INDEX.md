# BB10 project documentation index

仓库入口：`https://github.com/biglorange/retroarch_bbos10_adapt`。

当前项目状态唯一权威来源：[`../PROJECT-STATE.md`](../PROJECT-STATE.md)（`PROJECT-CLOSED / MAINTENANCE-ONLY`，M11 `FROZEN / COMPLETED`，不创建 M13）。历史文档只作参考，不代表当前状态。

## 入口与当前状态

- [`../README.md`](../README.md) — 项目介绍、组件、快速开始与导航。
- [`../PROJECT-STATE.md`](../PROJECT-STATE.md) — **唯一权威当前状态**（当前维护源码基线、2026-12-24/26 维护事实、正式 BAR、遗留分类、授权边界、历史入口）。
- [`../AGENTS.md`](../AGENTS.md) — Agent 必读入口与操作规则摘要。
- [`operations/AGENT-POLICY.md`](operations/AGENT-POLICY.md) — Agent 详细策略（任务生命周期、文档治理、版本引用、运行时参数、模型/成本、证据式调试、验证、报告、授权）。
- [`operations/Q10-DEVICE-OPERATIONS.md`](operations/Q10-DEVICE-OPERATIONS.md) — **Q10 真机操作规范（涉及 Q10 前强制阅读）**：人机边界、禁止自动打开游戏、系统/截图授权、人工交接、工具真实能力。
- [`../tools/deploy/README-q10ctl.md`](../tools/deploy/README-q10ctl.md) — `q10ctl` CLI 说明与限制（只读三命令；无 launch/输入/可靠截图）。

## 当前项目文档（结构与构建）

- [`PROJECT-STRUCTURE.md`](PROJECT-STRUCTURE.md) — 根/独立项目仓库布局与边界。
- [`BUILD-AND-VALIDATION.md`](BUILD-AND-VALIDATION.md) — 一键构建、构建顺序、BAR 打包、验证入口。
- [`BUILD-ENVIRONMENT.md`](BUILD-ENVIRONMENT.md) — 锁定工具链、环境变量、setup/check（被工具链清单引用，路径固定）。
- [`TOOLCHAIN-REFERENCE.md`](TOOLCHAIN-REFERENCE.md) — `tools/build/env/toolchain-manifest.json` 人类可读视图。
- [`REPOSITORY-MANAGEMENT.md`](REPOSITORY-MANAGEMENT.md) — 根与独立仓库模型、分支、远端、备份。
- [`RECOVERY.md`](RECOVERY.md) — 恢复流程与外部备份/远端处理（被工具链清单引用，路径固定）。
- [`PROJECT-CLOSEOUT.md`](PROJECT-CLOSEOUT.md) — M12 最终结项报告（历史快照；当前状态以 `../PROJECT-STATE.md` 为准；含 12-23/12-24 维护后记）。

## 近期维护与历史归档

- [`archive/management/PROJECT-STATE-HISTORY-20261224.md`](archive/management/PROJECT-STATE-HISTORY-20261224.md) — 原根 `PROJECT-STATE.md` 完整历史原文归档（2026-12-24 前全部维护/阶段记录；非当前权威状态）。
- [`archive/management/TASK_STATE-HISTORY-20261224.md`](archive/management/TASK_STATE-HISTORY-20261224.md) — 原根 `TASK_STATE.md` 完整历史交接记录归档（根目录已不再保留独立 TASK_STATE）。
- [`archive/management/FINAL-MAINTENANCE-CLOSEOUT-20261223.md`](archive/management/FINAL-MAINTENANCE-CLOSEOUT-20261223.md) — 2026-12-23 最终维护收尾报告：四仓库发布基线、JIT 实验审计、灾备入口、变更/安全审计。
- [`archive/management/QNX-LIFECYCLE-LFS64-MAINTENANCE-20261224.md`](archive/management/QNX-LIFECYCLE-LFS64-MAINTENANCE-20261224.md) — 2026-12-24 维护：LFS64 默认开启、QNX 前端生命周期修复与回归门禁、Q10 最小人工验证。
- [`archive/management/UNIFIED-LOGGING-20261224.md`](archive/management/UNIFIED-LOGGING-20261224.md) — 2026-12-24 维护补丁：RetroArch 文件日志 + Java/MRP `GET_LOG_INTERFACE` 统一日志、Host/QNX 验证与本地提交。
- [`archive/management/DEVELOPMENT-GOVERNANCE-20261224.md`](archive/management/DEVELOPMENT-GOVERNANCE-20261224.md) — 2026-12-24 跨仓库治理规范：任务生命周期、文档治理、版本引用/参数配置规则、子仓库规则继承、q10ctl 只读盘点与下一项任务计划。
- [`archive/management/Q10CTL-MAINTENANCE-20261224.md`](archive/management/Q10CTL-MAINTENANCE-20261224.md) — 2026-12-24 Q10CTL 维护：当前 1.3.6.3 profile、动态 core 期望、日志只读发现、`DEVICE_TMP` 清理、显式 BAR 校验、build-cycle run 关联、离线测试与审查记录（Q10 真机 `NOT TESTED`）。
- [`archive/management/QNX-LIBRETRO-LOGGING-REVIEW-20261226.md`](archive/management/QNX-LIBRETRO-LOGGING-REVIEW-20261226.md) — 2026-12-26 QNX Libretro Logging Backend 兼容性审查：确认 Java live-probe 回调丢失缺陷与最小修复、真实双阶段探测回归、Host/ASan/QNX 构建与 MRP/RetroArch 复核、mGBA bridge 对照及残余风险（Q10 真机 `NOT TESTED`）。
- [`archive/management/MRP-STALE-PIXELS-INVESTIGATION-20261225.md`](archive/management/MRP-STALE-PIXELS-INVESTIGATION-20261225.md) — 2026-12-25/26 MRP 底部状态栏异常只读调查（已结案）：初版记录口述印象、host/guest 刷新与 `video_buffer` 分析；2026-12-26 通过 Q10 截图/文件同一性、host 复现与 guest 写入/脏矩形追踪确认根因为游戏扩展自身地图/对象绘制路径缺少 `240×256` 视口裁剪，blitter 仅按 `240×320` 整屏裁剪导致 tile/对象覆盖状态栏背景；归类为游戏扩展绘制逻辑缺陷，不归类为 MRP 平台通用渲染缺陷，未修源码/设备，状态 `ROOT CAUSE IDENTIFIED / GAME-EXTENSION DEFECT / CLOSED FOR INVESTIGATION`。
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
