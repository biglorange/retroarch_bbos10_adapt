# Q10 基准性能测试、实际游玩验证与优化评估报告（2026-12-27）

> 独立维护任务报告；项目保持 `PROJECT-CLOSED / MAINTENANCE-ONLY`，不创建 M13，不修改 M11 正式基线/历史证据，不 push。当前权威状态见 [`../../../PROJECT-STATE.md`](../../../PROJECT-STATE.md)；Q10 操作/权限唯一权威见 [`../../operations/Q10-DEVICE-OPERATIONS.md`](../../operations/Q10-DEVICE-OPERATIONS.md)。本报告记录 Q10 远程自动化控制工具调整后的**基准性能测试（Phase A）、实际游玩验证（Phase B）与是否启动性能优化的评估（Phase C）**。本轮**未修改被测对象、未优化编译参数、未安装 BAR、未改变设备持久环境**。

## 1. 结论摘要

**`PASS WITH ISSUES` — 3 个核心/内容场景完成可追溯基准采集与完整日志归档；3 个场景完成实际游玩观察；已形成优化评估。** 主要限制：未安装诊断 profile BAR，无法给出核心内部阶段分解（VM/渲染/音频/JIT）；未做长时 soak；FCEUmm《魂斗罗》基准运行不足 4096 帧无 monitor Hz，且其 gameplay 窗口包含标题/玩家选择/过场/早期场景，不是纯稳定关卡；无实时视频录制，流畅度判断基于帧时间统计、CPU/内存采样与静态截图，不能替代人眼实时观察。

| 场景（核心/内容） | 核心 | 配置/参数 | 游戏窗口 CPU（单核%/双核总能力%） | 物理映射内存 / 虚拟映射（十进制 MB） | Monitor Hz（RetroArch 退出统计） | 稳定性/归档 |
|---|---|---|---:|---:|---|---|
| MRP《神兽传说》 | VMRP（项目维护核心） | 10 s live poll；脚本导航至游戏内；5 次方向/移动键；游戏窗口 40.88 s | **35.2% / 17.6%** | 13.38 MB / 62.48 MB | **59.69 Hz，偏差 28.31%**（2048 样本） | 0 error，1 warn（Stock GLSL shader）；finalize `complete` |
| Java《Pac-Man》（nano_j2me） | nano_j2me 0.6.1（项目维护核心） | 10 s live poll；脚本进入 1P 迷宫；5 次方向键；游戏窗口 41.69 s | **83.7% / 41.8%** | 19.67 MB / 132.82 MB | **59.99 Hz，偏差 6.85%**（2048 样本） | 0 error，2 warn；1 次 live poll SSH timeout（12 s，记录 error，后续 11 次 poll 正常）；finalize `complete` |
| FCEUmm《魂斗罗》 | fceumm（设备 stock 核心） | 10 s live poll；START 后进入标题/过渡/早期场景；5 次按键；窗口 37.87 s | **36.3% / 18.1%** | 11.80 MB / 53.17 MB | 基准日志样本不足（<4096 帧）；实际游玩补充 run：59.93 Hz，偏差 30.14% | 0 error，1 warn；finalize `complete` |

- CPU 为 **RetroArch 整个进程**的累计用户+系统 CPU 时间差分（含前端渲染/音频/核心/蓝牙异常等线程），不是单独核心线程的 CPU；单核 % = ΔCPU 秒 / Δ墙钟秒 ×100，双核总能力 % = 单核 % / 2。采样时刻来自 `q10ctl live` 10 s poll（每次 SSH 2–10 s 开销，时间对齐存在秒级误差），数值用于相对比较，不是硬实时剖析。
- 数据完整原始档案在 `out/logs/test-runs/<run_id>/`（session JSON、live polls/events、设备日志/压缩包、`final.json`、`SHA256SUMS`）；场景脚本/命令 JSON/timeline/汇总在 `.work/q10-benchmark/`（git-ignored，未入 Git）。运行环境记录在 `.work/q10-benchmark/environment/`。
- 数据恢复完成：所有测试新增 Pac-Man 存档已删除，`content_history.lpl` 恢复 `1424324192/8330`；`retroarch.cfg` `671725410/51449`、`retroarch-core-options.cfg` `2923845768/2959`；375 项文件清单与测试前 100% 一致；无 RetroArch/helper/启动请求，camera 12，PPS `state:c:none`。未修改锁屏配置；背景 keep-awake 停止后独立校验 `KEEP_AWAKES=0`、helper 进程消失。

