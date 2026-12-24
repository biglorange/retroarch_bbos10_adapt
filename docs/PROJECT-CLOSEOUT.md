# BB10 项目最终结项报告（M12，历史）

> **历史报告说明（2026-12-24 文档治理）**：本文件是 2026-12-23 M12 最终结项的历史快照，不是当前状态或当前操作指引。当前状态、当前维护基线、正式 BAR 身份与授权边界唯一以根 [`../PROJECT-STATE.md`](../PROJECT-STATE.md) 为准；2026-12-24 维护事实见 `archive/management/` 对应报告。文中第 2/10/11 节的旧分支、旧路径与旧操作说明仅作历史记录。

日期：2026-12-23（HKT）
项目最终状态：**`PROJECT-CLOSED / MAINTENANCE-ONLY`**
最终验证基线：**M11 `FROZEN / COMPLETED`**
未 push。

## 1. 最终状态

BB10 / RetroArch 1.3.6.3-ES2 项目已完成最终归档与结项，进入 **`PROJECT-CLOSED / MAINTENANCE-ONLY`**：

- M11 是当前最终已验证发布基线，已完成 MRP 生命周期修复、Host/QNX/Q10 验证、正式 BAR release-mode sideload 安装与运行验证、用户数据完整性验证和独立 Reviewer 复核。
- 不再自动启动 M12 之后的新开发阶段；不重新执行历史验证。
- 只有用户提出新功能、明确要求修复已知问题或重新启动维护时，才创建新的维护任务。
- 本轮 M12 仅做只读核对与文档收尾，未修改生产代码、未重新构建 BAR/核心、未操作 Q10、未重跑 M8/M9/M10/M11 测试、未 push/fetch/merge/rebase/cherry-pick/tag。

## 2. 最终源码基线

| 项目 | 正式源码仓库 / 分支 / HEAD | 最终验证分支 / worktree / HEAD | 与正式分支关系 |
|---|---|---|---|
| RetroArch | `projects/retroarch`，`bb10-lfs64`，`93adc9c27a333cbacbe120d8de4f9c6a2012e164` | `fix/bb10-retroarch-qnx-hardening`，`$WORKTREES_ROOT/retroarch-fixes`，`244c8a9ced5f22af911df64dbeb5809280172e4a`（tree `66e02ff2…`，clean） | 验证提交不在 `bb10-lfs64` 祖先链中；保留 feature branch，未擅自 merge/rebase |
| Java / nano_j2me | `projects/java`，`bb10`，`9925f37ddbbb558d2aaa61bdb68a979bc6b1cc8e` | `fix/bb10-java-libretro-environment`，`$WORKTREES_ROOT/java-fixes`，`308dc496ddfda5f1d2504b807ab922289d5aa47a`（tree `8a17ee8d…`，clean） | 验证提交不在 `bb10` 祖先链中；保留 feature branch，未擅自 merge/rebase |
| MRP / VMRP | `projects/mrp`，`bb10`，`fd7d7949999ef942efcd668c05797536e1a4b8e4`（工作区保留既有 5 项未提交 D1 修改） | `fix/bb10-mrp-qnx-pic`，`$WORKTREES_ROOT/mrp-fixes`，`72124d92d3be2abb53f1d9ff253959f347c0da34`（tree `2c870dd3146973571e55ec7cf308de42a934abc3`，clean） | M11 提交不在 `bb10` 祖先链中；修复位于已验证 feature branch，未擅自 merge/rebase |

MRP 修复链（`fix/bb10-mrp-qnx-pic`）：`f9a96f1e…`（M7）→ `3bbc842…`（M9）→ `5b091896…`（M9 runner 加固）→ `72124d92…`（M11，parent `5b0918963a262da80d63433f3cbdbd585e79d5c9`）。

将来维护 MRP 时，应以已验证的 `72124d92d3be2abb53f1d9ff253959f347c0da34`（及完整 feature 分支）为基线，经明确授权后再决定如何集成到维护分支；不得将 `projects/mrp` 当前 `bb10` HEAD 误称为已包含 M11 修复。

