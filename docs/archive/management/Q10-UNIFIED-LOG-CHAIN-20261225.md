# Q10 RetroArch 1.3.6.3 统一日志链路缺失维护报告（2026-12-25）

> 独立维护任务报告；项目保持 `PROJECT-CLOSED / MAINTENANCE-ONLY`，不创建 M13；未执行 Git commit/push/tag。当前权威状态仍见 [`../../../PROJECT-STATE.md`](../../../PROJECT-STATE.md)。背景报告：[`Q10-RUNTIME-PERF-CAPTURE-20261225.md`](Q10-RUNTIME-PERF-CAPTURE-20261225.md)（该报告只记录其历史结论与未定位问题，未被改写）。

## 1. 最终任务状态

| 状态项 | 结果 |
|---|---|
| 根因确认 `ROOT CAUSE CONFIRMED` | **PASS**（两段同链路缺陷，见 §2） |
| 修复实施 `FIX IMPLEMENTED` | **PASS**（RetroArch 前端 + MRP core 最小修改） |
| Host 构建 `BUILD VERIFIED` | **PASS**（`./build.sh check/build/test`，ASan/UBSan Host 回归） |
| Q10 安装/设备验证 `DEVICE VERIFIED` | **PASS**（最终 BAR/core 与真机日志归档见 §6） |
| 回归 `REGRESSION VERIFIED` | **PASS**（Host 回归；Q10 单一正常路径实测；见 §7 未测范围） |
| 启动核心闪退 | **OBSERVED / ROOT CAUSE UNKNOWN**（独立问题，不在本次修复范围，未处理） |
| MRP 下方状态区域贴图错误 | **OBSERVED / ROOT CAUSE UNKNOWN**（独立问题，不在本次修复范围，未处理） |

## 2. 根因、置信度、直接证据与竞争假设

### 2.1 主根因（高置信度）：内容加载重入 `retroarch_main_init()` 把活动配置日志重置回控制台，且被阻断的配置读取不再重挂日志文件

证据链：

1. `projects/retroarch/tasks/task_content.c:241-282`：菜单加载内容/核心调用 `content_load()`，先调用 `rarch_ctl(RARCH_CTL_MAIN_DEINIT, NULL)`，随后再次调用 `retroarch_main_init(argc, argv)`。
2. `projects/retroarch/retroarch.c:1018`：`retroarch_main_init()` 每次入口调用 `retro_main_log_file_init(NULL)`。
3. 修改前 `projects/retroarch/verbosity.c:257-272` 的 `retro_main_log_file_init(NULL)` 无条件调用 `retro_log_file_reset_to_console()`，关闭并 flush 活动配置日志文件，把 `log_file` 设为 `stderr`、`log_file_cfg_active=false`。
4. `projects/retroarch/config.def.h:591` 在 `HAVE_MENU` 下 `default_block_config_read = true`；`projects/retroarch/configuration.c:1372-1375` 在首次 `config_set_defaults()` 中设置 `RARCH_CTL_SET_BLOCK_CONFIG_READ`。
5. `projects/retroarch/configuration.c:2810-2828`：`config_load()` 首检查 `RARCH_CTL_IS_BLOCK_CONFIG_READ` 并直接 `return`，跳过其后的 `retro_log_file_configure(settings->log_to_file, ...)`。`RARCH_CTL_MAIN_DEINIT` 不清除该阻断标志。
6. 结果：菜单阶段已打开的文件被关闭/flush 后，内容/核心/VMRP 日志全部写到 stderr；没有新日志文件生成。与旧归档（仅菜单，无 `Loading core/content`/VMRP）以及最终修复前后日志逐项对应。

Host 可证伪实验：`.work/q10-log-chain/repro_log_reinit.c`（真实 `verbosity.c` + `file_path.c/retro_stat.c`，ASan/UBSan）模拟 `retro_main_log_file_init(NULL)` 重入：
- 修复前：`active_before=1 active_after=0 logs=1 menu_in_first=1 game_in_first=0`（`rc=1`）；
- 修复后：`active_before=1 active_after=1 logs=1 menu_in_first=1 game_in_first=1`（`rc=0`）。

### 2.2 次根因（高置信度）：core-info 探测对已加载 core 调 `retro_set_environment()`，MRP 日志回调被清空