## 2. 恢复与断点核对（实际仓库状态）

- 根仓库 `main` HEAD `8e9f53b`（前序 keep-awake 1.8 提交），工作区包含本任务已实现的 `q10ctl` 1.9 远程自动化控制修改（未提交状态；`tools/deploy/q10ctl` SHA256 `f74bd57b92360968b90fe40fee8744b68aecf67e86262966b7dd83a6393607fe`；测试 `267/0`；独立 Reviewer `ACCEPTED WITH NOTES`，无 MUST_FIX；SHOULD_FIX 文档项已修复）。子仓库干净：`projects/retroarch` `c18ac95df`、`projects/java` `53e4e95f`、`projects/mrp` `bf66fce`。
- 既有证据：前序工具 smoke（后台 keep-awake + session Pac-Man + finalize；`.work/q10-benchmark/logs/real-smoke-*.json`、`smoke-*.json`）与备份 `.work/q10-benchmark/backup/retroarch-userdata-prebench.tar`（20,244,480 B，SHA256 `5ce704fb825b067912981f406774800ff052c673487f0e3e18509f5ce5df55c8`）已存在；本轮未重复已有完整证据的测试，直接补齐尚未执行的基准场景。
- 本轮开始前再次只读核对设备数据清单 375 项与备份一致；`q10ctl` 1.9 工具与设备状态可用。

## 3. 测试环境与软件版本

| 项目 | 值 | 证据 |
|---|---|---|
| Host | Arch Linux x86_64，kernel `7.3.10-arch1-1`，Python 3.14.10，PuTTY `plink` 0.85 | `.work/q10-benchmark/environment/host.txt` |
| 设备 | BLACKBERRY-3959（`192.168.123.108`），QNX 8.0.0 2018/02/21-10:54:19EST `MSM8960_V3.2.1.1_F_R084_Rev:12 armle`；2× QCT Krait (MP) 1512 MHz ARMv7 NEON；2 GiB RAM；主显示 720×720（q10ctl root libscreen 2 displays，index 0，stride 2944） | `.work/q10-benchmark/environment/device.txt`、前序 screenshot meta |
| 应用 | 已安装 dev BAR `out/releases/build-20261226-161156/RetroArch-BB10-1.3.6.3-ES2-dev-g4869d53-20261226-161156.bar`（84,053,763 B，SHA256 `0ed0b031bfe23063779a9dd7846f0eb559543858d5639ee9e00416c4e7e4f860`）；/apps/native/RetroArch cksum `3888707383/1857176`；`q10ctl status` profile `retroarch-1.3.6.3` | `PROJECT-STATE.md`、`.work/q10-benchmark/environment/device-q10ctl-status.json` |
| 核心 | 设备 `data/cores`：`vmrp_libretro_qnx.so` cksum `430869504/311782`；`nano_j2me_libretro_qnx.so` cksum `1377884008/2961669`；`fceumm_libretro_qnx.so` cksum `103144658/633281`（stock 核心） | `.work/q10-benchmark/environment/device.txt` |
| 配置 | `retroarch.cfg` cksum `671725410/51449`；`retroarch-core-options.cfg` `2923845768/2959`；`content_history.lpl` `1424324192/8330`；video `gl`/vsync on/hard_sync off/threaded off/swap_interval 1/frame_delay 0/smooth off/fps_show false；audio openal 48000/sinc/sync on/latency 64；`input_driver=qnx_input`，`input_exit_emulator=escape`，`log_to_file=true`，`libretro_log_level=0`，`menu_driver=glui` | `.work/q10-benchmark/environment/device-config-summary.txt`、`device-q10ctl-status.json` |
| 已知状态说明 | `q10ctl status` 的 `core.match=false` 因工具按仓库 `artifacts/cores/vmrp_libretro_qnx.so`（历史基线 `2095846700/307122`）计算期望，而设备安装的是当前 dev 构建核心 `430869504/311782`（与 `out/cores` 一致）；非本轮异常，未改设备核心 | `.work/q10-benchmark/environment/device-q10ctl-status.json` |

