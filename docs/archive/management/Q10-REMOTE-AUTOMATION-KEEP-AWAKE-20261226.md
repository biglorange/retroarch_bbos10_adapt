# Q10 远程自动化控制：Host 主动保持唤醒与测试会话（2026-12-26）

> 独立维护任务报告；项目保持 `PROJECT-CLOSED / MAINTENANCE-ONLY`，不创建 M13，不修改 M11 正式基线/历史证据，不 push。当前权威状态见 [`../../../PROJECT-STATE.md`](../../../PROJECT-STATE.md)。操作权限与安全边界唯一权威见 [`../../operations/Q10-DEVICE-OPERATIONS.md`](../../operations/Q10-DEVICE-OPERATIONS.md)。本报告记录同一用户任务中的**工具/自动化控制调整**部分；Q10 基准性能测试及数据在后续独立基准报告中记录。

## 1. 结论

**`PASS`（工具与 Host 自动化控制；真机 smoke 与离线测试通过）**

- `q10ctl` 升级到 **1.9**，新增第十四个命令 `session`，并扩展 `keep-awake` 为前台 / Host 后台持续保持（`--background`）/ 只读状态（`--status`）/ 受控停止（`--stop`）四种模式，复用既有 root libscreen `KEEP_AWAKE` 窗口与清理机制，不引入新工具、不修改设备持久配置。
- `session` 将测试前后设备状态、自动 keep-awake 生命周期、Host 命令执行、SIGINT/SIGTERM/超时中断清理、可选低频 `live` 设备/进程指标与本地归档统一到一个有界运行归档中；测试命令仍由调用者显式提供，工具保持游戏无关。
- `live` 轮询追加只读 `device_state`（navigator 锁屏/页面/idle、内存）与 `process_metrics`（RetroArch 进程累计 CPU 秒、映射内存/物理映射/驻留字段）；原有 10 s 默认间隔、2–60 s 限制、单次 4096 B、积压上限与被动采集规则未放宽。
- 清理校验保持/加强为 fail-closed：后台 supervisor 与 session 都要求 helper READY/DONE 成功、窗口/context 销毁、helper 清理计数严格等于基线，并追加**独立只读 root libscreen `KEEP_AWAKES` 查询**与 **helper pid `/proc` 消失核验**；任一失败即失败。
- 不修改设备 2 分钟图片解锁/自动锁定配置、不修改 PPS/系统文件/持久设置、不安装/重建 BAR、不研究或修改智能卡；`Q10_PASSWORD` 仅用于测试命令内的已授权 `q10ctl launch`，未写入仓库/日志/报告。

## 2. 授权、基线与范围

- 当前任务明确授权：修改 `q10ctl`/Host 端工具、相关测试与文档；必要的 Q10 真机操作、远程运行、测试与数据采集；必要的开发构建与 dev BAR 安装（不得覆盖 M11 正式基线）；本地 Git commit；不允许 push 或其他远程 Git 操作；不修改设备持久锁屏/安全认证配置、不绕过认证、不再研究智能卡。
- 起始根仓库 `main` HEAD `8e9f53b`（前序 Security Timer Reset `q10ctl` 1.8 提交），工作区干净；`projects/retroarch`、`projects/java`、`projects/mrp` 子仓库干净，未修改子项目源码。
- 测试前备份（`.work/q10-benchmark/backup/retroarch-userdata-prebench.tar`，20,244,480 B，SHA256 `5ce704fb825b067912981f406774800ff052c673487f0e3e18509f5ce5df55c8`，461 条目），文件清单 375 项（372 saves 文件 + `retroarch.cfg`/`retroarch-core-options.cfg`/`content_history.lpl`）与 Phase 3 基线完全一致（`.work/q10-benchmark/backup/pre-cksums-rel.txt`）。
- Q10 初始状态：`192.168.123.108`，`notLocked`，无 RetroArch/helper；当前锁屏配置仍为图片解锁 + 自动锁定 2 分钟（未修改）。

## 3. 实现

### 3.1 `keep-awake` Host 主动持续保持（`--background/--status/--stop`）

