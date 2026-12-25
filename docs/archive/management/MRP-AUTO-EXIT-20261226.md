# MRP 主动退出自动返回 RetroArch 主菜单维护报告（2026-12-26）

> 独立维护任务报告；项目保持 `PROJECT-CLOSED / MAINTENANCE-ONLY`，不创建 M13，不改动 M11 正式基线/历史证据，未执行 Git commit/push/tag，未进行 Q10 真机操作、安装或设备写入。当前权威状态见 [`../../../PROJECT-STATE.md`](../../../PROJECT-STATE.md)。

## 1. 任务范围与最终状态

目标：MRP 游戏经 `exit()` / `mr_exit()` 正常退出路径主动结束后，不再停留在黑屏等待用户手动打开菜单并选择 Close Content，而是自动关闭当前内容并返回 RetroArch 主菜单，与其他 Libretro Core 行为一致；同时保持手动关闭内容、自动退出后重新加载、重复退出、加载中退出、加载失败等生命周期场景正常且无状态残留。

最终状态：**`PASS — MRP AUTO-EXIT REQUESTS FRONTEND SHUTDOWN`**；Q10 真机 **`NOT TESTED`**（按用户决定不单独安排设备维护，留待下一次既有 Q10 维护任务顺带验证）。

## 2. 根因调查与证据

### 2.1 现有 MRP 退出机制

- `projects/mrp/bridge.c:433-448` 保留既有 `br_exit()` / `br_mr_exit()` host 回调修复：guest 调用 `exit`/`mr_exit` 时调用 `exit_callback`（不回退为 `exit(0)`/`exit(1)`），`mr_exit` 同时返回 `MR_SUCCESS`。
- `projects/mrp/frontends/libretro/libretro.c:138-140` 的 `request_game_exit()` 仅置 `game_exit_requested = true` 并记录日志。
- 修改前 `retro_run()` 在 `game_exit_requested` 后持续输出黑帧/静音，仅在首次退出发送 `RETRO_ENVIRONMENT_SET_MESSAGE`（“Game ended. Open the RetroArch menu and choose Close Content.”），从未发送 `RETRO_ENVIRONMENT_SHUTDOWN`，因此 RetroArch 不会自动触发内容关闭/菜单返回。修复前日志序列为 `guest exit → game exit requested → game ended; frontend shutdown suppressed → SET_MESSAGE`，与历史 Q10 归档一致。

### 2.2 RetroArch 1.3.6 内容关闭生命周期与正确请求路径

- `projects/retroarch/dynamic.c:1033-1037`：`RETRO_ENVIRONMENT_SHUTDOWN` 设置 `RUNLOOP_CTL_SET_SHUTDOWN` 与 `RUNLOOP_CTL_SET_CORE_SHUTDOWN`（不直接在回调内重入卸载核心）。
- `projects/retroarch/runloop.c:780-805`：下一次 runloop 状态检查在 `runloop_core_shutdown_initiated && settings->load_dummy_on_core_shutdown` 时调用 `task_push_content_load_default(..., CORE_TYPE_DUMMY, CONTENT_MODE_LOAD_NOTHING_WITH_DUMMY_CORE, ...)` 并清除标志；`projects/retroarch/tasks/task_content.c:241-277` 的 `content_load()` 先 `RARCH_CTL_MAIN_DEINIT`，`projects/retroarch/command.c:1187-1204` 的 `command_event_deinit_core()` 依次 `core_unload_game()`（`retro_unload_game()`）→ `core_unload()`（`retro_deinit()`）→ `core_uninit_symbols()`，随后加载 dummy core、初始化菜单并返回主界面。该路径不是 MRP 专用逻辑，`projects/retroarch/cores/libretro-imageviewer/image_core.c:421`、`libretro-ffmpeg/ffmpeg_core.c:545` 以及 Java Core 均使用 `RETRO_ENVIRONMENT_SHUTDOWN`。
- `projects/retroarch/config.def.h:470-476`：非 console/Apple 平台默认 `load_dummy_on_core_shutdown = true`；Q10 设备既有配置备份 `config/retroarch-1.3.6-misc.cfg:813` / `.work/q10-core-startup/device/backup/retroarch.cfg.before:806` 为 `load_dummy_on_core_shutdown = "true"`。若用户显式关闭该项，`SHUTDOWN` 按 RetroArch 既有语义退出应用而非回菜单，属于全局配置语义，不是 MRP 缺陷。
- QNX 前端：自动关闭与手动 Close Content 走同一 `content_load()` → QNX 驱动重初始化路径；此前 QNX 前端生命周期维护已修复 App 级 Screen/Navigator 资源在内容重载时保留、driver 级 EGL 资源可重建；手动 Close Content 的 Q10 验证日志已证明 dummy core 返回菜单路径可用。最终应用退出时 `frontend_qnx_shutdown()` 的资源释放逻辑不变。
- 结论：**根因在 MRP Core 未按 Libretro API 使用 `RETRO_ENVIRONMENT_SHUTDOWN` 请求关闭内容**，不是 RetroArch 内容生命周期或 QNX 前端缺陷；无需修改 RetroArch/QNX 源码，避免影响其他 Core。