- 锁屏配置仍为图片解锁 + 自动锁定 2 分钟（未修改）；测试前用 1 次无凭据上滑解锁（`.work/q10-benchmark/logs/bench-unlock2.json`）。
- 测试期间使用 Host 端主动持续保持唤醒：`q10ctl keep-awake --background --duration 3600 --label bench-hold`（run `20261226T155906Z-bench-hold-d85068`），实际持续 `1,258,590.8 ms`（约 20.98 分钟），结束后 `--stop` 返回 `state=stopped`、`cleanup_confirmed=true`、`KEEP_AWAKES 1→0`、helper 进程消失（`.work/q10-benchmark/environment/bench-hold-start.json`、`-stop.json`、run `out/logs/test-runs/20261226T155906Z-bench-hold-d85068/`）。每个 `session` 同时自动启动/清理自身 keep-awake（基线 1→激活 2→清理回到 1，独立查询与 helper pid 消失均通过）。

## 4. Phase A：基准测试方法与结果

### 4.1 方法与统一参数

- 每个场景通过 `q10ctl session --label ... --duration 180 --poll-interval 10 --json -- .work/q10-benchmark/scripts/bench-<scenario>.sh` 执行（Host 命令显式提供，工具保持游戏无关）；session 记录测试前后设备状态/navigator/内存、自动 keep-awake 生命周期、SIGINT/SIGTERM/超时清理；结束后 `q10ctl finalize --run-id ... --user-confirmed --compression host --json` 一次性归档完整设备日志并校验 size/cksum/SHA256。
- 固定测量参数：live poll 间隔 `10 s`（Q10 规范默认低频），单次 poll 超时 12 s、单次增量 ≤4096 B；游戏窗口由场景脚本 timeline（`GAMEPLAY_START`/`GAMEPLAY_END`）标记，导航键后固定执行 5 次方向/动作键（每次按键注入命令后等待 4 s，按键命令本身 wall 约 2.8–5.9 s 含 SSH/root helper 开销）；游戏窗口约 37.9–41.7 s。未改变设备配置、未优化代码/编译参数、未安装 profile BAR。
- 帧率代理：RetroArch 退出时自身日志 `Average monitor Hz: ... (deviation %, based on 2048 last samples)`；这是主机呈现循环帧间隔统计，不是核心内部 FPS，也不是全程帧率；样本不足 4096 帧时 RetroArch 只记录 `Does not have enough samples...`。日志中该行出现两次（相同值），本报告按一次有效统计引用。

### 4.2 场景 1：MRP《神兽传说》（VMRP 核心）

- 内容：`/accounts/1000/removable/sdcard/ROMS/Mrp/角色扮演/神兽传说.mrp`；核心 `vmrp_libretro_qnx.so`（cksum `430869504/311782`）。
- 脚本流程：launch → 等待 7 s → `return`（声音提示）→ `k`（标题→主菜单）→ `k`（开始游戏→对话框）→ `return`（继续游戏→游戏内）→ 游戏窗口 5 键 `d/w/a/z/d` → `escape` 正常退出 → 状态检查。
- 有效 run：session `20261226T160257Z-bench-mrp-shenshou-v2-43d420`，目录 `out/logs/test-runs/20261226T160257Z-bench-mrp-shenshou-v2-43d420/`；launch `20261226T160311Z-bench-mrp-shenshou-launch-8b84d5`（ok）；session rc=0、`cleanup_confirmed=true`；finalize `status=complete`，raw 8500 B/cksum `3952087677`/SHA256 `03a9fbb300093680f022d2920726717e4b412e281fb091259912cc1c80d6b337`、gz 1923 B；日志 0 error、1 warn（`[GL]: Stock GLSL shaders will be used.`），VMRP `guest started file=game_69e6208e.mrp`、`CPU backend=native`。
- 性能：游戏窗口 40.88 s，CPU 差分 `10.705 s / 30.41 s` = **35.2% 单核**（17.6% 双核总能力）；全运行（含 launch）31.5% 单核；`map_phys=13,377,536 B`、`map_size=62,476,288 B`（窗口内稳定）；`Average monitor Hz: 59.690802 Hz (28.311% deviation, 2048 samples)`。launch 命令 wall 26.36 s（含 Host probe/BarDeploy/4 s settle/状态，不是纯加载时间）；游戏窗口按键命令 2.78–4.47 s 每次（含 SSH/helper，不等于 UI 响应）。
- 失败尝试（保留证据）：首次 run `20261226T155910Z-bench-mrp-shenshou-fb19c4` 在导航后**第二张检查点截图**超时 30 s（`q10ctl screenshot` exit 3：`timed out after 30s`，并发 session live poll + 截图 SSH 竞争/慢写导致；第一张游戏内截图 `8c690e4d...` 成功显示游戏内地图），脚本 `set -e` 退出留下 RetroArch；随后手动 `key escape` 正常退出并 `finalize --run-id ...` 归档完整日志（`status=complete`，8661 B/cksum `990116073`）。据此修正基准脚本：测量窗口内不再调用截图，并加入 EXIT trap 保证异常也正常退出应用；用修正脚本得到上面的有效 run；失败尝试与修正原因均已保留，未丢弃或伪造。
- 实际游玩截图（Phase B run）：见 §5.2。