首轮 Q10 主修复验证日志（run v2）已包含 VMRP 初始化/加载日志，但缺少同一帧中紧邻前端 `Environ SET_MESSAGE: Game ended...` 之前的 `[VMRP] game ended; frontend shutdown suppressed` 与后续 unload/deinit 日志。

证据链：

1. `projects/retroarch/dynamic.c:300-330/336-360`：`libretro_get_system_info()` 通过 `libretro_get_system_info_lib()` 对给定 `.so` 调 `retro_set_environment()` 探测能力；对已加载的动态库（同一路径返回同一实例）会重入 live core 的 `retro_set_environment`。
2. `projects/retroarch/menu/menu_driver.c:303-325` 的 `menu_update_libretro_info()` 调用 `CMD_EVENT_CORE_INFO_INIT`/`CMD_EVENT_LOAD_CORE_PERSIST`，会在菜单/核心信息更新时探测核心；`command.c:1823` 调用 `libretro_get_system_info`。
3. 修改前 `projects/mrp/frontends/libretro/libretro.c:878-889` 的 `retro_set_environment()` 无条件 `log_cb = NULL; vmrp_log_set_callback(NULL);`，探测后 live MRP 日志退回 stderr，但 `env_cb` 仍工作（前端仍打印 `Environ SET_MESSAGE`）。
4. Host 回归在 `projects/mrp/tests/libretro_log_test.c` 新增 live-probe 用例：修复前 FAIL（`20 checks, 1 failed`，`live probe: callback retained across set_environment`）；修复后 PASS（`20 checks, 0 failed`）。日志：`.work/q10-log-chain/mrp-test-before.log` / `mrp-test-after.log`。

### 2.3 已排除/未采用的竞争假设

- **回调未提供 / 日志等级过滤**：Q10 run v2/v3 实际文件内含 `Environ GET_LOG_INTERFACE` 与 `[VMRP] init/load/startVmrp` 行；配置 `libretro_log_level="0"`、`log_verbosity="true"`，排除。
- **路径/配置未开启**：配置 `log_to_file="true"`、`log_dir=""`；新 BAR 每次启动创建 `<appdata>/logs/retroarch-YYYYMMDD-HHMMSS-PID.log`，排除。
- **旧归因“非正常退出导致缓冲尾部丢失”**：上一任务已明确撤销；本轮 run v2 为正常退出仍缺日志，且通过主根因/次根因解释并修复，进一步排除。
- **MRP 退出修复回退或桥接生命周期**：未改 `br_exit`/`mr_exit`；`run_bridge_lifecycle_test.sh` 3 周期 PASS；MRP 日志修复仅涉及日志回调生命周期。
- **启动核心闪退/贴图错误与日志链路**：未发现直接因果证据；两项仍按用户要求分别标记 `OBSERVED / ROOT CAUSE UNKNOWN`，不混入修复结论。

## 3. 修复内容、因果、影响与副作用

### 3.1 `projects/retroarch/verbosity.c`

- 在 `retro_main_log_file_init(const char *path)` 开头增加：
  `if (path == NULL && log_file_cfg_active && log_file_owned) return;`
- 因果：内容加载重入 `retroarch_main_init()` 调用 `retro_main_log_file_init(NULL)` 时，若配置日志文件仍活动，不再关闭/降级到 stderr；后续 `config_load()` 被阻断也不影响同一文件继续写入，直到正常 `retro_log_file_deinit()`/`retro_log_file_configure(false)` 关闭。菜单、core/content、VMRP 与退出阶段保持同一文件。
- 影响/副作用：仅改变 `path == NULL` 且配置日志处于活动 owned 状态时的重入行为；初始启动、`log_to_file=false`、显式 `--log-file` legacy 路径、显式重新配置、`retro_main_log_file_deinit()` 保持原行为。

### 3.2 `projects/mrp/frontends/libretro/libretro.c`

- `retro_set_environment()` 仅更新 `env_cb` 并调用 `SET_SUPPORT_NO_GAME`，不再清空 `log_cb`/`vmrp_log_set_callback`。生命周期清除/刷新仍由 `retro_init()`（先清空后重新获取）与 `retro_deinit()`（unload/deinit 日志后清空）负责。
- 因果：core-info 探测重入环境回调不再丢失 live core 日志；后续 `[VMRP] game ended/unload/deinit` 回调恢复投递。
- 影响/副作用：未改 VMRP 模拟器、退出回调、桥接逻辑或持久化；既有 stale-callback 回归（refuse/null callback、reinit、deinit）继续通过。

