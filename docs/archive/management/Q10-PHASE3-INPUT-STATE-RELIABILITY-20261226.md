# Q10 Phase 3 — 输入自动化与运行时状态可靠性报告（2026-12-26）

> 独立维护任务报告；项目保持 `PROJECT-CLOSED / MAINTENANCE-ONLY`，不创建 M13，不修改 M11 正式基线/历史证据，不 push。当前权威状态见 [`../../../PROJECT-STATE.md`](../../../PROJECT-STATE.md)。本任务一次性完成三个工作包：**A 输入自动化能力**、**B MRP 退出状态归一化**、**C 代表性游戏兼容性验证**；另验证并固化无凭据锁屏上滑解锁（每锁屏事件最多 2 次尝试）。报告收尾追加用户明确授权的密码锁屏自动输入验证：键盘注入未到达锁屏密码输入路径，结论 **BLOCKED — MANUAL INPUT REQUIRED**；不将无凭据上滑解锁成功外推到密码锁屏。设备当前配置（用户确认；本次固化未执行 Q10 操作）：已改回图片解锁方式，自动锁定超时 1 小时。

## 1. 最终状态

**`PASS WITH ISSUES — INPUT AUTOMATION + EXIT NORMALIZATION + REPRESENTATIVE GAME COMPATIBILITY VERIFIED; PASSWORDLESS SWIPE UNLOCK VERIFIED; PASSWORD LOCK AUTO-UNLOCK BLOCKED — MANUAL INPUT REQUIRED`**

- **工作包 A：PASS（含已修复观察项与未独立实测项）**。`q10ctl` 1.7 共享有界触摸引擎 + `swipe`/`drag`/`multitouch` 命令、`click` 兼容；QNX keymap 补齐 `Tab`/`Escape`/`Minus`/`Equals`；Java 按钮默认文档/描述与代码/运行时一致；离线测试与 Q10 真机 fixture/按键回调验证完成。
- **工作包 B：PASS**。新增 pending main menu 归一化，MRP 退出、Java MIDlet 退出、其他核心（FCEUmm）关闭内容均由空 Quick Menu 旧行为改为直接落到主菜单；跨核心未发现回归。
- **工作包 C：PASS WITH ISSUES**。MRP《神兽传说》退出/键盘、MRP《愤怒的小鸟》菜单/教学点击、Java《Pac-Man》键盘/软键退出、Java《贪吃蛇3》点击/菜单/`Tab` 软左退出已验证；《愤怒的小鸟》游戏内拖拽尝试伴随 VMRP native ARM memory fault（游戏/内容级故障，未重试），Java 游戏级触摸仅证明点击响应而非精确坐标命中映射。核心指针/多点通路由 `multitouchdemo.jar` fixture 验证，**不将 fixture 结果当作游戏兼容性结论**。
- **无凭据锁屏上滑解锁：VERIFIED / ADOPTED（仅限无凭据上滑锁屏）**。Q10 锁屏初始为无密码上滑锁屏；两个锁屏事件各用 1 次 `q10ctl swipe` 上滑均成功解锁（`isDeviceLocked` 由 `passwordLocked`/`screenLocked` 变为 `notLocked`；研究授权最多 5 次，实际共 **2 次**、0 失败）。规范固化无凭据上滑解锁及 **每锁屏事件最多 2 次尝试**；需要密码/凭据、未知界面或真实系统安全确认仍需人工交接。
- **密码锁屏自动解锁：BLOCKED — MANUAL INPUT REQUIRED**。报告收尾阶段用户明确授权读取 `/tmp/opencode/q10-password` 并尝试自动输入密码；1 次完整密码提交（8 位数字 + Return）全部注入 rc=0，但界面无变化、状态保持 `passwordLocked`，证明当前 `screen_inject_event` 键盘注入路径未到达导航器锁屏密码输入路径。该尝试为用户授权、非越权；密码未写入仓库、日志、审计或报告。按用户要求停止，不再尝试密码注入、虚拟键盘或其他密码提交方式；无凭据上滑解锁结论不适用于密码锁屏。

## 2. 任务授权、基线、提交与构建

- 起始根仓库 `main` HEAD `ac327c4`，子仓库干净：`projects/retroarch` `bad00947c`、`projects/java` `186afcc1`、`projects/mrp` `bf66fce`。
- 本地提交（未 push）：
  - 根仓库 `4869d53` `feat(q10ctl): add bounded multi-touch gesture engine and commands`（`q10ctl` 1.7、208 项离线测试、README/Q10 规范/AGENTS/项目状态命令数更新）。
  - `projects/retroarch` `510de80ed` `fix(input): map QNX Tab Escape Minus and Equals keys`（keymap + 新 host 回归）。
  - `projects/retroarch` `c18ac95df` `fix(menu): normalize dummy-core content exit to main menu`（`menu_driver` pending main menu + `task_content` dummy core 路径）。
  - `projects/java` `53e4e95f` `docs(libretro): align Java button defaults with runtime mapping`。
  - 根仓库收尾提交：`dfe828e` `fix(q10ctl): keep measured duration alongside gesture duration`（设备期间发现 `duration_ms` 被 gesture movement duration 覆盖，新增 `gesture_duration_ms`，保留命令实测 `duration_ms`）、`9841fae` `docs: record Q10 Phase 3 input automation and state reliability`，以及最终文档/状态/报告固化提交（本报告最终版所在提交）。
