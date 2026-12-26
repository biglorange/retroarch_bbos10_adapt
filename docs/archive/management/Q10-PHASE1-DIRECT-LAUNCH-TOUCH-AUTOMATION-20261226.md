# Q10 Phase 1 直接启动、触摸自动化与异常恢复验证报告（2026-12-26）

> 独立维护任务报告；项目保持 `PROJECT-CLOSED / MAINTENANCE-ONLY`，不创建 M13，不修改 M11 正式基线/历史报告，不 push。当前权威状态见 [`../../../PROJECT-STATE.md`](../../../PROJECT-STATE.md)。本任务按用户补充授权完成 Phase 0 未提交修改本地提交、Q10 直接启动指定内容、通用触摸点击能力、有限真实设备验证、异常停止与恢复、用户数据保护/恢复、策略与文档更新及独立只读审查。测试内容严格限定为《神兽传说》MRP + `gsscs`，未测试其他游戏/核心。

## 1. 任务范围与最终状态

**最终状态：`PASS WITH ISSUES — DIRECT LAUNCH + TOUCH CONFIRM + ABNORMAL RECOVERY VERIFIED ON Q10; FINAL HARDENING BUILD INSTALLED; MANUAL UNLOCK HANDOFF USED`。**

- **直接启动游戏：PASS（会话前构建）**。`q10ctl launch` 写入应用私有一次性请求并经 BarDeploy `-launchApp` 启动，RetroArch 正常加载 `vmrp_libretro_qnx.so` 与 `神兽传说.mrp`；日志确认 VMRP 初始化/加载/guest 启动；请求被消费删除。随后修订的“拒绝符号链接父目录”硬化已通过 Host 回归/QNX 构建并安装最终 dev BAR，但因同一启动方法已用满 2 次（首次 + 异常恢复），未在设备上再次启动游戏；该硬化真机运行路径标 `NOT TESTED`。
- **输入注入：PASS**。游戏内 `shift`/F1 可开关 RetroArch 菜单；新通用 `q10ctl click` 触摸注入在设备上成功确认游戏自身声音提示（界面截图变化），为后续自动化真机测试提供键盘+触摸能力。
- **异常恢复：PASS（1 轮）**。直接启动的游戏进程被 `kill -KILL` 后无残留进程/新 core dump；再次 `q10ctl launch` 成功加载同一内容/存档并运行（恢复日志/截图/新 PID）。
- **权限/锁屏：人工交接边界保持**。离线构建/安装期间设备自动锁屏；按规则停止设备操作并交接，用户手工解锁、进入后台任务并切到游戏前景；未尝试解锁/输入密码。用户随后明确授权当前任务自动点击/按键确认，策略已按限次/审计/截图确认边界更新。系统 `screencapture` Allow 完整链路未触发（`NOT TESTED`）；游戏自身“是否开启声音?”提示经截图确认后由 `click` 确认。
- **数据与清理：PASS**。`content_history.lpl` 已恢复为备份 cksum `1424324192/8330`；`retroarch.cfg` 保持 `671725410/51449`；`retroarch-core-options.cfg` 保持 `2923845768/2959`；`gsscs` 146 文件与测试前/Phase 0 备份全一致；最终设备无 RetroArch 进程、无启动请求/临时文件、camera 12、PPS `state:c:none`。
- **工具通用性：PASS**。用户要求不得为单一游戏特化 `q10ctl`：`launch` 只提供通用白名单路径校验/一次性请求/启动，`click --x --y` 只提供通用屏幕坐标触摸注入；无游戏专用名称/坐标/遍历查找逻辑写入工具；测试内容与坐标仅由显式命令参数和报告记录。

## 2. 授权、基线与 Phase 0 收尾

- 任务开始根仓库 `main` HEAD `cdbd056`，工作区含 Phase 0 未提交修改与 Reviewer 最终 `ACCEPTED WITH NOTES` 记录；相关子仓库干净。
- 先按用户补充授权分两批本地提交 Phase 0 成果（未 push）：
  - `55a4c64` `fix(q10ctl): fix key CAP/SYM injection and BGRA capture order`
  - `46bdaa0` `docs: record Q10 phase 0 automation prerequisite verification`
