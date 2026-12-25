# QNX Libretro Logging Backend 兼容性审查维护报告（2026-12-26）

> 独立维护任务报告；项目保持 `PROJECT-CLOSED / MAINTENANCE-ONLY`，不创建 M13，不改动 M11 正式基线/历史证据，未执行 Git push/tag，未操作 Q10 设备。本次任务源码/文档已完成本地提交（见 §7）。当前权威状态见 [`../../../PROJECT-STATE.md`](../../../PROJECT-STATE.md)。

## 1. 任务范围与最终状态

对当前 QNX Libretro 日志接口与后端实现做一次性兼容性审查，覆盖：

- `RETRO_ENVIRONMENT_GET_LOG_INTERFACE` 获取/处理与接口契约；
- 日志回调注册、使用、重入（core-info 探测）与释放生命周期；
- QNX 持久化文件日志后端（默认目录、缓冲、唯一文件、失败回退、资源管理）；
- 日志级别映射、空指针及异常路径；
- `log_to_file`/详细日志关闭时的额外开销；
- 与上游 mGBA libretro logger bridge 的必要对照。

最终状态：**`PASS — JAVA LIVE-PROBE LOGGER RETENTION FIXED; COMPATIBILITY REVIEW COMPLETE`**，Q10 真机 **`NOT TESTED`**（本任务未授权/未进行设备安装或操作）。

结论：已完成的前序统一日志链路修复（RetroArch 文件日志、MRP 回调生命周期、Java 初始接入）不回退、不重做。本次确认并修复一个前序报告明确留作 `NOT TESTED` 的兼容性缺陷：**Java (`nano_j2me`) Core 在 RetroArch core-info 探测重入 `retro_set_environment()` 时会清空活动日志回调且无法恢复**，导致 live 游戏阶段 Java Core 日志退回 stderr、丢失统一文件日志。RetroArch 后端与 MRP Core 未发现新的需修复问题。

## 2. 审查证据与分项结论

### 2.1 `RETRO_ENVIRONMENT_GET_LOG_INTERFACE` 处理与接口兼容性

- **RetroArch 前端**：`projects/retroarch/dynamic.c:1386-1396` 的 `rarch_environment_cb()` 在 `RETRO_ENVIRONMENT_GET_LOG_INTERFACE` 分支设置 `cb->log = rarch_log_libretro` 并返回 true。`rarch_log_libretro()` (`dynamic.c:706-742`) 按标准 `retro_log_level` 映射到 `[libretro DEBUG/INFO/WARN/ERROR]`，阈值判断使用 `retro_log_level_enabled(level, settings->libretro_log_level)`，非法等级在 `switch default` 安全丢弃。Core 调用方按 libretro 契约提供非空 `struct retro_log_callback *`；MRP/Java 均 memset 后查询并同时检查 env 返回值和 `log.log != NULL`。
- **MRP Core**：`projects/mrp/frontends/libretro/libretro.c:898-920` 在 `retro_init()` 中先清空旧状态再查询接口，仅在前端返回 true 且 `log.log != NULL` 时注册 `vmrp_frontend_log_bridge`；`retro_set_environment()` (`:877-889`) 不再清空回调（前序统一日志修复已覆盖），core-info 探测不会丢失 live logger；`retro_deinit()` (`:922-935`) 先输出 deinit/unload 日志再清空。与 MRP Host 回归 22/22 PASS 一致。
- **Java Core（本次修复）**：`projects/java/src/port/libretro/nj_port_libretro.c:4832-4840`、`:4888-4890`、`:1014-1031` 保留 `retro_set_environment()`/`retro_init()` 查询，但探测失败不再清空已注册回调；详见 §3。

### 2.2 回调注册、使用、重入与释放生命周期

- **RetroArch**：`retroarch_main_init()` 在内容加载时重入并调用 `retro_main_log_file_init(NULL)`，前序修复在 `verbosity.c:257-267` 保留活动的配置日志文件，使菜单、core、VMRP、退出阶段写入同一文件；本次未改动该逻辑，Host reinit 回归 47/47 + 48/48 PASS。
- **MRP**：`vmrp_log.c` 以互斥锁串行化回调指针替换/投递；`vmrp_log_set_callback()` 与 `vmrp_log_write_v()` 同步。当前 `vmrp_frontend_log_bridge()` 只转发到 RetroArch `rarch_log_libretro`，不会重入 MRP logger，因此锁内投递不会形成自死锁，且保证 `retro_deinit()`/`retro_set_callback(NULL)` 等待在途投递完成后才返回。未发现需修改问题；MRP bridge lifecycle 3 周期回归 PASS。
- **Java**：`retro_init()` 显式 `s->log_cb = NULL` 后刷新；`retro_deinit()` 在 `lr_unload()` 完成后 `s->log_cb = NULL` 并 `memset`；live core 的 core-info 探测重入不再丢弃活动回调（见 §3）。测试新增真实双阶段探测回归。
- **其他 core（mGBA 等）**：上游 mGBA `retro_set_environment()` 不触碰 `logCallback`，不受该探测重入清除问题影响；本仓库未引入/修改 mGBA 源码。