- 收尾追加授权（用户明确授权）：在 Phase 3 收尾阶段读取 `/tmp/opencode/q10-password` 用于一次受控密码锁屏自动输入验证。密码仅经本地环境变量传给临时实验 helper，未写入仓库/日志/审计/报告；临时实验改动未提交并在收尾时回退，Phase 3 交付工具保持 `q10ctl` 1.7（208 项测试）。该用户授权尝试不作为越权操作记录，结论见 §6.2。
- 构建：初次 `./build.sh build` 因构建期间分阶段提交导致 `write-manifest` 检测版本变化失败（`build-20261226-161030`；二进制已生成但 manifest 未写）；在提交完成后重跑干净构建成功：`out/releases/build-20261226-161156/RetroArch-BB10-1.3.6.3-ES2-dev-g4869d53-20261226-161156.bar`（84,053,763 B，SHA256 `0ed0b031bfe23063779a9dd7846f0eb559543858d5639ee9e00416c4e7e4f860`）。
- `out/cores`：`RetroArch` cksum `3888707383/1857176` / SHA256 `8da32298...`；`vmrp_libretro_qnx.so` `430869504/311782` / SHA256 `0eb1d4e3...`；`nano_j2me_libretro_qnx.so` `1377884008/2961669` / SHA256 `c3f4d68a...`。
- 设备安装：`install-bar-136.sh` 返回 `result::success`；设备 `native/RetroArch` 与 appdata/native assets cores 均与 `out/cores` cksum/size 一致；同步 appdata `data/cores` 并保持 `apps:10192` 755。
- 初始测试前完整备份：`.work/q10-phase3/backup/retroarch-userdata-prephase3.tar`（20,244,480 B，SHA256 `30558924721045d6fb1cd102f633de0bfb257ec6a4824f87718e3ef0d449be5d`，457 条目）；`.work/q10-phase3/backup/pre-cksums.txt`（SHA256 `dc1ffd19a93779b91e0f68619c663d2841210829fde1bc710e0938ebc8d53358`，375 项 = 372 个 saves 文件 + 3 个配置/历史文件）。

## 3. 工作包 A：输入自动化能力

### 3.1 `q10ctl` 1.7 共享触摸引擎与命令

- **底层机制**：`TOUCH_SCRIPT` 接收有界事件列表 `{op:down|move|up, id, x, y, delay_ms}`，按验证过的属性顺序注入 `TYPE(100/101/102)` → `DEVICE_INDEX(10)`/`TOUCH_ID(touch_id)`/`TOUCH_ORIENTATION(1)`/`TOUCH_PRESSURE(1)`/`TOUCH_TYPE(0)`/`SEQUENCE_ID` → `POSITION`/`SIZE(5,5)`/`SOURCE_POSITION`/`SOURCE_SIZE`；事件异常/部分失败时在 `finally` 对仍处于 active 的 pointer 尝试释放（`down` 在调用前即登记，失败 down 也尝试清理；`up` 仅成功才移除）。
- **固定边界**：坐标 `0..4095`；最多 8 并发 pointer id；路径最多 16 路点；duration `0..5000 ms`（默认 300）；steps `1..32`（每路径段至少一步）；start/end hold `0..5000 ms`；最多 512 事件、总延迟 ≤15000 ms；helper 超时 30 s。参数非法退出码 2 且不连接设备。
- **命令接口**：
  - `click --x --y [--hold-ms]` 保持 `q10ctl/click-event/1`、默认 hold 80 ms。
  - `swipe (--from/--to | --path "x,y;x,y;...") [--duration-ms --steps --hold-ms --end-hold-ms]`：单指路径移动/滑动，沿段插值并精确落在端点。
  - `drag`：同上单指按下/长按/移动/结束保持/释放；`--hold-ms` 覆盖长按移动。
  - `multitouch --pointer ID:X,Y ... [--move ID:X,Y ...] [--duration-ms --steps --hold-ms --end-hold-ms]`：多指同时按下、可选独立目标线性移动、统一释放；无 `--move` 为静态多点保持。
  - 新命令写 `q10ctl/touch-event/1` 审计（含 `gesture`、points/pointers/targets、`gesture_duration_ms`、实测命令 `duration_ms`、逐事件 rc/seq）；`key` 新增 `minus`/`hyphen` (`0x2D`)、`equals`/`equal` (`0x3D`) 别名。
- **离线测试**：`python3 tools/deploy/test-q10ctl.py` **208 passed, 0 failed**；`sh tools/deploy/selfcheck.sh` **59 passed, 0 failed, 1 skipped**（既有并发 prune 限制）。测试覆盖事件构造/边界/路径/多点/插值/失败清理（真实生成 helper 在 fake ctypes/libscreen 下执行，含第二指针 down 失败后两 id 都清理、释放失败 fail-closed）、CLI 校验、审计、传输/helper 失败、click 兼容。
- **设备写入字段缺陷（已修复）**：设备真机多指调用发现结果/审计的 `duration_ms` 被手势参数覆盖（如 hold 3000 ms 被写成 300）；修复为 `duration_ms`=实测命令时长、`gesture_duration_ms`=移动时长，并补测试。

### 3.2 QNX keymap 与 Java 默认表

