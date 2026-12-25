# Q10 RetroArch 1.3.6.3 启动核心闪退专项维护报告（2026-12-25）

> 独立维护任务报告；项目保持 `PROJECT-CLOSED / MAINTENANCE-ONLY`，不创建 M13；未执行 Git commit/push/tag。当前权威状态见 [`../../../PROJECT-STATE.md`](../../../PROJECT-STATE.md)。前序统一日志链报告 [`Q10-UNIFIED-LOG-CHAIN-20261225.md`](Q10-UNIFIED-LOG-CHAIN-20261225.md) 与运行时性能采集报告 [`Q10-RUNTIME-PERF-CAPTURE-20261225.md`](Q10-RUNTIME-PERF-CAPTURE-20261225.md) 保留原文，不改写历史结论。

## 1. 最终任务状态

| 状态项 | 结果 |
|---|---|
| 最终验收状态 | **`PASS — CORE STARTUP ISSUE RESOLVED`** |
| 根因确认 `ROOT CAUSE CONFIRMED` | **PASS**（高置信度；见 §2） |
| 修复实施 `FIX IMPLEMENTED` | **PASS**（MRP 能力声明 + RetroArch 输入/NULL 防护最小修复） |
| Host 构建 `BUILD VERIFIED` | **PASS**（`./build.sh check/build/test`，ASan/UBSan Host 回归） |
| Q10 安装/设备验证 `DEVICE VERIFIED` | **PASS**（新 BAR + 同步 MRP 核心；`q10ctl` 归档校验通过；用户人工验证“启动核心”入口已不再显示、正常 MRP 游戏可运行与正常退出、无闪退） |
| 回归 `REGRESSION VERIFIED` | **PASS**（Host 定向/全量回归 + Q10 单一正常路径实测；见 §7 未测范围） |
| 贴图错误（MRP 下方状态区域） | **`OBSERVED / ROOT CAUSE UNKNOWN`**（独立观察项，不在本次修复范围，未处理） |

## 2. 根因、置信度、直接证据与竞争假设

### 2.1 主根因：MRP 错误声明支持 no-game，暴露无效“启动核心”入口并进入无内容启动/失败路径；随后空输入驱动数据被 QNX 输入回调解引用

**根因置信度**：入口与直接崩溃机制为**高**（既有 QNX core dump + 源码调用链）；原始崩溃发生前完整逐行分支日志不存在（旧 BAR 尚未包含统一日志文件链路修复），完整 teardown 时序为基于 core/source 的中高置信度推断，但已由修复后 Q10 入口消失与正常加载/退出验证支持。

证据链：

