# PROJECT-STATE — BB10 RetroArch 1.3.6.3-ES2

**唯一权威当前状态入口。** 每次新会话或维护任务开始前先读本文件；完整历史记录与证据在维护报告/归档中，不在本文件重复维护。

## 1. 当前状态

- 项目状态：**`PROJECT-CLOSED / MAINTENANCE-ONLY`**。
- 最终验证基线：**M11 `FROZEN / COMPLETED`**；M12 最终归档与结项已完成。
- 当前没有自动执行中的开发任务，不创建 M13；仅在用户明确授权的新维护任务中继续。
- **最近维护任务（`PASS WITH ISSUES`，2026-12-26/27，`Q10 BENCHMARK BASELINE COLLECTED + ACTUAL PLAY VERIFIED + OPTIMIZATION ASSESSMENT COMPLETED; INTERNAL PROFILING/LONG SOAK NOT TESTED`）**：**Q10 远程自动化控制后的基准性能测试、实际游玩验证与优化评估**。
  - Phase A 基准（3 场景，`q10ctl` 1.9 `session --poll-interval 10` + 背景 `keep-awake --background` 约 21 分钟持续保持 + `finalize --user-confirmed` 完整日志归档，全部 complete）：MRP《神兽传说》/VMRP 游戏窗口 CPU `35.2%` 单核（`17.6%` 双核总能力）、map_phys `13.38 MB` / map_size `62.48 MB`、Hz `59.69 ±` 偏差 `28.31%`；Java《Pac-Man》/nano_j2me `83.7%` 单核（`41.8%`）、`19.67 MB`/`132.82 MB`、`59.99 Hz` 偏差 `6.85%`（12 poll 中 1 次 SSH timeout 已记录，11 成功）；FCEUmm《魂斗罗》stock `36.3%` 单核（`18.1%`）、`11.80 MB`/`53.17 MB`、基准样本不足 4096 帧无 Hz（状态含标题/过渡/早期内容）。原始证据 run：MRP v2 `20261226T160257Z-bench-mrp-shenshou-v2-43d420`（失败尝试 `20261226T155910Z-bench-mrp-shenshou-fb19c4` 因并发截图 30 s 超时保留并已 finalize）、Pac-Man `20261226T160530Z-bench-java-pacman-65a237`、Contra `20261226T160818Z-bench-fceumm-contra-10d6d1`；环境/脚本/汇总/备份在 `.work/q10-benchmark/`。
  - Phase B 实际游玩（3 play sessions，全部 rc=0/finalize complete，0 error）：MRP 游戏界面/世界地图与地区标记随输入变化（截图哈希 `8c690e4d...`、`6830c541...`、`15995f81...`）；Pac-Man 迷宫移动/下一关 READY/Game Over/高分标题（`c378633d...`、`c5aff3d1...`、`60492cae...`、`f3dc0225...`、`aea60513...`）；Contra 标题/玩家选择→过渡→游戏/中文介绍（`698f0c05...`、`4115acef...`、`92a51c78...`、`c00d956a...`）；无崩溃，单次 1.5–3 分钟，未做长时 soak/实时视频主观流畅度。
  - Phase C 评估：当前基本可玩（约 60 Hz 平均、无崩溃），但 Java Pac-Man 单核 84% 接近饱和、MRP 帧时间偏差 28–31% 原因未明；建议开启**受限的诊断+优化评估下一阶段**（优先 `NJ_LIBRETRO_PROFILE_TIMING` profile core/BAR 阶段分解与 MRP 稳态帧时间采样，需新任务明确授权；未执行任何代码/编译参数优化；未安装 profile BAR）。如仅要求当前稳定可玩，可冻结当前 dev 基线。
  - 数据与边界：备份 `.work/q10-benchmark/backup/retroarch-userdata-prebench.tar`（20,244,480 B，SHA256 `5ce704fb...`）；测试后删除新增 Pac-Man 存档并恢复 `content_history.lpl` `1424324192/8330`，cfg `671725410/51449`、options `2923845768/2959`，375 项清单与测试前 100% 一致；无 RA/helper/启动请求，camera 12，PPS `state:c:none`；背景 keep-awake `KEEP_AWAKES 0`、helper gone；未改锁屏/安全配置、未覆盖 M11 正式基线。报告 [`docs/archive/management/Q10-BENCHMARK-PERFORMANCE-20261227.md`](docs/archive/management/Q10-BENCHMARK-PERFORMANCE-20261227.md)。
