# Q10 有界运行期保持唤醒（Security Timer Reset）报告（2026-12-26）

> 独立维护任务报告；项目保持 `PROJECT-CLOSED / MAINTENANCE-ONLY`，不创建 M13，不修改 M11 正式基线/历史证据，不 push。当前权威状态见 [`../../../PROJECT-STATE.md`](../../../PROJECT-STATE.md)。操作权限与安全边界唯一权威见 [`../../operations/Q10-DEVICE-OPERATIONS.md`](../../operations/Q10-DEVICE-OPERATIONS.md)。

## 1. 结论

**`PASS`** — 采用 QNX Screen 窗口属性 `SCREEN_PROPERTY_IDLE_MODE = SCREEN_IDLE_MODE_KEEP_AWAKE`（Security Timer Reset）实现 `q10ctl` 1.8 `keep-awake` 有界辅助程序。真机验证：

- 辅助程序运行期间显示 `SCREEN_PROPERTY_KEEP_AWAKES=1`，设备在无输入情况下超过 3 分钟保持 `isDeviceLocked::notLocked`（测试前自动锁定配置为 2 分钟）。
- RetroArch 启动、运行《Pac-Man》、正常退出全过程中辅助程序稳定、显示保持唤醒且无崩溃/不稳定；退出后无 RetroArch 残留进程。
- 停止辅助程序后 `KEEP_AWAKES=0`，无 root helper 残留，正常约 2 分钟自动锁屏恢复（`isDeviceLocked::passwordLocked`/`screenLocked`）。
- 未修改设备 2 分钟自动锁定配置、未修改 PPS/系统文件/持久配置、未安装/修改 BAR、未修改 RetroArch 源码、未绕过密码/安全解锁。
- 测试启动 RetroArch 产生的 Pac-Man 存档目录与 `content_history.lpl` 变更已按测试前基线恢复（saves 372 文件、3 个配置/历史文件 cksum 全部还原）。

## 2. 机制与本地证据

- SDK 权威定义：`toolchain/bbndk/target_10_3_1_995/qnx6/usr/include/screen/screen.h` — `SCREEN_PROPERTY_IDLE_MODE`（数值 80）、`SCREEN_IDLE_MODE_KEEP_AWAKE = 1`、`SCREEN_PROPERTY_KEEP_AWAKES`（数值 82，显示当前计数）。`libscreen` 在 `q10-root/work/rcfs/usr/lib/libscreen.so.1` 导出 `screen_set_window_property_iv`/`screen_create_context`。
- 设备策略：`/pps/system/perimeter/settings/1000-personal/policy` 含 `policy_enable_security_timer_reset::1`；`navigator`/`power_brain` 与 Cascades 封装（`libbbcascades.so.1` `Window::setScreenIdleMode`）均映射到 `SCREEN_PROPERTY_IDLE_MODE`。
- 真机探针确认：普通应用上下文的窗口会被主页遮挡；`SCREEN_WINDOW_MANAGER_CONTEXT`（flags `1`，需要 root `/dev/screen/.winmgr`）设置的 `SELF_LAYOUT=1`、`ZORDER=100000`、`VISIBLE=1` 有效，但 `screen_post_window()` 会把 `ZORDER`/`VISIBLE` 重置为 0，必须在 post 后重新设置并 flush。透明/低 alpha 属性若不是可计入的合成窗口（例如 `TRANSPARENCY=DISCARD`、`GLOBAL_ALPHA=0`、`SOURCE_OVER` 但未初始化透明缓冲）时 `KEEP_AWAKES` 为 0；使用 `SOURCE_OVER`、`GLOBAL_ALPHA=255`、16×16 RGBA8888 且将像素缓冲清零（alpha 0）后窗口不可见且 `KEEP_AWAKES=1`。
- 清理验证：销毁窗口后在**新 context** 读取 display `KEEP_AWAKES` 才能确认计数回到基线（同一旧 context 在未 flush 前可能读回缓存值 1）。最终实现要求清理查询成功且读数严格等于激活前基线（`cleanup_baseline_confirmed=true`）；查询失败、缺失或读数不等均 fail-closed，主机侧也要求整数基线/激活/清理读数满足 `active > baseline` 且 `cleanup == baseline`。
- 智能卡身份验证器是独立的认证/解锁通道（`perimeter_mgr`/`sys.smartcard`，涉及卡移除上锁）。其与 Security Timer Reset/空闲计时器的关系未验证；本任务未修改智能卡设置，也未依赖或验证该通道。