### 2.3 QNX 持久化文件日志后端与资源管理

- 默认目录：`projects/retroarch/frontend/drivers/platform_qnx.c:242-255` 的 `frontend_qnx_get_default_log_dir()` 使用启动时捕获的 `qnx_appdata_root`（`get_environment_settings` 捕获 cwd，不受后续 Core `chdir` 影响），返回 `<appdata>/logs`，不写 SD 卡/共享目录；捕获前回退到启动 cwd。`test_platform_qnx` 覆盖捕获与 chdir 后保持。
- 文件与缓冲：`verbosity.c:200-255` POSIX 使用 `open(O_WRONLY|O_CREAT|O_EXCL)` 创建每次运行唯一 `retroarch-YYYYMMDD-HHMMSS-PID.log`（冲突追加 `-N`，不覆盖旧文件）；`fdopen` 失败清理路径并 `unlink`。`retro_log_file_configure()` 处理显式 `--log-file` 兼容优先级、目录创建/类型/权限失败时直接向 stderr 报告并安全回退、`log_file_buf` 在 fclose 后释放，关闭/重开/退出 flush 与缓冲区资源成对释放；`retro_log_file_configure(false)` 无残留活动状态。
- 错误路径：目录不是目录、不可写、创建失败、打开失败均不递归日志系统、不泄漏 fd/buffer，回退 stderr；`retro_main_log_file_deinit()` 幂等关闭并清空状态。Host logging 47/47（通用）+ 48/48（QNX 默认）与 config 14/14 PASS。
- 并发/释放说明：文件输出层与现有 RetroArch 日志调用模式保持一致；本次未改动该后端，未发现新的根因证据支持大范围并发重构，保留为残余风险记录（见 §6）。

### 2.4 日志级别映射、空指针与异常路径

- Libretro 标准等级 `DEBUG=0/INFO=1/WARN=2/ERROR=3`：MRP `enum vmrp_log_level` 与映射（`vmrp_frontend_log_bridge`）一致；Java `lr_port_log()` 将 VM port `0/1/2/3` 映射为 `ERROR/WARN/INFO/DEBUG`，默认非法值 `DEBUG`，与既有行为一致。
- 空指针保护：MRP `log_msg()`/`vmrp_log_write_v()` 检查 `fmt == NULL`，bridge 对 `line == NULL` 安全转发 `""`；Java `lr_log()` 检查 `fmt == NULL`，`lr_port_log()` 对 `msg == NULL` 转空串；前端 `rarch_log_libretro()` 按 libretro 契约调用（`fmt` 非空由 API 约定）。`GET_LOG_INTERFACE` 拒绝/空 callback 时 MRP/Java 均安全回退 stderr（Java 修复后 reinit 仍不会复用 stale callback，修复前/后测试均覆盖）。
- 错误路径日志：MRP/Java 加载失败、文件读取/打开失败、视频格式拒绝、启动失败等均有上下文日志且保留原有 `br_exit`/`mr_exit` 退出修复；未发现回退或回归。

### 2.5 详细日志关闭时的额外开销

- `log_to_file=false`（默认）：`retro_main_log_file_init(NULL)`/`retro_log_file_configure(false, ...)` 不创建目录/文件、不分配缓冲；`RARCH_LOG_V` 保持原有 `verbosity_is_enabled()` 早退，`log_verbosity` 关闭时不做格式化/文件 I/O；Host 回归验证默认关闭零文件创建和 `log_verbosity` 过滤。
- `libretro_log_level`：前端阈值在 `rarch_log_libretro()` 入口过滤；Core 侧仍按 libretro 回调契约格式化后投递（MRP/Java 与 mGBA bridge 同类设计，无法从 Core 查询任意外部前端阈值），未引入逐帧日志或轮询重试；Java 测试验证 30 帧无逐帧日志流量。未发现需调整的额外开销缺陷。

### 2.6 与 mGBA libretro logger bridge 对照

2026-12-26 通过上游 mGBA 源码（`src/platform/libretro/libretro.c` 的 `GBARetroLog()` 与 `src/core/log.c`）只读对照：