- **前序维护任务（工具调整 `PASS`，2026-12-26，`Q10 REMOTE AUTOMATION CONTROL + HOST BACKGROUND KEEP-AWAKE + SESSION CLEANUP VERIFIED`）**：**Q10 远程自动化控制调整（`q10ctl` 1.9 `keep-awake --background/--status/--stop` + `session` + live 设备/进程指标）**。
  - 实现：`q10ctl` 1.9（第 14 命令 `session`）；`keep-awake` 新增 Host 独立 supervisor 后台持续保持（单后台锁 `.q10ctl.keep-awake.lock`、默认 1800 s / 最大 14400 s、归档 state/meta/helper log、`--status` 只读 Host 状态、`--stop` 定向 TERM + 等待 supervisor 归档）；`session` 统一记录测试前后设备状态/navigator/内存、自动启动并严格清理 keep-awake、运行显式 Host 命令、SIGINT/SIGTERM（exit 130）/duration（exit 124）终止命令进程组、可选 2..60 s 低频 `live` 轮询、归档 `session/` + `live/` + `SHA256SUMS`；不持有 collection lock 以允许子命令 `launch`/`key`；清理验证要求 READY/DONE/窗口/context/清理基线 + 独立只读 root libscreen `KEEP_AWAKES` 查询符合基线 + helper pid `/proc` 消失，失败即 fail-closed；`live` poll 追加只读 `device_state`（navigator/meminfo）与 `process_metrics`（RetroArch CPU 秒/映射内存），`prof` 行归入 performance；无新设备文件/daemon/PPS/持久配置，未改锁屏配置/未研究智能卡。
  - 真机 smoke：后台 keep-awake start active（KEEP_AWAKES 0→1）/status/stop rc=0（DONE cleanup confirmed + 独立查询 0 + helper gone，`bg-real-test`）；session smoke 包裹 Java Pac-Man（`--core nano_j2me_libretro_qnx.so`，经 `q10ctl launch` + `key escape` 退出）rc=0、cleanup confirmed、6 次成功 poll 含真实 `process_metrics`（如 pid 304836865、cpu_user 18.679 s/cpu_sys 0.412 s、map_phys 19,668,992 B）、`finalize --user-confirmed` complete（raw 17570 B/cksum 3052504416）；首次脚本遗漏 `--core` 的失败尝试与清理已记录。备份 `.work/q10-benchmark/backup/retroarch-userdata-prebench.tar`（20,244,480 B，SHA256 `5ce704fb...`）；测试后恢复删除新增 Pac-Man 存档/目录并恢复 `content_history.lpl` `1424324192/8330`，文件清单 375 项与测试前一致；当前无 RetroArch/helper/后台锁，设备随后按 2 分钟配置自动 `screenLocked`。离线测试 `test-q10ctl.py` 267/0、`selfcheck.sh` 59/0/1 skipped、`./build.sh test` PASS（19/0）；报告 [`docs/archive/management/Q10-REMOTE-AUTOMATION-KEEP-AWAKE-20261226.md`](docs/archive/management/Q10-REMOTE-AUTOMATION-KEEP-AWAKE-20261226.md)。
- **前序维护任务（`PASS`，2026-12-26，Q10 有界运行期保持唤醒 `KEEP_AWAKE VERIFIED ACROSS APP LAUNCH/RUN/EXIT; STOP RESTORES AUTO-LOCK; DATA RESTORED`）**：**Q10 Security Timer Reset 有界保持唤醒（`q10ctl` 1.8 `keep-awake`）**。
  - 机制与实现：QNX Screen `SCREEN_PROPERTY_IDLE_MODE = SCREEN_IDLE_MODE_KEEP_AWAKE`（80=1）；root libscreen `SCREEN_WINDOW_MANAGER_CONTEXT` 持有 16×16 RGBA8888 透明窗口（`SOURCE_OVER`、`SENSITIVITY=NEVER`、清零透明缓冲、post 后重设 `ZORDER=100000`/`VISIBLE=1` 并 flush）；`KEEP_AWAKES`（82）校验从基线 0→1，停止后销毁窗口/context 并在新 context 确认回到 0。默认 1800 s（1..14400 s），心跳/PPID/信号/断连自动清理，不写设备文件/PPS/持久配置，无需 `Q10_PASSWORD`。未修改 2 分钟自动锁屏配置，未安装/重建 BAR；智能卡是独立认证/解锁通道，其与 Security Timer Reset/空闲计时器的关系未验证，未纳入本方案与结论。
  - 真机与数据：Q10 内网 `192.168.123.108`；辅助程序运行 >3 分钟无输入保持 `notLocked`，含 RetroArch 启动/运行/退出《Pac-Man》兼容；停止后 `KEEP_AWAKES=0`、无 helper/RetroArch 进程，约 2 分钟自动锁屏恢复（`passwordLocked`/`screenLocked`）。最终加固版在用户手动解锁后真机复验 PASS：`duration=2` rc=0、`cleanup_baseline_confirmed=true`、独立查询 `ka=[0,0]`；主机 `SIGTERM` 中断 rc=130、`local_ssh_terminated=true`/`remote_cleanup_confirmed=false`、独立查询 `ka=[0,0]`/`NO_Q10_HELPER`。测试启动产生的 `saves/nano_j2me/pac-man/` 已删除，`content_history.lpl` 恢复 `1424324192/8330`，saves 372 文件；`retroarch.cfg` `671725410/51449`、`retroarch-core-options.cfg` `2923845768/2959` 未变；无启动请求。测试：`test-q10ctl.py` 234/0（含 fake-libscreen helper 生命周期、严格基线校验与进程级 SIGINT/SIGTERM 清理测试）、`selfcheck.sh` 与 `./build.sh test` PASS（无 C/C++/BAR 变更）。最近一次设备查询为 `notLocked`（用户手动解锁复验后），随后按 2 分钟自动锁定配置恢复正常锁屏。
  - 报告：[`docs/archive/management/Q10-KEEP-AWAKE-SECURITY-TIMER-RESET-20261226.md`](docs/archive/management/Q10-KEEP-AWAKE-SECURITY-TIMER-RESET-20261226.md)。