### 4.3 场景 2：Java《Pac-Man》（nano_j2me 核心）

- 内容：`/accounts/1000/shared/misc/retroarch/content/J2ME/ETC/Pac-Man.jar`；核心 `nano_j2me_libretro_qnx.so`（cksum `1377884008/2961669`，日志 `[nano_j2me] running Pacman (heap 32 MB, device generic)`）。
- 脚本流程：launch → 等待 7 s → `return`（语言）→ `q`（接受/PLAY GAME）→ `q`（1 PLAYER GAME）→ `q`（进入迷宫；与既有 Phase 2 流程一致，Phase B 截图确认）→ 游戏窗口 `d/w/z/a/d` → `escape` → 状态检查。
- 有效 run：session `20261226T160530Z-bench-java-pacman-65a237`，目录 `out/logs/test-runs/20261226T160530Z-bench-java-pacman-65a237/`；launch `20261226T160544Z-bench-java-pacman-launch-589352`；session rc=0、`cleanup_confirmed=true`；finalize `status=complete`，raw 17542 B/cksum `83844975`/SHA256 `c72dec9d6da8a3c6b93799b288fbdb14c78a194365aa60269dc87e1652174395`、gz 2734 B；日志 0 error、2 warn（Stock GLSL shader）；蓝牙无电台 `BluetoothStateException` 为 Java 应用探测环境日志，不导致崩溃/退出。
- 性能：游戏窗口 41.69 s，CPU 差分 `25.072 s / 29.955 s` = **83.7% 单核**（41.8% 双核总能力）；全运行 88.6% 单核；`map_phys=19,668,992 B`、`map_size=132,820,992 B`（窗口内稳定）；`Average monitor Hz: 59.991601 Hz (6.847% deviation, 2048 samples)`。launch wall 32.03 s；按键命令 3.47–5.90 s/次（含 SSH/helper，不等于 UI 响应）。
- 异常：12 次 live poll 中第 0 次在 session 开始/launch 并发阶段 `ssh rc=124 timed out after 12s`（记录 `ok=false`/error，不伪造数据），后续 11 次成功，live summary `had_errors=true`；最终完整日志归档 `complete`。
- 实际游玩截图（Phase B run）：见 §5.3。

### 4.4 场景 3：FCEUmm《魂斗罗》（设备 stock FCEUmm 核心）

