# Q10 运行时性能采集机制维护报告（2026-12-25）

> 维护报告；当前权威项目状态仍以 [`../../../PROJECT-STATE.md`](../../../PROJECT-STATE.md) 为准。本报告记录本次维护授权、实现、构建/安装、Q10 真机验证、观察问题与未验证项；不改变 `PROJECT-CLOSED / MAINTENANCE-ONLY`，不创建 M13。

## 1. 任务范围与授权

- 目标：实现 Q10 运行时性能采集机制——测试期间 Q10 本地记录完整 RetroArch 日志，Host 低频获取过滤后的增量实时信息；用户确认测试结束后一次性采集、压缩、校验并归档完整日志。
- 初始约束：不修改核心二进制/游戏内容、不替换 BAR、不自动启动游戏；设备测试期间禁止完整日志传输/压缩、禁止频繁 SSH/大量调试日志；最终采集必须 `--user-confirmed`，日志变化或校验不一致必须标 incomplete（exit 4）。
- 后续用户明确授权：
  - 构建最新 Host 可构建 BAR，确认包含统一文件日志功能且与 Host 最新可构建源码一致后安装；
  - 自动启动/停止 RetroArch（仅启动/停止 RetroArch，**禁止自动启动/加载 RetroArch 内部游戏**）；
  - 使用 `/tmp/opencode/q10-password` 中的密码安装（密码不写入仓库/日志/Git，不在输出中回显）。
- 项目保持 `PROJECT-CLOSED / MAINTENANCE-ONLY`；未创建 M13；未 commit/push/tag；正式 M11 BAR 未覆盖。

## 2. 实现与治理文档变更

### 2.1 `tools/deploy/q10ctl`（版本 `1.2`，schema `q10ctl/runtime/1`）

- 新增 `live`：
  - 默认间隔 10s（2–60s）、duration 默认 1800s/上限 7200s；
  - 单次 SSH 超时 12s、单次增量上限 4096 B、积压 >131072 B 跳过至尾部；
  - Host 端过滤、去重、部分行缓存；状态机处理增长/截断/同名前缀指纹替换/轮转/日志缺失重现/SSH 失败恢复；
  - Host 单采集锁，防止同一时间多个采集任务。
- 新增 `finalize --run-id <id> --user-confirmed`：
  - 两次稳定性检查、设备日志元数据与 `cksum` 查询；
  - 支持 `--compression auto|host|device`；Host 解压/压缩与 SHA256/大小/POSIX `cksum` 校验；
  - 传输后设备状态复核；生成 `final.json`、`meta.json`、`SHA256SUMS`；不覆盖已有 final；
  - final 状态 `complete`/`incomplete`，证据不完整退出 4。
- 增强 `probe`：日志 mtime、首段 cksum、设备 gzip/tar 能力；保留既有 `status`/`capture`/`collect-logs` 行为与只读边界。
- 修复 QNX 兼容性：`LIVE_PROBE_SCRIPT` 不能使用 QNX 缺失的 `printf`，改用 `echo`；补充回归测试断言。

### 2.2 测试与治理文档

- `tools/deploy/test-q10ctl.py`：扩展至 **104 passed, 0 failed**（含 live 状态机、finalize host/device、锁、错误、QNX `printf` 回归、DATA_LEN 上限与帧边界校验）。
- `tools/deploy/selfcheck.sh`：见第 5 节执行结果。
- 治理/说明文档：
  - `AGENTS.md` §7 摘要与 §9–§14 引用；
  - `docs/operations/AGENT-POLICY.md` 新增 §14 `Device Runtime Performance Data Collection Policy`；
  - `docs/operations/Q10-DEVICE-OPERATIONS.md` 更新连接/工具边界并新增 §10 `Q10 运行时性能采集规范`；
  - `tools/deploy/README-q10ctl.md` 重写覆盖 live/finalize/archive/限制与真机验证状态；
  - `docs/INDEX.md` 登记本报告并同步说明。

## 3. 最新 BAR 构建与真机安装

### 3.1 构建/测试（Host）