1. **既有 Q10 core dump（只读取证，非本次新测试）**：设备 `/accounts/1000/appdata/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/logs/RetroArch.core`，417,792 B，cksum `3587553545`，mtime `Dec 25 11:46`，SHA256 `fc0331df363ca703673274e1e378193e5d8daf6781868d6f5b2c0853ae0c60af`；复制至 `.work/q10-core-startup/evidence/RetroArch-20261225-1146.core`。原始 bundle 对应首次统一日志 BAR `build-20261225-111659` 的 `RetroArch`（cksum `4144440998/1852482`）。
2. **BBNDK `ntoarm-gdb` 分析**：`SIGSEGV`，崩溃 PC `qnx_input_state+116`，指令 `ldrb r5,[r0]`，`r0=0`（输入驱动数据 `qnx == NULL`）；回溯 `qnx_input_state <- input_poll <- core_run <- runloop_iterate`。`core_run` 返回地址对应 LATE poll 路径：`core_poll_type == 2`（设备 `input_poll_type_behavior="2"`）且 `core.retro_run()` 返回后 `core_input_polled == 0` 时调用 `input_poll()`。trace 见 `.work/q10-core-startup/evidence/gdb-{backtrace,detail,disasm,stack,globals,globals2,sections}.txt`。
3. **MRP 能力声明矛盾**：`projects/mrp/frontends/libretro/libretro.c` 的 `retro_set_environment()` 原来始终向环境回调发送 `RETRO_ENVIRONMENT_SET_SUPPORT_NO_GAME`，负载 `no_game = true`；但 `retro_load_game(NULL)` 明确 `return false`（需要 MRP 内容文件）。MRP 不应声明可无内容运行。
4. **RetroArch 入口机制**：`projects/retroarch/command.c` 的 `CMD_EVENT_LOAD_CORE_PERSIST` 通过 `RARCH_MENU_CTL_LOAD_NO_CONTENT_GET` 取得 `menu_driver_load_no_content` 的指针并传给 `libretro_get_system_info()`；`projects/retroarch/dynamic.c` 调用核心 `retro_set_environment(environ_cb_get_system_info)` 探测能力，`SET_SUPPORT_NO_GAME` 的值直接写入该指针。因此 MRP 交付 `true` 后 `menu_driver_load_no_content == true`；`projects/retroarch/menu/menu_displaylist.c` 仅在 `RARCH_MENU_CTL_HAS_LOAD_NO_CONTENT` 为真时把 `MENU_ENUM_LABEL_START_CORE`（中文“启动核心”）加入主菜单。修复前因此暴露了 MRP 不支持的“启动核心”入口。
5. **触发与崩溃**：`Start Core` 动作（`menu_cbs_ok.c`）调用 `CONTENT_MODE_LOAD_NOTHING_WITH_CURRENT_CORE_FROM_MENU`，清空内容并重入当前核心初始化/无内容加载；MRP 拒绝 `retro_load_game(NULL)`，失败/回退路径后输入驱动数据为空（`current_input_data == NULL`），runloop 的 LATE `input_poll()` 调用 QNX 输入回调 `qnx_input_state(NULL, ...)`，空指针解引用导致 SIGSEGV。旧 core stack 字符串还保留了此前已加载 MRP 游戏 `神兽传说.mrp` / `startVmrp` 上下文，与用户“之前可玩 MRP、点击启动核心后闪退”的观察一致。
6. **相关防御缺口**：`core_load_game()` 原先在检查 `load_info->content` 大小/`elems`/首元素 data 前直接解引用 `load_info->content->elems[0].data`；`qnx_input_poll()`/`qnx_input_state()` 与通用 `input_poll()`/`input_state()` 未防护 NULL 驱动数据。虽非本次 core dump 的直接 PC，但同属异常/空内容路径风险，已一并最小加固。

### 2.2 已排除/未采用的竞争假设

- **前序统一日志修复回退或日志回调问题**：本次日志完整记录 MRP init/load/unload/deinit；core dump 崩溃 PC 与日志回调无关，排除。
- **VMRP 退出修复（`br_exit`/`mr_exit`）回退或桥接生命周期**：未修改 VMRP 退出回调；正常游戏退出日志包含 `guest exit → game exit requested → game ended (frontend shutdown suppressed) → unload/freeVmrp/deinit`，排除。
- **仅需调整 `input_poll_type_behavior`/video 参数**：该配置是 LATE poll 的前置条件，不是根因；根因是无内容启动失败后 `current_input_data == NULL` 仍进入输入状态解引用；未修改用户配置来掩盖问题。
- **视频/渲染潜在问题或贴图错误**：崩溃为输入回调空指针，不在 GL/贴图路径；贴图错误继续独立标记 `OBSERVED / ROOT CAUSE UNKNOWN`，本次未修改渲染代码。
- **动态加载器/ABI/内存破坏**：现有 core dump 直接证明崩溃时 `qnx_input_state` 收到 NULL `data`（`r0=0`），调用栈明确；未发现支持动态加载器/ABI/内存破坏假说的证据，当前不将其作为领先假说；但原始失败过程的完整 teardown 分支未被逐行复现，不能据此宣称已单独排除所有上游导致 NULL 的可能。Host 构建与 Q10 正常加载均通过。

## 3. 修改文件、因果、影响与范围

本次任务新增修改（均未提交；前序统一日志链的既有未提交修改保留，不回退）：