- 前台 `q10ctl keep-awake [--duration]` 行为与退出码保持兼容（本地 SIGINT/SIGTERM 仍终止本地 `plink`、exit 130、标记远端清理未确认）。
- `--background`：
  - 校验 duration `1..14400 s`（默认 1800），探测设备可达后创建 `out/logs/test-runs/<run_id>/`（`meta.json`、`state.json`、`supervisor.log`、`keep-awake-helper.log`、ready/done/cleanup-verification、`SHA256SUMS`）。
  - 启动独立 session 的宿主 supervisor 子进程；单一后台锁 `.q10ctl.keep-awake.lock`（带 pid 校验的陈旧锁恢复）；父进程等待 READY 并仅在 `state=active` 时返回成功。
  - supervisor 持续持有同一个有界远程 `KEEP_AWAKE` helper；在 duration 到期、SIGINT/SIGTERM（来自 `--stop`）、helper 提前退出/失活或超时余量时进入清理；清理通过定向 `kill -TERM <READY pid>` 触发 helper 自身 `finally` 销毁窗口/context 并输出 DONE，再用独立 root libscreen 只读查询与 `/proc/<pid>` 消失核验 strict baseline；任一项失败即 `failed`。
- `--status [--run-id]`：只读 Host 状态（active 列表/最近运行、supervisor 存活、state/cleanup/error），不做设备写入；不改变设备。
- `--stop [--run-id]`：只读发现活动 run，向 supervisor 发送 SIGTERM 并等待其归档最终状态；若等待超时则强制结束 supervisor，记录失败并追加独立 `KEEP_AWAKES`/helper pid 证据（fail-closed，不冒充成功）。已停止的成功 run 幂等返回已停止结果。

### 3.2 `session` 有界测试会话

- 用法：`q10ctl session --label <label> [--duration <s>] [--poll-interval <s>] [--json] -- <host-command...>`。
- 参数校验在设备访问前完成（duration `1..14400`、poll interval 缺省关闭或 `2..60`、必须提供命令）；`--` 后命令原样作为 Host 子进程 argv 执行，不作为 shell 字符串解析。
- 流程：创建 `automation-session` run 归档 → 记录只读 `build_status` 与 `read_device_state`（navigator/memory）→ 自动启动并验证 keep-awake READY → 以新进程会话运行 Host 命令（stdin `/dev/null`，stdout/stderr 写入 `session/test.log`）→ 监控命令退出、duration 超时、SIGINT/SIGTERM、helper 提前退出 → 必要时终止命令进程组（SIGTERM，3 s 后 SIGKILL）→ 定向 TERM 停止 helper 并收集 DONE → 独立 KEEP_AWAKES/helper pid 严格清理校验 → 记录测试后设备状态 → 写入 `meta.json` 与 `SHA256SUMS`。
- 退出码：`0` 仅当命令 rc=0、keep-awake 清理验证通过且测试后设备状态成功；`1` 其他失败/命令非零；`2` 参数错误；`124` 达到 session duration 上限并已停止命令/清理；`130` 被 SIGINT/SIGTERM 中断并已停止命令/清理。
- Session 不持有 collection lock，允许被包裹的 Host 命令调用 `q10ctl launch`/`key`/`screenshot`/`live` 等；完整日志归档在 session 结束后通过既有 `q10ctl finalize --run-id <id> --user-confirmed` 完成（已在真机 smoke 验证兼容）。
- 归档：`meta.json`、`session/test.log`、`session/device-pre.json`、`session/device-state-pre.json`、`session/device-post.json`、`session/device-state-post.json`、`session/keep-awake-{ready,done}.json`、`session/keep-awake-helper.log`、`session/keep-awake-stderr.log`、`session/keep-awake-cleanup.json`、可选 `live/`、`SHA256SUMS`。

### 3.3 独立清理校验与设备/性能指标

- 新增只读 root libscreen `KEEP_AWAKE_QUERY_SCRIPT`：创建 `SCREEN_WINDOW_MANAGER_CONTEXT`（flags 1）→ 读取 display `KEEP_AWAKES`（82）→ 销毁 context 并检查返回码，不创建窗口/不写文件。
- `verify_keep_awake_cleanup` 逐项检查：READY 合法（baseline/active 为整数且 active > baseline、window/context created、helper pid 正整数）、DONE ok/window_destroyed/context_destroyed/cleanup_baseline_confirmed、DONE 清理值 == baseline、独立查询 ok 且计数 == baseline、helper `/proc/<pid>` 不存在；全部为真才通过。
- `DEVICE_STATE_SCRIPT` 只读读取 navigator `isDeviceLocked`/`ePage`/`idleMode` 与 `/proc/meminfo` 的 `MemTotal`/`MemFree`。
- `live` probe 追加同一 navigator/memory 字段、RetroArch 进程 `pidin -p <pid> -F "%u|%v"` 累计 CPU 时间（Host 侧解析 `2m07s`/小数秒/`1h02m03s` 等 QNX 文本），以及 `/proc/<pid>/vmstat` 的 `map_size`/`map_phys`/`rss_wired`（十六进制页数转字节）；字段缺失/进程不存在时保持 null/空，不猜测。`prof` 日志行纳入 `performance` 分类。

