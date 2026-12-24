# BB10 统一日志维护补丁报告（2026-12-24）

> 状态：`MAINTENANCE-ONLY` 一次性维护补丁；项目保持 `PROJECT-CLOSED / MAINTENANCE-ONLY`，不创建 M13，不恢复 ACTIVE。仅本地提交/合并，未 push；未安装 BAR、未写入 Q10、未进行真机验证。

## 1. 目标与实现摘要

本次将 RetroArch 1.3.6 前端、Java Core (`nano_j2me`) 与 MRP Core (`VMRP`) 接入同一文件日志链路，同时默认关闭文件写入。

### 1.1 RetroArch 前端

- `config.def.h` / `configuration.h` / `configuration.c` 新增配置项：
  - `log_to_file`（bool，默认 `false`）
  - `log_dir`（path，默认空；空或 `"default"` 解析平台默认目录）
  - 旧配置缺少以上键时，`config_load_file` 保持默认关闭/空目录，既有 `log_verbosity`、`libretro_log_level` 行为不变。
- `verbosity.c` / `verbosity.h`：
  - 统一单一日志输出目标；`RARCH_LOG*` 与 Libretro Core 日志（经 `rarch_log_libretro`）写入同一文件。
  - 每次运行生成唯一文件名：`retroarch-YYYYMMDD-HHMMSS-PID.log`，冲突时追加 `-N`；POSIX 使用 `open(O_CREAT|O_EXCL)` + `fdopen` 原子排他创建，不覆盖旧诊断记录。
  - 使用 16 KiB `setvbuf(_IOFBF)` 缓冲；`WARN`/`ERROR` 时立即 `fflush`；正常退出经 `CMD_EVENT_LOG_FILE_DEINIT` / `retro_main_log_file_deinit` 关闭并 flush。
  - 目录不存在时递归创建；路径不是目录、无权限、创建目录或打开文件失败时，直接向 stderr 输出一条错误并回退到原有 stderr 输出，不递归调用日志系统。
  - 日志文件默认关闭时不创建目录/文件、不执行文件写入。
  - 保留 `#ifdef HAVE_FILE_LOGGER` 的 `--log-file` 参数、`retro_main_log_file_init()`/`deinit()` 旧行为；旧式显式文件日志优先，不会被 `log_to_file` 配置覆盖，避免两套文件日志冲突。
  - 未移植上游 `log_to_file_timestamp`：已核对上游 v1.7.7 语义（`false` 时使用固定 `retroarch.log` 并在启动时覆盖/同会话追加）；本项目需求要求每次运行可区分且不覆盖历史诊断，因此始终使用时间戳+PID+冲突后缀，不提供覆盖式固定文件名选项。
  - 未增加日志保留/自动清理机制，不会删除用户目录中的任何已有文件。
- `frontend/drivers/platform_qnx.c`：
  - 新增 `frontend_qnx_get_default_log_dir()`；在 `frontend_qnx_get_environment_settings()` 首次捕获启动时 cwd 到静态 `qnx_appdata_root`，默认目录为 `<appdata>/logs`（即 `/accounts/1000/appdata/<package>/logs`，应用私有、可写，不写入 SD 卡/共享目录）。
  - 即使后续 Core 执行 `chdir()`，默认目录仍基于启动时 appdata 根目录。
- `dynamic.c`：`libretro_log_level` 过滤改用可单元测试的 `retro_log_level_enabled()`，语义保持 `level >= threshold`。
- `retroarch.cfg` 样例增加 `log_to_file`/`log_dir` 注释说明。

### 1.2 Java Core (`projects/java`)

- 统一 `lr_log()` 封装与 `lr_refresh_log_callback()`：
  - 通过 `RETRO_ENVIRONMENT_GET_LOG_INTERFACE` 获取 `retro_log_printf_t`；每次刷新前先清空旧指针；`retro_set_environment`、`retro_init` 重新获取；`retro_deinit` 显式清零旧回调。
  - 回调返回失败、未提供接口或 `log.log == NULL` 时保持安全运行，回退到现有 stderr 输出（无空指针调用）。
  - 所有 Core 日志统一前缀 `[nano_j2me] `，使用 `RETRO_LOG_DEBUG/INFO/WARN/ERROR` 标准等级；运行时 `port.log` 0/1/2/3 映射 ERROR/WARN/INFO/DEBUG，并接入同一前缀封装。
  - `nj_vm_set_verbose(..., 3)` 让运行时的 DEBUG/INFO/WARN/ERROR 都交给前端 `libretro_log_level` 过滤，不在 Core 另设全局等级系统。