| 维度 | mGBA bridge | 本项目 MRP/Java |
|---|---|---|
| 获取接口 | `retro_init()` 查询 `GET_LOG_INTERFACE`，失败置空 | MRP/Java 在 `retro_init()` 查询并检查返回/空指针；Java 也在 `retro_set_environment()` 首次获取；均安全回退 |
| 等级映射 | `mLOG_ERROR/FATAL→ERROR`、`WARN→WARN`、`INFO→INFO`、`DEBUG/STUB→DEBUG`（NDEBUG 丢弃调试类） | MRP 枚举同 Libretro 数值并映射四等级；Java VM port 0/1/2/3→ERROR/WARN/INFO/DEBUG；默认非法值安全 |
| 格式化/注入 | `vsnprintf` 后 `logCallback(level, "%s: %s\n", category, message)`，`%s` 转发 | MRP `[VMRP] %s\n` + `log_cb(lv, "%s", line)`；Java `[nano_j2me] %s\n` + `log_cb(level, "[nano_j2me] %s\n", buf)`；均避免格式串注入并在尾加换行 |
| 空回调 | 回调为空直接 return | MRP/Java 回退 stderr 并保留诊断可见性 |
| 生命周期 | 上游 `retro_deinit()` 未清 `logCallback`（依赖下次 init 覆盖） | 本项目在 `retro_deinit()` 明确清空、`retro_init()` 先清再查，回调和 hook 不留 stale；本次进一步修复 Java live probe 重入清除 |

结论：等级/前缀/格式与 null 处理与 mGBA 语义兼容；本项目在释放生命周期上更严格；不需要引入 mGBA 行为差异或额外格式层。

## 3. 确认的问题、根因与修复

### 3.1 缺陷（仅 Java Core）

`projects/java/src/port/libretro/nj_port_libretro.c` 的 `lr_refresh_log_callback()` 原先在每次查询前无条件 `s->log_cb = NULL`。RetroArch 在 core-info 探测/菜单更新时对已加载 live core 执行两次 `retro_set_environment()` 重入：

1. `projects/retroarch/menu/menu_driver.c:310-322` `menu_update_libretro_info()` → `CMD_EVENT_LOAD_CORE_PERSIST` → `libretro_get_system_info()`；
2. `projects/retroarch/dynamic.c:190-211` `libretro_get_environment_info()` 先以 `environ_cb_get_system_info` 调用 core 的 `retro_set_environment()`（该探测 env 只处理 `SET_SUPPORT_NO_GAME`，对 `GET_LOG_INTERFACE` 返回 false），再置 `ignore_environment_cb=true` 以真实 `rarch_environment_cb` 调用 `retro_set_environment()`（`dynamic.c:960-970` 因 ignore 对所有命令返回 false）。

两次调用中 Java 旧实现均先清空 `s->log_cb` 再查询失败，且 `retro_set_environment()` 之后不会再次 `retro_init()`，于是 live Core 的 `log_cb` 永久为 NULL；随后 `lr_log()` 全部回退 stderr，统一文件日志丢失 Java core 的 load/run/unload/deinit 日志，探测过程本身的 `lr_register_environment()` rumble INFO 也落到 stderr。MRP 在前序修复中已将 `retro_set_environment()` 改为不清理回调，因此无此问题；本次确认 Java 是该前序报告 §7 明确留作 `NOT TESTED` 的遗漏项，属于新的关联维护修复，不改写历史报告结论。

### 3.2 最小修复

- `lr_refresh_log_callback()` 改为仅在当前 env 返回 true 且 `lc.log != NULL` 时更新 `s->log_cb`；查询被拒绝/返回 NULL 时保留当前活动回调（live probe 保护）。
- `retro_init()` 在调用 `lr_refresh_log_callback()` 前显式 `s->log_cb = NULL`，保证重新初始化时绝不沿用旧回调；`retro_deinit()` 已在 unload 完成后清空 `log_cb` 并 `memset`。
- 不修改 MRP、RetroArch 后端、文件路径/缓冲语义、退出逻辑、配置默认值或 M11 基线。

### 3.3 测试变更

`projects/java/tests/test_libretro_log.c` 新增：