- `projects/retroarch/input/input_keymaps.c` `rarch_key_map_qnx` 新增 `KEYCODE_TAB→RETROK_TAB`、`KEYCODE_ESCAPE→RETROK_ESCAPE`、`KEYCODE_MINUS→RETROK_MINUS`、`KEYCODE_EQUAL→RETROK_EQUALS`。
- 新 Host 回归 `tests/qnx/input/test_qnx_keymap.c` + `keymap_mock/sys/keycodes.h`（键码值按 QNX SDK：F1–F12 为 `0xF0BE..0xF0C9`、字母为小写 ASCII，并断言 LUT 无重复 symbol）→ `QNX_KEYMAP_REGRESSION_PASS`；`run_host_regressions.sh` 全通过。
- Java 文档/描述校正：`projects/java/docs/libretro/nano_j2me.md`、`docs/LIBRETRO.md` 按钮默认表（A=5、B=SOFT_RIGHT、X=SOFT_LEFT、Y=STAR、L=9、R=3、Select=0、Start=5、L3=0、R3=POUND、L2=1、R2=7）与 Controllers 表；`nj_port_libretro.c` 输入描述标签同步；运行时默认数组未改。`check_libretro_option_docs.py` 通过（30 options documented）；上游快照 `docs/libretro/upstream/nano_j2me.md` 保持历史来源不动。

### 3.3 真机验证（fixture/按键回调）

- **触摸 pointer 生命周期（`multitouchdemo.jar` fixture，临时路径 `content/J2ME/p3-multitouchdemo.jar`，测试后删除）**：
  - 启动 run `20261226T083713Z-p3-mpt-launch3-37818a`，PID `178094330`，日志 `retroarch-20261226-163717-178094330.log`；初始 screenshot `5ea03690...`（`MPT events=0`）。
  - `click (270,360)` → `2e912b40...`：`MPT events=2`，白色准星位于点击坐标（canvas `80,160`）。
  - `swipe --path "270,360;360,300;450,360" --duration-ms 400 --steps 12` → `f1caad58...`：`MPT events=15`，准星落终点（canvas `160,160`），事件序列 down + 11 moves + up。
  - `drag --from 450,450 --to 270,450 --duration-ms 200 --steps 6 --hold-ms 600 --end-hold-ms 100` → `cba5fe75...`：`MPT events=23`，准星落 canvas `80,200`，长按后移动路径有效。
  - 静态双指 `multitouch --pointer 0:270,360 --pointer 1:450,360 --hold-ms 3000`（边保持边截图）→ `cbf2530b...`：保持期间 `MPT events=25`，红色 `id0 80,160` 与绿色 `id1 159,160` 双点同时显示，MIDP 准星归属 id0。
  - 双指移动 `multitouch --pointer 0:270,360 --pointer 1:450,360 --move 0:270,450 --move 1:450,270 --duration-ms 300 --steps 6 --hold-ms 150 --end-hold-ms 3000`（边保持边截图）→ `b079a1b9...`：`MPT events=41`，id0 移至 `80,199`、id1 移至 `159,120`（白色拖动环），两指独立坐标与 MOVE 生命周期正确。
  - 说明：fixture 证明 QNX 前端→libretro pointer_count/映射→Java core→MIDP/MultipointTouch 通路与坐标映射，**不代表具体游戏支持触摸**。
- **QNX keymap 核心回调（`devicedemo.jar` fixture，临时路径 `content/J2ME/p3-devicedemo.jar`，测试后删除）**：
  - 启动 run `20261226T083927Z-p3-devicedemo-launch-7b53ab`，PID `182665466`；日志 `retroarch-20261226-163932-182665466.log`。
  - `key q`（JOYPAD X→SOFT_LEFT 基线）与 `key tab`（QNX Tab→RETROK_TAB→Java keyboard→SOFT_LEFT）均产生 `[nano_j2me] KEY press -6 SOFTKEY1` / release。
  - `key y`（JOYPAD B→SOFT_RIGHT 基线）与 `key backspace` 均产生 `KEY press -7 SOFTKEY2` / release。
  - `key escape` 产生 `KEY press -8 -`（CLEAR -8；`getKeyName` 未定义 -8 名称显示 `-`）；同时触发当前配置 `input_exit_emulator = "escape"`，RetroArch 正常保存配置并退出/加载器卸载 core（config cksum 仍 `671725410/51449`）。此热键拦截是既有用户配置行为，列为兼容性注意事项。
  - `key minus`、`key equals` 注入返回 rc=0 且写审计；Java core 键盘回调未映射这两个键（无 MIDlet 事件），QNX LUT 映射由 Host 回归验证；MRP 游戏级 `*`/`#` 输入未单独验证。
  - 失败/观察：Escape 退出后循环继续向 home Assistant 注入了 `minus`/`equals`；随后用 `back`/home 点击退出 Assistant；未输入任何凭据。记录为操作观察，非工具失败。

## 4. 工作包 B：MRP/Java/其他核心退出状态归一化

### 4.1 根因与修复