| 文件 | 修改 | 因果/影响 |
|---|---|---|
| `projects/mrp/frontends/libretro/libretro.c` | `retro_set_environment()` 的 `no_game` 从 `true` 改为 `false` | 与 `retro_load_game(NULL)` 拒绝行为一致；不让 RetroArch 为 MRP 暴露无内容“启动核心”入口。保留前序日志回调生命周期修复与退出修复 |
| `projects/mrp/tests/libretro_log_test.c` | 捕获 `SET_SUPPORT_NO_GAME` 负载；增加“normal: no-game capability not advertised”“normal: NULL content rejected”两项检查 | 固化能力声明与拒绝空内容回归（22 checks） |
| `projects/retroarch/input/drivers/qnx_input.c` | `qnx_input_poll()`/`qnx_input_state()` 对 `data == NULL` 防护（直接返回/返回 0） | 防止驱动 teardown/失败路径空驱动数据被 libretro 轮询回调解引用；不改变有效输入行为 |
| `projects/retroarch/input/input_driver.c` | `input_poll()`/`input_state()` 对 `current_input`、回调指针、`current_input_data` 为 NULL 保护 | 纵深防护，避免无有效输入驱动状态时调用驱动；有效状态仍正常分发 |
| `projects/retroarch/core_impl.c` | `core_load_game()` 在解引用 `content->elems[0].data` 前检查 `content`、`size > 0`、`elems` 与首元素 data | 空内容列表/无效内容结构安全走 `retro_load_game(NULL)`，不 NULL 解引用 |
| `projects/retroarch/tests/qnx/input/test_qnx_input.c` | 增加 `qnx_input_poll(NULL)` 与 `qnx_input_state(NULL, ...)` 回归断言 | 覆盖直接崩溃点防护 |
| `projects/retroarch/tests/qnx/input/test_input_driver_null.c`（新增） | 真实 `input_driver.c` + fake driver：NULL data 时不回调，恢复有效 data 后正常调用 | 覆盖通用输入包装层保护（ASan/UBSan + LeakSanitizer） |
| `projects/retroarch/tests/qnx/core/test_core_load_game.c`（新增） | 真实 `core_impl.c` + fake `retro_load_game`：空路径、零大小 content、NULL load_info、非空内容路径 | 覆盖空内容/空列表边界防护 |
| `projects/retroarch/tests/qnx/run_host_regressions.sh` | 纳入上述两项新增 Host 回归 | 保持回归门禁 |

范围说明：未修改 VMRP 退出逻辑、渲染/贴图代码、用户配置默认值、Java 项目、正式 M11 BAR、历史 BAR/日志/证据；未提交/推送/打标签。前序任务改动 `projects/retroarch/verbosity.c`、`tests/qnx/logging/test_logging.c` 与此前 MRP logging 修改保持原样。

## 4. Host 构建与测试

| 检查 | 结果 |
|---|---|
| `projects/mrp/tests/run_libretro_log_test.sh` | **PASS**：`MRP_LIBRETRO_LOG_TEST: 22 checks, 0 failed` |
| `projects/retroarch/tests/qnx/run_host_regressions.sh`（ASan/UBSan） | **PASS**：`QNX_INPUT_REGRESSION_PASS`、`INPUT_DRIVER_NULL_TEST_PASS`、`CORE_LOAD_GAME_TEST_PASS`、`QNX_CTX_REGRESSION_PASS`、`ALSA_QSA_REGRESSION_PASS`、`PLATFORM_QNX_REGRESSION_PASS`、`LOGGING_TEST 47/47` + QNX-default `48/48`、`CONFIG_LOGGING_TEST 14/14`、`QNX_HOST_REGRESSIONS_PASS` |
| `./build.sh check` | **PASS**：`ENV_CHECK=PASS`（qnx-toolchain 4.6.3 / java 17.0.21.1） |
| `./build.sh build` | **PASS**：最终 BAR `out/releases/build-20261225-145408/RetroArch-BB10-1.3.6.3-ES2-dev-g5132399-dirty-20261225-145408.bar`，84,051,462 B，SHA256 `55cbfc535a760f733625fca5c66f96e4bdae1607f17d6122bcbc940a3efc7a28`；bar-metadata/barchecker/write-manifest PASS |
| `./build.sh test` | **PASS**：`BASIC_TESTS 19/19`、host-gates、MRP bridge lifecycle、MRP libretro log、logging/config 回归全部 PASS |
| BAR payload 身份 | `RetroArch`：cksum `1279189316 / 1852482 B`，SHA256 `f1bd3e197b270072f62e6d22da4baa26cd386083006a8c4e54d2322728948ecb`；`vmrp_libretro_qnx.so`：cksum `870779460 / 311809 B`，SHA256 `5214a34565c458c5596a8406ae7b663a1f91689044dae158e209bb5253d374a7`；`nano_j2me_libretro_qnx.so`：cksum `105237146 / 2961723 B`；BAR payload 与 `out/cores` 一致 |