- 本次新增提交：
  - `projects/retroarch` `bb10-adapt`：`8e2122538b8d5b0067c31d6a7ef777d409cb3098` `feat(qnx): consume one-shot q10 launch request with path validation`
  - 根仓库：`734f5064e5cca31b6dca5b62d16ce660f40f8510` `feat(q10ctl): add generic touch click and one-shot direct launch`
  - 本报告与策略/状态/索引文档随文档批次本地提交（未 push）；详细 SHA/文件见 `git log`。
- 设备任务前状态：dev 应用 `dev-g6435714`，app `native/RetroArch` `3573972749/1852482`，appdata cores `vmrp 1760131243/311782`、`nano 220144093/2961669`，`retroarch.cfg` `671725410/51449`，`content_history.lpl` `1424324192/8330`，RetroArch 未运行。
- 安装前 Host 备份：`.work/q10-phase0-followup/backup-before-phase1/`（旧 `RetroArch.g6435714`、旧 cores、cfg/history/options，cksums 见 `backup-before-phase1.cksums.txt`）；设备 Phase 0 备份目录保留。

## 3. 实现与修改

### 3.1 RetroArch 一次性直接启动请求（`projects/retroarch`）

- `frontend/drivers/platform_qnx.c`：`frontend_qnx_get_environment_settings()` 在构造默认路径后，若传入 `rarch_main_wrap*` 且存在 `<appdata>/data/q10-launch-request`，以 `O_NOFOLLOW` 打开、要求常规文件且 ≤2048 B，先 `unlink` 消费（失败则拒绝），严格解析三行：
  `version=1` / `core=<path>` / `content=<path>`。
- 路径校验：绝对规范路径、拒绝控制字符/`.`/`..`/重复或尾随 `/`；核心必须在 `<appdata>/data/cores/` 下且直接 `.so` 文件；内容必须在 `/accounts/1000/removable/sdcard/ROMS/`、`/accounts/1000/shared/misc/retroarch/content/` 或 `<user_path>/content/` 下；所有父目录逐级 `lstat` 必须为真实目录（拒绝符号链接父目录），最终文件必须为常规文件（拒绝符号链接/非常规）。
- 有效请求：设置 `wrap_args->touched/no_content/content_path/libretro_path`，由既有 `content_load_init_wrap()` 以等价 CLI `content + -L core` 路径加载；无效/缺失请求不加载并在日志记录警告；普通无请求菜单启动不变。
- `tests/qnx/platform_qnx/test_platform_qnx.c`：新增有效请求消费与路径映射、无请求、越界内容根、缺失文件、符号链接请求、符号链接父目录（内容与核心）拒绝回归；`run_host_regressions.sh` PASS。

### 3.2 `q10ctl` 新能力（1.5）

- **`q10ctl launch --content <device-path> [--core <name-or-path>]`**：
  - 校验 Host 侧路径（白名单内容根/核心目录、规范路径、拒绝 `..` 等）；要求 `Q10_PASSWORD`，缺失 exit 2 且不连接设备；要求 RetroArch 未运行；拒绝已存在启动请求/临时文件。
  - 以 stdin 原子写入 `<appdata>/data/q10-launch-request`（mode 0644，临时文件+`mv`，回读精确比对），调用一次 legacy Java 8 BarDeploy `-launchApp`（密码仅经 `Q10_PASSWORD` 环境进入 Java argv，输出对密码进行 `[REDACTED]`，不写日志/元数据），固定等待 4 s 后核对进程运行 + 请求已消费；生成 Host run 归档（`launch-request.txt`、`meta.json`、`SHA256SUMS`）。工具内不重试，不修改配置/列表/历史。
  - 注意：Host 侧路径校验为词法校验；设备侧 `platform_qnx.c` 为文件系统/父目录符号链接的权威校验。
