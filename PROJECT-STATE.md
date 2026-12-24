# PROJECT-STATE — BB10 RetroArch 1.3.6.3-ES2

**唯一权威当前状态入口。** 每次新会话或维护任务开始前先读本文件；完整历史记录已归档，不在本文件重复维护。

## 1. 当前状态

- 项目状态：**`PROJECT-CLOSED / MAINTENANCE-ONLY`**。
- 最终验证基线：**M11 `FROZEN / COMPLETED`**；M12 最终归档与结项已完成。
- 当前没有自动执行中的开发任务，不创建 M13；仅在用户明确授权的新维护任务中继续。
- 历史状态与阶段记录：[`docs/archive/management/PROJECT-STATE-HISTORY-20261224.md`](docs/archive/management/PROJECT-STATE-HISTORY-20261224.md)。
- 文档导航：[`docs/INDEX.md`](docs/INDEX.md)。

## 2. 当前维护源码基线（2026-12-24 本地核对）

| 项目 | 当前维护分支 / 本地 HEAD | 状态 |
|---|---|---|
| RetroArch | `projects/retroarch` `bb10-adapt` @ `2f00ac3f3ee89b09f2e6ee9b1fb46da9a7295a28` | 含 M11 + LFS64 默认开启 + QNX 生命周期修复 + 统一日志合并；统一日志合并为本地提交，未 push（此前已报告推送基线 `fe9e763e2…`） |
| Java / nano_j2me | `projects/java` `bb10-clean` @ `1a2837c54e87ca4cf028502f5f8719b2b3f158ca` | 含统一日志合并；本地 `origin/bb10-clean` ahead 2，未 push；GitHub 默认分支仍为 `main` |
| MRP / VMRP | `projects/mrp` `bb10-clean` @ `a931c91e1f5c5ff4cf06deb377195cca32d8f63a` | 含统一日志合并；本地 `origin/bb10-clean` ahead 2，未 push；GitHub 默认分支仍为 `main` |
| NanoCoat | `projects/nanocoat` `main` @ `cb8f55be75396915e6fe0ef7b685901efba074f9` | 本地 `main` 与 `origin/main` 一致 |

- 各子项目为独立 Git 仓库；根仓库不跟踪 `projects/*` 源码、不使用 submodule/gitlink、不固定子项目 commit。
- 历史 M11 验证提交：RetroArch `244c8a9ced5f22af911df64dbeb5809280172e4a`；Java `308dc496ddfda5f1d2504b807ab922289d5aa47a`；MRP `72124d92d3be2abb53f1d9ff253959f347c0da34`。
- 历史遗留分支、JIT 实验分支和旧验证 feature 分支按既有归档保留，不得据此重新启动开发。

## 3. 2026-12-24 维护事实

- **LFS64 与 QNX 前端生命周期**：`LFS64_STATUS=COMPLETE` / `LFS64_DEFAULT=ON` / `LFS64_PLATFORM=BB10_QNX`；`QNX_FRONTEND_LIFECYCLE_STATUS=FIXED`；Host/ASan/UBSan/QNX build gates PASS；Q10 最小人工验证 PASS（Java `植物大战僵尸_240x320_中文版`、MRP `神兽传说1-前篇`）；`SIGABRT_STATUS=NOT_REPRODUCED_AFTER_LIFECYCLE_FIX`（不宣称所有分配器路径已证明安全）。报告：[`docs/archive/management/QNX-LIFECYCLE-LFS64-MAINTENANCE-20261224.md`](docs/archive/management/QNX-LIFECYCLE-LFS64-MAINTENANCE-20261224.md)。
- **统一日志链路**：RetroArch 新增 `log_to_file`（默认 `false`）/`log_dir`（BB10 QNX 默认 `<appdata>/logs`）与每次运行独立日志文件；Java/MRP Core 接入 `RETRO_ENVIRONMENT_GET_LOG_INTERFACE`。Host 回归与 QNX 构建 PASS；仅本地提交/合并，未 push、未制作 BAR、未操作 Q10。报告：[`docs/archive/management/UNIFIED-LOGGING-20261224.md`](docs/archive/management/UNIFIED-LOGGING-20261224.md)。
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
- 保护路径（不修改、不迁移）：`q10-root/`、`Games/`、`.upstream-git/`、`.opencode/`、受保护 `ra136-adapt` 子树及独立 `projects/*` 源码仓库。

## 7. 历史、结项与证据入口

- 完整历史状态归档：[`docs/archive/management/PROJECT-STATE-HISTORY-20261224.md`](docs/archive/management/PROJECT-STATE-HISTORY-20261224.md)
- 历史阶段交接归档（原 `TASK_STATE.md`）：[`docs/archive/management/TASK_STATE-HISTORY-20261224.md`](docs/archive/management/TASK_STATE-HISTORY-20261224.md)
- M12 最终结项报告：[`docs/PROJECT-CLOSEOUT.md`](docs/PROJECT-CLOSEOUT.md)（历史报告；当前状态以本文件为准）
- 2026-12-23 最终维护收尾：[`docs/archive/management/FINAL-MAINTENANCE-CLOSEOUT-20261223.md`](docs/archive/management/FINAL-MAINTENANCE-CLOSEOUT-20261223.md)
- 2026-12-24 维护报告：[`docs/archive/management/QNX-LIFECYCLE-LFS64-MAINTENANCE-20261224.md`](docs/archive/management/QNX-LIFECYCLE-LFS64-MAINTENANCE-20261224.md)、[`docs/archive/management/UNIFIED-LOGGING-20261224.md`](docs/archive/management/UNIFIED-LOGGING-20261224.md)
- 验证证据：`artifacts/validation/`（M8–M11 等）；已验证核心：`artifacts/cores/`。
- 历史 RC 用户版发布说明：[`docs/archive/releases/RELEASE-NOTES-1.3.6.3-ES2.md`](docs/archive/releases/RELEASE-NOTES-1.3.6.3-ES2.md)
