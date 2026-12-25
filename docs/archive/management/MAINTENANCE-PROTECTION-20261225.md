# 维护成果总保护与源码基线整理报告（2026-12-25）

> 本地维护任务；项目保持 `PROJECT-CLOSED / MAINTENANCE-ONLY`，不创建 M13。本任务只做核验、备份、源码归属盘点与文档记录，未修改源码、未提交/推送/清理、未改动正式 M11 发布基线、未操作 Q10。当前权威状态见 [`../../../PROJECT-STATE.md`](../../../PROJECT-STATE.md)。

## 1. 任务范围与最终结果

| 核验/保护项 | 结果 |
|---|---|
| 两次维护报告与验证证据核验 | **PASS**（185 项自动检查全通过；报告链接全存在；报告 SHA256 记录见 §2） |
| 既有备份与 SHA256 | **PASS**（`q10-core-startup-20261225-2E5Civ` 全部校验通过，未覆盖） |
| 新建当前成果独立备份 | **PASS**（`q10-maintenance-protection-20261225-SCVuhZ`，28 个工作区文件 + 当前 BAR/证据 tar；`SHA256SUMS` 校验通过） |
| 备份可恢复性验证 | **PASS**（root 17/17、retroarch 9/9、mrp 2/2 提取文件 SHA256 与备份清单一致；保护 tar 清单完整、样本提取 `cmp` 一致） |
| 源码变更归属清单 | **PASS**（见 §4，区分 M11 正式基线、前序历史工作区修改、两次维护修改） |
| 最终任务状态 | **`PASS — MAINTENANCE OUTCOMES PROTECTED & SOURCE ATTRIBUTION COMPLETE`** |

边界：未修改任何源码/测试/工具/配置；未执行 `git commit`/`push`/`fetch`/`merge`/`rebase`/`tag`；未删除或清理任何文件；未覆盖旧备份/历史 BAR/证据；未操作 Q10 设备。本任务新增文件仅为本报告（并被忽略的本地备份/核验日志）。

## 2. 两次维护报告与验证证据核验

### 2.1 报告完整性与链接

- 统一日志链路报告：`docs/archive/management/Q10-UNIFIED-LOG-CHAIN-20261225.md`，17,451 B，SHA256 `da0bb77f0c132dfa71083bc6ed325c34590e7570311f02711130af3485147423`；本地链接全部存在，根因/Host/Q10/Reviewer 行完整。
- 启动核心闪退报告：`docs/archive/management/Q10-CORE-STARTUP-CRASH-20261225.md`，24,049 B，SHA256 `67646230f22ae83142de72715fd35c38cda616afdd14239126b8ee43a52b0f78`；本地链接全部存在，最终验收状态为 `PASS — CORE STARTUP ISSUE RESOLVED`。
- 两份报告在本次保护任务中均未改写；SHA256 与任务开始时一致（收尾复核见 §6）。
- 前序 `Q10-RUNTIME-PERF-CAPTURE-20261225.md`、`Q10CTL-DEVICE-VALIDATION-20261224.md` 等历史报告保留原样，未被改写。

### 2.2 证据核验结果

自动化核验日志：`.work/maintenance-protection/verification/evidence-verify.log`，**185 项检查全 PASS**，覆盖：

- **统一日志链路维护**：
  - 最终 BAR `out/releases/build-20261225-134643/...bar`：84,051,481 B，SHA256 `47198060c2eea488831aa804f8e78dbecc4ca46640caedb25e766a8175328af3`；从 BAR 实际提取 payload 校验 `RetroArch` 为 1,852,482 B / SHA256 `54e8c709...` / cksum `3609394059`，VMRP 核心为 311,805 B / SHA256 `1354c1d6...` / cksum `3682355045`，与报告一致。
  - 真机归档 `out/logs/test-runs/20261225T055623Z-q10-log-chain-v3-fb1468/`：`SHA256SUMS` 全部 OK；raw 16,634 B / cksum `2428646360` / SHA256 `e31a6f...` / 349 行；包含 `GET_LOG_INTERFACE`、`[VMRP] init/load`、`startVmrp: guest started`、`game ended`、`[VMRP] unload/deinit`、dummy core 返回与配置保存。
  - Host 证据：MRP 20/20、QNX host regressions（logging 47/47 + QNX-default 48/48、config 14/14）、bridge lifecycle 3 周期、复现 before/after（`game_in_first 0→1`）、`check2.log`/`build2.log`/`test2.log` 对应最终 BAR 与 `BASIC_TESTS 19/19` 均核对通过。