> **2026-12-24 编者注（仅标注历史定位，不改写 M12 结论）**：以上“将来维护”及本节其他旧分支/旧路径是 M12 当时的快照；当前维护基线、当前分支与操作规范以根 [`../PROJECT-STATE.md`](../PROJECT-STATE.md)、[`../AGENTS.md`](../AGENTS.md) 与 [`operations/AGENT-POLICY.md`](operations/AGENT-POLICY.md) 为准。

## 3. MRP 生命周期修复

- **根因**：`freeVmrp()` 销毁 ArmRuntime 和 guest arena 后，`bridge.c` 静态状态未复位；同一进程第二轮 `bridge_init()->hooks_init()` 在相同 guest 地址 `0x280004` 重复插入 `bridgeHashTable`，触发 `bridge_insert() failed 0x280004 exists.`；旧 `mr_c_function_P` 等指针也可能指向已销毁 arena。
- **修复**：`bridge.c` 新增 `reset_bridge_cycle_state()`，在 `bridge_init()` 开头复位 `bridgeHashTable`、`mr_table`、`mr_c_function_P`、`dsm_require_funcs`、`mr_c_event`、`dsm_event`、`mr_start_dsm_param`、`mr_extHelper_addr`、`readdirSharedMem`、`uptime_ms`、`pending_sms_result`、`bridgeRuntime`，并处理 spinlock destroy/reinit，保留 `exit_callback`。
- **提交**：`72124d92d3be2abb53f1d9ff253959f347c0da34`（tree `2c870dd3146973571e55ec7cf308de42a934abc3`，parent `5b0918963a262da80d63433f3cbdbd585e79d5c9`），包含 `bridge.c` 与 `tests/bridge_lifecycle_test.c`、`tests/run_bridge_lifecycle_test.sh`。
- **验证结论**：Host 修复前 cycle 2 复现/修复后 3 轮普通 + ASan/UBSan PASS；QNX MIDI/no-MIDI 构建无 TEXTREL 且已提交树重建一致；Q10 MIDI/no-MIDI 同进程 3 轮 PASS；`br_mr_exit` 动态探针 PASS；已安装核心 3 轮 PASS。

## 4. 正式 BAR 与最终产物

| 项 | 值 |
|---|---|
| 正式 BAR | `ra136-adapt/release/RetroArch-BB10-1.3.6.3-ES2-M11-20261223/final/RetroArch.bar` |
| 分发副本 | `ra136-adapt/dist/RetroArch-1_3_6_3-ES2-ra136-20261223.bar` |
| 大小 | `84,046,266 B` |
| SHA256 | `9b1063953f5a5c5e0026a8558dc0684bc7b01ee084ad9dcf022da544e2443ddf` |
| Package ID | `com.RetroArch`（设备 app ID `gYABgCVlRf6IPt9rEjoC-3ISxas`） |
| Version | `1.3.6.3` |
| 开发模式标志 | `Application-Development-Mode: false` |
| 发布方式 | **unsigned release-mode sideload**（当前最终可用发布方式，`VALIDATED`） |

Payload 对应源码/提交：

| Payload | 大小 | SHA256 | 来源 |
|---|---:|---|---|
| `native/RetroArch` | 1,847,285 B | `22526f3e148f6678c1ff8be0bcfe34011f19772791ea7881df35d353b44b703f` | RetroArch `244c8a9ced5f22af911df64dbeb5809280172e4a` |
| `vmrp_libretro_qnx.so` | 307,122 B | `b790764ebb38ac40fe3cf62b949955687dd3c3c49250ba3f39e105118cdea4f5` | MRP `72124d92d3be2abb53f1d9ff253959f347c0da34` |
| `nano_j2me_libretro_qnx.so` | 2,957,635 B | `d8056bd96303ba73f1cf8eeed61b743f1e463909bead3276dc6b6c448973c4fa` | Java `308dc496ddfda5f1d2504b807ab922289d5aa47a` |

`ra136-adapt/cores/` 已提升同一 MRP/Java 核心（`b790764e…` / `d8056bd9…`）；info 文件为 `87f58e64…`（VMRP）和 `0fd98c8d…`（nano）。M12 只读核对：BAR 存在、大小 84,046,266 B、SHA256 一致、M11 manifest 与产物一致，无缺失或哈希不一致。