- **前序维护任务（`PASS WITH ISSUES`，2026-12-26，Q10 真机 `INPUT AUTOMATION + EXIT NORMALIZATION + REPRESENTATIVE GAME COMPATIBILITY VERIFIED; PASSWORDLESS SWIPE UNLOCK VERIFIED; PASSWORD LOCK AUTO-UNLOCK BLOCKED — MANUAL INPUT REQUIRED`）**：**Q10 Automation Phase 3 — 输入自动化与运行时状态可靠性**。
  - 工作包 A（已完成）：`q10ctl` 1.7 共享有界 pointer 事件引擎与 `swipe`/`drag`/`multitouch`（坐标 0..4095、最多 8 指针、路点≤16、steps≤32、duration/hold≤5000 ms、事件≤512、总延迟≤15000 ms；`finally` 释放含失败 down；每次审计 `q10ctl/touch-event/1`，字段 `gesture_duration_ms` + 实测 `duration_ms`），`click` 兼容；QNX keymap 补 `Tab`/`Escape`/`Minus`/`Equals`（Host 回归 `QNX_KEYMAP_REGRESSION_PASS`）；Java 按钮默认文档/输入描述与运行时对齐（`53e4e95f`）；真机 `multitouchdemo.jar` fixture 验证 click/路径 swipe/长按 drag/双指静态与独立移动（MPT events 2/15/23/25/41），`devicedemo.jar` 验证 Tab→SOFT_LEFT、Backspace→SOFT_RIGHT、Escape→CLEAR（`escape` 触发既有 RetroArch 退出热键；minus/equals 注入审计 + Host LUT，Java 无映射）；fixture 临时文件已删除，fixture 结果不代表游戏支持。
  - 工作包 B（已完成）：`projects/retroarch` `c18ac95df` 修复 dummy core 转换（核心 SHUTDOWN/关闭内容/配置重载）菜单栈归一化到主菜单（`RARCH_MENU_CTL_SET_PENDING_MAIN_MENU` + `task_content`）；MRP《神兽传说》、Java《Pac-Man》/《贪吃蛇3》、FCEUmm《魂斗罗》关闭内容均落到主菜单（截图/日志确认），跨核心无回归。
  - 工作包 C（已完成，`PASS WITH ISSUES`）：MRP《神兽传说》键盘/退出 PASS；《愤怒的小鸟》菜单/选关/教学点击 PASS（游戏内拖拽尝试伴随 VMRP native ARM memory fault，游戏级故障未重试/未验证）；Java《Pac-Man》键盘/软键退出 PASS；《贪吃蛇3》click 响应（打开 Player name，但为当前高亮项而非坐标命中）、z/w 菜单、y 返回、Tab 软左退出 PASS；核心 pointer/multitouch 通路仍以 fixture 区分于游戏级支持。
  - 锁屏解锁结论：**无凭据上滑解锁 VERIFIED / ADOPTED（仅限无凭据上滑锁屏）**。Phase 3 真机 2 个锁屏事件各 1 次 `q10ctl swipe` 成功（研究授权 5 次、实际 2 次、0 失败；`passwordLocked`/`screenLocked`→`notLocked`，显示应用网格）；规范固化每锁屏事件最多 2 次尝试。**密码锁屏自动解锁：`BLOCKED — MANUAL INPUT REQUIRED`**：收尾阶段用户明确授权读取 `/tmp/opencode/q10-password` 进行受控测试（非越权；密码未写入仓库/日志/审计/报告）；`screen_inject_event` 键盘注入未到达导航器锁屏密码输入路径，1 次完整密码提交（8 位数字 + Return，注入 rc=0）后界面无变化、状态保持 `passwordLocked`；按用户指示不再尝试密码注入/虚拟键盘/其他提交方式。无凭据上滑成功不得外推到密码锁屏。
  - 构建/安装：`./build.sh build` PASS（初次失败因构建期间提交导致版本变化，干净重建成功）；dev BAR `out/releases/build-20261226-161156/RetroArch-BB10-1.3.6.3-ES2-dev-g4869d53-20261226-161156.bar`（84,053,763 B / SHA256 `0ed0b031...`）安装 `result::success`，app `3888707383/1857176`，cores `vmrp 430869504/311782`、`nano 1377884008/2961669` 与 `out/cores` 一致。
  - 测试/恢复：`test-q10ctl.py` 208/0、`selfcheck.sh` 59/0/1 skipped、`./build.sh check`/`test` PASS（`HOST_GATES_PASS`/`QNX_HOST_REGRESSIONS_PASS`/`BASIC_TESTS 19/0`）；saves 372 文件与测试前 100% 一致（加 3 个配置/历史文件共 375 项；恢复 `content_history.lpl` `1424324192/8330`，cfg/options 不变；删除测试新建存档/临时 fixture jar）；Phase 3 数据恢复核验记录：无 RetroArch/请求/临时文件，camera 12，PPS `state:c:none`，当时 `notLocked`。后续锁屏测试由用户授权且未修改应用数据；本次固化未再执行 Q10 真机操作/未重新核验当前锁定与进程状态。
  - 报告：[`docs/archive/management/Q10-PHASE3-INPUT-STATE-RELIABILITY-20261226.md`](docs/archive/management/Q10-PHASE3-INPUT-STATE-RELIABILITY-20261226.md)。