### 3.4 变更文件

- `tools/deploy/q10ctl` — `q10ctl` 1.9：常量/版本、只读设备状态与 KEEP_AWAKES 独立查询、`KeepAwakeController`、后台 supervisor/status/stop、`session`、live 指标与分类、严格清理校验、解析/帮助/退出码。
- `tools/deploy/test-q10ctl.py` — 新增 33 项测试（总计 267 项），覆盖只读设备状态、KEEP_AWAKE 查询 helper fake libscreen、cleanup 验证分支、live 指标解析、进程级后台 start/status/stop/坏清理 fail-closed、session 成功/命令失败/helper 丢失/超时/SIGINT/SIGTERM/可选 live 轮询/清理失败/参数错误，以及 session 子命令可获取 collection lock。
- `tools/deploy/README-q10ctl.md` — 1.9 命令、后台/session 实现与退出码、live 指标、真机验证记录。
- `docs/operations/Q10-DEVICE-OPERATIONS.md`、`docs/operations/AGENT-POLICY.md`、`AGENTS.md` — 权限/能力摘要同步（`session`、Host 后台 keep-awake、十四个命令），安全边界不变。
- `docs/INDEX.md`、`PROJECT-STATE.md`、本报告 — 状态与索引更新。
- 未修改设备持久设置、未安装/重建 BAR、未修改子仓库源码。

## 4. 验证

### 4.1 离线测试与检查

| 检查 | 结果 | 证据 |
|---|---|---|
| `python3 -m py_compile tools/deploy/q10ctl tools/deploy/test-q10ctl.py` | PASS | `.work/q10-phase3/q10ctl-tests-v19.log` 同次执行前检查 |
| `python3 tools/deploy/test-q10ctl.py` | **PASS：267 passed, 0 failed** | `.work/q10-phase3/q10ctl-tests-v19.log` |
| `sh tools/deploy/selfcheck.sh` | **PASS：59 passed, 0 failed, 1 skipped**（既有并发 prune 限制） | `.work/q10-benchmark/logs/selfcheck-tool.log` |
| `./build.sh test` | **PASS**（`BASIC_TESTS: 19 passed, 0 failed`；无 C/C++/BAR 源码变更） | `.work/q10-benchmark/logs/build-test-tool.log` |
| `git diff --check` / 文档链接检查 | PASS | 本轮终端记录（报告新增后重跑） |

注：进程级测试使用 fake `plink` 模拟 READY/DONE/独立查询/清理；需要 Host 无活动真实后台 keep-awake 锁（测试会校验单后台锁）；测试产生的 fake run 目录位于忽略的 `out/logs/test-runs/`，未清理既有历史归档。

### 4.2 Q10 真机 smoke（工具能力；非基准测试）

1. **基础后台保持/停止**：`keep-awake --background --duration 600 --label bg-real-test --json` → `ok=true`、state `active`、READY `keep_awakes_before=0 → after=1`；`--status` active 1、supervisor alive；独立查询 `keep_awakes=1`（`.work/q10-phase3/bg-real-test-start.json`、`-status.json`）；`--stop` rc=0、`state=stopped`、`cleanup_confirmed=true`、DONE `window_destroyed/context_destroyed/cleanup_baseline_confirmed=true`、`keep_awakes_after_cleanup=0`，独立查询 `keep_awakes=0`、helper pid 不存在（`.work/q10-phase3/bg-real-test-stop.json`）。
2. **Host 主动持续保持用于开发期**：`--background --duration 7200 --label dev-hold-bg` 运行并保持设备 `notLocked`；随后通过新 `--stop --run-id 20261226T134937Z-dev-hold-bg-e4b870` 停止，`ok=true`、`cleanup_confirmed=true`（`.work/q10-phase3/dev-hold-bg-stop.json`）。
3. **Session 自动 keep-awake/归档基础 smoke**：`session --label real-session-smoke --poll-interval 2 -- python3 -c ...` rc=0、cleanup confirmed、2 次 live poll、归档完整（`out/logs/test-runs/20261226T134858Z-real-session-smoke-6e2dc4/`）。
4. **Session 包裹真实应用测试**：`Q10_PASSWORD` 通过环境变量提供，session 内执行 `q10ctl launch --content ".../J2ME/ETC/Pac-Man.jar" --core nano_j2me_libretro_qnx.so` → 运行约 8 s → `q10ctl key --key escape` 正常退出。
   - 首次尝试（`20261226T135316Z-real-smoke-pacman-025673`）失败：脚本遗漏 `--core`，MRP/VMRP 默认核心无法加载 J2ME JAR（日志 `startVmrp: bridge_dsm_mr_start_dsm failed`）；session 仍确认 keep-awake 清理并归档失败（`keep_awake.cleanup_confirmed=true`）。这是测试脚本参数错误，不是工具缺陷；按证据修正为显式 `--core nano_j2me_libretro_qnx.so` 后重跑成功，未盲目重复原命令。
   - 成功 run `20261226T135426Z-real-smoke-pacman2-3fa937`：rc=0、`ok=true`、`test_rc=0`、`keep_awake.cleanup_confirmed=true`、独立查询基线 0、helper pid gone；6 次成功 poll 中捕获真实 `process_metrics`：例如 `pid=304836865`、`cpu_user=18.679 s / cpu_sys=0.412 s`、`map_phys_bytes=19,668,992`、`map_size_bytes=132,784,128`；7 次 poll 中 6 成功、1 次 SSH timeout（记录 error，不伪造数据，下一次继续）。使用 `finalize --run-id ... --user-confirmed --compression host` 成功归档完整日志：`status=complete`、`evidence_complete=true`、全部 checks true（raw 17570 B，cksum `3052504416`，SHA256 `eaef6442e256343434036d327da5bd86c47455fe55a8d71b7c0917fda6b0361b`；`.work/q10-benchmark/logs/real-smoke-pacman2.json`、`smoke-finalize.json`）。
   - 设备数据已恢复：删除新增 `saves/nano_j2me/pac-man/`、`saves/vmrp/Pac-Man.jar`、`saves/vmrp/mythroad/Pac-Man.jar`，从备份恢复 `content_history.lpl` → `1424324192/8330`；恢复后文件清单 375 项与测试前完全一致（`.work/q10-benchmark/backup/post-restore-cksums-rel.txt`）。当前设备无 RetroArch/helper、无后台 keep-awake 锁；随后设备按 2 分钟配置自动回到 `screenLocked`（本次工具任务未修改锁屏配置）。