## 5. Q10 正式安装与运行验证结论

以下结果来自 M11 已验证记录（M12 未重装/未重测）：

- 正式 BAR 通过 BarDeploy 单次 `-installApp`（无 `-devMode`）安装，`result::success`，`com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas` / `1.3.6.3`。
- 安装后 app/assets payload cksum 与 M11 候选一致；`deploy-136.sh --apply` 成功并保留备份 `/accounts/1000/shared/misc/retroarch/.ra136-adapt-backup-20261223-115902-1398364`；最终 `deploy-136.sh --check` 为 `result=ok warnings=0`。
- 应用正常启动（PID 49352908），用户确认 GUI 正常并完成正常退出；无残留进程。
- 已安装 appdata MRP 核心同进程 `--cycles 3` 生命周期 PASS（`LIFECYCLE_DONE`/RC=0）。
- Q10 结论：**正式 BAR 设备端 release-mode sideload 安装和运行验证通过**。

## 6. 用户数据完整性结论

- **`USER_DATA_PRESERVED` / PASS**。
- SAVES 219/219、STATES 1/1、SAVEDIRS 71/71、INFO 132/132 与 M11 pre 及 M10 post 基线一致；content/saves/states 无近期修改。
- 配置仅发生 deploy managed-key 合并及正常退出保存，部署备份保留；未卸载正式应用、未清理用户数据；测试根已删除；临时密码文件已删除；`.deployData` 未变。

## 7. 证据位置

- M8：`artifacts/validation/q10/m8-unified-acceptance/`（报告 `M8-UNIFIED-Q10-ACCEPTANCE-REPORT.md`）
- M9：`artifacts/validation/q10/m9-mrp-fix/`（报告 `M9-REPORT.md`）
- M10：`artifacts/validation/q10/m10-devmode-bar-mrp-followup/`（报告 `M10-REPORT.md`）
- M11：`artifacts/validation/q10/m11-bridge-lifecycle/`（`M11-REPORT.md`、`M11-TEST-MATRIX.md`、`M11-RESULT-MANIFEST.json`、`M11-REVIEWER-RESULT.md`、`SHA256SUMS.txt` 及 Host/QNX/Q10/BAR/部署/完整性日志）
- M8/M9/M10/M11 证据 `SHA256SUMS.txt` 均已校验通过；M11 根仓库证据提交 `2cde834b7ccdc5ab916e50578d8e4a124a649d7a`，M11 冻结文档提交 `b2a2d0134d555d22e3423c7a9a6379c6a9e021c6`。

## 8. 官方签名状态

- `official_signing = UNAVAILABLE_PERMANENTLY`
- 原因：**BlackBerry 官方签名服务已关闭**（用户已明确确认）。
- 不再将官方签名列为待办或发布阻断项；不再调查签名服务器、申请签名凭据或寻找替代官方签名服务；不修改证书、密钥或绕过签名机制。
- 当前正式 BAR 是 **unsigned release-mode sideload**，不是官方签名包；不声称完成官方签名分发，也不因此否定已完成的 Q10 release-mode 安装和运行验证。

## 9. 遗留事项与限制定稿

| 事项 | 状态 | 说明 |
|---|---|---|
| `wavtest_mahjong` 内容特定 native ARM fault | **`KNOWN_ISSUE`** | 未修复；不属于 M11 bridge 生命周期修复范围；本轮不扩大调查；将来仅在明确重新授权后启动针对性修复 |
| 大于 2GiB 文件测试 | **`DEFERRED_BY_USER`** | 按用户要求延期，不执行 |
| MIDI 实际扬声器输出 | **`NOT_REQUIRED`** | 不属于验收要求，不执行；M9 PCM 级证据保留 |
| BlackBerry 官方签名 | **`UNAVAILABLE_PERMANENTLY`** | 官方签名服务已关闭；不再作为待办或发布阻断项 |
| unsigned release-mode sideload | **`VALIDATED`** | 当前最终可用发布方式，已完成 Q10 安装/启动/退出/多周期/用户数据验证 |