- **Q10 设备状态（2026-12-26 Phase 3 收尾记录）**：已安装 dev BAR `out/releases/build-20261226-161156/RetroArch-BB10-1.3.6.3-ES2-dev-g4869d53-20261226-161156.bar`（84,053,763 B / SHA256 `0ed0b031...`；app `3888707383/1857176`；appdata/native assets cores `vmrp 430869504/311782`、`nano 1377884008/2961669`）；Phase 3 数据/恢复核验（后续锁屏研究前）：RetroArch 未运行、无启动请求/临时文件、camera 12、PPS `state:c:none`、`isDeviceLocked::notLocked`、`retroarch.cfg` `671725410/51449`、`retroarch-core-options.cfg` `2923845768/2959`、`content_history.lpl` `1424324192/8330`，saves 372 文件（加 3 个配置/历史文件共 375 项）与测试前备份完全一致。**当前锁屏配置（用户确认；本次固化未执行设备设置修改）**：图片解锁方式；自动锁定超时 2 分钟（2026-12-26 Security Timer Reset 研究任务配置）。已提供有界运行期 `q10ctl keep-awake`（运行期辅助，不修改持久设置）；不授权修改设备安全设置，仍需人工解锁密码/凭据锁屏。
- **近期维护任务摘要（细节/证据/截图见各报告）**：
  - 2026-12-26/27 **Q10 基准性能测试、实际游玩验证与优化评估** — **`PASS WITH ISSUES`**（见上方最近维护任务；3 核心场景基准 + 3 实际游玩 session、完整日志/原始数据归档、数据恢复 375 项一致；限制：无核心内部 profile/长时 soak/实时视频；建议受限诊断优化下一阶段；报告链接见上）。
  - 2026-12-26 **Q10 远程自动化控制调整** — **`PASS`（工具）**（见上方前序维护任务；`q10ctl` 1.9 第 14 命令 `session` + `keep-awake` 后台/状态/停止 + live 指标；离线 267/0、真机后台/session smoke、清理严格校验与数据恢复；报告链接见上）。
  - 2026-12-26 **Q10 Security Timer Reset 有界保持唤醒** — **`PASS`**（见上方前序维护任务；`q10ctl` 1.8 `keep-awake` 第 13 命令、真机保持唤醒/停止恢复/数据恢复/`test-q10ctl.py` 234/0；报告链接见上）。
  - 2026-12-26 **Q10 Automation Phase 3 — 输入自动化与运行时状态可靠性** — **`PASS WITH ISSUES`**（见上方前序维护任务；`q10ctl` 1.7 `4869d53`/`dfe828e`、RetroArch keymap `510de80ed`/menu `c18ac95df`、Java docs `53e4e95f`、新 dev BAR `build-20261226-161156`；无凭据上滑解锁 VERIFIED，密码锁屏自动解锁 `BLOCKED — MANUAL INPUT REQUIRED`；报告链接见上）。
  - 2026-12-26 **Q10 规范/权限整合与 Phase 2 游戏输入兼容性验证** — **`PASS WITH ISSUES`**（Part 1 `4d3a700`、RetroArch `bad00947c`、dev BAR `build-20261226-134618`；规范权限分级、MRP/Java 输入与 pointer 修复、Java live logger、数据恢复；报告：[`docs/archive/management/Q10-PHASE2-POLICY-INPUT-COMPATIBILITY-20261226.md`](docs/archive/management/Q10-PHASE2-POLICY-INPUT-COMPATIBILITY-20261226.md)）。
  - 2026-12-26 **Q10 Phase 1 直接启动、通用触摸点击与异常恢复** — **`PASS WITH ISSUES`**（直接启动加载《神兽传说》+`gsscs`、键盘 `shift`/F1、`click` 确认游戏声音提示、SIGKILL 后再次启动恢复；自动锁屏人工解锁交接；最终加固 BAR 安装，加固版运行时启动当时 `NOT TESTED`；测试 165/0、selfcheck 59/0/1、build check/test PASS；Reviewer 修复后 `ACCEPTED WITH NOTES`）。报告：[`docs/archive/management/Q10-PHASE1-DIRECT-LAUNCH-TOUCH-AUTOMATION-20261226.md`](docs/archive/management/Q10-PHASE1-DIRECT-LAUNCH-TOUCH-AUTOMATION-20261226.md)。
  - 2026-12-26 **Q10 Phase 0 游戏自动化前置验证** — **`PASS WITH ISSUES`**（安装 dev BAR、游戏内 root 截图、修复 `q10ctl key` CAP/SYM 与截图 BGRA 红蓝交换、MRP 自动退出落点为空 Quick Menu 需 backspace 的记录、`live`/`finalize` 完整归档、用户数据恢复与清理；测试 144/0；Reviewer 修复后 `ACCEPTED WITH NOTES`）。报告：[`docs/archive/management/Q10-PHASE0-AUTOMATION-PREREQUISITES-20261226.md`](docs/archive/management/Q10-PHASE0-AUTOMATION-PREREQUISITES-20261226.md)。
  - 2026-12-26 **Q10 原生截图可行性与截图性能优化** — **`COMPLETED`**（PathTrust 根因、原生 `.so` 不采用；`q10ctl` 1.4 raw BGRA 流式 + Host PNG，7 次真机性能 4.42–10.42 s、像素/归档校验；重启清除临时 PathTrust；`q10ctl key` 更新后当时未重跑）。报告：[`docs/archive/management/Q10-NATIVE-SCREENSHOT-OPTIMIZATION-20261226.md`](docs/archive/management/Q10-NATIVE-SCREENSHOT-OPTIMIZATION-20261226.md)。
  - 2026-12-26 **多仓库/worktree 集成、统一版本准备与 Q10 root 截图/按键能力** — **`COMPLETED`**（`q10ctl` 1.3 root libscreen `screenshot`/`key`；系统 `volume-up+volume-down` 注入未触发系统截图；真机 720×720 截图/输入/清理；测试 138/0；Reviewer 两轮 `ACCEPTED WITH NOTES`）。报告：[`docs/archive/management/Q10-ROOT-CAPTURE-INPUT-INTEGRATION-20261226.md`](docs/archive/management/Q10-ROOT-CAPTURE-INPUT-INTEGRATION-20261226.md)。
  - 2026-12-26 **MRP 主动退出自动返回主菜单修复** — **`COMPLETED`**（MRP 最终黑帧后单次 `RETRO_ENVIRONMENT_SHUTDOWN`；Host/ASan/QNX 构建 PASS；真机随后在 Phase 0 验证并记录为空 Quick Menu 落点）。报告：[`docs/archive/management/MRP-AUTO-EXIT-20261226.md`](docs/archive/management/MRP-AUTO-EXIT-20261226.md)。
  - 2026-12-26 **QNX Libretro Logging Backend 审查与 Java live-probe 回调保留修复** — **`COMPLETED`**（Java live logger 双阶段探测保留修复，Host/ASan/QNX 构建 PASS；真机当时 `NOT TESTED`，2026-12-26 Phase 2 已确认 Java live logger 写入设备持久日志）。报告：[`docs/archive/management/QNX-LIBRETRO-LOGGING-REVIEW-20261226.md`](docs/archive/management/QNX-LIBRETRO-LOGGING-REVIEW-20261226.md)。
  - 2026-12-25 **维护成果总保护与源码基线整理** — **`COMPLETED`**（185 项证据核验、独立恢复备份、归属清单；未改源码/未操作 Q10）。报告：[`docs/archive/management/MAINTENANCE-PROTECTION-20261225.md`](docs/archive/management/MAINTENANCE-PROTECTION-20261225.md)。
  - 2026-12-25 **Q10 启动核心闪退修复** — **`COMPLETED`**（MRP `no_game=false` + QNX 输入/空内容列表空指针防护；Host/QNX/真机 PASS，主菜单不再显示“启动核心”，《神兽传说》正常加载/运行/退出无新 core dump）。报告：[`docs/archive/management/Q10-CORE-STARTUP-CRASH-20261225.md`](docs/archive/management/Q10-CORE-STARTUP-CRASH-20261225.md)。
  - 2026-12-25 **Q10 统一日志链路修复** — **`COMPLETED`**（内容重入保留活动 logger + MRP probe 回调生命周期修复；同一日志含菜单/核心/内容/VMRP 退出完整生命周期）。报告：[`docs/archive/management/Q10-UNIFIED-LOG-CHAIN-20261225.md`](docs/archive/management/Q10-UNIFIED-LOG-CHAIN-20261225.md)。
  - 2026-12-25 **Q10 运行时性能采集机制** — **`COMPLETED`**（`q10ctl` 1.2 `live`/`finalize` 两阶段采集与真机归档；后续日志缺口已由统一日志链路修复）。报告：[`docs/archive/management/Q10-RUNTIME-PERF-CAPTURE-20261225.md`](docs/archive/management/Q10-RUNTIME-PERF-CAPTURE-20261225.md)。
  - 2026-12-24 维护：**QNX 生命周期/LFS64**（[`QNX-LIFECYCLE-LFS64-MAINTENANCE-20261224.md`](docs/archive/management/QNX-LIFECYCLE-LFS64-MAINTENANCE-20261224.md)）、**统一日志**（[`UNIFIED-LOGGING-20261224.md`](docs/archive/management/UNIFIED-LOGGING-20261224.md)）、**Agent 治理/OpenCode 优化**（[`AGENT-GOVERNANCE-20261224.md`](docs/archive/management/AGENT-GOVERNANCE-20261224.md)、[`OPENCODE-AGENT-OPTIMIZATION-20261224.md`](docs/archive/management/OPENCODE-AGENT-OPTIMIZATION-20261224.md)）、**Q10CTL 维护/真机只读验收**（[`Q10CTL-MAINTENANCE-20261224.md`](docs/archive/management/Q10CTL-MAINTENANCE-20261224.md)、[`Q10CTL-DEVICE-VALIDATION-20261224.md`](docs/archive/management/Q10CTL-DEVICE-VALIDATION-20261224.md)）— 均 **`COMPLETED`**（维护时真机未测项见各报告）。