- 补充低频诊断点：`init`/`deinit`/`unload`（带内容路径）、`load` 内容路径/大小 DEBUG、JAR/JAD 读取失败 ERROR（带路径）、软/硬及可恢复错误已有路径保留；移除直接 `log_cb` 分散调用。
- 不新增逐帧/音频/视频/输入路径日志；运行时自带日志上限/重复警告抑制继续有效。
- 新增 Host 回归 `tests/test_libretro_log.c`（CMake `test_libretro_log`）：覆盖四等级映射、前缀/格式、生命周期、失败路径、拒绝/空回调、重初始化不沿用旧回调、30 帧无逐帧日志。

### 1.3 MRP Core (`projects/mrp`)

- 新增轻量共享日志模块 `vmrp_log.c`（声明于 `header/vmrp.h`，加入所有 Makefile 源列表）：
  - `vmrp_log_set_callback()` / `vmrp_log_write()` / `vmrp_log_write_v()`；统一输出 `[VMRP] ` 前缀单行；`pthread_mutex` 串行化回调指针读取/替换与日志投递。
  - 无前端回调时回退 stderr；libretro 桥接回调通过 `"%s"` 转发完整行，避免格式字符串注入。
- `frontends/libretro/libretro.c`：
  - 修复原 `log_msg` 将 `va_list` 直接传给变参回调的错误；改为经 `vmrp_log_write_v` 统一格式化和投递。
  - `retro_set_environment`、`retro_init` 清理并重新获取 `GET_LOG_INTERFACE`；`log.log` 为空/接口失败安全运行；`retro_deinit` 清理回调与 hook，支持重新初始化。
  - 补充初始化/反初始化、内容加载/卸载、运行时目录、cfunction/mythroad 准备、内容名称映射、读取/写入/启动失败、音频/MIDI 资源失败等诊断日志；重要错误含路径/返回码/原因上下文。
  - 对重复音频警告按 5 秒窗口限频；保留 `br_exit`/`mr_exit` 回调路径未被改动。
- `vmrp.c`、`bridge.c`、`memory.c`：
  - 将原无条件 stdout/stderr 启动/错误打印迁移到统一 `vmrp_log_write`（保留非 libretro 前端 stderr 回退）；移除 `hooks_init` 大量逐步刷屏输出；ARM 执行错误合并为带 PC/fault/backend 的单条 ERROR；SMS 存根不再打印号码/内容，仅记录 blocked/success 与 flags。
- 新增 Host 回归 `tests/libretro_log_test.c` / `tests/run_libretro_log_test.sh`：覆盖回调获取、四等级映射、`[VMRP]` 前缀/参数格式、加载/卸载/失败/节流、拒绝/空回调、不沿用旧回调、deinit 后 hook 清理；现有 `run_bridge_lifecycle_test.sh` 更新链接 `vmrp_log.c`。

## 2. 配置方式与使用示例

在 RetroArch 配置文件 `retroarch.cfg` 中设置：

```ini
# 默认 false：不创建目录，不写文件
log_to_file = true
# 省略 / 空 / "default" 时使用平台默认；BB10/QNX 为 <appdata>/logs
# 也可指定绝对路径，例如：
# log_dir = "/accounts/1000/shared/misc/retroarch/logs"
log_verbosity = true
# 0=DEBUG, 1=INFO, 2=WARN, 3=ERROR（越小越详细）
libretro_log_level = 0
```

- BB10/QNX 默认目录：`/accounts/1000/appdata/<package>/logs`（应用私有 appdata，不默认写 SD 卡）。
- 默认文件名：`retroarch-YYYYMMDD-HHMMSS-PID.log`；同一秒/PID 冲突追加 `-1`、`-2` 等。
- 默认关闭时无文件 I/O；打开后 `WARN`/`ERROR` 立即 flush，普通退出/关闭时 flush 并关闭。
- 日志覆盖范围：仅 RetroArch 前端 `RARCH_LOG*` 与接入 `RETRO_ENVIRONMENT_GET_LOG_INTERFACE` 的 Libretro Core 日志。不包含 QNX `slog2info`、Navigator、Screen 等系统日志；MRP 非 Libretro 前端/部分底层模块（如 `network.c`、非 libretro `main`、`backend_native_arm.c` 信号故障兜底打印）仍可能走 stdout/stderr，不进入 RetroArch 文件日志。

## 3. 验证结果

### 3.1 Host 回归