- `./build.sh check`：`ENV_CHECK=PASS`（LFS64 defaults、QNX host regressions、FreeType、Java toolchain、QCC/QNX 检查均通过）。
- `./build.sh build`：`build_rc=0`；`validate-bar` 的 `bar-metadata`/`barchecker` 通过；`write-manifest` 通过。
- 最新可构建输出 BAR：
  - 路径：`out/releases/build-20261225-111659/RetroArch-BB10-1.3.6.3-ES2-dev-g5132399-dirty-20261225-111659.bar`
  - 大小：`84,051,419 B`
  - SHA256：`3e2c086879dae00b792e688380d082a0c6b0af2fe27b74759f4c6cf92e576895`
  - Manifest：`Package-Version`/`Application-Version` = `1.3.6.3`；`Application-Development-Mode: false`；版本标识 `dev-g5132399-dirty`（为当前 Host 工作区可构建 dev BAR，**不是正式 M11 BAR**）。
- `./build.sh test`：`test_rc=0`；`BASIC_TESTS: 19 passed, 0 failed`；统一日志 `LOGGING_TEST: 43 passed, 0 failed`、`CONFIG_LOGGING_TEST: 14 passed, 0 failed`；`HOST_GATES_PASS`、`QNX_HOST_REGRESSIONS_PASS`、`LFS64_DEFAULTS_PASS`。
- BAR payload 核验（`.work/q10-runtime-perf/20261225-runtime/build/bar-verification.txt`）：
  - `native/RetroArch`：`1,852,482 B`，cksum `4144440998`，SHA256 `03b2fd6fa07fc5b947cfe51a6af8c342ac04e09bd26bbff874a831bf6ea9a113`；含 `log_to_file`、`log_dir`、`frontend_qnx_get_default_log_dir`、`%s/retroarch-%s-%lu.log` 等统一日志逻辑。
  - `native/assets/cores/vmrp_libretro_qnx.so`：`311,813 B`，cksum `2223477426`，SHA256 `8b1448e02f05d863755ca48c41cb9d0934aab424b4629831a217c6ac24370113`；含 `vmrp_log_*` / `[VMRP] %s`。
  - 与 `out/cores/RetroArch`、`out/cores/vmrp_libretro_qnx.so` 一致。

### 3.2 Q10 安装与配置

- 使用用户授权的安装脚本安装上述 BAR：
  - `Q10_PASSWORD="$(cat /tmp/opencode/q10-password)" ./tools/deploy/install-bar-136.sh 100.74.248.99 <BAR>`；
  - **注意**：脚本在 Host 端 `timeout 180` 下于约 94% 进度返回 `124`（Tool 超时），但随后只读设备核验确认安装已生效：
    - 设备 `/apps/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/native/RetroArch`：`1,852,482 B`，cksum `4144440998`，与 BAR 内 payload 一致；
    - 设备 manifest：`Package-Version`/`Application-Version` 为 `1.3.6.3`，`Application-Development-Mode: false`；
    - 设备 `native/assets/cores/vmrp_libretro_qnx.so`：`311,813 B`，cksum `2223477426`，与 BAR 一致。
  - 未重新执行安装以免重复写入；该非零退出作为工具超时/安装完成性备注记录。
- 设备 `appdata/data/cores/` 曾保留旧 core；已将旧 core 备份到 `.work/q10-runtime-perf/20261225-runtime/backup/`（`vmrp` 旧 `765329468 / 306823`、`nano_j2me` 旧 `1140128288 / 2957607`），随后用 BAR/`out/cores` 中的新 core 原子替换并核对 cksum：
  - `vmrp_libretro_qnx.so` = `2223477426 / 311813`；
  - `nano_j2me_libretro_qnx.so` = `105237146 / 2961723`。
  - 该 core 与当前本地 `artifacts/cores/`（历史正式/验证基线 `2095846700 / 307122`）不同；本次未改 `artifacts/cores`，`status` 仍按历史基线报告 `core=mismatch`，仅客观记录，不据此判定故障。