- 内容：`/accounts/1000/removable/sdcard/ROMS/FC/001 魂斗罗 中文版.nes`；核心 `fceumm_libretro_qnx.so`（cksum `103144658/633281`，stock BAR 核心，非当前项目维护源码）。
- 脚本流程：launch → 等待 7 s → `right-shift`（START）→ 游戏窗口 `d/k/w/z/a` → `escape` → 状态检查。
- 有效 run：session `20261226T160818Z-bench-fceumm-contra-10d6d1`，目录 `out/logs/test-runs/20261226T160818Z-bench-fceumm-contra-10d6d1/`；launch `20261226T160832Z-bench-fceumm-contra-launch-29f160`；session rc=0、`cleanup_confirmed=true`；finalize `status=complete`，raw 10193 B/cksum `1010797604`/SHA256 `cc282e618e91b19012915ccc14c7ab9933513ecc298d6831913c6506c3d57b24`、gz 1942 B；日志 0 error、1 warn（Stock GLSL shader），`Video @ 720x720`（NES 原生分辨率）。
- 性能：窗口 37.87 s，CPU 差分 `10.818 s / 29.842 s` = **36.3% 单核**（18.1% 双核总能力）；全运行 33.9% 单核；`map_phys=11,804,672 B`、`map_size=53,166,080 B`；基准日志 `Does not have enough samples for monitor refresh rate estimation. Requires to run for at least 4096 frames.`（运行不足 4096 帧，无基准 Hz）。
- 状态限定：Phase B 截图确认 `right-shift` 后仍在玩家选择/标题画面，随后 `d` 出现黑屏过渡、`k` 后可见游戏场景/随后进入中文介绍文字；因此本场景基准窗口包含标题/玩家选择/过场/早期内容，不是稳定关卡纯 gameplay；CPU 数值仅代表该混合窗口，不能外推为关卡满载性能。`play-fceumm-contra` 会话提供了 59.934 Hz / 30.141% deviation 的补充统计（同样含过场/截图开销，仅参考）。
- 实际游玩截图：见 §5.4。

### 4.5 汇总与原始证据清单

| 场景 | session run_id | 关键日志/校验 | 场景证据目录 |
|---|---|---|---|
| MRP《神兽传说》有效 | `20261226T160257Z-bench-mrp-shenshou-v2-43d420` | raw 8500 B，cksum `3952087677`，gz 1923 B；final `complete` | `.work/q10-benchmark/logs/mrp-shenshou/` |
| MRP 失败尝试（保留） | `20261226T155910Z-bench-mrp-shenshou-fb19c4` | raw 8661 B，cksum `990116073`；final `complete` | `.work/q10-benchmark/logs/mrp-shenshou-failed-attempt/`（部分截图/最终归档）及 run 目录 |
| Java《Pac-Man》 | `20261226T160530Z-bench-java-pacman-65a237` | raw 17542 B，cksum `83844975`，gz 2734 B；final `complete` | `.work/q10-benchmark/logs/java-pacman/` |
| FCEUmm《魂斗罗》 | `20261226T160818Z-bench-fceumm-contra-10d6d1` | raw 10193 B，cksum `1010797604`，gz 1942 B；final `complete` | `.work/q10-benchmark/logs/fceumm-contra/` |
| 背景 keep-awake | `20261226T155906Z-bench-hold-d85068` | `KEEP_AWAKES 0→1→0`，持续 1,258,590.8 ms，cleanup confirmed | `out/logs/test-runs/20261226T155906Z-bench-hold-d85068/` |
| 汇总计算 | — | 机器可读汇总 `analysis.json` / `analysis.txt` | `.work/q10-benchmark/analysis.json`、`.work/q10-benchmark/analysis.txt`、`analyze.py` |
| 环境/备份 | — | host/device/config/cksum/备份 | `.work/q10-benchmark/environment/`、`.work/q10-benchmark/backup/` |

## 5. Phase B：实际游玩验证

> 说明：验证通过 Host 脚本注入真实按键并抓取 root libscreen 截图完成（未做实时视频录制，也未由人眼连续观看）；流畅度判断依据帧时间/CPU/内存统计与截图状态变化，**不等同于实时主观体验**。`session` 关键命令每次约 2.8–5.9 s wall 包含 SSH/root helper 开销，**不是游戏 UI 输入延迟**；输入响应只以截图前后画面状态变化确认。所有 play session 使用 `q10ctl session --label play-*`（无 live poll，避免截图并发竞争），结束后 `finalize --user-confirmed` 全部 `complete`；日志 0 error。

### 5.1 游玩会话与证据