- `probe_env()`：模拟 core-info 探测 env（仅 `SET_SUPPORT_NO_GAME` 返回 true，`GET_LOG_INTERFACE` 返回 false）；
- `gated_env()`：模拟 `rarch_environment_cb` 在 `ignore_environment_cb=true` 时全部拒绝；
- 在真实 loaded live core（`retro_init()` 后）依次调用两次 `retro_set_environment(probe_env)`、`retro_set_environment(gated_env)`，随后通过 `retro_cheat_set()` 触发 WARN，断言仍由原 capture 收到、前缀/格式保持正确。
- 按独立审查 `SHOULD_FIX` 加固原有 reinit stale-callback 断言：新增独立 `g_log_calls` 调用计数（在 `capture_log()` 检查 `g_capture` 前递增），即使 capture 已停止也能观察旧回调是否被调用；断言 refused re-init 期间计数不变。
- 原有 refuse/null callback、reinit stale callback、deinit 清理、等级映射、失败路径、30 帧无逐帧日志测试全部保留未削弱；测试数由 16 增至 17。

## 4. 验证结果

所有主 Agent 验证日志保存在本地忽略目录 `.work/java-log-review/`（未提交）。

| 检查 | 结果 | 证据 |
|---|---|---|
| 修复前 Java Host 定向测试（复现缺陷） | **FAIL**（预期）：`LIBRETRO_LOG_TEST: 17 checks, 1 failed`，`live probe: callback retained across set_environment` 失败；stderr 见探测回调丢失后的 `ignoring cheat 7` 回退行 | `.work/java-log-review/before.log`（SHA256 `de820ccd...`） |
| 修复后 Java Host 定向测试（RelWithDebInfo） | **PASS**：`17 checks, 0 failed`（含加固后的 reinit 旧回调调用计数断言） | `.work/java-log-review/after.log`（SHA256 `3f8facc1...`） |
| Java ASan/UBSan 定向测试（`NJ_SANITIZE=ON`） | **PASS**：`17 checks, 0 failed`，无 sanitizer 报告 | `.work/java-log-review/after-asan.log`（SHA256 `3f8facc1...`） |
| Java `ctest -R test_libretro_log` | **PASS**：1/1 | `.work/java-log-review/ctest-log.log`（SHA256 `7a9b7e46...`） |
| Java mock libretro frontend 全矩阵 | **PASS**：`21 passed, 0 failed, 0 skipped` | `.work/java-log-review/frontend-matrix.log`（SHA256 `d65202c0...`） |
| Java QNX 交叉构建（`build-nano-136.sh`，输出到 `.work` 临时目录，未覆盖 `out/cores`） | **PASS**（rc=0，无错误）：`nano_j2me_libretro_qnx.so` 2,961,669 B，SHA256 `b1006f88...`，cksum `220144093` | `.work/java-log-review/qnx-build.log`、`.work/java-log-review/qnx-out/cores/` |
| MRP libretro log（未改动，兼容性复核） | **PASS**：22 checks, 0 failed | `.work/java-log-review/mrp-log.log` |
| MRP bridge lifecycle（未改动，兼容性复核） | **PASS**：3 cycles（首次命令因传入相对 build 路径导致脚本 `cd "$BUILD"` 失败 rc=127，改用绝对路径后 PASS） | `.work/java-log-review/mrp-bridge.log` |
| RetroArch QNX Host regressions（未改动，后端复核） | **PASS**：logging 47/47、QNX-default 48/48、config 14/14、QNX host regressions、LFS64 defaults 31/31 | `.work/java-log-review/retroarch-host.log` |
| 根 `./build.sh check` | **PASS**：`ENV_CHECK=PASS`（未访问 Q10） | `.work/java-log-review/build-check.log`（SHA256 `2ed396b7...`） |

说明：QNX 交叉构建只验证编译/链接，不构成 Q10 真机运行验证；新 Java QNX 二进制未安装到设备，`out/cores` 未覆盖，M11 正式 BAR 未动。

## 5. 未测项、残余风险与边界

- **Q10 真机**：本任务未授权也未执行任何 SSH、安装、启动、截图或设备写入，Java 修复在 Q10 真机上的运行日志完整性为 `NOT TESTED`；不声称已完成设备验收。
- **宿主 RetroArch 集成**：本次用 Host 测试精确复现 `dynamic.c` 的双阶段探测语义，并依据源码确认调用链；未运行完整 RetroArch GUI/菜单探测，完整端到端为 `NOT VERIFIED`（代码路径/测试已覆盖）。
- **并发/异常**：未引入新的锁；RetroArch `verbosity.c` 未改动，其无锁写入在既有并发模型下未观察到故障，作为残余风险记录；未测试断电/磁盘满/进程强杀丢缓冲尾部等异常。Java `retro_set_environment()` 在探测时仍会执行既有 `lr_register_environment()` 查询（与本次日志修复无关，第二次真实回调恢复状态），本次不扩大重构。
- **mGBA**：仅通过上游源码只读对照，未在本仓库构建或运行 mGBA。
- 其它历史未决观察项（MRP 贴图错误已归类为游戏扩展缺陷、启动核心闪退已修复）不在本任务范围，未重开。