- **启动核心闪退维护**：
  - 最终 BAR `out/releases/build-20261225-145408/...bar`：84,051,462 B，SHA256 `55cbfc535a760f733625fca5c66f96e4bdae1607f17d6122bcbc940a3efc7a28`；payload `RetroArch` 1,852,482 B / cksum `1279189316` / SHA256 `f1bd3e...`，VMRP 核心 311,809 B / cksum `870779460` / SHA256 `5214a3...`，Java 核心 2,961,723 B / cksum `105237146`，与报告一致。
  - 真机归档 `out/logs/test-runs/20261225T070716Z-q10-core-startup-v1-c1e4cc/`：`SHA256SUMS` 全部 OK；raw 18,466 B / cksum `583859333` / SHA256 `e5038d...` / 364 行；`final.json` `status=complete`、`evidence_complete=true`、六项 checks 全 true；`meta.json` live 41 polls / 41 ok / 0 errors；关键日志行（`SET_SUPPORT_NO_GAME: no.`、VMRP 加载/运行/退出/unload/deinit、配置保存、无 `SIGSEGV`/`[ERROR]`/`[FATAL]`）核对通过。
  - Host 证据：MRP 22/22、QNX host regressions（含 `INPUT_DRIVER_NULL_TEST_PASS`、`CORE_LOAD_GAME_TEST_PASS`、logging 47/47 + 48/48、config 14/14）、`check.log`/`build.log`/`test2.log` 对应最终 BAR 与 `BASIC_TESTS 19/19` 均核对通过。
  - 设备证据：旧 core dump 417,792 B / cksum `3587553545` / SHA256 `fc0331...`；GDB 回溯 `qnx_input_state <- input_poll <- core_run <- runloop_iterate`、PC `0x106f4e8c`、`ldrb r5,[r0]`、`r0=0` 存在；`install.log` 成功；`post-run-v1.txt` 显示无 RetroArch 进程、旧 core dump 未变、设备 BAR/core/config cksum 与报告一致；设备修改前 core 备份 SHA256 一致。
- **归档完整性**：
  - `out/logs/test-runs/` 中所有 5 个带 `SHA256SUMS` 的最终归档（runtime v3/v4、log-chain v2/v3、core-startup v1）共 35 个文件全部 `OK`（`.work/maintenance-protection/verification/all-test-run-archives.log`）。
  - 4 个无 `SHA256SUMS` 的前置/不完整 run（`023453 preflight-no-log`、`024645 runtime`、`033140 runtime-v2`、`050347 log-chain-v1`）保留原样并明确为非最终归档，不冒充验收证据。
  - 当前 `python3 tools/deploy/test-q10ctl.py` 离线复核：`Q10CTL_TESTS: 104 passed, 0 failed`（`.work/maintenance-protection/verification/test-q10ctl-recheck.log`）。
- **M11 正式基线只读核验**：
  - `out/releases/m11-20261223/RetroArch.bar` 与 `RetroArch-1_3_6_3-ES2-ra136-20261223.bar` 均为 84,046,266 B，SHA256 `9b1063953f5a5c5e0026a8558dc0684bc7b01ee084ad9dcf022da544e2443ddf`，未改动。
  - 4 个 2026-12-25 BAR（111659/125210/134643/145408）均为 `dev-g5132399-dirty`、`release=false`，不是正式 M11 BAR。
  - `git diff --check` 在根/RetroArch/MRP/Java 均通过；无 staged 修改。

## 3. 备份与恢复校验

### 3.1 既有备份（保留且复核）

- `out/backups/q10-core-startup-20261225-2E5Civ/`：`sha256sum -c SHA256SUMS` 19 项全 OK；`protected-artifacts-evidence.tar` 383,016,960 B，SHA256 `f0eb8439c6e9f040f88951f76d882a8f9854e8bda4d5c715e9fb9a264356d2b5`；原 `/tmp/opencode/q10-backup-restore-test` 仍存在。旧备份未被覆盖或修改。

