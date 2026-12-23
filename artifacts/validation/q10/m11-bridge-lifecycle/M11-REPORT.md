# M11 — MRP 同进程多周期生命周期修复与正式 BAR 发布报告

日期：2026-12-23（HKT）
M11 状态：**`FROZEN / COMPLETED`**
MRP 修复：**`PASS`**（Host/QNX/Q10）；MRP 修复 commit `72124d92d3be2abb53f1d9ff253959f347c0da34`（tree `2c870dd3146973571e55ec7cf308de42a934abc3`）
正式 BAR：**`RELEASED`**（Q10 安装/启动/正常退出/已安装核心多周期/用户数据验证 PASS；unsigned release-mode sideload，非官方签名分发）
根仓库证据 commit：`2cde834b7ccdc5ab916e50578d8e4a124a649d7a`
独立 Reviewer：**`PASS`**（无 MUST_FIX）
MIDI 可听输出：**`NOT_TESTED`**（用户明确不要求验收）
>2GiB 文件测试：**`DEFERRED_BY_USER`**
未 push。

## 1. 结论摘要

| 项目 | 结果 | 说明 |
|---|---|---|
| 冻结状态 | **`FROZEN / COMPLETED`** | M11 已冻结；MRP 修复 commit `72124d92…`；根仓库证据 commit `2cde834…`；本轮冻结文档提交见最终报告；未 push |
| MRP 根因与最小修复 | **PASS** | `bridge_init()` 开头统一复位静态桥接状态（`bridgeHashTable`、旧 guest arena 指针、`mr_c_function_P`、`pending_sms_result`、`uptime_ms`、`readdirSharedMem` 等）并正确处理 spinlock destroy/reinit；保留 `exit_callback`；生产修改仅 `bridge.c` + 必要回归测试 |
| Host 回归 | **PASS** | 旧代码 cycle 2 `bridge_insert() failed 0x280004 exists.` rc=1；修复后 3 轮普通 + ASan/UBSan PASS |
| QNX 构建/ELF | **PASS** | MIDI 307,122 B / `b790764e…`；no-MIDI 274,994 B / `87f0581e…`；68 warnings/0 errors；`text_relocs=0`、无 `DT_TEXTREL`；25 `retro_*`，14/0 `mj_*`；trampoline 双 `ldr lr,[lr]`；已提交树同路径重建字节一致 |
| Q10 复现与修复后生命周期 | **PASS** | 修复前 M9 候选复现 cycle 2 既有失败；修复后 MIDI/no-MIDI 同进程 3 轮均 `LIFECYCLE_DONE`/RC=0；`br_mr_exit` 夹具探针 PASS |
| 发布门槛 | **PASS** | MRP 修复完成；RetroArch/Java 候选未变；无剩余发布阻断项 |
| 正式 BAR 构建 | **PASS** | 唯一新 BAR 84,046,266 B / SHA256 `9b1063953f5a5c5e0026a8558dc0684bc7b01ee084ad9dcf022da544e2443ddf`；`barchecker` rc=0；unsigned release-mode sideload（历史正式流程；未使用签名密钥/debug token，非官方签名分发）；manifest/载荷哈希核对 PASS |
| Q10 正式安装 | **PASS** | `result::success`；`com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas` / `gYABgCVlRf6IPt9rEjoC-3ISxas` / `1.3.6.3`；payload 安装后 cksum 一致 |
| Q10 启动/运行/退出 | **PASS** | 启动 PID 49352908；用户确认 GUI 正常并完成正常退出；无残留进程 |
| Q10 已安装核心 MRP 多周期 | **PASS** | 使用 appdata 已安装新 MRP 核心（cksum `2095846700 307122`）隔离测试根 `--cycles 3`：3 轮 load/run/unload/deinit 全通过，`LIFECYCLE_DONE`/RC=0 |
| 用户数据完整性 | **PASS / USER_DATA_PRESERVED** | SAVES 219/219、STATES 1/1、SAVEDIRS 71/71、INFO 132/132 与 pre-M11 及 M10 post 基线一致；content/saves/states 近 90 分钟无修改（预 manifest CONTENT 段因 60s 超时被截断，post 多出的 190 条为旧文件漏采，0 条 pre 条目丢失）；config 仅 deploy managed-key 合并及正常退出保存（备份保留） |
| 设备清理 | **PASS** | 测试根删除；无测试/RetroArch 进程；`.deployData` 30 B / `ce673593…acaa` 未变；临时密码文件已删除 |
| 历史产物/证据 | **PASS / UNCHANGED** | 历史 RC/LFS64 BAR、M7 候选、M8/M9/M10 证据、保护路径未变 |
| 独立 Reviewer | **PASS_WITH_NOTES** | 详见 `M11-REVIEWER-RESULT.md` |