- **`q10ctl click --x <px> --y <px> [--hold-ms 80]`**：通过既有 root Python/libscreen 输入上下文注入 `SCREEN_EVENT_MTOUCH_TOUCH(100)` → hold → `MTOUCH_RELEASE(102)`；属性顺序必须先 `TYPE` 再位置/尺寸数组；设置 `DEVICE_INDEX=10`、`TOUCH_ID=0`、`ORIENTATION=1`、`PRESSURE=1`、`TYPE=FINGER`、`POSITION(35)`、`SIZE(40)`、`SOURCE_POSITION(41)`、`SOURCE_SIZE(42)`、`SEQUENCE_ID`；`finally` 始终尝试 release；注入失败返回 1；每次追加 `out/logs/input-events.jsonl` 审计。坐标/触发完全由显式调用参数提供，工具不含游戏专用逻辑。
- `tools/deploy/test-q10ctl.py`：新增触摸脚本属性/顺序/坐标校验、click 命令注入/审计/越界拒绝、launch 白名单/请求格式/拒绝已运行/BarDeploy 失败不重试/密码脱敏/应用归档测试；更新旧“无设备写”断言为符合新边界的通用工具/写入边界断言。

## 4. Q10 真机验证

### 4.1 构建、安装与备份

- 首次构建（含一次性启动请求支持）：`./build.sh build` PASS；BAR `out/releases/build-20261226-121536/RetroArch-BB10-1.3.6.3-ES2-dev-g46bdaa0-dirty-20261226-121536.bar`，84,053,370 B，SHA256 `56f75e079e54f923ae58d796ac187dde035787733f9ba85f7981ec36b1e03eca`；`out/cores/RetroArch` `925774658/1857049`。安装命令被用户误触中断但日志已显示 `result::success`，随后只读核验 app/cores/config/history。
- 设备 appdata cores 同步：`vmrp 3432573327/311782`、`nano 220144093/2961669`；配置/历史未变。
- 审查修复父目录符号链接硬化后再次 `./build.sh build` PASS，最终 BAR `out/releases/build-20261226-125950/RetroArch-BB10-1.3.6.3-ES2-dev-g46bdaa0-dirty-20261226-125950.bar`，84,053,520 B，SHA256 `33e6836dd2fdfb2a88204505fc2d182757658a4ac2f7436ff1e1c9a350c3b182`；最终安装 `result::success`（`install-bar-phase1-final.log`），最终 app `1085141735/1857130`、appdata cores `vmrp 2154487334/311782`、`nano 220144093/2961669`，native assets cores 一致。最终加固版未重新启动游戏（限次），仅核验构建/安装/身份与数据不变。

### 4.2 直接启动尝试与结果

- **直接 exec 方法（未采用，共 2 次尝试后停止）**：
  - A1：`setuidgid apps`（UID 89）直接运行应用二进制 + `-L core content`，失败原因：权限/`--libretro` 不可见/配置不可读，日志 5,972 B 保存于 `.work/q10-phase0-followup/launch-A1-device.log`；分析：正常应用进程以 UID `101921000`、GID `10192`、补充组 `[1000,1005,1001,750]` 运行，UID 89 无共享路径权限。
  - A2：root 帮助脚本准备切到应用 UID/组并 exec，但 Python 3.2 stdin 脚本默认 ASCII 解码中文路径失败，未进入设备启动；按同启动方法最多 2 次约束停止该路径，转向应用正常启动 + 启动请求。
