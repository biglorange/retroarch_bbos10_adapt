# PROJECT-STATE — BB10 RetroArch 1.3.6.3-ES2

**唯一权威当前状态入口。** 每次新会话或维护任务开始前先读本文件；完整历史记录已归档，不在本文件重复维护。

## 1. 当前状态

- 项目状态：**`PROJECT-CLOSED / MAINTENANCE-ONLY`**。
- 最终验证基线：**M11 `FROZEN / COMPLETED`**；M12 最终归档与结项已完成。
- 当前没有自动执行中的开发任务，不创建 M13；仅在用户明确授权的新维护任务中继续。
- 最近只读调查任务（**`ROOT CAUSE IDENTIFIED / GAME-EXTENSION DEFECT / CLOSED FOR INVESTIGATION`**，2026-12-26；不改变项目结项状态）：**MRP 底部状态栏贴图/背景异常只读调查**。初版（2026-12-25）记录用户口述印象并分析 host/guest 刷新与 `video_buffer`；后续经授权提取 Q10 最近 12 张截图与相关文件、在主机使用同一 runtime/游戏/core 确定性复现，并通过 guest 像素写入、`DrawRect` 调用、dirty tile 监视与 `0x320a94` 脏矩形追踪确认：游戏扩展地图/对象绘制路径缺少 `240×256` 地图视口裁剪，地图渲染器 `0x31d268` 的额外底行 tile（`y=256..271`）和底部对象精灵直接写入 `mr_screenBuf`，而其自带 blitter `0x32fe90` 仅按 `mr_getScreenInfo()` 的 `240×320` 整屏裁剪，覆盖状态栏背景（`0x3186`）；状态栏背景仅在 `[r11+0x26]` 条件满足时重绘（复现 frame 1125/1150），HP/MP/DM 条与图标每帧在上层重绘，故出现底板被世界像素覆盖而条/图标仍可见。归类：**游戏扩展自身绘制逻辑缺陷，非 MRP 平台通用渲染缺陷**；原始 Mythroad 是否另有裁剪语义及 VMRP 是否存在兼容性差异为 `UNVERIFIED`。未实施修复、未修改源码/配置/测试/runtime，未提交/推送，M11 正式 BAR 与历史报告未改；诊断产物仅在忽略目录 `.work/q10-stale-pixels/`。详见 [`docs/archive/management/MRP-STALE-PIXELS-INVESTIGATION-20261225.md`](docs/archive/management/MRP-STALE-PIXELS-INVESTIGATION-20261225.md) §10。
- 最近维护任务（**`COMPLETED`**，2026-12-26，Q10 真机 **`NOT TESTED`**）：**QNX Libretro Logging Backend 兼容性审查与 Java live-probe 回调保留修复**；逐项审查 `RETRO_ENVIRONMENT_GET_LOG_INTERFACE`、回调注册/使用/重入/释放、QNX 持久化文件日志后端资源、等级映射/空指针/异常路径、详细日志关闭开销并与上游 mGBA logger bridge 对照。确认前序维护留作未测的 Java Core 缺陷：RetroArch core-info 探测对 live core 两次调用 `retro_set_environment()`（临时探测 env + `ignore_environment_cb` 真实 env 均拒绝 `GET_LOG_INTERFACE`）时，`lr_refresh_log_callback()` 先清空 `log_cb` 且无法恢复，live Java 日志永久回退 stderr。修复为仅在查询成功且非空时更新 `s->log_cb`，`retro_init()` 显式先清空再刷新、`retro_deinit()` 继续清空；新增真实双阶段探测回归。修复前定向测试 FAIL（17 checks, 1 failed），修复后 Java Host/ASan `17/17`、`ctest`、mock frontend 矩阵 `21 passed`、QNX 交叉构建 PASS，MRP log 22/22、bridge lifecycle 3 周期与 RetroArch QNX host regressions（47/47 + 48/48 + 14/14）复核 PASS；未覆盖 `out/cores`、未安装/操作 Q10、已完成本地提交（Java `186afcc1`、root `6266bee`）、未 push。详见 [`docs/archive/management/QNX-LIBRETRO-LOGGING-REVIEW-20261226.md`](docs/archive/management/QNX-LIBRETRO-LOGGING-REVIEW-20261226.md)。
- 2026-12-24 维护任务（**`COMPLETED`**，2026-12-24 本地维护；Q10 真机 **`NOT TESTED`**）：**Q10CTL 运行参数、版本识别与过时硬编码清理**。报告与证据见 [`docs/archive/management/Q10CTL-MAINTENANCE-20261224.md`](docs/archive/management/Q10CTL-MAINTENANCE-20261224.md)。
- 历史状态与阶段记录：[`docs/archive/management/PROJECT-STATE-HISTORY-20261224.md`](docs/archive/management/PROJECT-STATE-HISTORY-20261224.md)。
- 文档导航：[`docs/INDEX.md`](docs/INDEX.md)。

