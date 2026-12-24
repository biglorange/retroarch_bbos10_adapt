# BB10/QNX LFS64 默认启用与 QNX 前端生命周期修复（维护更新 2026-12-24）

项目状态保持 **`PROJECT-CLOSED / MAINTENANCE-ONLY`**（不创建 M13）。本次维护任务完成 LFS64 默认启用、RetroArch QNX 生命周期修复、Host/ASan/UBSan 回归及构建门禁、Q10 最小人工验证和正式主线整合。

## 1. 最终状态

```text
LFS64_STATUS=COMPLETE
LFS64_DEFAULT=ON
LFS64_PLATFORM=BB10_QNX
LFS64_HOST_TEST=PASS
LFS64_QNX_BUILD=PASS
Q10_GT_2GIB_ROM_TEST=LEGACY_DEFERRED_NOT_REQUIRED

QNX_FRONTEND_LIFECYCLE_STATUS=FIXED
QNX_LIFECYCLE_HOST_TEST=PASS
QNX_LIFECYCLE_ASAN=PASS
QNX_LIFECYCLE_UBSAN=PASS
QNX_LIFECYCLE_BUILD_GATE=ENABLED
QNX_LIFECYCLE_QNX_BUILD=PASS
QNX_LIFECYCLE_Q10_MANUAL_TEST=PASS
SIGABRT_STATUS=NOT_REPRODUCED_AFTER_LIFECYCLE_FIX
```

## 2. QNX 前端生命周期修复

根因：菜单加载内容时 `content_load()` → `RARCH_CTL_MAIN_DEINIT` → `CMD_EVENT_CORE_DEINIT` → `command_event_deinit_core(true)` → `driver_ctl(RARCH_DRIVER_CTL_UNINIT, DRIVERS_CMD_ALL)`；M11 的 `gfx_ctx_qnx_destroy()` 销毁了应用唯一 Screen 窗口并停止事件，Navigator 据此发出 `msg:exit`/`NAVIGATOR_EXIT`，`qnx_input.c` 设置 `RUNLOOP_CTL_SET_SHUTDOWN`，导致应用退出。Java 核心首次 `retro_run` 的 `SET_SYSTEM_AV_INFO` 还会再触发一次 driver reinit。

修复：
- Screen window/context、Screen/Navigator 事件注册为应用级资源，driver 重初始化时保留；
- 窗口格式/usage、buffer size/rotation 和 `screen_create_window_buffers()` 仅在首次创建窗口时执行；重初始化只重建 EGL context/surface；
- 首次初始化失败清理本次新建资源；重初始化失败保留现有应用窗口/事件并可恢复；
- 最终 `frontend_qnx_shutdown()` 在视频驱动释放 EGL 后调用 `gfx_ctx_qnx_platform_shutdown()`，释放 Screen window/事件/context 一次，再调用 `bps_shutdown()`；
- `qnx_input.c` 继续正确处理真实 `NAVIGATOR_EXIT`（包括 THUMBNAIL/INVISIBLE 阻塞循环中的退出事件）。

修改文件位于 RetroArch `bb10-adapt`：
- `gfx/drivers_context/qnx_ctx.c`
- `frontend/drivers/platform_qnx.c`
- `tests/qnx/ctx/test_qnx_ctx.c`
- `tests/qnx/input/test_qnx_input.c`
- `tests/qnx/platform_qnx/test_platform_qnx.c`
- `tests/qnx/run_host_regressions.sh`

回归覆盖：初始 init；正常 driver destroy；content-load 重初始化；Java 双重重初始化；MRP 普通重初始化；64 轮连续重初始化；EGL Display/Context/Surface 重初始化失败；首次 init 各阶段（含窗口属性/buffer）失败清理；最终退出顺序与幂等；重复 destroy(NUL)/平台 shutdown；真实 NAVIGATOR_EXIT 退出事件；ASan/UBSan（`-fno-sanitize-recover=all`、`halt_on_error=1`、`detect_leaks=1`）。

## 3. LFS64 默认启用

- `tools/build/build-config.py` 统一解析平台默认：BB10/QNX Release/Debug/Test 默认 LFS64=ON；Linux Host 和其他非 BB10 平台保持原配置。
- RetroArch `bb10-adapt/scripts/build-retroarch-136.sh`：`release`（无参数亦为 `release`）为规范生产变体，默认加 `-D_FILE_OFFSET_BITS=64`；`release-lfs64` 为兼容别名，配置/输出一致；`off64` 为遗留 LFS64-on 别名；`off32`/`--no-lfs64` 仅诊断用途并标记 `release_eligible=no`，正常构建/BAR 与 Release manifest 均拒绝。
- QNX 构建加入编译期 `__OFF_BITS__ == 64 && sizeof(off_t) == 8` 检查；`BUILD-INFO.txt` 记录 `requested_variant`/`variant`/`lfs64_enabled`/`lfs64_config`/`lfs64_abi_check`/`release_eligible`/`extra_cflags`。
- Root helper `tools/build/build-retroarch-qnx.sh` 的 `off32` 不安装生产 `cores/RetroArch`；正式脚本同行为。
- Manifest 记录 `build_configuration.lfs64_enabled`/`extra_cflags`/`config`/`eligible`，诊断关闭时 `status=DIAGNOSTIC_NO_LFS64_NOT_RELEASE`、`validation.lfs64_release_gate=FAIL`。