- **采用方法：正常 BB10 应用启动 + 一次性启动请求（`q10ctl launch`）**：
  - 基线正常 BarDeploy 启动主菜单（run `20261226T040632Z-q10-phase0-followup-normal-menu-b04458`，截图 SHA256 `4cd5ad10...`）确认应用框架/窗口正常。
  - **Launch #1**（`20261226T043153Z-q10-phase1-direct-launch-1-99cefb`）：`ok=true`、request consumed=true、PID `78684268`、新日志 `retroarch-20261226-123157-78684268.log`（4,377 B、cksum `4094559322`、SHA256 `62bb55cc...`）；日志包含 `Loading dynamic libretro core .../vmrp_libretro_qnx.so`、`GET_LOG_INTERFACE`、`正在加载内容文件 ...神兽传说.mrp`、`[VMRP] loaded ...`、`startVmrp: guest started`、GL/EGL 初始化。首张截图（`20261226T043213Z...` SHA256 `e68a4709...`）为**锁屏**：设备在离线构建/安装期间自动锁屏；停止自动操作并人工交接。
  - 用户手工解锁后：截图 `20261226T043825Z-q10-phase1-after-unlock-6c5854`（SHA256 `0cdc263b...`）显示主屏后台任务卡片中的游戏自身“是否开启声音?”提示；用户手工进入游戏前台。
  - 游戏前景截图 `20261226T044224Z-q10-phase1-game-foreground-b16c4b`（SHA256 `f474df89...`）显示《神兽传说》标题画面，红蓝通道正确（同时也完成 Phase 0 修复后游戏内颜色复核）。
  - 键盘输入：`q10ctl key --key shift` → 截图 `20261226T044253Z-q10-phase1-foreground-quick-menu-b18ff8`（SHA256 `10177a3f...`）显示 `主菜单 (VMRP 1.0)`；`key --key 0xF0BE`（F1）→ 截图 `20261226T044314Z-q10-phase1-foreground-game-after-9e767b`（SHA256 `29138ce3...`）回到游戏标题（显示“按任意键继续”），PID `78684268` 保持运行。
  - 异常停止：`kill -KILL 78684268` 后无 RetroArch 进程，日志目录未出现新 core dump（既有 core 文件时间/大小未变）。
  - **Launch #2 / 恢复轮 1**（`20261226T044344Z-q10-phase1-recovery-1-cedb60`）：`ok=true`、request consumed=true、PID `83042504`、新日志 `retroarch-20261226-124347-83042504.log`（4,377 B、cksum `2445104960`、SHA256 `4018aedb...`），日志同样确认 VMRP 加载/guest 启动；截图 `20261226T044402Z-q10-phase1-recovery-1-game-4a4b07`（SHA256 `8d50b7e5...`）显示游戏自身“是否开启声音? / 开启 / 关闭”提示界面。
  - 恢复会话键盘 `shift`/F1 再次验证（`20261226T044714Z...recovery-menu-diag` SHA256 `10177a3f...`；`20261226T044741Z...recovery-after-f1-dia` SHA256 `8d50b7e5...`）。
  - 恢复会话结束：`kill -TERM 83042504`；随即无 RetroArch 进程，无新 core dump。

### 4.3 触摸点击确认（通用 `click`）

- 在 recovery 会话游戏声音提示界面（截图 `8d50b7e5...`）执行显式测试点击（坐标为调用参数，仅本次任务测试值，不写入工具默认）：
  - 尝试 1：`--x 580 --y 695 --hold-ms 80`，旧属性仅 TYPE/TOUCH_ID/TOUCH_ORIENTATION/TOUCH_PRESSURE/TOUCH_TYPE/SOURCE_POSITION，rc=0 但截图仍为 `8d50b7e5...`（无界面变化）。
  - 尝试 2：`--x 580 --y 690 --hold-ms 500`，仍无变化（截图同 SHA）；分析对照 QNX Screen mtouch 注入样例，缺少 `DEVICE_INDEX/POSITION/SIZE/SOURCE_SIZE` 等属性。
  - 尝试 3：补齐属性后因代码将位置/尺寸数组设在 `TYPE` 之前，`screen_set_event_property_iv` 返回失败 rc=-1（未注入）；只读属性诊断确认各属性单独可设/可读。修复为先设 `TYPE` 再设数组。
  - 尝试 4（代码修复后）：`--x 580 --y 690 --hold-ms 300`；touch/release rc=0，`out/logs/input-events.jsonl` 审计写入；截图 `20261226T044911Z-q10-phase1-after-sound-off-click-74d3e3`（SHA256 `f474df89...`）变为游戏标题画面，提示已确认关闭。**实际设备 UI 变化验证通过**。