### 3.3 测试变更

- `projects/retroarch/tests/qnx/logging/test_logging.c`：新增 reinit 回归，验证同一文件保留菜单/core/VMRP marker、无分裂文件、deinit 关闭。
- `projects/mrp/tests/libretro_log_test.c`：新增 live `retro_set_environment` 探测后回调保持用例。

## 4. Host 构建与测试

| 检查 | 结果 |
|---|---|
| `projects/retroarch/tests/qnx/run_host_regressions.sh`（ASan/UBSan） | **PASS**：`LOGGING_TEST 47/47`、QNX-default `48/48`、`CONFIG_LOGGING_TEST 14/14`，其余 QNX input/ctx/alsa/platform 回归 PASS |
| `projects/mrp/tests/run_libretro_log_test.sh` | **PASS**：修复前 `20 checks, 1 failed`（复现 live-probe 缺陷）；修复后 `20 checks, 0 failed` |
| `projects/mrp/tests/run_bridge_lifecycle_test.sh` | **PASS**：3 周期 |
| `./build.sh check` | **PASS**：`ENV_CHECK=PASS` |
| `./build.sh build` | **PASS**：最终 BAR `out/releases/build-20261225-134643/RetroArch-BB10-1.3.6.3-ES2-dev-g5132399-dirty-20261225-134643.bar`，84,051,481 B，SHA256 `47198060c2eea488831aa804f8e78dbecc4ca46640caedb25e766a8175328af3` |
| `./build.sh test` | **PASS**：`BASIC_TESTS 19/19`、`LOGGING_TEST 47/47` + QNX-default `48/48`、`CONFIG_LOGGING_TEST 14/14` |
| BAR payload 身份 | `RetroArch`：`3609394059 / 1852482 B`，SHA256 `54e8c709831964883179ee0b5536a8b603c7ac0e48251195daa2f74a11c870a3`；`vmrp_libretro_qnx.so`：`3682355045 / 311805 B`，SHA256 `1354c1d6f147e73aea6ba30f977d7ec281b4ac064a9accb974db7bc681315a39`；`nano_j2me_libretro_qnx.so`：`105237146 / 2961723 B`；BAR payload 与 `out/cores` 一致 |
| 中间 BAR（主修复，首轮真机） | `out/releases/build-20261225-125210/...bar`，84,051,510 B，SHA256 `a416a6b861d62aec17aabd55dd579e3c10cb9bb96b223d4665b50f5647dda527`；保留为证据，最终设备使用 `build-134643` |

## 5. 独立 Reviewer 记录

- Reviewer 会话：`ses_d5473c9bfffenS8S1f2rYwqldi`（独立只读，未修改文件/设备）。
- 首轮范围：`projects/retroarch/verbosity.c` + `test_logging.c` 及根因链源码；结论 **`ACCEPTED WITH NOTES`**，`MUST_FIX: 无 / SHOULD_FIX: 无`；未验证项：主 Agent 提供测试/构建结果未由 Reviewer 独立重跑、设备未验证、完整 diff 快照未提供。
- 定向复审范围：MRP `retro_set_environment` 回调保留、`libretro.c:877-931`、新增 live-probe 测试与 `vmrp_log.c` 生命周期；结论 **`ACCEPTED WITH NOTES`**，`MUST_FIX: 无 / SHOULD_FIX: 无`；NOT_VERIFIED：新 BAR 未安装/设备未复测（后续由主 Agent 按 §6 完成）；提示 unload/deinit 日志依赖实际生命周期调用，需在设备上分别确认（本轮 v3 已确认 `[VMRP] unload`、`[VMRP] deinit` 均出现）。
- 最终文档/证据复审（同一 Reviewer 会话）：核对最终日志 349 行、行号阶段、`final.json`/`SHA256SUMS`、设备状态记录、BAR build-info/身份、旧报告未被改写、`PROJECT-STATE.md`/`docs/INDEX.md` 登记后结论 **`ACCEPTED WITH NOTES`**；`MUST_FIX: 无`；唯一 `SHOULD_FIX` 为 `PROJECT-STATE.md` 维护基线核验日期仍为 2026-12-24 与新报告冲突，已修正为 2026-12-25；NOT_VERIFIED：Reviewer 不执行 shell，未独立重算 BAR/测试/设备，仅核对可读证据与文档一致性。