Host 与构建证据：
- `python3 tools/build/test-build-defaults.py`：33 passed（含 Release/Debug/Test 默认、非 BB10 不变、alias、诊断关闭、manifest 拒绝、非法 source 拒绝）
- `sh tools/build/test-source-selection.sh`：11 passed
- `sh tools/build/test-build-helper-defaults.sh`：21 passed
- `sh bb10-adapt/tests/code-fixes/test-build-defaults.sh`：31 passed
- QNX 正式 `release` 构建：`out/tmp/retroarch-release/RetroArch`，1,847,371 B，SHA256 `6f649132820a62a6680190a545cfa00343d036c097b46bad5a2ed74fa9d6e98b`；`BUILD-INFO` 记录 `lfs64_enabled=yes`、`lfs64_abi_check=PASS (__OFF_BITS__=64, sizeof(off_t)=8)`、`variant=release`；ELF 导入 `fopen64/open64/lseek64/stat64/lstat64/readdir64`。
- `Q10_GT_2GIB_ROM_TEST=LEGACY_DEFERRED_NOT_REQUIRED`：按用户决定不寻找/测试 >2 GiB ROM，不阻塞 LFS64 完成。

## 4. 构建门禁

- `tools/build/run-host-gates.sh` 接入 `check-env.sh`，因此普通 `./build.sh check/build/release` 在编译和 BAR 打包前自动运行：LFS64 默认配置矩阵、显式 source 选择测试、root RetroArch helper 测试、QNX lifecycle/ASan/UBSan 回归和 RetroArch 构建脚本默认测试。
- `tests/qnx/run_host_regressions.sh` 不再允许缺失 `bb10-adapt/tests/code-fixes/test-build-defaults.sh` 时静默跳过（缺失即 exit 1）。
- `run-basic-tests.sh` 不再接受外部 marker 跳过 host gates；`BB10_TEST_BAR` 路径要求 `BB10_TEST_LFS64_ENABLED=1`；manifest 路径检查 `lfs64_enabled` 与 `lfs64_release_gate=PASS`。
- `build-all.sh` 自定义选择后检查 `BB10_SELECTED_RELEASE_ELIGIBLE/LFS64_ENABLED`；`release` 调用 basic-tests 使用 `BB10_TEST_OUTPUT_DIR=$OUT` 并正确记录 `TEST_LOG_REL`。

## 5. Q10 最小人工验证

- 测试 BAR：`/tmp/opencode/bb10-qnx-lifecycle-q10-20261224/releases/build-20261224-112500/RetroArch-BB10-1.3.6.3-ES2-dev-gb0c8053-dirty-20261224-112500-QNX_LIFECYCLE_REGRESSION_TEST.bar`
  - 84,046,614 B，SHA256 `3c936160908a079ea3a94a47bf64c566d65e81e9414623774da8c5f2d97e1da9`
  - RetroArch payload：1,847,558 B，SHA256 `d2e4362e6602cad674ac1b76367f78052935af01f6219105f277ae601a1d8a08`
  - Java Core（复用已验证）：`b92a2db4e25dbeb95a614d61708ed08d0685f820edd93c9ce7aef477649b406d`
  - MRP MIDI Core（复用已验证）：`636b9e003779b48c9dd9811bde06fb41ef281a25f143588b4aa17c5616d4281b`
  - `validate-bar.py` PASS、`barchecker` PASS、label `QNX_LIFECYCLE_REGRESSION_TEST / NOT_OFFICIAL_RELEASE / NOT_FOR_DISTRIBUTION`