- 设备 `retroarch.cfg`：测试前按授权追加 `log_to_file = true`（旧二进制定时忽略）；新 BAR 首次启动后生成 `retroarch-YYYYMMDD-HHMMSS-PID.log`，`log_to_file = "true"` 保留并生效；`log_dir = ""`（默认 `<appdata>/logs`）。
- 新 BAR 启动方式：`BarDeploy -launchApp`（PID 记录见 `.work/q10-runtime-perf/20261225-runtime/startstop/`）；停止使用 `BarDeploy -terminateApp` 或授权 `kill -CONT/-TERM/-KILL`（旧进程早前 STOPPED 时 `slay` 无效，改用 `kill` 后停止）。**未自动加载/打开任何游戏**；游戏由用户手工启动。

## 4. Q10 真机验证结果

### 4.1 旧 BAR 预检与问题定位

- 旧安装 RetroArch（`1,847,558 B`，cksum `1479278002`）虽含旧 `--log-file=FILE`/`retro_main_log_file_init`，但**不含 `log_to_file`/`log_dir`/新统一日志**；追加 `log_to_file=true` 被忽略，无文件日志生成。
- 因而旧 BAR 下的 `live`（含 `preflight-no-log`、`20261225T024645Z-q10-mrp-runtime-5a6c79`，31 polls 全 `log_missing`）不能作为正式结果；证据保留于 `.work/q10-runtime-perf/20261225-runtime/preflight/` 与 `out/logs/test-runs/`。

### 4.2 新 BAR 下的真机运行

- 新 BAR 启动后成功在 `<appdata>/logs/` 生成统一日志（如 `retroarch-20261225-112832-120279201.log`、`...-114645-133673018.log` 等）。
- 修复 `LIVE_PROBE_SCRIPT` 的 QNX `printf` 问题后，`q10ctl live` 正常读取真实日志并执行过滤/增量/轮转检测。
- 测试期间各轮次：

| run_id | 期间/轮询 | 动作统计 | 事件 | 失败/轮转 | 说明 |
|---|---|---|---|---|---|
| `20261225T033328Z-q10-mrp-runtime-v3-5eadef` | 03:33:59–03:47:49Z，84 polls（约 14m21s） | read 4 / no_change 78 / resync_rotation 2 | 36（lifecycle 30、warn 3、performance 3） | fail 0；resync 2 | 验证真实日志增长、进程/日志轮转自动重同步、增量读取；单次 poll 1.96–5.46s（中位 2.51s）；接收 57,256 B，日志数据 13,726 B。 |
| `20261225T034923Z-q10-mrp-runtime-v4-065ce6` | 03:49:53–04:13:43Z，144 polls（约 24m10s） | read 2 / no_change 142 | 12（lifecycle 10、warn 1、performance 1） | fail 0；resync 0 | 用户手工进入 MRP 游戏并观察到底部状态贴图问题；期间 `game_69e6208e.mrp` mtime 更新为 12:08，但归档设备日志仅有菜单启动/退出部分（见 4.4 限制）。 |

- 两次正式 `finalize --user-confirmed --compression host` 均返回 `0`、`status=complete`、`evidence_complete=true`：
  - run3：raw `logs/log` 4,495 B，cksum `362160298`，SHA256 `f0da5af5c4df6165f146f3a04af54049d79f1f98da6ffc42760d49daf47b661c`；`logs/log.gz` 1,026 B，SHA256 `7166f86b9683d0743010a9c54c8eda3ba6fd5e7e444c08ffaf825f92844da2aa`；传输墙钟 1.759s；校验项 `cksum_match_device`/`size_match_device`/`log_stable_between_pre_checks`/`device_log_unchanged_after_transfer`/`post_status_ok`/`compressed_ok` 全 `true`。
  - run4：raw 4,483 B，cksum `3831680957`，SHA256 `002d8b1da13589f816b1f3539e0e5dc5c18c0df9ce71bae9e0d3a585d7d3fff5`；`logs/log.gz` 1,030 B，SHA256 `77af95992892e0601b0d1b9ffc0b442a0029968c17d92d6effff1e81d167d098`；传输墙钟 1.963s；全部校验项 `true`。
  - 归档目录内 `sha256sum -c SHA256SUMS` 全 OK；`gzip -t logs/log.gz` OK；`meta.json`/`final.json` 正常；`retroarch_running_at_final=false`。