- 生命周期证据：MRP 游戏退出 → `[VMRP] bridge: guest exit()` → `game exit requested` → `Environ SHUTDOWN` → `No content, starting dummy core.` → `[VMRP] unload/freeVmrp/deinit`；Java `MIDlet called notifyDestroyed()` → `Environ SHUTDOWN` → dummy core → unload/deinit。RetroArch 进程保持运行并因 dummy core 拉起菜单。
- 根因：从菜单加载内容时菜单栈保留了 `快捷菜单`（Content Settings）层；dummy core 加载后菜单在旧栈层渲染，而 dummy core 无内容项 → 空 Quick Menu（需 `backspace` 才回 Main Menu）。直接 CLI 启动可能无该层，但核心主动退出/关闭内容/重载配置都必须归一化。
- 最小修复（`projects/retroarch` `c18ac95df`）：
  - `menu_driver.h`/`menu_driver.c` 新增 `RARCH_MENU_CTL_IS/SET_PENDING_MAIN_MENU`（与 pending quick menu 互斥；DESTROY 清零）；ITERATE 处理 pending main menu：`menu_entries_flush_stack(NULL, MENU_SETTINGS)`、重置选择到 0、用 `menu_displaylist_ctl(DISPLAYLIST_MAIN_MENU/DISPLAYLIST_PROCESS)` 重建当前核心主菜单列表，再继续正常 iterate。
  - `tasks/task_content.c` 在成功处理 `CONTENT_MODE_LOAD_NOTHING_WITH_DUMMY_CORE` 时设置 pending main menu（覆盖核心 SHUTDOWN、`CMD_EVENT_UNLOAD_CORE`、`config_replace` 等 dummy core 路径）；普通内容加载仍按原逻辑设置 pending quick menu（互斥）。

### 4.2 真机回归（全部落到主菜单/对应状态，进程保持）

- **MRP《神兽传说》正常退出**：launch `20261226T084241Z-p3-mrp-launch-703989`，PID `187863290`，日志 `retroarch-20261226-164244-187863290.log`；经 `return` 声音提示 → 标题 `f474df89...` → `k` 主菜单 `34d6e559...` → 4×`z` 高亮“退出游戏” `cd9d2473...` → `k` 退出；截图 `1bbd3077...` 显示 **`主菜单 (VMRP 1.0)`**（加载核心/载入游戏内容...），非空 Quick Menu；`pidin` PID 保持运行；完整日志 `mrp-exit-full.log` 136–144 行确认 SHUTDOWN/dummy/unload/freeVmrp/deinit。之后 `escape` 触发 RetroArch 正常退出（`已保存新配置`，配置 cksum 不变）。
- **Java《Pac-Man》MIDlet 正常退出**：先尝试 `ROMS/J2ME/.../Pac-Man.jar` 启动失败（run `20261226T084456Z-p3-pacman-launch-c4e7f4`；日志 `cannot load local JAR`；只读核实该文件 mode 640 属 `1000:dev98`，app UID 不可读）；分析后改用可读内容副本 `content/J2ME/ETC/Pac-Man.jar` 成功（第 2 次启动，run `20261226T084545Z-p3-pacman-launch2-8bb597`，PID `196559098`）；语言界面 `return` → 声音提示 `9ea6a3b5...` → `y`（SOFT_RIGHT EXIT）→ 截图 `cdd5009c...` 为 **`主菜单 (nano_j2me 0.6.1)`**；日志 `pacman-exit-full.log` 317–323 行 `run ended: the MIDlet called notifyDestroyed()` / `Environ SHUTDOWN` / dummy core / unload/deinit。
- **Java《贪吃蛇3》`Tab` 软左退出**：launch `20261226T085731Z-p3-snake-launch-1f39b6`，PID `212340986`；`tab`（QNX LUT→RETROK_TAB→Java SOFT_LEFT）在主菜单触发 Exit → 截图 `cdd5009c...` 主菜单；日志 `snake-full.log` 331–336 行 notifyDestroyed/SHUTDOWN/dummy/unload。重复验证 Java 退出与 keymap 在游戏层的组合。
- **其他核心 FCEUmm《魂斗罗》关闭内容**：launch `20261226T084730Z-p3-fceumm-launch-3414a5`，PID `201023738`；`shift` 打开菜单（主菜单 FCEUmm）→ `return` 进快捷菜单 → 2×down + `return` 选择“关闭” → 截图 `511c7661...` 为 **`主菜单 (没有核心)`**（非空 Quick Menu）；进程保持；`fceumm-close-full.log` 174 行 `No content, starting dummy core.`；随后 `escape` 正常退出。
- 结论：三类路径（核心主动 SHUTDOWN、内容加载器关闭、其他核心 unload）均归一化到主菜单，未见跨核心回归；当前配置 `escape` 退出热键行为仍在（记录为已有配置交互）。

## 5. 工作包 C：代表性游戏兼容性扩展