| 项目 | 结果 |
|---|---|
| RetroArch `tests/qnx/run_host_regressions.sh`（ASan/UBSan） | PASS：`test_platform_qnx`（含 appdata 默认目录、chdir 后保持、缓冲区截断），`test_logging` 通用 42/42 + QNX-default 43/43（默认关闭/自定义目录/默认目录/失败回退/缓冲 flush/关闭重开/正常退出/旧 verbosity/旧 libretro_log_level/`--log-file` 兼容），`test_config_logging` 14/14（旧配置兼容、新键、`log_dir=default`、无效值） |
| RetroArch `HAVE_FILE_LOGGER` 兼容编译 | PASS（`test_logging` 带 `-DHAVE_FILE_LOGGER` 运行 42/42） |
| RetroArch 根 `tools/build/run-host-gates.sh` | PASS（含上述回归、LFS64 默认矩阵、source selection） |
| Java Host CTest（RelWithDebInfo） | `test_libretro_log` 15/15 PASS；`test_libretro_frontend` 全矩阵 PASS（21 passed）；全量 221 项中 216 通过，失败 5 项复核：`no_statics`、`check_libretro_determinism`、`check_threaded_dispatch` 在 TMPDIR 指向工作区后均重新 PASS；剩余 `test_ttf` 为已知系统 FreeType 2.15 环境限制（文档既有记录），`test_m3g_parallel` 因 `tmpfile()` 使用 `/tmp` 且预存 `/tmp/opencode` 占满用户配额导致 fwrite 失败，未归因为本次改动 |
| Java ASan/UBSan | `test_libretro_log` 15/15 PASS |
| MRP Host | `run_bridge_lifecycle_test.sh` 3 周期 PASS（普通 + ASan/UBSan）；`run_libretro_log_test.sh` 19/19 PASS（普通 + ASan/UBSan）；`lowpage_decode_test` PASS |
| 根 `tools/build/run-basic-tests.sh` | `sh -n` PASS；已加入 MRP 日志测试调用（完整 QNX 构建后测试入口需构建输出） |

### 3.2 QNX/qcc 构建

| 项目 | 结果 |
|---|---|
| RetroArch `release`（LFS64 + PIE） | PASS：`out/tmp/logging-build/qnx2/cores/RetroArch`，1,852,554 B，SHA256 `fd2caf791dce1bfdd11de738e2dd7732081488456a3fe60390cdac20fe8be68f` |
| Java `nano_j2me_libretro` QNX 交叉构建 | PASS：`nano_j2me_libretro_qnx.so`，2,961,723 B（构建时源码与提交 `ad16eab332f1dce3b1b99139761738e0ff3bedb8` 一致） |
| MRP MIDI=1 QNX 构建 | PASS：`vmrp_libretro_qnx.so`，311,837 B，SHA256 `55026cd9c3f7fc29a8e131016cbedf4881262efe48070460fe727566d24b18bb` |
| MRP MIDI=0 QNX 构建 | PASS：`vmrp_libretro_qnx-nomidi.so`，279,853 B，SHA256 `4eb15c3366cf86835cace146bb6901a337773aab2f8586285331f3b6f0014514` |

### 3.3 未执行/限制

- 未安装 BAR、未运行 Q10 真机测试、未读取/写入设备配置；无真机动态验证结果。
- 未运行 BAR 打包/发布流程；未修改正式冻结 BAR。
- 未执行任何 `git push`、远端更新、tag 或 force 操作。

## 4. 独立 Reviewer 结论

- 首轮只读 Reviewer：无 `MUST_FIX`；提出 3 项 `SHOULD_FIX`（MRP 回调并发锁、QNX 默认目录依赖 cwd、唯一文件名创建检查-打开竞态）及测试/文档建议。
- 主 Agent 已修复：MRP `vmrp_log.c` 加 `pthread_mutex` 并重新构建/回归；QNX 启动时捕获 appdata 根并新增 chdir 测试；RetroArch 改为 `O_EXCL` 排他创建。
- 复核 Reviewer：无 `MUST_FIX`/`SHOULD_FIX`，可进入本地提交与合并（静态只读复核；复核未重跑测试/设备）。

## 5. 本地 Git 记录

- RetroArch：feature `fix/unified-logging` `44fe341680c77b5083841f62cd8d42c66abc428d`；合并到 `bb10-adapt` `2f00ac3f3ee89b09f2e6ee9b1fb46da9a7295a28`。
- Java：feature `fix/unified-logging` `ad16eab332f1dce3b1b99139761738e0ff3bedb8`；合并到 `bb10-clean` `1a2837c54e87ca4cf028502f5f8719b2b3f158ca`。
- MRP：feature `fix/unified-logging` `2396ed61c160d26a784e2d8fa6161f6638f9b504`；合并到 `bb10-clean` `a931c91e1f5c5ff4cf06deb377195cca32d8f63a`。
- 根仓库：本报告与 `tools/build/run-basic-tests.sh`、状态/索引文档在根仓库独立本地提交并合并到 `main`（根提交见最终执行报告）。