| 游玩会话 | run_id | session 时长 | 截图/状态 | finalize |
|---|---|---:|---|---|
| `play-mrp-shenshou` | `20261226T161331Z-play-mrp-shenshou-f76f87` | 175.3 s | 5 张 root 截图（start/after d/w/a/z）；log 8661 B，0 error，1 warn；Hz 59.55/31.49% | complete |
| `play-java-pacman` | `20261226T161648Z-play-java-pacman-dd685c` | 171.0 s | 5 张截图；log 19145 B，0 error，2 warn；Hz 59.99/12.00% | complete |
| `play-fceumm-contra` | `20261226T161042Z-play-fceumm-contra-484476` | 139.9 s | 4 张截图；log 10006 B，0 error，1 warn；Hz 59.93/30.14% | complete |

截图 JSON 与 PNG 路径见 `.work/q10-benchmark/logs/play-*/shot-*.json`（归档在 `out/logs/test-runs/<screenshot_run_id>/screenshot.png`）。

### 5.2 MRP《神兽传说》

- 启动/导航：launch 成功，`return` 确认声音提示、`k` 进主菜单、`k` 开始、`return` 继续游戏后截图显示游戏内草地主界面（角色/HP/MP/技能栏，SHA256 `8c690e4d...`）。
- 游玩输入与响应：按键注入均 rc=0；`d` 后画面切换/显示世界地图“高山森林”标记（`6830c541...`），`w/a/z` 后世界地图地区/角色标记变化（如“冰封雪山” `15995f81...`），截图哈希随输入变化、无崩溃/卡死。截图仅证明画面状态变化与输入被游戏响应；未测连续实时移动手感。
- 性能与稳定性：基准 CPU 35.2% 单核（低）；play 62–175 s 期间 0 error、无进程退出；`Average monitor Hz` 基准 59.69 Hz / 偏差 28.31%，play 59.55 Hz / 31.49%。**高帧时间偏差（约 28–31%）在两轮中一致出现**，但可能包含加载、场景/地图切换、截图/输入 helper 干扰，未证明稳态画面抖动根因。
- 兼容性/体验问题：正常（已知大地图/菜单切换行为由游戏自身控制）；截图显示中文渲染正常。

### 5.3 Java《Pac-Man》

- 启动/导航：launch 成功进入 Pac-Man；`return` 语言、三次 `q` 进入 1P 迷宫，play-start 截图显示迷宫开场（`c378633d...`）。
- 游玩输入与响应：`d` 后 Pac-Man 从左侧向右移动并吃豆（`c5aff3d1...`）；`w` 后进入下一关 `READY!`、分数 100（`60492cae...`）；`a` 后显示 `GAME OVER`（`f3dc0225...`）；`z` 后回到高分/标题画面（`aea60513...`）。输入均被游戏响应，画面状态连续变化；未崩溃。
- 性能与稳定性：游戏窗口 CPU **83.7% 单核**（全运行 88.6%），明显高于其他两个场景，接近单核饱和；内存 19.67 MB 物理映射稳定；Hz 59.99 / 偏差 6.85%（play 59.99 / 12.00%）；约 2–3 分钟运行 0 error。日志有 `BluetoothStateException: this device has no Bluetooth radio`（Java 环境探测异常，已有行为，不影响运行）。
- 兼容性/体验问题：无明显兼容性阻断；高单核 CPU 占用是当前最明确的性能风险（功耗/发热/长时稳定性未知）。

### 5.4 FCEUmm《魂斗罗》

- 启动/导航/响应：launch 成功，标题/玩家选择界面（`698f0c05...`）→ `d` 后黑屏过渡（`4115acef...`）→ `k` 后可见游戏/过场画面（`92a51c78...`）→ `a` 后显示中文介绍文字（`c00d956a...`）。`right-shift` 单独未离开玩家选择；`d`/`k` 推进了游戏流程；输入均 rc=0、无崩溃。
- 性能与稳定性：基准 CPU 36.3% 单核；play 59.93 Hz / 30.14% deviation（含过场/截图开销）。FCEUmm 是设备 stock 核心，非当前项目维护核心；本轮仅作为对照，未发现崩溃/兼容性异常；未做稳定关卡长时间游玩。

### 5.5 长时间稳定性、兼容性与体验边界