## 2. 当前维护源码基线（分支级状态）

> 最近本机工作区核验日期：2026-12-26（未自动 fetch 远端）。本表只记录维护分支与状态，不追踪普通文档/治理提交后的实时 Git HEAD；精确验证/维护提交与产物身份见对应历史维护报告和验证证据。任务执行时必须实际读取 `git -C projects/<name>` 状态，不以本表代替。

| 项目 | 当前维护分支 | 状态 |
|---|---|---|
| RetroArch | `projects/retroarch` `bb10-adapt` | 含 M11 + LFS64 默认开启 + QNX 生命周期修复 + 统一日志合并；统一日志合并为本地未 push 提交，后续文档/规则提交可继续推进分支 |
| Java / nano_j2me | `projects/java` `bb10-clean` | 含统一日志合并 + core-info 探测 live Java 日志回调保留修复；本地领先 `origin/bb10-clean`，未 push；GitHub 默认分支仍为 `main` |
| MRP / VMRP | `projects/mrp` `bb10-clean` | 含统一日志合并；本地领先 `origin/bb10-clean`，未 push；GitHub 默认分支仍为 `main` |

- 各子项目为独立 Git 仓库；根仓库不跟踪 `projects/*` 源码、不使用 submodule/gitlink、不固定子项目 commit。
- M11 最终验证身份、正式 BAR payload 来源与历史保留分支见 [`docs/PROJECT-CLOSEOUT.md`](docs/PROJECT-CLOSEOUT.md)、[`docs/archive/management/PROJECT-STATE-HISTORY-20261224.md`](docs/archive/management/PROJECT-STATE-HISTORY-20261224.md) 与 `docs/validation/` 历史证据。
- 历史遗留分支、JIT 实验分支和旧验证 feature 分支按既有归档保留，不得据此重新启动开发。

## 3. 2026-12-24/26 维护事实

- **QNX Libretro Logging Backend 兼容性审查与 Java live-probe 修复（2026-12-26）**：**`PASS — JAVA LIVE-PROBE LOGGER RETENTION FIXED; COMPATIBILITY REVIEW COMPLETE`**（Q10 真机 `NOT TESTED`）。确认真实双阶段 core-info 探测会清空 Java live logger，最小修复 `nj_port_libretro.c` 成功查询才更新 `log_cb`、`retro_init` 先清后查、`retro_deinit` 清理；测试新增 probe/gated env 回归。Host 普通/ASan `17/17`、ctest、frontend 矩阵 21/21、QNX Java 交叉构建 PASS（2,961,669 B / SHA256 `b1006f8830025b03a752c4e7ba6080efd57595ad3bfdf45fce2bcfc5c96a1a81` / cksum `220144093`，输出在 `.work/java-log-review/qnx-out`，未覆盖 `out/cores`）；MRP log 22/22、bridge lifecycle 3 周期、RetroArch QNX host regressions（logging 47/47 + QNX 48/48 + config 14/14）复核 PASS；未安装/操作 Q10、未 commit/push、未改 M11 基线/历史证据。报告：[`docs/archive/management/QNX-LIBRETRO-LOGGING-REVIEW-20261226.md`](docs/archive/management/QNX-LIBRETRO-LOGGING-REVIEW-20261226.md)。

- **LFS64 与 QNX 前端生命周期**：`LFS64_STATUS=COMPLETE` / `LFS64_DEFAULT=ON` / `LFS64_PLATFORM=BB10_QNX`；`QNX_FRONTEND_LIFECYCLE_STATUS=FIXED`；Host/ASan/UBSan/QNX build gates PASS；Q10 最小人工验证 PASS（Java `植物大战僵尸_240x320_中文版`、MRP `神兽传说1-前篇`）；`SIGABRT_STATUS=NOT_REPRODUCED_AFTER_LIFECYCLE_FIX`（不宣称所有分配器路径已证明安全）。报告：[`docs/archive/management/QNX-LIFECYCLE-LFS64-MAINTENANCE-20261224.md`](docs/archive/management/QNX-LIFECYCLE-LFS64-MAINTENANCE-20261224.md)。
- **统一日志链路**：RetroArch 新增 `log_to_file`（默认 `false`）/`log_dir`（BB10 QNX 默认 `<appdata>/logs`）与每次运行独立日志文件；Java/MRP Core 接入 `RETRO_ENVIRONMENT_GET_LOG_INTERFACE`。Host 回归与 QNX 构建 PASS；仅本地提交/合并，未 push、未制作 BAR、未操作 Q10。报告：[`docs/archive/management/UNIFIED-LOGGING-20261224.md`](docs/archive/management/UNIFIED-LOGGING-20261224.md)。
- **Q10CTL 维护（2026-12-24）**：默认 profile 更新为 `retroarch-1.3.6.3`（完整应用 ID `com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas`），旧 1.0.2 仅非默认 legacy reference；core 期望由本地 `artifacts/cores/vmrp_libretro_qnx.so` 动态计算，日志只读发现 `<appdata>/logs`（优先最新 `retroarch-*.log`，legacy `log` fallback）；`DEVICE_TMP` 删除；`install-bar-136.sh` 显式 BAR + manifest 校验 fail closed；`build-cycle.sh` 使用 `tools/deploy/q10ctl` 并绑定本次 run；`deploy-136.sh` UID/GID 注释校正；离线测试 PASS，Q10 真机 `NOT TESTED`。报告：[`docs/archive/management/Q10CTL-MAINTENANCE-20261224.md`](docs/archive/management/Q10CTL-MAINTENANCE-20261224.md)。
- `Q10_GT_2GIB_ROM_TEST=LEGACY_DEFERRED_NOT_REQUIRED`。