## 6. Q10 真机验证

### 6.1 设备/安装状态

- 设备：BlackBerry Q10，hostname `BLACKBERRY-3959`，QNX 8.0.0 armle；应用 `com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas`，版本 `1.3.6.3`，`Application-Development-Mode=false`。
- 最终安装 BAR：`out/releases/build-20261225-134643/...bar`（`install-bar-136.sh` 首次连接 443 超时失败后仅重试一次成功；无无限重试）。
- 设备核验（只读）：
  - `/apps/.../native/RetroArch` cksum `3609394059 / 1852482`，与最终 BAR payload 一致；
  - appdata `data/cores/vmrp_libretro_qnx.so` cksum `3682355045 / 311805`，与最终 BAR/`out/cores` 一致；`nano_j2me_libretro_qnx.so` `105237146 / 2961723`；
  - 配置 `log_to_file="true"`、`log_dir=""`、`log_verbosity="true"`、`libretro_log_level="0"`（cksum `671725410 / 51449`）；未修改其他配置。
  - 旧 core 备份：`.work/q10-log-chain/device/backup/vmrp_libretro_qnx.so.before-mrp-fix`（`2679458164 / 311813`，从中间 BAR 提取保留）与历史备份 `.work/q10-runtime-perf/20261225-runtime/backup/` 均未删除。
- 测试结束后 RetroArch 进程已正常退出，无残留进程；一个 PID 仅生成一个日志文件。

### 6.2 最终验收 run（v3）

- 运行：`q10ctl live --label q10-log-chain-v3 --interval 10 --duration 7200` → run_id **`20261225T055623Z-q10-log-chain-v3-fb1468`**；42 polls（read 6 / no_change 36），0 失败，0 resync，事件 28（lifecycle 24 / warn 1 / performance 3）。
- 最终归档：`out/logs/test-runs/20261225T055623Z-q10-log-chain-v3-fb1468/`
  - `logs/log`：16,634 B，设备/归档 cksum `2428646360`，SHA256 `e31a6fb455322c66d09ba593af6043c5e6e40351e07ec29be42b86997f0e8727`
  - `logs/log.gz`：1,980 B，SHA256 `33aa9968442a1400f7b2989d08de3615b7a54cb845c0194960c6b7536651a957`
  - `final.json` SHA256 `71d15d917bd774496a9244c835a7571b9dc8668b3ffd30e9626f3398be9af0ae`
  - `finalize --user-confirmed --compression host`：`status=complete`、`evidence_complete=true`；`checks` 六项全 `true`（size/cksum/device unchanged/stable/post-status/gzip）；`sha256sum -c SHA256SUMS` 全 OK、`gzip -t` OK。
- 设备原日志路径：`/accounts/1000/appdata/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/logs/retroarch-20261225-135619-200720556.log`（16,634 B，cksum `2428646360`，Dec 25 14:03；同 PID 仅 1 个日志文件）。

### 6.3 同一份统一日志的阶段证据（行号基于归档 `logs/log`）

| 阶段 | 证据行 |
|---|---|
| 菜单启动/初始化 | 1–101（`Video @ 720x720`、EGL/GL、菜单内容历史等） |
| 内容加载重入前端 | 104–106（`=== Build`、`Version`） |
| core 加载 | 108 `Loading dynamic libretro core from: ".../data/cores/vmrp_libretro_qnx.so"`；109 `SET_SUPPORT_NO_GAME`；110 `GET_LOG_INTERFACE` |
| VMRP 回调/初始化 | 111–112 `[VMRP] init: VMRP core 1.0 (MIDI enabled)` / `[VMRP] init: log callback registered` |
| 内容加载 | 113 `正在加载内容文件: .../神兽传说.mrp`；116 `[VMRP] load: ...`；119–127 content 映射、`startVmrp`、`guest started`、`loaded ...`；135 `Video @ 960x960` |
| 游戏运行 | 128–227（EGL/GL、运行时状态、保存恢复等正常路径） |
| 游戏退出/回调 | 228 `[VMRP] bridge: guest exit()`；229 `[VMRP] game exit requested`；230 `[VMRP] game ended; frontend shutdown suppressed`；231 前端 `Environ SET_MESSAGE: Game ended...` |
| 内容卸载/core 去初始化 | 234 `No content, starting dummy core.`；236 `[VMRP] unload: .../神兽传说.mrp`；237 `[VMRP] freeVmrp: releasing guest memory and runtime`；238 `[VMRP] deinit: VMRP core` |
| 回菜单/退出落盘 | 240–343 重入菜单 dummy core、334/336 历史写回、345 `已保存新配置`、347 写 playlist；文件完整关闭（无截断） |