## 3. 实现

- 工具：`tools/deploy/q10ctl` 升级为 `1.8`，新增第 13 个命令 `keep-awake [--duration <seconds>] [--label <label>] [--json]`。
- 机制：root SSH 启动系统 Python 3.2 + `libscreen`，创建 `SCREEN_WINDOW_MANAGER_CONTEXT` 与 16×16 `RGBA8888` 窗口（位置 `0,0`，`SELF_LAYOUT=1`，`ZORDER=100000`，`VISIBLE=1`，`TRANSPARENCY=SOURCE_OVER=3`，`SENSITIVITY=NEVER=2`，`IDLE_MODE=KEEP_AWAKE=1`，`GLOBAL_ALPHA=255`，缓冲清零并 post/flush，再重设 `ZORDER`/`VISIBLE`）。
- 有界与清理：默认 1800 s、范围 1..14400 s；主机超时 `duration + 30 s`。辅助程序输出 `Q10CTL_KEEP_AWAKE_READY=...` JSON 和每秒换行心跳；在 duration 到期、SIGINT/SIGTERM、stdout/会话关闭、父进程 PID 变化或 `KEEP_AWAKE` 丢失时停止；`finally` 销毁窗口/context（检查销毁返回码，非零即失败），并用新 context 查询 `KEEP_AWAKES`，清理查询 context 销毁返回码也必须为 0；查询必须成功且严格等于激活前基线（`cleanup_baseline_confirmed=true`），输出 `DONE` JSON。主机侧 `cmd_keep_awake` 仅在 helper rc=0、READY/DONE 成功、窗口和 context 已销毁、显式确认基线、整数读数满足激活增加且清理值严格等于基线时返回成功；无效 duration 不连接设备并退出 2。
- 主机中断：`run_plink_raw` 使用显式 `Popen` 管理 SSH 子进程；本地 SIGINT/SIGTERM 触发中断时终止并回收本地 `plink` 子进程，关闭 SSH 会话后返回 130。中断 JSON 标记 `local_ssh_terminated=true`、`remote_cleanup_confirmed=false`，并明确提示远端清理未由本命令确认（依赖远端 heartbeat/close/PPID 检查，可由后续查询核对）；不把本地中断误报为已完成远端清理确认。
- 无设备文件、PPS 写入、daemon、BAR 或持久配置修改；无需 `Q10_PASSWORD`。仅作为明确授权的自动化测试运行期辅助：不能解锁已经锁定的设备，不能绕过密码/安全确认，不改变图片解锁与自动锁定配置。

## 4. 真机验收证据（Q10，内部网络 `192.168.123.108`）