## 5. 限制与未测项

- 本报告不包含基准性能结论；Q10 基准性能测试另行执行/报告。
- `session` 的 `--poll-interval` 是辅助实时观测；完整日志仍须在测试结束确认后 `finalize`。session 不持有 collection lock 以允许子命令 `launch`，因此不要与另一个完整日志采集任务并发运行同一设备测试（测试授权与编排负责串行）。
- 后台 keep-awake 单后台 supervisor、单次时长上限 14400 s；helper 失活时 session fail-closed 终止测试命令，supervisor 记录失败，不自动无限重连。
- 未重新执行完整 MRP/Java/FCEUmm 游戏矩阵；真实应用 smoke 仅验证 Java Pac-Man 启动/运行/退出与工具指标通路。离线测试的 fake 行为不替代真机验证。
- 智能卡未纳入、未研究、未修改。

## 6. 独立审查记录

- 独立只读 Reviewer（会话 `ses_d4cec149affeB73zXcAOS1l82Z`）对当前工作区全部工具/测试/文档/报告变更完成审查，结论 **`ACCEPTED WITH NOTES`**（无 MUST_FIX）。确认：实现满足用户要求与治理边界、session 自动/中断/超时清理与后台持续保持逻辑正确、fail-closed 清理校验严谨、session 不持 collection lock 使子命令 `launch`/`key` 可用、无僵尸/资源泄漏、无敏感/临时文件混入、文档与测试数字一致。
  - SHOULD_FIX 1（已修复，文档）：`session/test.log` 原样归档被包裹命令输出，无凭据脱敏/大小上限；已在 `README-q10ctl.md` 与 `Q10-DEVICE-OPERATIONS.md` 明确操作者不得在 session 内运行回显 `Q10_PASSWORD`/凭据的命令，并说明 `q10ctl launch` 自身输出已脱敏。
  - OPTIONAL 2（已修复，文档）：`README-q10ctl.md` 历史 Phase 3 段落的“auto-lock timeout 1 hour”已标注为当时历史快照，当前以 `PROJECT-STATE.md`/Q10 规范的 2 分钟为准。
  - OPTIONAL 3（未改代码）：`verify_keep_awake_cleanup` 的冗余别名检查项为只读兼容字段，功能无影响；保留以减少已审测试/归档字段变动。
  - OPTIONAL 4/5/6（已记录限制）：README/Q10 规范补充 SIGKILL 无法捕获导致残留 helper 最长持窗至 duration 上限；session/test.log 无大小上限与不脱敏的操作注意已写入文档。
  - Reviewer `NOT_VERIFIED`：未执行测试/构建/设备操作（267/0、selfcheck、build、真机 smoke 由主 Agent 实测）；未逐项重算 `.work` 证据与备份哈希；结论不替代主 Agent 最终验收。