### 3.2 新建当前成果独立备份

- 位置：`out/backups/q10-maintenance-protection-20261225-SCVuhZ/`（`/out/` 忽略，未入 Git；任务开始前、更新保护文档前的已验证工作区快照）。
- 包含：`MANIFEST.md`、`SHA256SUMS`、root/retroarch/mrp 工作区文件 tar 与未提交 patch、状态/文件清单、源码文件 SHA256、Java 空状态文件、当前 BAR/证据总 tar。
- 关键文件：

| 文件 | 大小 | SHA256 |
|---|---|---|
| `root-workspace.tar.gz` | 125,061 B | `5904af9fccdc6c9e2583c0d05b2ca3e5f048a86c1dcefa2cff882dd48f1eb41c` |
| `retroarch-workspace.tar.gz` | 25,150 B | `056a9036f0b6232bcb818903e02178c538c941987ac885c827ce44f39649020f` |
| `mrp-workspace.tar.gz` | 13,989 B | `6c5dbb18f7052f931008b5c1b8846a3f2509e1519fd655a08745d70bbf161d5b` |
| `root-uncommitted.patch` | 199,982 B | `0cc11eb17f6e49052e9e5437e321189c26f73c18179b5581c1b82e558a0b4253` |
| `retroarch-uncommitted.patch` | 7,229 B | `71ee7c1277f2457aa199137655891c82d0fce84e8bf9bf833ed90997948b4a12` |
| `mrp-uncommitted.patch` | 3,480 B | `df850a38269f8f92b00431db75e106e755b723709e36424647d222908d7e3b25` |
| `protected-artifacts-evidence-20261225.tar` | 475,914,240 B（453.9 MiB，3,377 entries） | `7031491f9f3367c8ca8c3b84be7c018d583ef73728549bfbdba0fd568e4f315c` |
| `MANIFEST.md` | 7,314 B | `e53f4fef209092d1320e5d72eb3e081e001cd2f26a0d1f6db03ed4f489ed40e7` |
| `SHA256SUMS` | 2,938 B | `cf23b90196df09be599dd26bbcb7a395c9f7a75a1d210f056f1647ca88e07df8` |

- 保护 tar 内容：`out/releases/build-20261225-{111659,125210,134643,145408}/`、`out/manifests/`、`out/logs/test-runs/`、`.work/q10-log-chain/`、`.work/q10-core-startup/`、`.work/q10-runtime-perf/20261225-runtime/`。
- 恢复验证（`.work/maintenance-protection/verification/backup-restore-verify.log`）：
  - 解包三个 workspace tar 到新的临时验证目录，28 个文件 SHA256 与 `source-*-sha256.txt` 全部一致（root 17/17、retroarch 9/9、mrp 2/2）。
  - `tar -tf` 列出 3,377 entries；关键最终 BAR/日志/core dump/repro/运行时证据存在；从 tar 提取 v3 raw log 与旧 core dump，与本机现文件 `cmp` 一致。
  - `sha256sum -c SHA256SUMS` 全 OK。
- 说明：本备份记录的是本保护任务开始前、已验证成果的工作区状态；本任务新增的本报告以及 `PROJECT-STATE.md`/`docs/INDEX.md` 的保护任务索引更新是其后新增的文档变更，不改动任何已验证源码。恢复源码时按 `MANIFEST.md` 解包对应 workspace tar/patch 即可。

## 4. 源码变更归属清单

归属分为四类：**M11 正式基线**（冻结、未动）、**历史/前序工作区修改**（两次 2026-12-25 源码修复之前既有，不属于两次修复）、**维护 #1 统一日志链路**、**维护 #2 启动核心闪退**。下表为任务开始时的完整未提交工作区清单（对应新备份）；`PROJECT-STATE.md`/`docs/INDEX.md` 为累计文档，包含历史及两次维护入口。

### 4.1 根仓库（`main` @ `51323992899b9b86fe42019c45ca0b82e4048145`；10 modified + 7 untracked）