| 项目 | 结果 | 证据 |
|---|---|---|
| 短时启停与基线恢复 | **PASS**：`duration=2`，READY `keep_awakes_before=0 → after=1`，DONE `window_destroyed=true/context_destroyed=true/keep_awakes_after_cleanup=0`，rc=0 | `.work/q10-phase3/ka-short5.json` |
| 长时保持（无输入超过 2 分钟） | **PASS**：`ka-hold` duration 600 s，运行约 189 s 期间 `KEEP_AWAKES=[1,0]`；20:08:52、20:09:26 设备均为 `notLocked`/`not idle`（超过 2 分钟阈值）；停止（远端 SIGTERM）后 DONE ok、cleanup=0、`ka=[0,0]`；20:12:41 自动锁屏恢复为 `passwordLocked`/`idle` | `.work/q10-phase3/ka-hold.json`、`.work/q10-phase3/ka-hold-shot.json` 及 `out/logs/test-runs/20261226T120730Z-ka-hold-shot-3414a0/screenshot.png`、设备状态查询记录 |
| 主机中断清理 | **PASS**：主机 `SIGTERM` 后 host 进程退出，`ka_after=[0,0]`，`NO_Q10_HELPER`，`notLocked` | `.work/q10-phase3/ka-sigterm.json`、`.work/q10-phase3/ka-sigterm.err` |
| 应用启动/运行/退出兼容 | **PASS**：`keep-awake`（duration 300）运行中 `q10ctl launch` 启动 RetroArch + Pac-Man（`ok=true`，PID `263323899`），运行截图显示 Pac-Man 语言画面，`ka_with_app=[1,0]`、`notLocked`；`q10ctl key --key escape` 退出后无 `retroarch`/`nano_j2me` 进程，helper 仍在，运行至约 3 分 18 秒时 `ka=[1,0]`、`notLocked`；停止 helper 后 `ka_after=[0,0]`、`NO_Q10_HELPER`；随后设备自动回到 `screenLocked` | `.work/q10-phase3/ka-pacman-launch.json`、`.work/q10-phase3/ka-pacman-running.json`、`out/logs/test-runs/20261226T121851Z-ka-pacman-running-a3fe02/screenshot.png`、`.work/q10-phase3/ka-pacman-esc.json`、`.work/q10-phase3/ka-pacman-after-esc.json`、`.work/q10-phase3/ka-pacman-accept.json` |
| 停止后自动锁屏恢复 | **PASS**：helper 停止后 `ka=0`，约 2 分钟后 navigator 回到 `isDeviceLocked::passwordLocked`（第一次），以及 `screenLocked`（应用验收后） | 上述查询/设备状态记录 |
| 最终加固版真机短时复验（2026-12-26 20:39 HKT，用户手动解锁后） | **PASS**：`keep-awake --duration 2` rc=0；READY `keep_awakes_before=0 → after=1`；DONE `cleanup_baseline_confirmed=true`、`keep_awakes_after_cleanup=0`、window/context destroyed；独立查询 `ka_after=[0,0]` | `.work/q10-phase3/ka-final-recheck.json`、设备查询记录 |
| 最终加固版主机中断复验 | **PASS**：后台 `keep-awake --duration 60` 运行 6 s 时 `ka=[1,0]`；主机 `SIGTERM` 后 host rc=`130`、JSON `local_ssh_terminated=true`/`remote_cleanup_confirmed=false`、host 已退出；独立查询 `ka_after=[0,0]`、`NO_Q10_HELPER`、`notLocked` | `.work/q10-phase3/ka-final-sigterm.json`、`.work/q10-phase3/ka-final-sigterm.err`、设备查询记录 |
| 数据恢复 | **PASS**：测试启动产生的 `saves/nano_j2me/pac-man/` 已删除，`content_history.lpl` 恢复为 `1424324192/8330`；`retroarch.cfg` `671725410/51449`、`retroarch-core-options.cfg` `2923845768/2959` 未变；saves 文件数恢复 372；无 `q10-launch-request`；无 RetroArch/helper 进程 | 设备 cksum/find 记录；测试前备份 `.work/q10-phase3/backup/retroarch-userdata-prephase3.tar`（SHA256 `30558924721045d6fb1cd102f633de0bfb257ec6a4824f87718e3ef0d449be5d`） |
| 设备配置/安全 | 未修改 2 分钟自动锁定/图片解锁配置；未写入 PPS/系统文件；未安装 BAR；未输入/记录锁屏密码 | 任务约束与操作记录 |

说明：主机 `SIGTERM`/Ctrl-C 中断会结束本地 `plink` 会话，故该路径主机 JSON 只记录 `interrupted`（exit 130），不会收到远端 `DONE`；远端清理通过随后独立查询 `KEEP_AWAKES=0`、无 helper 进程确认。正常 duration 到期或远端信号停止则返回完整 READY/DONE。

## 5. 测试与构建验证