说明：`artifacts/cores/` 仍是前序跟踪的旧基线（`vmrp 2095846700/307122`、`nano 1050676609/2957635`），因此 `deploy-136.sh --check` 会报告 cores drift；本次未用旧 artifact 做 `--apply` 覆盖设备，而是安装新 BAR 并显式同步 `out/cores` 最新核心。此基线差异为前序已有状态，未在本次任务修改正式 artifact 基线。

## 5. 备份、证据保护与校验

### 5.1 任务前恢复备份（已创建并验证）

- 位置：`out/backups/q10-core-startup-20261225-2E5Civ/`（由 `/out/` 忽略，未入 Git）；366M；清单 `MANIFEST.md`、`SHA256SUMS` 完整。已解包到 `/tmp/opencode/q10-backup-restore-test` 逐文件 SHA256 校验一致。
- 覆盖既有工作区与保护产物：
  - `root-workspace.tar.gz` 112K，SHA256 `d30a7b2bd3f94672cf896e222bfbc22086c06c64a21f91e6d8d4a9d2f1f6e074`；`root-uncommitted.patch` 192K，SHA256 `946ee896e6defe2055c9d7ac89171322217d1dd3440073cdb14d54cd5c68067d`
  - `retroarch-workspace.tar.gz` 7.5K，SHA256 `e11f31544038f7c625476e736bce365aeefdb6f4baa0f1d8d6474aac4e30c2ee`；`retroarch-uncommitted.patch` 2.8K，SHA256 `34ffe5d6946ca5c3ebdeacd4927920615ae89990916713da91c5bbdb932d5928`
  - `mrp-workspace.tar.gz` 14K，SHA256 `4f4d0cca1968a95dc58087a77bf4cd8bdf7a653eb248739846edf3f1c48424d0`；`mrp-uncommitted.patch` 1.9K，SHA256 `42b4903265c7eec2a3ed8f6444506080373b44eaba0632815aeee61822108aca`
  - `protected-artifacts-evidence.tar` 366M（383,016,960 B），SHA256 `f0eb8439c6e9f040f88951f76d882a8f9854e8bda4d5c715e9fb9a264356d2b5`；包含 `out/releases/build-20261225-111659/125210/134643`、`out/logs/test-runs/` 既有归档、`.work/q10-log-chain/`、`.work/q10-runtime-perf/20261225-runtime/`。
- 全部既有备份（`out/backups/`、`.work/q10-log-chain/device/backup/`、`.work/q10-runtime-perf/20261225-runtime/backup/`）均保留未覆盖。SHA256SUMS 全部 OK。

### 5.2 设备修改前只读备份（本任务本地）

- `.work/q10-core-startup/device/backup/retroarch.cfg.before`：51,449 B，SHA256 `93f848c1d335e3f182655dac7231820a7ec8e2b6fa00696e550356dd6fd84f24`，设备cksum `671725410/51449`。
- `.work/q10-core-startup/device/backup/vmrp_libretro_qnx.so.before`：311,805 B，cksum `3682355045`，SHA256 `1354c1d6f147e73aea6ba30f977d7ec281b4ac064a9accb974db7bc681315a39`（前序统一日志版本，可回滚）。
- 安装/同步后设备核对：`native/RetroArch` cksum `1279189316/1852482`；`native/assets/cores/vmrp_libretro_qnx.so` 与 appdata `data/cores/vmrp_libretro_qnx.so` 均 cksum `870779460/311809`；`retroarch.cfg` cksum `671725410/51449` 未变。旧设备 core dump 保留未改：417,792 B，cksum `3587553545`，mtime `Dec 25 11:46`。

## 6. 独立 Reviewer 记录