- 安装：单次 BarDeploy `-installApp`，`result::success`，`actual_version::1.3.6.3`；安装后设备 RetroArch SHA256 与 `d2e4362e...` 一致（1,847,558 B）；未卸载应用/未清用户数据/未改存储卡 ROM。
- 测试 run：`reports/runs/q10-20261224-1130`（Java Worktree tests 下），日志会话已启动、采集并停止归档（`log-manifest.json`）；`system.log`/`process-events.jsonl`/`install/`/`pre/`/`post/` 保留。
- Java 人工观察：`java-8c6bb1f17a97e92c`《植物大战僵尸_240x320_中文版》进入正常画面；RetroArch 保持运行未被退出；关闭游戏后 RetroArch 仍可操作。用户备注游戏速度主观不确定是卡顿还是慢。
- MRP 人工观察：`mrp-1ebc3a246a81c826`《神兽传说1-前篇》（`神兽传说.mrp`）黑屏约 30s 以上后打开，较此前主观更慢；RetroArch 保持运行未被退出；点击开始游戏进入较慢但游戏正常运行；关闭游戏后回到 RetroArch 主界面。性能主观差异记录为后续观察项，不属本次生命周期阻断。
- 退出：用户正常退出 RetroArch；`system.log` 中仅在最终退出 11:47:20.557 出现一次 Navigator `msg:exit`，内容加载期间无窗口关闭/`msg:exit`；最终退出日志为 `PPS helper destructor` / `BPS shutdown` / `Shutting down navigator` / `navigator_thread quitting`，随后 Navigator 标记 stopped。
- SIGABRT 核对：本轮 `sanity_monitor` crash notification 数量 0；设备 `appdata/logs/RetroArch.core` mtime 仍为 2026-12-24 10:07（上一轮旧 core，PID 131379453），拉回文件的 SHA256 `f98888bbaedd4516fcc6dde5121f388c349e598dd4f3c8a8a18bfc7f21a9020c` 与上一轮 `q10-20261224-0100` 的 core 完全一致，不是本轮生成。按约定标记 `NOT_REPRODUCED_AFTER_LIFECYCLE_FIX`，不宣称所有分配器路径已被证明安全。
- 用户数据：pre/post cksum 对比：原有 223 个文件 0 删除、0 修改；新增 109 个游戏保存文件（Java PvZ.rms、MRP `gsscs` 保存、`game_69e6208e.mrp` 等，均为正常游戏使用产生）；`retroarch.cfg` 前后 SHA256 一致；`content_history.lpl` 因用户选择游戏按预期更新；未删除/清空任何用户数据。

## 6. 独立审查

三组独立只读审查（QNX lifecycle、LFS64 build、tests/build gates）均完成复审并确认 **无残留 MUST_FIX**，结论为 PASS_WITH_NOTES；所有 MUST_FIX 和主要 SHOULD_FIX（marker 绕过、可选跳过测试、UBSan fail-open、screen buffer 重入语义、shutdown 顺序断言、临时目录/NDEBUG、helper off32 安装、--output-dir basic-tests、--source 验证）均已在合入前修复并复测。

## 7. 主线整合

- RetroArch 正式仓库 `projects/retroarch` 分支 `bb10-adapt`：
  - 合并提交 `fe9e763e2c9a442e3352ed8d513ee9503e450e1d`
  - 包含 feature 提交 `e36730620`（LFS64 默认构建）、`7d50b0f6c`（QNX lifecycle 修复）、`b8036f152`（lifecycle 回归测试与门禁）
  - 保留 M11 `244c8a9ced5f22af911df64dbeb5809280172e4a` 历史提交
  - 已正常推送 `origin bb10-adapt`；远端与本地一致
- 根仓库 `main`：
  - 构建系统提交 `9e11af8c731a7f039808d3cd52153b4d62dfed52`
  - 文档与状态更新提交见最终报告（本次提交）
  - 已正常推送 `origin main`；远端与本地一致
- 未修改 Java/MRP/NanoCoat 生产源码，未合并历史 `bb10-lfs64` 分支，未 force push，未创建正式发布 Tag/Release，未创建 M13。
- 后续正式开发基线：`projects/retroarch` `bb10-adapt` @ `fe9e763e2c9a442e3352ed8d513ee9503e450e1d`（已含 M11 + LFS64 默认 + QNX lifecycle 修复和 host 回归门禁）；根构建系统 `main` 使用 LFS64 默认构建配置和强制 host gate。

## 8. 证据路径

- Q10 运行证据：`/home/orange/Work/00_Code/01_BB10-worktrees/java-game-compatibility/tests/game-compatibility/reports/runs/q10-20261224-1130/`
  - `result-summary.json`、`run-metadata.json`
  - `install/bar-install.log`、`install/after/device-install-state.txt`、`install/after/installed-RetroArch`
  - `system.log`、`process-events.jsonl`、`log-manifest.json`
  - `pre/`、`post/`（含 `retroarch.cfg`、`content_history.lpl`、`user-data-cksum.txt`）
  - `crash/RetroArch.core`（旧 core，hash 与上一轮一致）
- 测试 BAR 与构建证据：`/tmp/opencode/bb10-qnx-lifecycle-q10-20261224/`（及保留工作副本 `/home/orange/Work/00_Code/01_BB10/out/tmp/qnx-lifecycle-staging-20261224/`）
- RetroArch 独立审查/QNX build 证据：最终提交 `fe9e763e2`、`BUILD-INFO.txt`、Host 回归日志与 `build-check`/`build-test` 日志位于 `/tmp/opencode/`。