其他历史遗留事项按既有状态归档（原 `PROJECT-STATE.md` 第 7、14.2 节见 [`archive/management/PROJECT-STATE-HISTORY-20261224.md`](archive/management/PROJECT-STATE-HISTORY-20261224.md)）、`ra136-adapt/KNOWN-ISSUES.md` 与 M8–M10 报告保留原分类（如 KI-JAVA-001/002 `OBSERVED/OPEN` 已归档、O2 `DEFERRED`、O5 历史保留、Java B 慢动作 `NOT VERIFIED`、VMRP 历史语义待确认、nano 0.6.1 同步版 Q10 未测等），本轮不重新进行技术调查，也不将其扩大为 M11 阻断项。

## 10. 如何找到源码、产物与历史证据

- 源码：`projects/retroarch`（`bb10-lfs64`）、`projects/java`（`bb10`）、`projects/mrp`（`bb10`）；已验证 feature worktrees 位于 `$WORKTREES_ROOT/{retroarch-fixes,java-fixes,mrp-fixes}`。
- 产物：正式 BAR 与 `SHA256SUMS` 位于 `ra136-adapt/release/RetroArch-BB10-1.3.6.3-ES2-M11-20261223/final/`；分发副本及 `SHA256SUMS-20261223.txt` 位于 `ra136-adapt/dist/`；当前核心位于 `ra136-adapt/cores/`；历史 RC/LFS64 BAR 保留在 `ra136-adapt/dist/`、`ra136-adapt/release/` 和 `ra136-adapt/work/build/release-lfs64/`。
- 历史证据：`artifacts/validation/q10/m8-unified-acceptance/`、`m9-mrp-fix/`、`m10-devmode-bar-mrp-followup/`、`m11-bridge-lifecycle/`；各目录 `SHA256SUMS.txt` 可校验完整性。
- 状态文档（当前）：根 [`../PROJECT-STATE.md`](../PROJECT-STATE.md)（权威当前状态）、[`INDEX.md`](INDEX.md)（统一入口）；历史记录：[`archive/management/PROJECT-STATE-HISTORY-20261224.md`](archive/management/PROJECT-STATE-HISTORY-20261224.md)、[`archive/management/TASK_STATE-HISTORY-20261224.md`](archive/management/TASK_STATE-HISTORY-20261224.md) 与本 M12 报告。

## 11. 后续维护最小操作指引

> **2026-12-24 编者注**：以下为 2026-12-23 当时的历史维护建议，仅保留供追溯；其中旧分支/旧路径/旧授权描述不再作为当前操作依据。当前维护、任务生命周期与授权规则以根 [`../PROJECT-STATE.md`](../PROJECT-STATE.md)、[`../AGENTS.md`](../AGENTS.md)、[`operations/AGENT-POLICY.md`](operations/AGENT-POLICY.md) 与 [`operations/Q10-DEVICE-OPERATIONS.md`](operations/Q10-DEVICE-OPERATIONS.md) 为准。

1. 仅在有明确用户授权的新维护任务中操作；默认保持 `PROJECT-CLOSED / MAINTENANCE-ONLY`，不自动启动新阶段。
2. 以 M11 冻结基线为当前最终验证基线；不要修改或覆盖历史 BAR、备份、证据和受保护路径。
3. MRP 维护从已验证的 `72124d92d3be2abb53f1d9ff253959f347c0da34`（`fix/bb10-mrp-qnx-pic`）继续；是否合入 `projects/mrp` `bb10` 由后续授权决定，禁止擅自 merge/rebase。
4. RetroArch/Java 维护从各自已验证 feature 分支提交继续；保持 `Application-Development-Mode: false` 的 release-mode 打包与历史验证边界。
5. 官方签名永久不可用，不要重新调查签名服务或修改证书/密钥；如需分发，继续使用已验证的 unsigned release-mode sideload 流程。
6. 不重新执行历史验证，不扩大 `wavtest_mahjong`、`>2GiB`、MIDI 可听输出等已定稿事项，除非用户明确重新授权。
7. Git 操作遵守既有授权边界：不得 push/fetch/merge/rebase/cherry-pick/tag，除非用户明确授权。