## 2. 根因与修复

- 事实：`freeVmrp()` 销毁 ArmRuntime 与 guest memory，但未清理 `bridge.c` 进程静态状态；新 `initVmrp()` 重建 arena 且 `initMemoryManager()` 复位分配器，首次 `my_mallocExt()` 仍返回 guest `0x280004`。第二次 `bridge_init()->hooks_init()` 向未清空的静态 `bridgeHashTable` 插入相同地址，`bridge_insert()` 返回 -1 并 `exit(1)`。
- 事实：`mr_c_function_P` 等静态指针指向旧 guest arena；若只清哈希表，第二次 `_mr_c_function_new` 会对已销毁/重建的 guest 内存调用 `my_freeExt()`，存在 stale guest pointer 误释放风险。
- 修复：`bridge.c` 新增 `reset_bridge_cycle_state()`，在 `bridge_init()` 开头复位 `bridgeHashTable`、`mr_table`、`mr_c_function_P`、`dsm_require_funcs`、`mr_c_event`、`dsm_event`、`mr_start_dsm_param`、`mr_extHelper_addr`、`readdirSharedMem`、`uptime_ms`、`pending_sms_result`、`bridgeRuntime`；spinlock 记录初始化状态并 destroy/reinit；保留 host 配置 `exit_callback`。
- 提交：MRP worktree `/home/orange/Work/00_Code/01_BB10-worktrees/mrp-fixes`，分支 `fix/bb10-mrp-qnx-pic`，commit `72124d92d3be2abb53f1d9ff253959f347c0da34`（tree `2c870dd3146973571e55ec7cf308de42a934abc3`），父提交 `5b0918963a262da80d63433f3cbdbd585e79d5c9`；修改 `bridge.c`、新增 `tests/bridge_lifecycle_test.c` / `tests/run_bridge_lifecycle_test.sh`。

## 3. Q10 验证

### 3.1 修复前复现与 M11-C

- 修复前 M9 MIDI 候选 + `wavtest_love.mrp` 隔离测试根 `--cycles 2`：cycle 1 PASS，cycle 2 `bridge_insert() failed 0x280004 exists.` / `M11_RC=1`（`q10/m11-pre-fix-multicycle.*`）。
- 修复后 MIDI 与 no-MIDI 核心同进程 `--cycles 3`：每轮 `active_backend 0→nonzero→0`、`cleared=1`、`RUN frames=120`、`LIFECYCLE_DONE`/`M11_*_RC=0`（`q10/m11-post-*`）。
- `br_mr_exit` 直接动态探针（M10 fixture `a7685e3a…c3221`）+ 新 MIDI 核心 + `gxcb_n.mrp`：`VMRP: game exit requested`、`game ended; frontend shutdown suppressed`、`FRONTEND_DONE`、`M11_exit_RC=0`（`q10/m11-post-exit-probe.*`）。

### 3.2 正式 BAR 与 Q10 正式发布验证