## 4. 正式发布基线（M11，唯一正式 BAR）

- 本地正式 BAR：`out/releases/m11-20261223/RetroArch.bar`（84,046,266 B，SHA256 `9b1063953f5a5c5e0026a8558dc0684bc7b01ee084ad9dcf022da544e2443ddf`）。
- `com.RetroArch`（Package-Id `gYABgCVlRf6IPt9rEjoC-3ISxas`，完整应用 ID `com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas`），version `1.3.6.3`，`Application-Development-Mode: false`。
- 发布方式：已验证的 **unsigned release-mode sideload**；BlackBerry 官方签名服务永久不可用（`OFFICIAL_SIGNING_UNAVAILABLE_PERMANENTLY`），不再作为待办或阻断项，也不得重新调查签名服务/修改证书密钥。
- 该正式 BAR 的 payload 来自 M11 验证提交（见第 2 节），**不是 2026-12-24 维护 HEAD 的构建产物**；2026-12-24 测试 BAR 不是正式 BAR。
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
- **Q10 真机操作必须遵守 [`docs/operations/Q10-DEVICE-OPERATIONS.md`](docs/operations/Q10-DEVICE-OPERATIONS.md)**：默认只读；禁止自动打开游戏、自动处理系统授权或截图授权、无限重试 RetroArch 启动；每次设备读写/安装/启动仍需当前任务显式授权。
- `deploy-136.sh --check` 为默认只读；`--apply`/`--restore`、BAR 安装、`migrate-content-136.sh --apply` 及任何设备写入须显式用户授权。
- Git `commit`/`push`/`fetch`/`merge`/`rebase`/`tag` 等均须当前任务明确授权；未经授权不得 push、强推、改远端或创建 Tag。
- 保护路径（不修改、不迁移）：`q10-root/`、`Games/`、`.upstream-git/`、`.opencode/`、受保护 `ra136-adapt` 子树。
- 独立 `projects/*` 源码：根文档/构建任务不得代改；仅在当前任务明确授权且遵守该子仓库规则（含 `.noai` 等禁止性约束）时，由该子仓库端到端修改与提交。

## 7. 历史、结项与证据入口

- 完整历史状态归档：[`docs/archive/management/PROJECT-STATE-HISTORY-20261224.md`](docs/archive/management/PROJECT-STATE-HISTORY-20261224.md)
- 历史阶段交接归档（原 `TASK_STATE.md`）：[`docs/archive/management/TASK_STATE-HISTORY-20261224.md`](docs/archive/management/TASK_STATE-HISTORY-20261224.md)
- M12 最终结项报告：[`docs/PROJECT-CLOSEOUT.md`](docs/PROJECT-CLOSEOUT.md)（历史报告；当前状态以本文件为准）
- 2026-12-23 最终维护收尾：[`docs/archive/management/FINAL-MAINTENANCE-CLOSEOUT-20261223.md`](docs/archive/management/FINAL-MAINTENANCE-CLOSEOUT-20261223.md)
- 2026-12-24/26 维护报告：[`docs/archive/management/QNX-LIFECYCLE-LFS64-MAINTENANCE-20261224.md`](docs/archive/management/QNX-LIFECYCLE-LFS64-MAINTENANCE-20261224.md)、[`docs/archive/management/UNIFIED-LOGGING-20261224.md`](docs/archive/management/UNIFIED-LOGGING-20261224.md)、[`docs/archive/management/QNX-LIBRETRO-LOGGING-REVIEW-20261226.md`](docs/archive/management/QNX-LIBRETRO-LOGGING-REVIEW-20261226.md)
- 验证证据：`artifacts/validation/`（M8–M11 等）；已验证核心：`artifacts/cores/`。
- 历史 RC 用户版发布说明：[`docs/archive/releases/RELEASE-NOTES-1.3.6.3-ES2.md`](docs/archive/releases/RELEASE-NOTES-1.3.6.3-ES2.md)