## 维护后记（2026-12-23 最终维护收尾）

本节不改变 M12 当时结项事实与历史验收结论。第 2、10 节记录的是 M12 结项时的历史分支/路径快照（RetroArch `bb10-lfs64`、Java/MRP `bb10`、feature worktrees 等）；最终五仓库发布、灾备、JIT 实验归档与维护策略的历史记录见 [`archive/management/PROJECT-STATE-HISTORY-20261224.md`](archive/management/PROJECT-STATE-HISTORY-20261224.md)（原第 27 节）与 [`archive/management/FINAL-MAINTENANCE-CLOSEOUT-20261223.md`](archive/management/FINAL-MAINTENANCE-CLOSEOUT-20261223.md)；当前维护基线与 2026-12-24 维护事实以根 [`../PROJECT-STATE.md`](../PROJECT-STATE.md) 为准。历史记录中的 `ra136-adapt/release/RetroArch-BB10-1.3.6.3-ES2-M11-20261223/final/RetroArch.bar` 与 `ra136-adapt/dist/RetroArch-1_3_6_3-ES2-ra136-20261223.bar` 路径在当前工作区为 `PATH_NOT_FOUND`（consolidation 后产物位于 `out/releases/m11-20261223/`）；当前本地正式 BAR 位于 `out/releases/m11-20261223/RetroArch.bar`（84,046,266 B / SHA256 `9b1063953f5a5c5e0026a8558dc0684bc7b01ee084ad9dcf022da544e2443ddf`，与 HDD/NFS 备份副本一致）。


## 维护后记（2026-12-24）

本次为 M12 结项后的正式维护更新，不改变 M12 历史事实，不创建 M13，项目状态保持 `PROJECT-CLOSED / MAINTENANCE-ONLY`。

- **LFS64**：`LFS64_STATUS=COMPLETE / DEFAULT=ON / PLATFORM=BB10_QNX`；Release/Debug/Test 由共享 build-config 默认开启；`release-lfs64` 为兼容别名；诊断 `off32/--no-lfs64` 不能进入正常构建/BAR；`Q10_GT_2GIB_ROM_TEST=LEGACY_DEFERRED_NOT_REQUIRED`。
- **QNX frontend lifecycle**：修复 driver reinit 销毁应用 Screen 窗口触发 Navigator `msg:exit` 的退出问题；Screen window/context/events 跨 driver reinit 保留，最终 `frontend_qnx_shutdown()` 释放一次；Host/QNX build/ASan/UBSan gates PASS；Q10 Java `植物大战僵尸_240x320_中文版` 与 MRP `神兽传说1-前篇` 最小人工验证 PASS，无中途 window close/msg:exit，无新 crash notification，无新 SIGABRT core（旧 core 残留 `f98888…` 未变，标记 `NOT_REPRODUCED_AFTER_LIFECYCLE_FIX`）。
- **正式主线**：RetroArch `bb10-adapt` 合并并推送 `fe9e763e2c9a442e3352ed8d513ee9503e450e1d`；根仓库 `main` 构建系统提交 `9e11af8c731a7f039808d3cd52153b4d62dfed52`（文档状态提交见最终报告）；保留 M11 `244c8a9ce` 历史，后续开发基线为 `bb10-adapt` @ `fe9e763e2…`，不合并历史 `bb10-lfs64`。
- **Q10 证据**：`/home/orange/Work/00_Code/01_BB10-worktrees/java-game-compatibility/tests/game-compatibility/reports/runs/q10-20261224-1130/`；测试 BAR `/tmp/opencode/bb10-qnx-lifecycle-q10-20261224/`（84,046,614 B / SHA256 `3c936160908a079ea3a94a47bf64c566d65e81e9414623774da8c5f2d97e1da9`）；详细报告 [`archive/management/QNX-LIFECYCLE-LFS64-MAINTENANCE-20261224.md`](archive/management/QNX-LIFECYCLE-LFS64-MAINTENANCE-20261224.md)。