### 2.3 方案选择

采用最小修复：MRP `retro_run()` 在 guest 退出后输出一个最终黑帧/静音帧（保持现有帧边界），随后只调用一次 `env_cb(RETRO_ENVIRONMENT_SHUTDOWN, NULL)`；移除仅提示用户手动 Close Content 的 `SET_MESSAGE`。未采用：
- 在 RetroArch 中根据 MRP 的 `SET_MESSAGE` 或黑帧猜测定时关闭内容（会改变其他 Core 语义、扩大前端耦合）；
- 在 `br_exit` 中直接 `exit()`/调用前端卸载（违反既有 `br_exit`/`mr_exit` host 回调修复，且旧前端可能在 `retro_run()` 内重入卸载）。

## 3. 实际修改

- `projects/mrp/frontends/libretro/libretro.c`
  - `game_exit_message_sent` → `game_exit_shutdown_sent`；`retro_run()` 退出分支在最终黑帧/音频后仅发送一次 `RETRO_ENVIRONMENT_SHUTDOWN`，记录 `"game ended; requesting frontend shutdown"`；前端拒绝时记录一次 WARN，无环境回调时记录 WARN，不崩溃、不重复请求。
  - `retro_init()`、`retro_load_game()`（开始与 `startVmrp` 失败路径）、`retro_unload_game()`（含无内容早退）、`retro_deinit()` 统一清除 `game_exit_requested` / `game_exit_shutdown_sent`，避免重新加载或手动关闭后的状态残留/重复 SHUTDOWN。
  - 保留 `poll_input(!game_exit_requested)` 对 QNX 事件队列/菜单热键的持续排空；保留 `br_exit`/`mr_exit` 回调修复与全部音频/视频/退出资源释放路径。
- `projects/mrp/tests/libretro_log_test.c`
  - 环境 stub 新增 `RETRO_ENVIRONMENT_SHUTDOWN` / `SET_MESSAGE` 调用计数与拒绝开关；`startVmrp`/`freeVmrp`/退出回调 stub 支持记录调用次数、加载中触发退出、poll 中触发退出。
  - 新增 36 项退出生命周期断言（总检查 22 → 58 项）：手动关闭不发送 SHUTDOWN；自动退出发送一次 SHUTDOWN 且不发送 SET_MESSAGE；重复 `retro_run`/重复退出回调不重复请求；unload/deinit 不双释放 runtime；完整 deinit 后重新加载无 stale SHUTDOWN；`startVmrp` 中退出后手动关闭清除请求；`startVmrp` 失败后标志清除；前端拒绝 SHUTDOWN 安全警告一次；无 env 回调时不崩溃/不发送 SHUTDOWN并记录警告；日志前缀/格式保持。