- 设备无 gzip/bzip2/xz/compress（`device_tools.gzip=false`，tar=true），故本机最终压缩使用 `--compression host`；设备端流式 gzip 仅由离线 fail-closed 测试覆盖（`device compression unavailable fails closed`）。

### 4.3 观察问题记录（用户要求）

- **MRP 贴图错误**：用户于 2026-12-25 run4 测试期间报告：“**mrp 存在下方显示状态部分存在贴图错误问题，先记录**”。该问题发生于 MRP 游戏画面下方状态显示区域，表现为贴图错误；用户未指定具体游戏名/精确时刻。
- **点击“启动核心”直接闪退**：用户后续澄清，第一次测试是点击“启动核心”后直接闪退；第二次测试在 MRP 游戏运行后通过 RetroArch 正常退出。该闪退为用户报告现象；本次已有归档日志未捕获对应 crash/core dump/崩溃信号证据，未做根因分析。
- 本次任务范围是运行时性能采集机制与 BAR 验证，**未对贴图或闪退问题做根因分析或修复**；未修改游戏内容、core 源码或渲染代码。两者仅记录为后续独立维护任务输入，需另行授权调查与复现。
- 关联客观证据（仅记录、不推断因果）：run4 期间 `/accounts/1000/shared/misc/retroarch/system/vmrp/game_69e6208e.mrp` mtime 为 `Dec 25 12:08`，`content_history.lpl` mtime 更新为 `Dec 25 12:13`；归档日志无对应崩溃信号/crash 证据。设备日志目录内现有 `RetroArch.core` mtime 为 `Dec 24 19:49`，非本次测试产生。

### 4.4 真机限制与未验证项（重要）

- **游戏阶段完整日志未落入归档**：run4 归档 raw 日志（4,483 B）仅包含 RetroArch 菜单启动、EGL/GL 初始化、读取历史、firmware status 及 monitor Hz 统计，**没有** `Loading dynamic libretro core`、`Loading content file`、VMRP/`[VMRP]` 或核心/游戏运行日志；run3 同样仅含菜单生命周期。用户已澄清第二次测试是经 RetroArch 正常退出（第一次为点击启动核心后闪退），因此**不能**将日志缺失简单归因于非正常退出导致缓冲区尾部丢失；正常退出路径下归档日志仍无游戏/VMRP 内容，具体原因（日志路径选择、核心/内容日志是否进入统一日志、退出 deinit/flush 时序或实际运行路径差异）尚未定位。**未修改日志实现**（不在本次授权范围），需后续独立调查。
- 因此：真实新 BAR 的日志创建、live 增量/过滤/轮转、finalize 校验/压缩/归档已真机验证；但**真实 MRP 游戏阶段完整日志归档与实时 VMRP 事件过滤未验证**（`PARTIAL`/`NOT TESTED`），不得将菜单日志当作完整游戏性能日志。
- Q10 设备端压缩不可用，仅离线验证 fail-closed；单采集锁并发冲突、SSH 失败恢复、截断/同名前缀替换/积压跳过等主要在离线测试覆盖，未逐一在真机人为构造场景。
- `install-bar-136.sh` Host 端 180s 超时返回 124（已由设备身份/二进制/manifest 核验确认安装生效）；未重复安装验证幂等性。

## 5. 验证命令与结果汇总

| 检查 | 结果 |
|---|---|
| `python3 tools/deploy/test-q10ctl.py` | `Q10CTL_TESTS: 104 passed, 0 failed` |
| `sh tools/deploy/selfcheck.sh` | `59 passed, 0 failed, 1 skipped`（并发 prune 测试为既有已知限制跳过） |
| `./build.sh check` | `ENV_CHECK=PASS` |
| `./build.sh build` | `build_rc=0`，生成上述 dev BAR |
| `./build.sh test` | `test_rc=0`；basic 19/19，logging 43/43，config logging 14/14，host gates PASS |
| Q10 `q10ctl live`（run3/run4） | 真实日志读取/过滤/轮转/状态保存 PASS；run4 功能限制见 4.4 |
| Q10 `q10ctl finalize --user-confirmed --compression host` | run3/run4 均 `complete`；raw/gz/cksum/SHA256/设备一致性全部 PASS |
| Q10 `status` core 检查 | 按 `artifacts/cores` 历史基线为 `mismatch`（设备 core 与本次构建 `out/cores` 一致；未改基线） |