- 失败尝试/属性诊断证据：`.work/q10-phase0-followup/click-sound-off-1..4.json`、`after-click*-shot.json`、`touch-prop-diag.out`。没有 `q10ctl` 内置坐标或游戏名特化；坐标仅由测试命令显式传入。

### 4.4 用户数据与设备清理

- 测试后仅 `content_history.lpl` 因直接启动被更新为 `1584985914/8330`；已从设备备份恢复为 `1424324192/8330`（与备份/初始一致）；`retroarch.cfg`、`retroarch-core-options.cfg` 未变。
- `gsscs` 146 个文件：测试前快照、测试后清理、最终安装后复核均与 Phase 0 备份全一致（`pre-snapshot-saves.txt`、`device-cleanup-phase1.txt`、`final-device-state.txt`）。
- 最终设备状态（`final-device-state.txt`，SHA256 `ff83b219...`）：app `1085141735/1857130`、appdata/native assets cores `vmrp 2154487334/311782`、`nano 220144093/2961669`；无 `q10*`/phase1 临时文件；启动请求不存在；无 RetroArch 进程；camera 12；PPS `state:c:none`。设备 Phase 0 备份与 Host 备份保留。

## 5. 策略与文档更新（按用户授权）

用户明确要求当前任务授权自动点击/模拟按键确认等（仍遵循尝试次数与防无效循环），成功后更新 policy/操作限制/说明以尽量自动化真机测试，并特别要求工具不得为单一游戏特化。更新如下：

- `AGENTS.md` §6 / `docs/operations/AGENT-POLICY.md` §4/§11/§14：保留默认手工边界；新增当前任务明确授权下的有界 `q10ctl launch`/`key`/`click` 自动化规则、限次（同启动方法≤2 次且第二次需证据/修复、不同方法先分析前次证据、自动异常恢复≤2 轮）、锁屏/凭据/未知权限提示停止交接、系统 Allow 默认人工（仅明确授权且只读截图确认已知弹窗时有界确认）、BarDeploy `Q10_PASSWORD` legacy JVM argv 限制扩展说明、通用工具/禁止单游戏硬编码约束。
- `docs/operations/Q10-DEVICE-OPERATIONS.md`：新增直接启动一次性请求/白名单/通用性硬约束章节（§4）、系统授权例外边界（§5/6.1）、触摸点击 API/属性/顺序/真机结果/授权边界（§6.3）、工具表与真实能力/限制（§8，9 个命令）、运行时采集与独立自动化授权区分（§10）。
- `tools/deploy/README-q10ctl.md`：q10ctl 1.5 命令列表、`click`/`launch` 用法/实现/边界、设备端启动请求解析与父目录符号链接拒绝、密码处理、最新测试与 Phase 1 真机证据、通用工具无游戏特化说明。
- 独立只读 Reviewer（OpenCode `reviewer`，会话 `ses_d4f4b4311ffexyOAJa3yY5WpJA`）：
  - 首轮 **`NEEDS FIXES`**：无 `MUST_FIX`；3 项 `SHOULD_FIX`：① 启动白名单仅词法检查、未拒绝符号链接父目录；② `PROJECT-STATE.md` 旧边界仍声称禁止自动打开/自动弹窗并限制单次；③ `docs/INDEX.md` q10ctl 摘要未更新。
  - 主 Agent 修复：`platform_qnx.c` 新增逐级 `lstat` 父目录真实目录检查 + 内容/核心符号链接父目录回归测试；`PROJECT-STATE.md`、`docs/INDEX.md`、`README-q10ctl.md` 对齐新边界并说明 Host 词法/设备端权威检查。修复后运行 Host 回归/`test-q10ctl.py` 165/0、`selfcheck.sh` 59/0/1 skipped、`./build.sh check`/`test` PASS。
  - 定向复审 **`ACCEPTED WITH NOTES`**：3 项 `SHOULD_FIX` 全部解决，未发现新 `MUST_FIX`/`SHOULD_FIX`，确认工具保持游戏无关；定向复审 `NOT_VERIFIED`：未运行测试/设备操作、未独立复验 Q10 真机行为。首轮 `NOT_VERIFIED`：未独立复算截图/归档/完整 gsscs 前后对比/报告（当时未创建）。