- Reviewer 会话：`ses_d54042970ffegkbDPAlZmP2aLD`（仅只读，不改文件/不执行 shell/不操作设备）。
- 首轮审查范围：根因证据/core dump/回溯、MRP `no_game` 能力与测试、QNX 输入与通用输入防护、`core_load_game` 空内容防护、Host 测试结果与平台兼容性。
  - 结论：**`ACCEPTED WITH NOTES`**。
  - 问题：`MUST_FIX: 无`；`SHOULD_FIX: 补测 RetroArch 层实际空内容/空指针保护分支`；`NOT_VERIFIED`：完整 diff 快照、备份、测试与 BAR 独立复核（Reviewer 不执行 shell）、Q10 真机验证尚未完成。
  - 根因意见：core dump 支持 NULL input data 崩溃位置与修复；MRP `no_game=false` 与实际拒绝行为一致；但 core 字符串不能单独证明点击“启动核心”是唯一 teardown 原因，需真机回归确认。
- 定向复审（补测后）：审阅新增 `test_core_load_game.c`、`test_input_driver_null.c` 及 `run_host_regressions.sh` 接入与运行结果；结论 **`ACCEPTED WITH NOTES`**，先前 **SHOULD_FIX 已解决**，`MUST_FIX: 无`。
  - 剩余 `OPTIONAL`：可再补 `content->elems == NULL` 与 `size > 0` 但首元素 `data == NULL` 两个边界用例（未加，不影响定向通过）；`NOT_VERIFIED`：Reviewer 不执行测试，Q10 真机验证当时尚未进行。
- 最终文档/证据复核（本轮，会话 `ses_d54042970ffegkbDPAlZmP2aLD`）：结论 **`ACCEPTED WITH NOTES`**。已核对新报告/`PROJECT-STATE.md`/`docs/INDEX.md` 与可读设备快照、`final.json`/`meta.json`/`SHA256SUMS`/`logs/log` 记录一致（归档六项校验均 true、`evidence_complete=true`；`SET_SUPPORT_NO_GAME: no` 与 MRP 生命周期日志存在；Host 压缩方式如实记录；前序历史报告与 M11 正式基线未被改写/混淆；贴图问题仍独立标为 `OBSERVED / ROOT CAUSE UNKNOWN`）。`MUST_FIX: 无`；`SHOULD_FIX` 两项（补录本轮复核结论、将 §2.2 “动态加载器/ABI/内存破坏”的“已排除”措辞收敛为“无证据/非领先假设”并保留完整 teardown 时序推断披露）已在本文件最终版修正；`OPTIONAL: 无新增`；`NOT_VERIFIED`：Reviewer 不执行 shell，因此未独立重算 `SHA256SUMS` 与归档字节、未读取 BAR 二进制/安装日志/完整备份 tar、未独立核对 Git 状态/构建与 Host 测试结果/人工操作经过；原始崩溃路径未在修复后复现，真机证据验证入口隐藏与正常 MRP 加载/退出，而非旧故障时序的逐分支复现。上述意见不改变对 Host/真机验收证据的接受判断。
- 修订后最终定向确认（同一会话 `ses_d54042970ffegkbDPAlZmP2aLD`）：**`ACCEPTED WITH NOTES`**；确认 §2.2 已保留 teardown 时序未逐行复现/不能排除所有上游原因的限制，§6 已记录复核结论/遗留意见/NOT_VERIFIED；**`MUST_FIX: 无`、`SHOULD_FIX: 无`，文档可关闭**。
- 说明：Reviewer 的结论不替代主 Agent 最终验证；主 Agent 已完成构建、Host 回归、Q10 安装/人工验证与归档校验。

## 7. Q10 安装与真机验证

### 7.1 安装与设备状态

- 设备：BlackBerry Q10 `BLACKBERRY-3959`（QNX 8.0.0 armle），应用 `com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas` 1.3.6.3。
- 安装命令：`install-bar-136.sh 100.74.248.99 out/releases/build-20261225-145408/...bar`；一次成功（`device/install.log`，`result::success`，84,051,462 B）。密码仅用于该次授权安装，未写入仓库/日志/报告。
- 设备应用核心同步：将 `out/cores/vmrp_libretro_qnx.so`（SHA256 `5214a345...`）上传到 appdata `data/cores/.vmrp_core_startup.tmp`，校验 cksum 后设置 owner `89:10192`、mode `755`，原子 `mv` 覆盖目标；同步后核对见 §5.2。
- 设备安装前后 `retroarch.cfg` cksum 一致，未额外修改配置；未修改其他设备文件/用户数据/系统设置。