## 6. 关键证据路径

- 构建：`.work/q10-runtime-perf/20261225-runtime/build/`（`check.log`、`build.log`、`test.log`、`bar-verification.txt`、`verify/bar/`）。
- 预检/备份/安装/启停：`.work/q10-runtime-perf/20261225-runtime/{preflight,backup,install,startstop}/`。
- 本地运行记录：`.work/q10-runtime-perf/20261225-runtime/run3/`、`run4/`（live/finalize 输出/错误日志）；run4 `slog-check.txt`、设备日志复核记录。
- 归档（本地忽略目录，未提交）：`out/logs/test-runs/20261225T033328Z-q10-mrp-runtime-v3-5eadef/`、`out/logs/test-runs/20261225T034923Z-q10-mrp-runtime-v4-065ce6/`（含 `logs/log`、`logs/log.gz`、`final.json`、`meta.json`、`SHA256SUMS`、`live/`）。
- 旧版无效预检 run：`out/logs/test-runs/20261225T024645Z-q10-mrp-runtime-5a6c79/`（未删除）、`20261225T033140Z-q10-mrp-runtime-v2-881baa/`（`printf` 修复前中止，保留）。
- 新构建 BAR：`out/releases/build-20261225-111659/RetroArch-BB10-1.3.6.3-ES2-dev-g5132399-dirty-20261225-111659.bar`。

## 7. 独立审查记录

- 独立只读 Reviewer 结论：**`ACCEPTED WITH NOTES`**；**无 `MUST_FIX`**，提出 3 项 `SHOULD_FIX`，均已处理：
  1. `README-q10ctl.md` 关于进程重启检测表述过强：已将状态机说明收窄为通过新 PID 命名日志的路径轮转/截断/指纹变化识别重启，不声称独立比较 PID 历史；
  2. `AGENTS.md` 的 `q10ctl` 命令清单过时：已更新为 `status`、`capture`、`collect-logs`、`live`、`finalize` 五个命令并注明设备侧只读、`finalize` 需 `--user-confirmed` 且仅写 Host；
  3. `parse_live_output` 未限制 `DATA_LEN <= LIVE_MAX_CHUNK` 且未严格要求 END 标记位于声明的数据边界后：已增加上限校验与 `\n` + END 紧邻边界校验，并新增两项负向测试；`test-q10ctl.py` 更新为 **104 passed, 0 failed**，`selfcheck.sh` **59 passed, 0 failed, 1 skipped**（既有并发 prune 已知限制），并对保存的 QNX 真机响应样本复核解析通过。
- Reviewer `NOT_VERIFIED`：未提供任务前 diff 快照（审查基于当前文件与现存证据）；未重新执行构建/设备测试；QNX 异常帧/进程重启但日志未轮转等边界未真机构造；OpenCode 配置运行时解析不在本次范围。

## 8. 最终结论

**`PASS WITH ISSUES — RUNTIME CAPTURE MECHANISM VALIDATED; GAME-PHASE ARCHIVE PARTIAL`**

- Host 侧 `q10ctl live`/`finalize` 实现、离线测试、最新 BAR 构建/统一日志功能核验、Q10 安装事实核验、真实设备 live/轮转/归档校验与压缩均完成。
- 用户已记录两项观察问题：MRP 下方状态显示贴图错误；第一次点击“启动核心”直接闪退（本次均未修复/未定位根因，需另行授权处理）。
- 未验证/受限项见 4.4：用户确认第二次测试为 RetroArch 正常退出，但归档设备日志仍仅含菜单阶段，未包含真实游戏/VMRP 运行日志；日志缺失根因尚未定位，不得宣称已完成游戏阶段完整日志捕获。遗留问题定论：作为“已记录、根因未定位、待独立维护任务调查”的 open issue 保留，不纳入本次性能采集机制 PASS 范围。