## 6. 测试与构建证据

| 检查 | 结果 | 证据 |
|---|---|---|
| `python3 tools/deploy/test-q10ctl.py` | **PASS**：165 passed, 0 failed（含 click 属性顺序/审计、launch 路径/请求/拒绝运行/BarDeploy 失败不重试/密码脱敏/归档） | `.work/q10-phase0-followup/q10ctl-tests-final.log`（SHA256 `e91098a7...`） |
| `tools/deploy/selfcheck.sh` | **PASS**：59 passed, 0 failed, 1 skipped（已知并发 prune 限制） | `.work/q10-phase0-followup/selfcheck-final.log`（SHA256 `339b152e...`） |
| `projects/retroarch` host regressions | **PASS**（Assan/UBSan，含新平台启动请求/符号链接父目录回归） | `.work/q10-phase0-followup/ra-host-regressions-2.log`（SHA256 `ce5294f1...`） |
| `./build.sh check` | **PASS**：`ENV_CHECK=PASS`（含 `HOST_GATES_PASS`/`QNX_HOST_REGRESSIONS_PASS`） | `.work/q10-phase0-followup/build-check-final.log`（SHA256 `1a5e482a...`） |
| `./build.sh test` | **PASS**：`HOST_GATES_PASS`/`QNX_HOST_REGRESSIONS_PASS`/`BASIC_TESTS 19 passed, 0 failed` | `.work/q10-phase0-followup/build-test-final.log`（SHA256 `e1b34982...`） |
| `./build.sh build`（首次 + 审查修复后最终） | **PASS** | `.work/q10-phase0-followup/build-phase1.log`、`build-phase1-final.log` |
| Q10 安装（首次 + 最终） | **PASS**：`result::success`（首次日志因误触中断但已完成，后核验身份） | `install-bar-phase1.log`、`install-bar-phase1-final.log`（SHA256 `2eb96e5a...`） |

未测试/未验证项：
- 最终加固版（父目录符号链接拒绝）在 Q10 上的实际启动运行路径 `NOT TESTED`（仅 Host/QNX 构建与安装身份核验；前一次构建真机验证通过）。
- Java Core live-probe logger 真机、其他游戏/核心、MRP 正常退出回空 Quick Menu→backspace 在本次 Phase 1 未重跑（Phase 0 已记录）、系统 `screencapture` Allow 完整链路、锁屏密码自动解锁/自动凭据、性能/FPS benchmark、通用 benchmark/无界自动化框架均未执行。
- 触摸注入已实测屏幕坐标点击成功；未测试拖拽/多点/长按菜单滚动等扩展手势。

## 7. 进入下一阶段的条件

**结论：`PASS WITH ISSUES`，具备继续受控自动化真机测试的条件，但需满足：**

1. 已实现通用 `q10ctl click`（触摸点击）与 `q10ctl launch`（白名单一次性请求+BarDeploy 启动）并在 Q10 实际设备上验证直接加载《神兽传说》/`gsscs`、键盘菜单切换、触摸确认游戏提示及 SIGKILL 后恢复；后续扩展其他游戏/核心前须按任务明确授权并保持游戏无关的工具设计（坐标/流程不写入工具）。
2. 策略已允许在任务明确授权、截图确认已知界面、限次/审计前提下自动点击/按键确认；锁屏密码/凭据/未知权限请求仍须人工交接；系统 `screencapture` Allow 自动化未验证。
3. 最终加固 dev BAR 已安装并按最新源码构建；若需完成加固版运行时回归，需下一次任务在新的启动方法尝试预算内执行（当前任务同方法已达 2 次上限）。
4. 设备保持清理后的正常状态：无 RetroArch 进程、无临时请求、camera 12、PPS `state:c:none`、用户配置/历史/指定存档与备份一致；后续测试继续先备份用户数据并按需恢复。