### 7.2 用户人工验证与日志归档

- 采集：`q10ctl live --label q10-core-startup-v1 --interval 10 --duration 1800`，run_id **`20261225T070716Z-q10-core-startup-v1-c1e4cc`**，41 polls 全成功（0 错误），58 filtered events；用户完成测试并确认后以 SIGINT 正常停止。
- 用户手工操作（Agent 未自动启动/打开游戏或模拟输入）：手工打开 RetroArch；系统授权如出现由用户自行处理；确认主菜单/核心界面**不再显示“启动核心”**；手工选择并打开普通 MRP 游戏《神兽传说》，正常运行；正常退出游戏回菜单，再正常退出 RetroArch；未报告闪退/卡死。
- 最终归档：`out/logs/test-runs/20261225T070716Z-q10-core-startup-v1-c1e4cc/`
  - `logs/log`：18,466 B，设备/归档 cksum `583859333`，SHA256 `e5038d43c0c898aff1b0b2f58ea3c456c4802e3c810e8d509910e5757b5b4894`（设备原路径 `/accounts/1000/appdata/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/logs/retroarch-20261225-151052-219959430.log`）
  - `logs/log.gz`：2,283 B，SHA256 `5d2d3586c09fd5cb7c72d60ec21207295d21473175526796f3ca614dcd4b247e`
  - `final.json` SHA256 校验见归档 `SHA256SUMS`；`finalize --user-confirmed --compression host` 返回 `status=complete`、`evidence_complete=true`，6 项 checks 全部 `true`（size/cksum/device unchanged/stable/post-status/gzip）；`sha256sum -c SHA256SUMS` 全 OK，`gzip -t` OK。
- 设备运行后只读复核（`.work/q10-core-startup/evidence/post-run-v1.txt`）：无 RetroArch 残留进程；旧 `RetroArch.core` mtime/cksum 未变化（无新崩溃转储）。

### 7.3 同一份归档日志的阶段证据（行号基于 `logs/log`，共 364 行）

| 阶段 | 行号/证据 |
|---|---|
| 菜单启动 | 1–106（EGL/GL、菜单、内容历史等） |
| 内容/core 加载 | 107 `=== Build`；111 `Loading dynamic libretro core .../data/cores/vmrp_libretro_qnx.so`；119 **`Environ SET_SUPPORT_NO_GAME: no.`**；125 `GET_LOG_INTERFACE` |
| VMRP 初始化/加载 | 126–127 `[VMRP] init ...`；128 `正在加载内容文件: .../神兽传说.mrp`；131 `[VMRP] load`；135–142 `startVmrp → guest started → loaded` |
| 游戏运行 | 143–242（正常渲染/音频/输入/保存状态路径） |
| 退出回调与卸载 | 243–253 `guest exit → game exit requested → game ended; frontend shutdown suppressed → No content, starting dummy core → unload → freeVmrp → deinit` |
| 返回菜单/正常退出 | 255–364（dummy core 重入、历史写回、`已保存新配置`；无 SIGSEGV/ERROR/FATAL 行） |

结论：修复后 MRP 核心报告 `SET_SUPPORT_NO_GAME: no`，未再暴露“启动核心”；正常 MRP 游戏加载/运行/退出全链路正常，且无新崩溃 core dump，满足本次真机验收标准。

## 8. 未验证项、风险与独立观察项