结论：**菜单、core/content 生命周期、VMRP 回调与退出阶段均在同一份统一日志文件中完整记录并落盘**。首轮主修复 run v2（`20261225T053406Z-q10-log-chain-v2-9a03a2`，raw 16,180 B cksum `1456254799`）保留作为主根因独立证据；run v1（`20261225T050347Z-q10-log-chain-v1-94bb6a`，仅菜单 935 B、0 事件）保留为等待测试历史，不作为验收依据。

## 7. 未验证项、风险与独立观察项

- **启动核心闪退**：`OBSERVED / ROOT CAUSE UNKNOWN`；本次未复现/修复；本次 Q10 用户经正常 MRP 内容加载运行，未出现该闪退；不得将日志修复与闪退根因混同。
- **MRP 下方状态区域贴图错误**：`OBSERVED / ROOT CAUSE UNKNOWN`；本次未复现/修复，日志修复不处理渲染问题。
- **Java core/其他 core 的类似探测回调行为**：本次只修改并验证 MRP core 的 `retro_set_environment` 回调保留；Java core 及其它动态 core 在类似 core-info 探测下是否清空 `log_cb` 未测试（`NOT TESTED`），不宣称全局修复。
- **QNX 平台其它边界**：仅完成本路径正常加载/退出验证，未测试崩溃/异常退出、强制断电、磁盘满、日志目录权限错误等场景。
- **旧归档/旧 BAR**：`out/releases/m11-20261223/RetroArch.bar` 正式 M11 BAR 未修改；历史 `out/logs/test-runs/` 未删除；本任务新增归档仅本地保留。
- **设备端遗留 core dump**：`RetroArch.core`（Dec 25 11:46，417792 B）等原有文件未删除、未调查（属独立启动闪退观察证据）。

## 8. 最终 Git 状态与证据路径

- 根仓库 `main` HEAD `51323992899b9b86fe42019c45ca0b82e4048145`（未 commit/push）；既有任务前未提交修改（`.gitignore`、`AGENTS.md`、`PROJECT-STATE.md`、`docs/INDEX.md`、`docs/PROJECT-STRUCTURE.md`、`docs/operations/*`、`tools/deploy/*`、既有 20261224 归档文件、`opencode.json` 等）保留；本次新增本报告、更新 `PROJECT-STATE.md`、`docs/INDEX.md`。
- `projects/retroarch` `bb10-adapt` HEAD `24c87b8f6508b7f4f95fc445fd1ce95a39a9d20d`，未提交修改：`verbosity.c`、`tests/qnx/logging/test_logging.c`。
- `projects/mrp` `bb10-clean` HEAD `6ffd12dee2fe9deb654bf3e53fd65a065c65dd92`，未提交修改：`frontends/libretro/libretro.c`、`tests/libretro_log_test.c`。
- `projects/java` 干净，未修改。
- 本地证据（均未入 Git）：
  - `.work/q10-log-chain/checkpoint.md`、`repro_log_reinit.c`、`repro-before.log` / `repro-after.log`、`host-regressions-after.log`、`mrp-test-before.log` / `mrp-test-after.log`、`mrp-bridge-test.log`；
  - `.work/q10-log-chain/build/`（`check*.log`、`build*.log`、`test*.log`、`verify2/`）；
  - `.work/q10-log-chain/device/`（`pre-install.txt`、`post-install.txt`、`install*.log`、`post-install2.txt`、`live-v*-session.log`、`finalize-v3.out`、`verified-v3-raw.log`、`final-v3.json`、`post-run-v3.txt`、`backup/`）；
  - 最终归档 `out/logs/test-runs/20261225T055623Z-q10-log-chain-v3-fb1468/`；中间/历史 run `...053406Z...v2...`、`...050347Z...v1...`。
- 未执行任何 `git commit`、`git push`、tag 或远端操作。