- 历史状态与阶段记录：[`docs/archive/management/PROJECT-STATE-HISTORY-20261224.md`](docs/archive/management/PROJECT-STATE-HISTORY-20261224.md)、[`docs/archive/management/TASK_STATE-HISTORY-20261224.md`](docs/archive/management/TASK_STATE-HISTORY-20261224.md)。
- 文档导航：[`docs/INDEX.md`](docs/INDEX.md)。

## 2. 当前维护源码基线（分支级状态）

> 最近本机工作区核验日期：2026-12-26（未自动 fetch 远端）。本表只记录维护分支与状态，不追踪普通文档/治理提交后的实时 Git HEAD；精确验证/维护提交与产物身份见对应报告和证据。任务执行时必须实际读取 `git -C projects/<name>` 状态，不以本表代替。

| 项目 | 当前维护分支 | 状态 |
|---|---|---|
| RetroArch | `projects/retroarch` `bb10-adapt` | 含 M11 + LFS64 默认开启 + QNX 生命周期/输入/核心空内容保护 + 统一日志 + one-shot 启动请求 + QNX 指针计数/触摸映射修复 + QNX keymap `Tab/Escape/Minus/Equals`（`510de80ed`）+ dummy core 退出主菜单归一化（`c18ac95df`，工作区干净，未 push） |
| Java / nano_j2me | `projects/java` `bb10-clean` | 含统一日志合并 + core-info 探测 live Java 日志回调保留修复 + 按钮默认文档/输入描述对齐（`53e4e95f`）；本地提交 `53e4e95f`（工作区干净，领先 `origin/bb10-clean`，未 push；GitHub 默认分支仍为 `main`） |
| MRP / VMRP | `projects/mrp` `bb10-clean` | 含统一日志合并 + `no_game=false` 启动核心修复 + 主动退出请求 frontend shutdown 修复；本地提交 `bf66fce`（工作区干净，领先 `origin/bb10-clean`，未 push；GitHub 默认分支仍为 `main`） |