| 游戏/核心 | 操作（工具参数显式） | 结果与证据 | 归类 |
|---|---|---|---|
| MRP《神兽传说》/ VMRP | `return` 声音、`k` 标题→主菜单、`z` 菜单、`k` 退出游戏 | 退出直达 `主菜单 (VMRP 1.0)`；截图 `8d50b7e5`→`f474df89`→`34d6e559`→`cd9d2473`→`1bbd3077`；日志见 §4.2 | 游戏键盘/退出 PASS；Phase 2 已验证 click 触摸 |
| MRP《愤怒的小鸟》/ VMRP | click 标题开始 (360,360)、关卡1 (385,200)、1-1 (480,118)、教学确认 (294,475)；2 次 drag 尝试 | 菜单→选关→关卡→教学→游戏内画面均 click 生效（截图 `ac5289ab`→`50ac6258`→`b37572a8`→`2d4a941b`→`3c957725`→`9311ad8a`）；游戏内 drag 后进程退出，日志 `[VMRP] audio: type 2 is not implemented`×4 后 `bridge: ARM run failed ... pc=002C445C ... fault=00000002: native ARM memory fault`（`angry-full.log`） | **游戏级点击 PASS；游戏内拖拽/触摸未验证（游戏/内容级 ARM fault，未重试；按游戏问题记录）** |
| Java《Pac-Man》/ nano_j2me | `return` 语言；`y` SOFT_RIGHT EXIT；启动失败→修正路径 | 声音提示 `9ea6a3b5`；退出截图 `cdd5009c` 主菜单；日志 notifyDestroyed/SHUTDOWN | 键盘/软键/退出 PASS；游戏级触摸未测 |
| Java《贪吃蛇3》/ nano_j2me | click (250,155) 主菜单；`y` 返回；`z`/`w` 菜单；`tab` 软左退出 | click 后打开 `Player name`（截图 `03008590`）；`y` 返回 `9cfd67d6`；`z` 高亮 `ecfc2fc6`；`w` 回 `9cfd67d6`；`tab` 后主菜单 `cdd5009c` + 日志 SHUTDOWN | 键盘/click 响应/软键退出 PASS；**click 显示为触发当前高亮项（New game→Player name）而非确认行坐标命中，坐标命中映射未证实** |
| Java fixture `multitouchdemo.jar` / nano_j2me | click/swipe path/drag hold/multitouch static+move | §3.3 全部 PASS（MPT events 2/15/23/25/41；双指独立坐标与移动） | **仅核心 pointer 通路/坐标映射/多点生命周期；不是游戏兼容性结论** |

- **能力边界区分**：VMRP/nano_j2me 核心键盘与经典/多指 pointer 通路已有 Q10 证据；具体游戏是否用触摸、是否按坐标命中/拖动取决于游戏自身（《贪吃蛇3》点击响应但命中语义不同；《愤怒的小鸟》菜单点击支持但游戏内拖拽遇游戏级 fault；《Pac-Man》仅验证键盘/软键）。未把 fixture 结果外推到游戏。

## 6. 锁屏解锁研究与结论

### 6.1 无凭据上滑解锁（VERIFIED / ADOPTED；仅限无凭据上滑锁屏）

- 起始设备锁屏（navigator `isDeviceLocked::passwordLocked`；锁屏时钟/相机画面；初始截图 `eaacf8d0...`）。在本次任务明确授权下尝试 1 次：`q10ctl swipe --from 360,620 --to 360,180 --duration-ms 350 --steps 12 --label p3-unlock1-swipe`（rc=0，14 事件，审计正常）；1 s 后截图 `2da69ac8...` 显示应用网格；navigator 状态转为 `isDeviceLocked::notLocked`。未输入任何密码/凭据；研究授权最多 5 次，实际使用 1 次。
- 研究结论：**仅就无凭据上滑锁屏而言，自动上滑解锁可行（VERIFIED / ADOPTED）**；该操作不涉及密码/凭据，不触发系统安全确认。若锁屏要求密码/凭据输入或出现未知界面，仍必须停止并人工交接；不得将该结论外推到密码锁屏。
- 规范固化（`Q10-DEVICE-OPERATIONS.md` §1.1/§1.2/§3.1/§4.1/§5/§7、`AGENTS.md` §6）：无凭据锁屏允许以显式参数的 `q10ctl swipe` 上滑尝试，**每锁屏事件最多 2 次尝试**（与其他行为限次一致）；第 2 次前必须有新证据/分析；2 次失败、密码/凭据界面、未知界面或真实系统安全确认 → 人工交接。该结论**不适用于密码锁屏**，不得外推为密码锁屏可自动解锁。
- 第二次（任务收尾时再次自动锁屏，`isDeviceLocked::screenLocked`）：按新规范再次单次上滑 `q10ctl swipe --from 360,620 --to 360,180 --duration-ms 350 --steps 12 --label p3-final-autounlock-swipe`（rc=0，14 事件，`gesture_duration_ms=350`，实测 `duration_ms=1913.3`）→ 截图 `abbeb3c4...` 显示解锁后的任务界面，navigator 转 `notLocked`；该锁屏事件 1 次成功，无失败重试；整个无凭据上滑研究总计 2 个锁屏事件、共 2 次成功尝试（0 失败，各 ≤2 上限；研究授权 5 次未用尽）。随后 home 点击（`f20fbd0c...`）保持 `notLocked`。
- 自动锁屏观察（Phase 3 测试期间）：Q10 空闲约 10 s 自动锁屏；app 前台测试期间保持 `notLocked`。

### 6.2 密码锁屏自动输入验证（BLOCKED — MANUAL INPUT REQUIRED）