- **启动核心闪退原始触发路径的逐分支日志**：旧 BAR 崩溃前缺少统一文件日志，本次通过既有 core dump/反汇编与源码链定位；修复后入口已隐藏、NULL 输入数据防护有 Host 测试，但未也不应重新制造旧崩溃路径。完整 teardown 时序属中高置信度推断（见 §2.1）。
- **MRP 下方状态区域贴图错误**：仍为 `OBSERVED / ROOT CAUSE UNKNOWN`，本次未复现/修复，不因本报告改变分类。
- **仅在 Q10 验证单一正常路径**：已覆盖手工启动、启动核心入口不可见、普通 MRP 游戏加载/退出、正常退出；未测试异常断电、磁盘满、强制杀进程、其他 Java/核心内容或压力场景（`NOT TESTED`）。
- **Reviewer `OPTIONAL` 边界用例**：`content->elems == NULL` 与 `size > 0 && elems[0].data == NULL` 未新增测试（现有空内容/零大小/空路径/NULL load_info 用例已覆盖主要边界并通过 ASan/UBSan）。
- **`artifacts/cores` 部署基线差异**：前序已有旧跟踪 artifact，本次验收使用新构建 BAR 与 `out/cores` 显式同步；`deploy-136 --check` 仍会提示 cores drift，未改正式基线与 artifact；未来若正式发布需按治理流程处理。
- **系统授权/截图**：本次未请求/拍摄截图；未自动处理系统授权。用户手工启动过程中如出现授权弹窗由用户自行确认，Agent 未代点。
- **历史产物保留**：正式 M11 BAR、历史 BAR、既有日志归档、旧 core dump 与既有备份均未覆盖/删除。

## 9. 最终 Git 状态与本地证据路径

- 根仓库 `main` HEAD `51323992899b9b86fe42019c45ca0b82e4048145`（未 commit/push）。既有任务前未提交修改保留（`.gitignore`、`AGENTS.md`、`PROJECT-STATE.md`、`docs/INDEX.md`、`docs/PROJECT-STRUCTURE.md`、`docs/operations/AGENT-POLICY.md`、`docs/operations/Q10-DEVICE-OPERATIONS.md`、`tools/deploy/README-q10ctl.md`、`tools/deploy/q10ctl`、`tools/deploy/test-q10ctl.py` 及既有未跟踪文档、`opencode.json`）；本次新增本报告并更新 `PROJECT-STATE.md`、`docs/INDEX.md`。
- `projects/retroarch`：`bb10-adapt` HEAD `24c87b8f6508b7f4f95fc445fd1ce95a39a9d20d`；未提交修改：`core_impl.c`、`input/drivers/qnx_input.c`、`input/input_driver.c`、`tests/qnx/input/test_qnx_input.c`、`tests/qnx/logging/test_logging.c`（前序日志修复）、`tests/qnx/run_host_regressions.sh`、`verbosity.c`（前序日志修复）；未跟踪新增：`tests/qnx/core/`、`tests/qnx/input/test_input_driver_null.c`。
- `projects/mrp`：`bb10-clean` HEAD `6ffd12dee2fe9deb654bf3e53fd65a065c65dd92`；未提交修改：`frontends/libretro/libretro.c`、`tests/libretro_log_test.c`（含前序日志修复）。
- `projects/java`：`bb10-clean` HEAD `4a9f5ba20de3a59f73ad61fa28f61304b6816dc1`，工作区干净，未修改。
- 本任务本地证据（均未入 Git，位于被忽略 `.work/` 或 `out/`）：
  - 备份：`out/backups/q10-core-startup-20261225-2E5Civ/`（MANIFEST/SHA256SUMS/workspace tar/patch/protected tar）
  - core dump 与 GDB：`.work/q10-core-startup/evidence/RetroArch-20261225-1146.core`、`RetroArch-111659.bin`、`gdb-*.txt`
  - 设备记录/日志：`.work/q10-core-startup/evidence/{device-preinstall.txt,old-logs-113844-114645.txt,post-install.txt,post-core-update.txt,post-run-v1.txt,q10ctl-preinstall.json}`、`.work/q10-core-startup/device/`（`install.log`、`backup/`、`pscp-*.log`）
  - Host 构建/测试：`.work/q10-core-startup/build/{check.log,build.log,test2.log,verify/}`、`.work/q10-core-startup/{mrp-test-after.log,host-regressions.log,host-regressions2.log}`
  - 真机采集/归档：`.work/q10-core-startup/{live-v1-session.out,live-v1-session.log,finalize-v1.out,finalize-v1.err}` 与 `out/logs/test-runs/20261225T070716Z-q10-core-startup-v1-c1e4cc/`
  - 最终新 BAR：`out/releases/build-20261225-145408/RetroArch-BB10-1.3.6.3-ES2-dev-g5132399-dirty-20261225-145408.bar`
- 未执行任何 `git commit`、`git push`、`fetch`、`merge`、`rebase`、`tag` 或远端操作。