- 各子项目为独立 Git 仓库；根仓库不跟踪 `projects/*` 源码、不使用 submodule/gitlink、不固定子项目 commit。
- M11 最终验证身份、正式 BAR payload 来源与历史保留分支见 [`docs/PROJECT-CLOSEOUT.md`](docs/PROJECT-CLOSEOUT.md)、[`docs/archive/management/PROJECT-STATE-HISTORY-20261224.md`](docs/archive/management/PROJECT-STATE-HISTORY-20261224.md) 与 `docs/validation/` 历史证据。
- 历史遗留分支、JIT 实验分支和旧验证 feature 分支按既有归档保留，不得据此重新启动开发。

## 3. 已核实长期技术事实

- **LFS64 与 QNX 前端生命周期**：`LFS64_STATUS=COMPLETE` / `LFS64_DEFAULT=ON` / `LFS64_PLATFORM=BB10_QNX`；`QNX_FRONTEND_LIFECYCLE_STATUS=FIXED`；`SIGABRT_STATUS=NOT_REPRODUCED_AFTER_LIFECYCLE_FIX`（不宣称所有分配器路径已证明安全）。
- **统一日志**：RetroArch 提供 `log_to_file`（默认 `false`）/`log_dir`（BB10 QNX 默认 `<appdata>/logs`）与每次运行独立日志文件；MRP/Java Core 接入 `GET_LOG_INTERFACE`；Q10 运行时日志归档遵循 `Q10-DEVICE-OPERATIONS.md` §10。
- **MRP 自动退出**：MRP Core 在退出最终黑帧后单次发送 `RETRO_ENVIRONMENT_SHUTDOWN`；Q10 真机 Phase 3 已由 `projects/retroarch` `c18ac95df` 归一化 dummy core 菜单栈，MRP/Java 核心退出及其他核心关闭内容均直达主菜单（不再落空 Quick Menu）。
- **MRP 底部状态栏贴图异常**：**`ROOT CAUSE IDENTIFIED / GAME-EXTENSION DEFECT / CLOSED FOR INVESTIGATION`**；游戏扩展自身绘制缺少 `240×256` 视口裁剪，非 MRP 平台通用渲染缺陷，未修源码。报告：[`docs/archive/management/MRP-STALE-PIXELS-INVESTIGATION-20261225.md`](docs/archive/management/MRP-STALE-PIXELS-INVESTIGATION-20261225.md)。
- **Q10 工具**：`q10ctl` 1.9 提供 `status`/`capture`/`collect-logs`/`live`/`finalize`/`screenshot`/`key`/`click`/`swipe`/`drag`/`multitouch`/`keep-awake`/`session`/`launch` 十四个命令（`click`/`swipe`/`drag`/`multitouch` 共享有界 pointer 事件引擎，Phase 3 真机验证；`keep-awake` 为有界运行期 `SCREEN_PROPERTY_IDLE_MODE=KEEP_AWAKE` 透明窗口，支持前台与 Host `--background/--status/--stop` 持续保持，已真机验证且停止后恢复自动锁屏；`session` 自动 keep-awake + 设备状态 + 中断清理 + 归档并支持可选 live 指标，已真机 smoke 验证）；root libscreen 截图不触发/不需要系统 Allow；直接启动已验证；输入注入与启动均审计、限次、工具实现游戏无关；无凭据上滑锁屏允许显式上滑解锁（每锁屏事件最多 2 次，Phase 3 验证，仅限无凭据上滑锁屏）；密码锁屏自动解锁为 `BLOCKED — MANUAL INPUT REQUIRED`（经用户授权的键盘输入尝试未到达密码输入路径；需人工输入）。设备当前配置（用户确认）：图片解锁 + 自动锁定 2 分钟；有界 `keep-awake` 仅用于明确授权的自动化测试运行期，不修改持久配置/不绕过锁屏认证。操作权限与安全边界见 [`docs/operations/Q10-DEVICE-OPERATIONS.md`](docs/operations/Q10-DEVICE-OPERATIONS.md)。
- `Q10_GT_2GIB_ROM_TEST=LEGACY_DEFERRED_NOT_REQUIRED`。