- **授权与凭据边界**：用户后续明确授权从 `/tmp/opencode/q10-password` 获取锁屏密码，用于验证自动化解锁闭环。尝试属于用户明确授权，**不是越权操作**；密码仅通过本地环境变量传给临时实验 helper，不写入仓库、临时文件、日志、审计、报告或命令行明文输出。经本地扫描，密码未出现在 `out/logs/input-events.jsonl`、相关 JSON 或本报告；收尾时实验 helper 改动已回退，未纳入提交。
- **测试过程（按时间顺序；证据在 `.work/q10-phase3/p4-*.json` 与 `out/logs/test-runs/`）**：
  1. 用户关闭图片锁屏并确认需要密码后，只读状态为 `isDeviceLocked::passwordLocked`，截图 `out/logs/test-runs/20261226T092751Z-p4-password-lock-e0c670/screenshot.png`（SHA256 `944646ec...`，时钟锁屏）。
  2. 触摸导航（非密码提交）：`p4-pw1-swipe`（09:28:07Z，360,620→360,180，350 ms/12 steps）后进入暗色锁孔画面，截图 `9c6e978a...`，状态仍 `passwordLocked`；随后 `p4-pw2-swipe`（360,620→360,80）、`p4-pw3-edge-swipe`（360,710→360,10）、`p4-pw-click-padlock`（360,510）与 `p4-pw4-offscreen-swipe`（360,760→360,40）均未显示密码输入框或数字键盘，界面无变化（截图 `d757ecd8...`、`c2a0b1d5...`、`4a3c29b5...`）；状态保持 `passwordLocked`。
  3. 临时 `unlock` 实验（未提交）：`p4-auto-unlock1`（09:31:58Z）未设置 `Q10_PASSWORD`，仅完成 1 次 swipe 后因缺少密码环境变量失败（`password_used:false`，未输入任何密码；审计 `out/logs/input-events.jsonl` 第 162 行）；`p4-auto-unlock2`（09:32:15Z）在 `Q10_PASSWORD` 环境变量提供密码后执行 1 次 swipe + 顺序输入 8 位数字密码 + Return（helper 报告 9 次 down、9 次 up，共 18/18 事件 rc=0），但界面无变化、状态仍 `passwordLocked`（截图 `c2a0b1d5...`；审计 `out/logs/input-events.jsonl` 第 163 行，已抽取到 `.work/q10-phase3/p4-password-audit-excerpt.jsonl`）：schema `q10ctl/unlock-event/1`、`label=p4-auto-unlock2`、`ok=false`、`state_before/state_after_swipe/state_after=passwordLocked`、`password_used=true`、`password_input={ok:true,event_count:18,down_ok:9,up_ok:9}`；仅记录汇总计数，不记录密码字符/键符号。此为 **1 次完整密码提交**，失败后未重试。
  4. `p4-lock-key-probe`（09:34:08Z）单次按键 `a` 探针（未提交、不是密码）后截图 `1a77f3a6...` 无界面变化；确认键盘注入未产生可见输入。
  5. 诊断观察：曾向运行时 `/pps/services/automation/navigator/control` 写入一次只读意图查询 `msg::isPasswordScreenUp`，`output` 返回 `error=1`，未产生状态变化、未用于解锁，也未纳入工具。之后未再做任何密码提交尝试。
- **结论**：当前 root libscreen `screen_inject_event` 的 `SCREEN_EVENT_KEYBOARD` 路径只到达聚焦应用/窗口层，未到达导航器锁屏密码输入路径（无密码输入框/无输入变化，状态保持 `passwordLocked`）；**密码锁屏自动解锁暂不可行，标记为 `BLOCKED — MANUAL INPUT REQUIRED`**。按用户指示不再继续尝试密码注入、虚拟键盘或其他密码提交方式；后续需要密码时人工输入。仅发生 1 次完整密码提交（非多次猜测；BB10 默认 10 次错误密码清除风险未接近），未将无凭据上滑解锁的成功扩大解释为密码锁屏能力。
- **设备当前锁屏配置（用户确认；本次固化未执行 Q10 真机操作、未修改设备设置）**：已改回**图片解锁**方式；自动锁定超时设置为 **1 小时**。
- **后续优化方向（未授权、未实现）**：未来在获得明确任务授权后，可研究是否能通过合规的系统设置、测试流程或其他可靠方式减少自动锁定对长时间自动化测试的干扰。这只是后续优化方向，不代表已具备保持不锁定的能力，也不构成修改设备安全设置的授权。

## 7. 用户数据恢复与最终设备状态

- 测试后恢复并校验（`.work/q10-phase3/final-inventory.txt`、`final-device-state.txt`；以下为 Phase 3 数据恢复核验记录，后续锁屏测试未安装 BAR 或修改应用数据，本次固化未重新核验设备）：
  - 从备份恢复 `content_history.lpl` → `1424324192/8330`（测试期间变为 `3167119202/9245`）；`retroarch.cfg` 保持 `671725410/51449`（虽有正常退出保存但 cksum 不变）；`retroarch-core-options.cfg` 保持 `2923845768/2959`。
  - 删除本次测试产生的存档/目录：`saves/nano_j2me/pac-man/`、`saves/nano_j2me/贪吃蛇3/`、`saves/vmrp/game_cc02eccd.mrp`、`saves/vmrp/mythroad/game_cc02eccd.mrp`、`saves/vmrp/mythroad/gfkxn2/`、`saves/vmrp/mythroad/time.py.sys`；删除临时 fixture `content/J2ME/p3-multitouchdemo.jar`、`p3-devicedemo.jar`。
  - 最终 `saves` 372 个文件 cksum 与测试前 pre-cksums **100% 一致**（加 3 个配置/历史文件共 375 项；含 `gsscs` 146 文件、既有 Java/vmrp 存档；无新增/改动）。
  - 无 RetroArch 进程；无 `q10-launch-request`/临时请求；`camera` 12；PPS `state:c:none`；navigator `notLocked`（以上为后续锁屏密码测试前的核验值）；已安装 app/cores cksum 与 `out/cores` 一致。后续锁屏测试后用户已恢复设备锁屏配置为图片解锁 + 自动锁定 1 小时；本次收尾未重新执行设备状态/锁定状态核验。