- 长时间稳定性：单次运行约 1.5–3 分钟，跨约 21 分钟连续会话无崩溃/卡死/掉进程；**未做 >10 分钟单场景 soak**，`NOT TESTED`。
- 自动锁屏：背景 keep-awake 覆盖全部 6 个 session（约 21 分钟），设备保持 `notLocked`，每 session 结束自动清理并验证基线；结束后设备按 2 分钟配置可正常自动锁屏（配置未改）。
- 兼容性：3 个场景均加载/渲染/输入/退出正常；MRP 世界地图切换与契约内行为一致；Pac-Man 脚本在短时间内触发 GAME OVER 属脚本按键路线结果，不是崩溃；FCEUmm 过场/介绍界面正常。未发现新的平台兼容性缺陷。
- 实时体验判断限制：无法替代人工连续观看/实机手感；截图证明了输入响应与画面变化，Hz 统计给出了帧间隔平均值与偏差，但 MRP 高偏差的成因未定位。

## 6. Phase C：性能优化评估

### 6.1 当前性能是否可接受

- **基本可接受**：三个场景均能运行并响应输入、平均呈现约 59.5–60.0 Hz、无明显崩溃/错误；MRP/FCEUmm CPU 约 35–36% 单核，留有较多余量。
- **未达到“无需优化”的充分证据**：Java Pac-Man 游戏窗口已用 **83.7% 单核**（全运行 88.6%），软件核心+前端在单核上接近饱和，存在长时运行发热/功耗/复杂场景掉帧风险；MRP 两次运行显示约 28–31% 帧时间偏差，原因未知，可能是真实的帧节奏问题（也可能包含加载/过场/helper 干扰）。FCEUmm 基准不足 4096 帧、状态混合，结论权重较低。

### 6.2 明确、可验证的优化方向（需先诊断）

1. **Java/nano_j2me 单核 CPU 优化（优先级最高）**：先用现有源码支持的 `NJ_LIBRETRO_PROFILE_TIMING`（诊断 profile core/BAR）或等价阶段计时，在同一 Q10、同一内容/参数下量化 `retro_run`、VM 线程、blit/present、video/audio、bytecodes/GC 占比；再根据实测热点优化（如 VM 解释器调度、渲染 blit、纹理上传、音频混音等）。预计收益需实测，**当前未测核心内部阶段，不能编造比例**；潜在回归风险：渲染像素/纹理正确性、J2ME 兼容性、输入/音频时序，应以现有 fixture/测试与 Q10 视觉/日志回归验证。
2. **MRP/VMRP 帧节奏偏差定位（优先级中高）**：先排除测量干扰（关闭/减少 SSH/截图/helper，做稳态 60+ 秒无输入的固定场景采样与更长样本），确认 28–31% deviation 是否为真实稳态帧时间抖动；若是，再按 VMRP native ARM backend/绘帧/音频/MIDI/前端 vsync 调用链分析。预计收益不确定；回归风险涉及模拟器兼容性与音频同步，必须先有根因证据。
3. **不建议现在直接做的变更**：不要无证据改编译参数（包括开启 archived JIT ARMv7 分支；其历史 Q10/QNX 原生执行未验证且历史性能慢 16–21%、默认关闭，需单独证据）；不要改变当前设备配置/持久设置。

### 6.3 是否值得开启下一阶段优化

- **建议：开启“受限的诊断 + 优化评估”下一阶段**（不直接进入大改）：优先补做 `nano_j2me` profile 计时与 MRP 稳态帧时间采样（需要新任务明确授权诊断 dev build/BAR 安装或等价合规手段；本轮恢复指令禁止擅自安装 BAR/写设备，故未做），基于数据决定是否修改核心代码。理由：Pac-Man 单核 84% 是明确且可验证的优化空间；MRP 高偏差需先归因；当前基线仍可冻结作为回退。
- **若业务目标仅为“当前可玩/稳定”**：可冻结本基线（M11 正式基线保持不动；当前 dev BAR 保持现状），不为跑分而修改；将上述诊断留给未来有实际体验诉求时再授权。
- **不允许在评估阶段擅自执行**：本轮未修改任何被测代码、未改编译参数、未安装 BAR、未修改持久锁屏/安全配置；因此本报告仅给出评估，不构成本轮已实施优化。

## 7. 原始数据、恢复与证据完整性