| 文件 | 归属 | 说明 |
|---|---|---|
| `.gitignore` | 历史/前序工作区修改 | 增加 `/.work/` 本地工作目录忽略（2026-12-24 既有；不属两次源码修复） |
| `AGENTS.md` | 历史/前序工作区修改 | Agent 治理/OpenCode 优化/Q10 运行时采集摘要（含 #1/#2 报告入口之外的治理摘要；不含源码修复） |
| `PROJECT-STATE.md` | 累计文档 | 历史治理 + 运行时采集 + 维护 #1 + 维护 #2 的状态/报告入口；本次保护任务再追加保护记录 |
| `docs/INDEX.md` | 累计文档 | 同上索引登记；本次保护任务再登记本报告 |
| `docs/PROJECT-STRUCTURE.md` | 历史/前序工作区修改 | `opencode.json` 结构说明（Agent 治理/OpenCode 优化） |
| `docs/operations/AGENT-POLICY.md` | 历史/前序工作区修改 | Agent 治理 + OpenCode 优化 + 运行时采集 §14 规范 |
| `docs/operations/Q10-DEVICE-OPERATIONS.md` | 历史/前序工作区修改 | Q10 运行时性能采集 §10 与工具/授权边界更新 |
| `tools/deploy/README-q10ctl.md` | 历史/前序工作区修改 | Q10 运行时采集维护：`q10ctl` 1.2 `live`/`finalize` 文档重写 |
| `tools/deploy/q10ctl` | 历史/前序工作区修改 | 同上：`live`/`finalize` 实现（Q10CTL 1.3.6.3 profile 维护部分已在 HEAD `5132399`） |
| `tools/deploy/test-q10ctl.py` | 历史/前序工作区修改 | 同上：离线测试扩展（当前复核 104/0） |
| `opencode.json`（untracked） | 历史/前序工作区修改 | OpenCode 项目级 Compaction、Explore/Reviewer 只读配置 |
| `docs/archive/management/AGENT-GOVERNANCE-20261224.md`（untracked） | 历史报告 | Agent 治理维护报告 |
| `docs/archive/management/OPENCODE-AGENT-OPTIMIZATION-20261224.md`（untracked） | 历史报告 | OpenCode Agent 优化报告 |
| `docs/archive/management/Q10CTL-DEVICE-VALIDATION-20261224.md`（untracked） | 历史报告 | Q10CTL 只读真机验收报告 |
| `docs/archive/management/Q10-RUNTIME-PERF-CAPTURE-20261225.md`（untracked） | 历史报告 | Q10 运行时性能采集机制维护报告 |
| `docs/archive/management/Q10-UNIFIED-LOG-CHAIN-20261225.md`（untracked） | **维护 #1** | 统一日志链路修复报告 |
| `docs/archive/management/Q10-CORE-STARTUP-CRASH-20261225.md`（untracked） | **维护 #2** | 启动核心闪退修复报告 |

### 4.2 RetroArch（`bb10-adapt` @ `24c87b8f6508b7f4f95fc445fd1ce95a39a9d20d`；7 modified + 2 untracked）

| 文件 | 归属 | 说明 |
|---|---|---|
| `verbosity.c` | **维护 #1** | `retro_main_log_file_init(NULL)` 保留活动配置日志文件跨内容加载重入 |
| `tests/qnx/logging/test_logging.c` | **维护 #1** | reinit 保留同一日志文件回归 |
| `core_impl.c` | **维护 #2** | `core_load_game()` 空内容列表/空元素防护 |
| `input/drivers/qnx_input.c` | **维护 #2** | QNX `qnx_input_poll()`/`qnx_input_state()` NULL data 防护 |
| `input/input_driver.c` | **维护 #2** | 通用 `input_poll()`/`input_state()` NULL 驱动数据/回调防护 |
| `tests/qnx/input/test_qnx_input.c` | **维护 #2** | QNX NULL data 回归断言 |
| `tests/qnx/run_host_regressions.sh` | **维护 #2** | 接入两个新增 Host 回归 |
| `tests/qnx/core/test_core_load_game.c`（untracked） | **维护 #2** | 新增 `core_load_game` 空内容边界测试 |
| `tests/qnx/input/test_input_driver_null.c`（untracked） | **维护 #2** | 新增通用输入 NULL data 测试 |

### 4.3 MRP（`bb10-clean` @ `6ffd12dee2fe9deb654bf3e53fd65a065c65dd92`；2 modified，均为两次维护共同修改）