## 8. 测试与构建证据

| 检查 | 结果 | 证据 |
|---|---|---|
| `python3 tools/deploy/test-q10ctl.py`（q10ctl 1.7，含 duration 字段修复） | **PASS**：208 passed, 0 failed | `.work/q10-phase3/q10ctl-tests-final.log` |
| `sh tools/deploy/selfcheck.sh` | **PASS**：59 passed, 0 failed, 1 skipped（既有并发 prune 限制） | `.work/q10-phase3/selfcheck-final.log` |
| RetroArch host regressions（含新 QNX keymap 测试，ASan/UBSan） | **PASS**：`QNX_INPUT_REGRESSION_PASS`、`QNX_KEYMAP_REGRESSION_PASS`、`QNX_HOST_REGRESSIONS_PASS` | `.work/q10-phase3/host-regressions.log` |
| `./build.sh check` / `./build.sh test`（最终） | **PASS**：`HOST_GATES_PASS`、`QNX_HOST_REGRESSIONS_PASS`、`BASIC_TESTS 19 passed, 0 failed` | `.work/q10-phase3/build-test-final.log` |
| `./build.sh build`（最终） | **PASS**：`build-20261226-161156`；BAR SHA256 `0ed0b031...` | `.work/q10-phase3/build-phase3-clean.log`、`build-identity.txt` |
| Q10 安装 BAR + core 同步 | **PASS**：`result::success`；app/core cksum 与 `out/cores` 一致 | `.work/q10-phase3/install-bar-phase3.log`、`post-install-synced.txt` |
| Q10 真机 A/B/C + 无凭据上滑解锁研究 | **PASS（含《愤怒的小鸟》游戏级 fault 与 Java 触摸边界，见 §5/§9）；无凭据上滑解锁仅限无凭据锁屏** | `.work/q10-phase3/*.json`、`device-logs/`、`out/logs/test-runs/`、`out/logs/input-events.jsonl` |
| Q10 密码锁屏自动输入验证（用户授权） | **BLOCKED — MANUAL INPUT REQUIRED**：1 次完整密码提交无效；未到达锁屏密码输入路径；已停止且未重试 | `.work/q10-phase3/p4-*`、`out/logs/test-runs/*p4-*`、`out/logs/input-events.jsonl:162-163` / `.work/q10-phase3/p4-password-audit-excerpt.jsonl`（审计无密码） |
| 数据恢复校验 | **PASS**：375 项（372 saves + 3 配置/历史）完全一致；最终设备状态核验 | `.work/q10-phase3/final-inventory.txt`、`final-device-state.txt` |
| Java 文档选项 gate | **PASS**：30 options documented | `python3 projects/java/tools/check_libretro_option_docs.py` |
| 收尾文档/状态固化检查（不操作 Q10） | **PASS**：链接/状态一致性/敏感信息本地扫描通过；q10ctl 208/0、selfcheck 59/0/1 skipped、`./build.sh test` PASS | `.work/q10-phase3/closure-*.log` |
| 独立审查（Phase 3 初版 + 收尾追加） | 见 §11 | Reviewer 会话 |

## 9. 失败尝试、限次与未测/遗留项

- **失败/观察记录**：
  - 锁屏期间（用户手动解锁前）两次 `launch` 进程加载内容成功但前台被锁屏覆盖（截图仍锁屏）；按规范未自动输入，停止并清理进程；得知锁屏为无凭据上滑后，在授权下 1 次上滑解锁成功（§6）。
  - Pac-Man 首次启动 `ROMS/J2ME/.../Pac-Man.jar` 失败（不可读权限），分析后改用可读 content 副本成功（§4.2），未盲目重试原路径。
  - `Escape` 测试触发既有 `input_exit_emulator="escape"` 正常退出；后续循环向 home Assistant 注入 `minus`/`equals`，已恢复界面；无凭据/安全影响；设备最终状态已核验。
  - MRP《愤怒的小鸟》游戏内拖拽实验期间出现 VMRP native ARM memory fault（日志显示 audio type 2 未实现警告后 fault）；按游戏级问题记录，未重复尝试，未修改 MRP 核心/游戏。游戏存档写入已恢复。
  - 初始构建因分阶段提交期间版本变化导致 manifest fail；提交后干净重建成功。