- 构建：历史 stock BAR 为底，`repack-bar-frontend.py` 换入 M7 RetroArch，`repack-bar-136.py` 换入 M11 MRP MIDI + M7 Java 核心/info/font；新唯一路径，不覆盖历史 BAR。
- 元数据：`Package-Name: com.RetroArch`、`Package-Id: gYABgCVlRf6IPt9rEjoC-3ISxas`、version `1.3.6.3`、`Application-Development-Mode: false`；2987 entries；仅 `META-INF/MANIFEST.MF`；manifest 资产 SHA-512 全部匹配；`barchecker` rc=0；`blackberry-signer -verify` 报 not RDK/AUTHOR signed（与历史正式 BAR 同为 unsigned release-mode sideload）。
- 安装：单次 `-installApp`（无 `-devMode`），`result::success`；安装后 `/apps/.../native/RetroArch` cksum `1976603840 1847285`、assets MRP `2095846700 307122`、Java `1050676609 2957635`。
- 部署：将新 MRP/Java 核心提升到 `ra136-adapt/cores/`（旧 RC 核心哈希记录在 `checks/core-promotion.txt`）；`deploy-136.sh --check` 先报告 cores drift，`--apply` 成功（backup `.ra136-adapt-backup-20261223-115902-1398364`），安装后 appdata cores cksum 一致；最终 `--check` `result=ok warnings=0`。
- 启动/退出：`-launchApp` 成功，PID 49352908；用户确认 GUI 并正常退出；清理检查无 RetroArch/test 进程。
- 已安装核心多周期：隔离测试根使用 appdata `cores/vmrp_libretro_qnx.so` 副本 `--cycles 3` 全 PASS（`q10/formal-installed-core-cycles3.*`）；测试根删除。
- 用户数据：见 `checks/manifest-verification.txt` 与 `checks/content-saves-check.txt`；预 manifest CONTENT 段曾因 60s 超时截断（post 补齐 190 条旧文件、pre 已采集 1658 条全部保留），且 content/saves/states 无近期修改；配置备份保留；无卸载正式应用、无清理用户数据。
- 正式产物：`ra136-adapt/release/RetroArch-BB10-1.3.6.3-ES2-M11-20261223/final/RetroArch.bar` 与 `ra136-adapt/dist/RetroArch-1_3_6_3-ES2-ra136-20261223.bar`（同一 SHA256）；旧 release/dist BAR 未变。

## 4. 限制与未测项（非阻断）

1. `wavtest_mahjong` 内容特定 native ARM fault（M9 记录）未在本轮修复，不属 M11 bridge 生命周期修复范围。
2. 大于 2GiB 文件测试按用户要求延期：`DEFERRED_BY_USER`。
3. MIDI 实际扬声器可听输出：`NOT_TESTED`（用户明确不要求验收；M9 PCM 级证据保留）。
4. 正式 BAR 为历史流程的 unsigned release-mode sideload；未使用/生成签名密钥或 debug token，只能认定设备端 release-mode 安装和运行验证通过，**不能声称已完成官方签名分发**。
- Host 测试验证 `bridge_init`/hash/旧 guest 指针复位；完整原生 ARM 执行与真实 guest 生命周期由 Q10 验证。
- M11 已冻结（`FROZEN / COMPLETED`）；MRP 修复 commit `72124d92d3be2abb53f1d9ff253959f347c0da34`，根仓库证据 commit `2cde834b7ccdc5ab916e50578d8e4a124a649d7a`；未 push；不启动 M12 或其他新任务。

## 5. 证据索引

- 本目录：`M11-REPORT.md`、`M11-TEST-MATRIX.md`、`checks/m11-matrix.json`、`M11-RESULT-MANIFEST.json`、`M11-REVIEWER-RESULT.md`、`SHA256SUMS.txt`。
- `host/`：修复前失败、修复后普通/ASan/UBSan 日志。
- `q10/`：修复前复现、修复后 MIDI/no-MIDI 3 轮、exit 探针、正式已安装核心 3 轮日志。
- `bar/`：正式 BAR 元数据、`barchecker`/signer、安装/启动/Developer Mode 日志。
- `checks/`：QNX 构建日志、ELF/核心提升、部署 check/apply、manifest/内容完整性验证。
- `device/pre/`、`device/post/`：设备预快照/manifest、post manifest/cleanup。
- `tools/`：`M11Deploy.java`、`build-formal-bar.sh`。