- 未修改 `projects/retroarch`、`projects/java`、Q10 配置/设备文件或 M11 基线。

## 4. 验证结果

| 检查 | 结果 | 证据 |
|---|---|---|
| MRP Libretro Host 定向回归（真实 `libretro.c` 包装 + stub） | **PASS**：`MRP_LIBRETRO_LOG_TEST: 58 checks, 0 failed` | `.work/mrp-auto-exit/log-test2.log`（SHA256 `8fa7fdc1...`） |
| 同上 ASan/UBSan 构建（`-fsanitize=address,undefined -fno-sanitize-recover=all`） | **PASS**：`58 checks, 0 failed`，无 sanitizer 报告 | `.work/mrp-auto-exit/log-asan-ubsan2.log`（SHA256 `9c65e6e0...`） |
| MRP bridge 多周期 lifecycle | **PASS**：3 cycles | `.work/mrp-auto-exit/bridge-lifecycle.log`（SHA256 `740c8b94...`） |
| MRP QNX native 交叉构建 MIDI=1（输出 `.work/mrp-auto-exit/qnx-out-midi`，未覆盖 `out/cores`） | **PASS**（rc=0）：`vmrp_libretro_qnx.so` 311,811 B，SHA256 `97bdcadb72e44924b64d55844ca4a0b1864d63649470e6d62fb8e9dc6d431d59`，cksum `129418148`；二进制含新日志串，无旧 Close Content 提示 | `.work/mrp-auto-exit/qnx-midi.log`（SHA256 `a509e6c9...`） |
| MRP QNX native 交叉构建 MIDI=0（输出 `.work/mrp-auto-exit/qnx-out-nomidi`，未覆盖 `out/cores`） | **PASS**（rc=0）：`vmrp_libretro_qnx-nomidi.so` 279,825 B，SHA256 `4f4c6c441fe6c374e4356648df0ab43647664bed1e34e76cb9b8de6dcffd24c7`，cksum `167319041` | `.work/mrp-auto-exit/qnx-nomidi.log`（SHA256 `875a1dc9...`） |
| `./build.sh check` | **PASS**：`ENV_CHECK=PASS` | `.work/mrp-auto-exit/build-check.log`（SHA256 `f51cacf9...`） |
| `./build.sh test`（扩展测试后复跑） | **PASS**：`BASIC_TESTS: 19 passed, 0 failed`，host gates 与 `host-mrp-libretro-log` PASS | `.work/mrp-auto-exit/build-test2.log`（SHA256 `50f369d3...`） |
| `sh tools/build/run-host-gates.sh` | **PASS**：`HOST_GATES_PASS` | `.work/mrp-auto-exit/host-gates.log`（SHA256 `32b99003...`） |

说明：QNX 交叉构建只证明编译/链接与符号/字符串，不等同 Q10 真机运行验证；新二进制未安装到设备，`out/cores` 未覆盖。

## 5. 独立审查记录