- **未测/受限/遗留**：
  - Java 游戏级触摸：仅 Snake3 点击响应（语义可能为触发当前高亮项），坐标命中/滑动/拖拽/多点游戏级支持未证实；核心 pointer 通路由 fixture 验证，不等同游戏支持。
  - MRP《愤怒的小鸟》游戏内拖拽/触摸因游戏级 ARM fault 未完成验证；其他 MRP/Java 游戏样本有限。
  - `minus`/`equals` 的 MRP 游戏级 `*`/`#` 行为未独立验证（Host LUT + 真机注入审计已过；Java 无此键映射）。
  - `Escape` 在当前设备配置绑定 `input_exit_emulator`，会触发 RetroArch 正常退出热键（已记录，不改配置）；`Tab` 已通过 QNX keymap 进入 Java 核心回调并触发游戏软左动作。
  - 无凭据上滑解锁仅覆盖无凭据上滑锁屏；本次 2 个锁屏事件各 1 次成功（共 2 次尝试、0 失败），每锁屏事件 2 次上限/第二次失败分析分支为规范约束，未在真机实演失败重试。
  - **密码锁屏自动解锁：BLOCKED — MANUAL INPUT REQUIRED**（§6.2；用户授权尝试 1 次完整密码提交失败；键盘注入未到达锁屏密码输入路径）；密码/凭据/真实系统安全确认仍需人工。按用户指示不再尝试密码注入、虚拟键盘或其他提交方式。
  - 设备当前锁屏配置（用户确认，非本次真机核验）：图片解锁 + 自动锁定超时 1 小时；长时间自动化测试的防锁定优化仅为后续可研究方向，当前无保持不锁定的能力，也不授权修改设备安全设置。
  - 未测：新 BAR 下其他 core/game 全矩阵、系统 `screencapture` Allow、性能/FPS 专项、M11 正式基线相关变更（明确保持不动）；后续未再做 Q10 现时锁定/进程状态核验（按任务边界不重复设备操作）。

## 10. 结论

工作包 A/B/C 的代码、工具、文档与真机验证闭环完成；输入自动化能力与退出状态归一化已验证并本地提交；用户数据恢复校验一致。锁屏解锁结论明确限定为：**无凭据上滑解锁已验证/已固化（每锁屏事件最多 2 次尝试），仅适用于无凭据上滑锁屏；密码锁屏自动解锁为 `BLOCKED — MANUAL INPUT REQUIRED`（用户授权的 1 次完整密码提交未到达密码输入路径，未再重试，密码未泄露）**。设备当前配置由用户确认为图片解锁 + 自动锁定超时 1 小时；防锁定优化仅为需未来明确授权的后续方向。遗留项均为游戏级支持/内容级故障/未测边界，已明确区分核心能力与游戏支持，不阻塞本阶段验收。

## 11. 独立审查记录（最终整合）

- **Phase 3 收尾追加审查（密码锁屏结论与文档/状态固化；独立只读 Reviewer 会话 `ses_d4e3fdc93ffesvkvJqviXkfjhi`）**：首轮结论 **`NEEDS FIXES`**（1 项 MUST_FIX）：报告 §6.2/§8 的密码提交审计证据引用缺少可读审计定位；随后已补充 `out/logs/input-events.jsonl` 第 162–163 行（`p4-auto-unlock1/2`）及安全摘录 `.work/q10-phase3/p4-password-audit-excerpt.jsonl`（SHA256 `0451b9590d9bf106a15ad3a5a4f2f9b610536516ddd0698b7157ce5b3085b235`，仅汇总元数据、无密码/键符号），并在报告 §6.2/§8 明确引用。定向复审结论：**`ACCEPTED WITH NOTES`**，此前 MUST_FIX 已解决；确认无凭据上滑解锁与密码锁屏 `BLOCKED — MANUAL INPUT REQUIRED` 区分清晰、用户授权尝试非越权且仅 1 次完整提交未重试、设备当前配置（图片解锁 + 自动锁定 1 小时）与未授权防锁定优化边界一致、工作包状态/提交/BAR 身份/375 项计数一致。Reviewer `NOT_VERIFIED`：未读取授权密码文件做内容比对、未独立重算摘录 SHA256、未检查完整 Git diff/全部截图与 JSON/未重跑测试或设备操作；本次固化未执行任何 Q10 真机操作。
- 独立只读 Reviewer（会话 `ses_d4e667ff8ffeWnfYAGvARRwsAU`）审查最终批次（`q10ctl` duration 字段修复、README、Q10 规范/AGENTS/AGENT-POLICY 自动解锁条款、本报告、PROJECT-STATE/INDEX、设备/构建/恢复证据文本），结论：**`ACCEPTED WITH NOTES`**（无 MUST_FIX；3 项 SHOULD_FIX）。
  - SHOULD_FIX 1（已修复）：`AGENTS.md` 摘要"无凭据上滑解锁失败"可能被读成首次失败即交接；已改为"连续失败 2 次"并保留 Q10 §5 先分析再第 2 次尝试的完整规则。
  - SHOULD_FIX 2（已修复）：报告/`PROJECT-STATE.md` 将 375 项清单称为"375 saves 文件"；已区分 **372 saves 文件 + 3 配置/历史文件 = 375 项**（备份/校验清单）；README/INDEX 同步。
  - SHOULD_FIX 3（已修复）：README 摘要仍泛称锁屏需人工交接；已区分需要密码/凭据的锁屏/未知界面人工交接与无凭据上滑解锁（§5、每锁屏事件最多 2 次）。
- Reviewer `NOT_VERIFIED`：未独立检查最终 git diff/status、未逐项重算 375 项校验清单、未检查全部截图/命令 JSON，也未重跑测试/构建/设备操作（上述设备、测试、构建结论依据主 Agent 提供的证据文件与记录）。
- 此前源码审查记录：q10ctl 触摸引擎首轮 `NEEDS FIXES`（失败 down 漏清理）→ 修复并补真实 helper 故障注入测试 → `ACCEPTED WITH NOTES`；RetroArch keymap 首轮 `SHOULD_FIX`（mock F8/F9 与 Backspace/Tab 键码别名）→ 修复并加 LUT 唯一性断言 → `ACCEPTED WITH NOTES`；Java 文档/描述 `ACCEPTED`。