- 备份：`.work/q10-benchmark/backup/retroarch-userdata-prebench.tar`（20,244,480 B，SHA256 `5ce704fb...`，461 条目）；`pre-cksums-rel.txt` 375 项。
- 测试后恢复：删除测试新增 `saves/nano_j2me/pac-man/`（4 文件），恢复 `content_history.lpl` 为 `1424324192/8330`；`environment/post-restore-cksums-rel.txt` 与备份清单 375 项完全一致。
- 最终设备状态（`.work/q10-benchmark/environment/final-device-state.txt`）：无 RetroArch/helper 进程、无 `q10-launch-request`、camera 12、PPS `state:c:none`、`isDeviceLocked=notLocked`（随后按 2 分钟配置可自动锁屏）；无 Host 锁文件残留；背景 keep-awake `KEEP_AWAKES 0`、helper pid 不存在。
- 归档：所有 session run 目录含 `meta.json`/`session/*`/`live/*`/`logs/log`/`logs/log.gz`/`final.json`/`SHA256SUMS`；所有 `finalize` 均 `status=complete`、`evidence_complete=true`、size/cksum/post-status/log-stable 检查全部 true。
- 工具/环境遗留：`q10ctl status` 的 core mismatch 为旧 artifact 期望差异（见 §3），不影响运行；`Average monitor Hz` 日志行重复为前端重复打印相同值；`q10ctl screenshot` 在并发 session polling 时可能慢到 30 s 超时（失败尝试已记录并修正脚本，不作为基准测量步骤）。

## 8. 固定限制/未测项

- 未安装 diagnostic profile BAR / 未改源码，故无核心内部函数/线程阶段分解、无 GPU/EGL 帧耗时、无 JIT 对比；`NOT MEASURED`。
- 未做长时 soak（>10 分钟单场景）、未录制视频/人眼连续观察；实际游玩结论基于脚本输入 + 截图 + 统计，主观流畅度/手感有限。
- FCEUmm 基准运行不足 4096 帧且状态混合；仅作对照，不能作为纯关卡性能结论。
- 未测试其他 MRP/Java/FCE 内容、未测试待机/菜单独立场景；智能卡未涉及。
- 所有真机测试在当前已安装 dev BAR 与原设备环境上完成；未改变设备持久锁屏配置、未绕过认证、未覆盖 M11 正式基线。

## 9. 独立审查记录

- 工具变更独立审查（会话 `ses_d4cec149affeB73zXcAOS1l82Z`）：**`ACCEPTED WITH NOTES`**，无 MUST_FIX；SHOULD_FIX（session 输出不脱敏/无大小上限的文档警示）与相关 OPTIONAL 文档限制已修复/记录；详见 [`Q10-REMOTE-AUTOMATION-KEEP-AWAKE-20261226.md`](Q10-REMOTE-AUTOMATION-KEEP-AWAKE-20261226.md) §6。
- 本基准报告与文档/状态更新已完成独立只读 Reviewer 复核（会话 `ses_d4cec149affeB73zXcAOS1l82Z`）：**`ACCEPTED WITH NOTES`**，无 MUST_FIX、无 SHOULD_FIX。确认：上轮 SHOULD_FIX/OPTIONAL 文档修复（README session 输出不脱敏/无大小上限警示、SIGKILL 残留窗口、Phase 3 auto-lock 1 hour 历史标注；Q10 规范 session 行；工具报告 §6）均已完成；三场景基准数值、run_id、失败尝试、Pac-Man poll timeout、FCEUmm 样本不足/状态混合均与 `analysis.json` 及 `out/logs/test-runs/<run_id>/` 证据一致，如实披露、未夸大；Phase C 优化评估基于证据、未声称已实施优化、未安装 profile BAR/未改代码/未动 M11 与设备持久配置；`PROJECT-CLOSED / MAINTENANCE-ONLY` 与数据恢复（375 项一致）保持。Reviewer `NOT_VERIFIED`：未独立重算全部 play 会话 Hz/日志大小（抽查 `play-fceumm-contra` final.json 10006 B 一致）、设备 core cksum 与备份 tar 哈希、离线测试计数未重跑；其结论不替代主 Agent 最终验收。主 Agent 已完成最终校验：`test-q10ctl.py` 267/0、`selfcheck.sh` 59/0/1 skipped、`./build.sh test` PASS（19/0）、`git diff --check`、链接检查无断链。