- **首轮完整只读综合审查**：Reviewer 会话 `ses_d51a38188ffeUhnwic1ZzzXVM5`（独立只读，未修改文件/未执行 shell/构建/设备操作）。范围：任务增量 diff `/tmp/opencode/mrp-auto-exit-review.diff`（首轮 296 行，MRP `libretro.c` + `libretro_log_test.c`）、当前源码上下文及 RetroArch `dynamic.c:1033-1037`、`runloop.c:786-801` 源码路径；未独立读取 `.work/` 日志或 QNX 配置备份（见下 `NOT_VERIFIED`）。结论 **`ACCEPTED WITH NOTES`**；`MUST_FIX: 无`；`SHOULD_FIX: 无`；`OPTIONAL: 1`：建议补充 `env_cb == NULL` 分支测试（当前仅验证拒绝 SHUTDOWN，未覆盖无 env 回调）。Reviewer 确认使用标准 `RETRO_ENVIRONMENT_SHUTDOWN` 路径、退出状态复位/防重复合理、`br_exit`/`mr_exit` 回调路径无回退、无需修改 RetroArch 源码。
- **主 Agent 处理**：已采纳可选覆盖建议，在 `libretro_log_test.c` 增加 `retro_set_environment(NULL)` 场景，验证不发送 SHUTDOWN、记录一次警告、无崩溃且 unload 正常释放；`MRP_LIBRETRO_LOG_TEST` 更新为 `58 checks, 0 failed`（普通与 ASan/UBSan 均 PASS），`./build.sh test` 复跑 PASS。核心 `libretro.c` 未再修改。
- **首轮 `NOT_VERIFIED`**：Reviewer 受工具范围限制未独立读取 `.work/mrp-auto-exit/` 测试/QNX 日志及 QNX 配置备份；未执行构建/测试/Q10 真机。主 Agent 已在 §4 提供日志哈希与构建摘要，Q10 真机仍为 `NOT TESTED`。
- **最终文档/状态与定向复审**：同一 Reviewer 会话 `ses_d51a38188ffeUhnwic1ZzzXVM5` 复审刷新后的任务 diff（314 行，含无 env 新增测试）、普通/ASan 日志、`build-test2.log`、本报告及 `PROJECT-STATE.md`/`docs/INDEX.md`。结论 **`ACCEPTED WITH NOTES`**；代码/测试 `MUST_FIX: 无` / `SHOULD_FIX: 无` / `OPTIONAL: 无`。定向复审提出 2 项纯文档 `SHOULD_FIX`：本 §5 占位文本与首轮范围措辞已由主 Agent 修正；无代码/测试改变，无需再次复审。定向复审 `NOT_VERIFIED`：Reviewer 未独立重算日志 SHA256、Q10 真机与完整 RetroArch GUI 自动回菜单未验证、Reviewer 上下文未暴露会话 ID（本记录采用主 Agent 工具调用返回的会话 ID）。

## 6. 未测项、残余风险与后续

- **Q10 真机 `NOT TESTED`**：按用户决定，本任务不单独安排 Q10 真机测试，留待下一次本来就要进行的 Q10 维护任务顺带验证 Java Core 日志回调以及本 MRP 自动退出路径（游戏加载、正常退出自动回菜单、重新加载、手动关闭对比）；真机验证前不宣称实机通过。
- **端到端 RetroArch GUI 菜单未在本机运行**：Host 测试验证 MRP 精确环境请求与资源释放语义，RetroArch `SHUTDOWN → dummy core → 菜单` 路径依据现有源码、其他 Core 共用实现及历史 Q10 手动 Close Content 日志；完整 GUI 自动回菜单为 `NOT VERIFIED`，真机待下一次 Q10 任务确认。
- 若设备 `retroarch.cfg` 被用户改为 `load_dummy_on_core_shutdown = false`，RetroArch 按自身既有语义在 SHUTDOWN 时退出应用；Q10 当前配置为 `true`。
- 测试用 stub `startVmrp/freeVmrp/pollVmrpEvent/timer` 模拟 guest 出口与资源释放，未在本机运行真实 MRP guest 内容（真实 guest 路径仍由既有 Q10 游戏运行历史与下一次真机验证覆盖）。
- 未修改 `br_exit`/`mr_exit` 桥接、`vmrp.c`、音频/视频或 QNX 前端代码；未提交/推送，未改动历史 BAR/备份/证据。

## 7. 修改文件与 Git 状态

- `projects/mrp/frontends/libretro/libretro.c`（本任务修改；文件内前序统一日志/启动核心未提交修改保留）
- `projects/mrp/tests/libretro_log_test.c`（本任务扩展；前序日志回归保留）
- `docs/archive/management/MRP-AUTO-EXIT-20261226.md`（本报告）、`PROJECT-STATE.md`、`docs/INDEX.md`：维护记录登记
- 未执行 Git commit/push/tag；未操作 Q10；`out/cores`、M11 正式 BAR 未改。