## 4. 正式发布基线（M11，唯一正式 BAR）

- 本地正式 BAR：`out/releases/m11-20261223/RetroArch.bar`（84,046,266 B，SHA256 `9b1063953f5a5c5e0026a8558dc0684bc7b01ee084ad9dcf022da544e2443ddf`）。
- `com.RetroArch`（Package-Id `gYABgCVlRf6IPt9rEjoC-3ISxas`，完整应用 ID `com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas`），version `1.3.6.3`，`Application-Development-Mode: false`。
- 发布方式：已验证的 **unsigned release-mode sideload**；BlackBerry 官方签名服务永久不可用（`OFFICIAL_SIGNING_UNAVAILABLE_PERMANENTLY`），不再作为待办或阻断项，也不得重新调查签名服务/修改证书密钥。
- 该正式 BAR 的 payload 来自 M11 验证提交，**不是当前维护分支 HEAD 的构建产物**；维护/开发 dev BAR 不是正式 BAR，不得覆盖或重新发布正式 BAR，除非用户明确授权。
- 正式 BAR/历史 BAR/验证证据受保护，不覆盖、不删除、不重新发布除非用户明确授权。

## 5. 遗留事项与最终分类（不得重开调查）

| 事项 | 分类 |
|---|---|
| `wavtest_mahjong` 内容特定 native ARM fault | `KNOWN_ISSUE / OUT_OF_SCOPE` |
| >2 GiB 文件/ROM 测试 | `DEFERRED_BY_USER` / `LEGACY_DEFERRED_NOT_REQUIRED` |
| MIDI 实际扬声器输出 | `NOT_REQUIRED` |
| BlackBerry 官方签名 | `UNAVAILABLE_PERMANENTLY` |
| Docker GCC 9 | `ABANDONED_UNAVAILABLE`（不得重试） |
| XIAZY Clang 19 + LLD 19 | `RESEARCH_ONLY` |
| JIT ARMv7 实验分支 | `ARCHIVED / EXPERIMENTAL / DEFAULT-OFF / NOT-FOR-RELEASE` |
| NFS 远端副本 | 主机已验证，地理隔离/物理介质 `NOT_VERIFIED` |

其他历史遗留分类见归档状态文件与 M12 结项报告，除非用户明确重新授权，不执行相关调查。

## 6. 授权与操作边界