| 文件 | 归属拆分 | 说明 |
|---|---|---|
| `frontends/libretro/libretro.c` | **#1 + #2** | 同一函数 `retro_set_environment()`：移除 `log_cb = NULL` / `vmrp_log_set_callback(NULL)` 并更新注释属于 **维护 #1**（统一日志回调保留，当前 877–883 行）；`no_game = true` 改为 `false` 及说明属于 **维护 #2**（启动核心能力声明，当前 884–887 行） |
| `tests/libretro_log_test.c` | **#1 + #2** | live probe 回调保持回归（当前 243–258 行）属于 **维护 #1**；`g_no_game_reported`、no-game 未声明检查、`retro_load_game(NULL)` 拒绝检查（当前 47/89/135–136 行）属于 **维护 #2** |

### 4.4 Java 与 M11 正式基线

- `projects/java`（`bb10-clean` @ `4a9f5ba20de3a59f73ad61fa28f61304b6816dc1`）：工作区干净，0 项未提交修改，无需恢复动作。
- **M11 正式基线**：正式 BAR 与 `artifacts/validation/q10/m11-bridge-lifecycle/` 等历史验证证据未改动；正式 BAR 身份 `out/releases/m11-20261223/RetroArch.bar`（84,046,266 B，SHA256 `9b1063953f5a5c5e0026a8558dc0684bc7b01ee084ad9dcf022da544e2443ddf`）保持冻结。当前各仓库 HEAD 为维护分支基线；所有上述修改均为工作区未提交状态，不改变正式发布基线。

## 5. 保护与操作边界确认

- 源码/测试/工具/配置：**0 处修改**（仅新增本报告及更新状态/索引文档）。
- Git：未 commit/push/fetch/merge/rebase/tag；无 staged 内容；各仓库分支/HEAD 未变。
- 文件保护：未删除或清理任何文件；新备份使用新目录 `q10-maintenance-protection-20261225-SCVuhZ`，旧备份 `q10-core-startup-20261225-2E5Civ` 未覆盖；历史 BAR/归档/证据未覆盖；M11 正式 BAR 未改。
- Q10：本任务未执行任何设备操作；设备最后状态仍为先前的正常退出、无 RetroArch 进程（见维护 #2 报告），本次未重新连接/启动设备。
- 独立观察项：MRP 下方状态区域贴图错误保持 `OPEN / ROOT CAUSE UNKNOWN`；本次未调查/未修复。`artifacts/cores/` 与设备运行版本的基线差异（前序已有）保持原样，未修改正式 artifact 基线，后续发布时按治理流程另行处理。

## 6. 最终状态与本地证据

- 收尾 Git 状态（未提交）：
  - root `main` HEAD `51323992899b9b86fe42019c45ca0b82e4048145`：10 个已跟踪修改（同 §4.1）+ 8 个未跟踪（原 7 项 + 本报告 `docs/archive/management/MAINTENANCE-PROTECTION-20261225.md`）；无 staged。
  - `projects/retroarch` `bb10-adapt` HEAD `24c87b8f6508b7f4f95fc445fd1ce95a39a9d20d`：7 modified + 2 untracked（同 §4.2），无 staged。
  - `projects/mrp` `bb10-clean` HEAD `6ffd12dee2fe9deb654bf3e53fd65a065c65dd92`：2 modified（同 §4.3），无 staged。
  - `projects/java` `bb10-clean` HEAD `4a9f5ba20de3a59f73ad61fa28f61304b6816dc1`：clean。
- 本地保护/核验证据（未入 Git）：
  - 新备份：`out/backups/q10-maintenance-protection-20261225-SCVuhZ/`（`MANIFEST.md`、`SHA256SUMS`、workspace tar/patch、protected tar）
  - 旧备份：`out/backups/q10-core-startup-20261225-2E5Civ/`（未改）
  - 核验任务目录：`.work/maintenance-protection/`（`verify_evidence.py`、`backup-dir.txt`、`restore-verify/`、`verification/evidence-verify.log`、`verification/backup-restore-verify.log`、`verification/all-test-run-archives.log`、`verification/test-q10ctl-recheck.log`、`verification/protected-tar-list.txt`）
- 文档更新：本报告、`PROJECT-STATE.md`、`docs/INDEX.md`；未改写任何既有维护报告或历史报告。