## 6. 独立审查记录

- **首轮完整只读综合审查**：Reviewer 会话 `ses_d51b3bf61ffePzt7y6H9aF71gA`（独立只读，未修改文件、未执行 shell/构建/设备操作）。范围：`/tmp/opencode/java-log-review.diff`（Java 源码/测试 diff）、`nj_port_libretro.c`、`test_libretro_log.c`、`dynamic.c` 环境回调/日志接口、MRP logger 生命周期对照与提供的验证日志。结论 **`ACCEPTED WITH NOTES`**；`MUST_FIX: 无`；`SHOULD_FIX: 1`：原 reinit stale-callback 测试在 `stop_capture()` 后 `capture_log()` 因 `g_capture == NULL` 直接返回，`c1.lines` 不变不能证明旧回调未被调用；建议使用独立调用计数。`OPTIONAL: 无`。Reviewer 确认双阶段探测测试语义合理、修复只在成功非空回调时覆盖、未削弱旧测试、无 NULL/级别/资源回归。
- **主 Agent 处理**：已采纳 `SHOULD_FIX`：`test_libretro_log.c` 新增 `g_log_calls`，在 `capture_log()` 检查 `g_capture` 前递增，并断言 refused re-init 前后计数不变；重新执行修复后 Java Host/ASan 定向测试均 `17/17` PASS、`ctest` PASS。
- **首轮 `NOT_VERIFIED`**：Reviewer 未独立追踪完整 RetroArch core-info 调用点（主 Agent 已提供 `menu_driver.c`→`command.c`→`dynamic.c` 源码链条并在测试中建模）；Q10 真机未验证；mGBA 上游源码不在 Reviewer 工作区可读范围（主 Agent 独立只读上游源码对照见 §2.6）。
- **最终文档/状态与定向复审**：同一 Reviewer 会话 `ses_d51b3bf61ffePzt7y6H9aF71gA` 定向复审加固后的测试、更新 Java diff（140 行）、本报告及 `PROJECT-STATE.md`/`docs/INDEX.md`。确认首轮 `SHOULD_FIX` 已解决，代码/测试 `MUST_FIX: 无` / `SHOULD_FIX: 无`；结论 **`ACCEPTED WITH NOTES`**。定向复审提出的纯文档项已由主 Agent 完成：本 §6 审查占位填写完成；`docs/INDEX.md` 状态摘要日期已同步包含本次 `2026-12-26` 记录（前序未提交的 `2026-12-25` 条目保留在同一工作区中，审查记录中的最终工作区日期为 `2026-12-24/25/26`）（`OPTIONAL`）。无代码/测试变更，无需再次复审。
- **定向复审 `NOT_VERIFIED`**：Reviewer 未独立重跑测试/构建（依据所读日志与报告）；Q10 真机未验证；QNX 交叉构建不等同设备运行；mGBA 上游源码对照未由 Reviewer 独立核验；完整 RetroArch GUI/菜单端到端未运行（探测调用链已源码核对、测试覆盖其回调语义）。Reviewer 会话记录以本报告登记的 `ses_d51b3bf61ffePzt7y6H9aF71gA` 为准。

## 7. 修改文件与 Git 状态

- `projects/java/src/port/libretro/nj_port_libretro.c`：修复 `lr_refresh_log_callback()` 与 `retro_init()` 回调注册生命周期。
- `projects/java/tests/test_libretro_log.c`：新增 live probe 双阶段回归。
- `docs/archive/management/QNX-LIBRETRO-LOGGING-REVIEW-20261226.md`（本报告）、`PROJECT-STATE.md`、`docs/INDEX.md`：维护记录登记。
- `projects/java`：`bb10-clean`，本地提交 `186afcc1`（`fix(java): preserve libretro logger across environment probes`），仅包含上述 2 文件；未 push/tag，工作区干净。前序任务未提交变更未触碰。
- `projects/retroarch`、`projects/mrp`：本次未新增修改，前序任务未提交修改保持原样。
- 根仓库：`main` 本地提交 `6266bee`（`docs: record QNX libretro logging review`），仅选择性暂存本报告、`PROJECT-STATE.md` 任务相关增量与 `docs/INDEX.md` 登记；其他任务已有修改保持未暂存/未提交，未 push/tag。`out/`、`.work/` 均未入 Git；历史报告、M11 正式 BAR、备份与设备证据未改。随后仅追加本次提交状态说明的文档收尾提交（不改变源码/测试/验证结论）。