- 默认保持 `PROJECT-CLOSED / MAINTENANCE-ONLY`；不自动创建新阶段/M13，不自动升级源码基线，不自动制作/发布 BAR。
- **Q10 真机操作唯一权威为 [`docs/operations/Q10-DEVICE-OPERATIONS.md`](docs/operations/Q10-DEVICE-OPERATIONS.md)**：当前任务须明确授权 Q10 真机工作及范围，规范不构成常设授权。授权后按权限分级执行：
  - 常规只读与有界测试自动化（`q10ctl` 只读/截图/启动/输入、测试期应用启停、测试数据备份恢复）在任务授权范围内执行，不再逐条要求开发者/root 权限或手工确认；root libscreen 截图是标准路径，不触发/不需要系统 Allow；直接启动（`launch`）是已验证的标准启动方式。
  - BAR 安装（`install-bar-136.sh` 仅安装；卸载另行确认）、`deploy-136.sh --apply/--restore`、`migrate-content-136.sh --apply`、设备配置/系统安全/权限修改、重启、测试范围外的永久用户数据修改等敏感写操作须当前任务明确点名授权；严重依赖 `Q10_PASSWORD` 的操作按 legacy BarDeploy 限制执行且不记录密码。
  - 始终保留：测试前备份/测试后恢复校验用户数据；输入/启动审计；启动方法每失败场景最多 2 次（第二次须有新证据/修复）、自动异常恢复最多 2 轮、无新证据不重复；需要密码/凭据的锁屏、无凭据上滑解锁连续失败 2 次、真实系统安全确认/未知界面停止并人工交接（无凭据上滑解锁见 Q10 规范 §5；密码锁屏自动输入 `BLOCKED — MANUAL INPUT REQUIRED`，不再继续密码注入/虚拟键盘/其他提交方式）；工具实现游戏无关、禁止单游戏硬编码；禁止无界循环与通用无界 UI 自动化。
- `deploy-136.sh --check` 为默认只读；不使用 `Q10_SKIP_RUNNING_CHECK=1` 绕过保护。
- Git `commit`/`push`/`fetch`/`merge`/`rebase`/`tag` 等均须当前任务明确授权；未经授权不得 push、强推、改远端或创建 Tag。
- 保护路径（不修改、不迁移）：`q10-root/`、`Games/`、`.upstream-git/`、`.opencode/`、受保护 `ra136-adapt` 子树。
- 独立 `projects/*` 源码：根文档/构建任务不得代改；仅在当前任务明确授权且遵守该子仓库规则（含 `.noai` 等禁止性约束）时，由该子仓库端到端修改与提交。

## 7. 历史、结项与证据入口

- 完整历史状态归档：[`docs/archive/management/PROJECT-STATE-HISTORY-20261224.md`](docs/archive/management/PROJECT-STATE-HISTORY-20261224.md)
- 历史阶段交接归档（原 `TASK_STATE.md`）：[`docs/archive/management/TASK_STATE-HISTORY-20261224.md`](docs/archive/management/TASK_STATE-HISTORY-20261224.md)
- M12 最终结项报告（历史）：[`docs/PROJECT-CLOSEOUT.md`](docs/PROJECT-CLOSEOUT.md)（当前状态以本文件为准）
- 2026-12-23 最终维护收尾：[`docs/archive/management/FINAL-MAINTENANCE-CLOSEOUT-20261223.md`](docs/archive/management/FINAL-MAINTENANCE-CLOSEOUT-20261223.md)
- 2026-12-24–26 维护报告：[`docs/INDEX.md`](docs/INDEX.md) “近期维护与历史归档”登记；包括 QNX-LIFECYCLE-LFS64-MAINTENANCE-20261224、UNIFIED-LOGGING-20261224、AGENT-GOVERNANCE-20261224、OPENCODE-AGENT-OPTIMIZATION-20261224、Q10CTL-MAINTENANCE-20261224、Q10CTL-DEVICE-VALIDATION-20261224、Q10-RUNTIME-PERF-CAPTURE-20261225、Q10-UNIFIED-LOG-CHAIN-20261225、Q10-CORE-STARTUP-CRASH-20261225、MAINTENANCE-PROTECTION-20261225、QNX-LIBRETRO-LOGGING-REVIEW-20261226、MRP-AUTO-EXIT-20261226、Q10-ROOT-CAPTURE-INPUT-INTEGRATION-20261226、Q10-NATIVE-SCREENSHOT-OPTIMIZATION-20261226、Q10-PHASE0-AUTOMATION-PREREQUISITES-20261226、Q10-PHASE1-DIRECT-LAUNCH-TOUCH-AUTOMATION-20261226、Q10-PHASE2-POLICY-INPUT-COMPATIBILITY-20261226、Q10-PHASE3-INPUT-STATE-RELIABILITY-20261226。
- 验证证据：`artifacts/validation/`（M8–M11 等）；已验证核心：`artifacts/cores/`。
- 历史 RC 用户版发布说明：[`docs/archive/releases/RELEASE-NOTES-1.3.6.3-ES2.md`](docs/archive/releases/RELEASE-NOTES-1.3.6.3-ES2.md)