| 检查 | 结果 | 证据 |
|---|---|---|
| `python3 -m py_compile tools/deploy/q10ctl` | PASS | 执行记录 |
| `python3 tools/deploy/test-q10ctl.py` | PASS：234 passed, 0 failed（含 fake-libscreen 运行 helper 验证真实属性顺序/post 重设/flush/缓冲清零/销毁返回码/清理；严格基线等同与清理查询/销毁失败；主机缺失字段/低于或高于基线/缺少确认；输出解析；进程级 SIGINT/SIGTERM 终止本地 fake-plink 子进程；不可达/参数边界） | `.work/q10-phase3/ka-q10ctl-tests.log` |
| `sh tools/deploy/selfcheck.sh` | PASS（见收尾日志） | `.work/q10-phase3/ka-selfcheck.log` |
| `./build.sh test` | PASS（见收尾日志；无 C/C++ 源码修改，本次未重建 BAR） | `.work/q10-phase3/ka-build-test.log` |
| 独立只读 Reviewer | 见 §6（审查结果） | Reviewer 会话 |

## 6. 独立审查与修复

- 首轮独立只读 Reviewer 结论：**NEEDS FIXES**。
  - MUST_FIX：清理基线校验仅拒绝 `> baseline`，查询失败/缺失字段可能假阳性；已改为 helper 要求清理查询成功且读数严格等于基线并写入 `cleanup_baseline_confirmed`，主机要求显式确认与整数 `active > baseline && cleanup == baseline`，并补缺失/低于/高于/查询失败测试。
  - MUST_FIX：主机 SIGTERM 路径未显式关闭 SSH 子进程；已改为 `Popen` 管理并在中断时 terminate/kill+wait 回收本地 `plink`，中断 JSON 明确 `remote_cleanup_confirmed=false`；补进程级 SIGINT/SIGTERM 测试。
  - SHOULD_FIX：补 fake-libscreen helper 生命周期测试、收紧测试覆盖表述；同步 `AGENT-POLICY.md` 设备超时摘要为 2 分钟；权限分级摘要补充 `keep-awake`。
- 修复后定向复审结论：**ACCEPTED WITH NOTES**（无 MUST_FIX）。两项 SHOULD_FIX 已修复：销毁窗口/context 与清理查询 context 的 `screen_destroy_*` 返回码非零时 fail-closed，且 fake-libscreen 测试覆盖三种销毁失败；`AGENT-POLICY.md` 有界自动化摘要补入 `keep-awake`。测试最终 `234 passed, 0 failed`。
- 提交前最终独立复核：复核修复闭环、治理/文档一致性与提交范围；唯一 MUST_FIX 为智能卡表述超出可核验证据，已改为仅说明智能卡是独立认证/解锁通道、其与 Security Timer Reset/空闲计时器的关系未验证、未纳入本方案与结论，并同步 `PROJECT-STATE.md`。其余实现/测试/治理检查通过。

## 7. 限制与未测项

- 设备当前处于内网 `192.168.123.108`；Tailscale 当时 `offline`，未使用 Tailscale 路径。地址顺序保持不变。
- 辅助程序必须在设备已解锁且可正常显示窗口时启动才生效；锁屏状态下启动探针得到 `KEEP_AWAKES=0`（`ka-probe12`），不能解锁设备，也不替代人工解锁。
- 本次未修改 RetroArch/BAR 实现内嵌 `SCREEN_PROPERTY_IDLE_MODE` 的方案；`keep-awake` 需主机保持 SSH 会话或由调用方管理后台进程。设备侧无持久守护/自动重启。
- 图片解锁交互在本次未重新执行（测试期间由用户手动解锁）；未修改图片解锁/自动锁定配置，仍按设备当前 2 分钟自动锁定验证恢复。
- 最终加固后的清理严格等同/销毁返回码/主机中断代码已通过离线测试与用户解锁后的短时真机复验（`cleanup_baseline_confirmed=true`、`ka_after=0`、无 helper 残留）。
- 未修改或验证智能卡认证/读卡器行为；智能卡与 Security Timer Reset 的关系未验证，未将智能卡通道纳入防锁方案。
- 最终真机复验查询时设备为 `notLocked`（用户手动解锁后）；本任务已实测停止 helper 后约 2 分钟恢复正常自动锁屏（`passwordLocked`/`screenLocked`），设备当前按既有 2 分钟配置运行。
