# Q10 Phase 2 规范整合与游戏输入兼容性验证报告（2026-12-26）

> 独立维护任务报告；项目保持 `PROJECT-CLOSED / MAINTENANCE-ONLY`，不创建 M13，不修改 M11 正式基线/历史报告，不 push。当前权威状态见 [`../../../PROJECT-STATE.md`](../../../PROJECT-STATE.md)。本报告记录两个阶段的闭环：
> - **Part 1**：按 Phase 0/1 真机结果整合并精简治理/Q10 规范，建立任务授权内的权限分级，放宽过时限制（root libscreen 截图不再要求系统 Allow、直接启动成为标准启动方式、取消逐命令开发者/root 权限门槛），同时保留用户数据保护、审计、限次与异常停止；
> - **Part 2**：确认 MRP 与 Java 核心输入实现/键位映射，在 Q10 真机以 Q10 键盘模拟为主、触摸为辅助验证方向/确认/取消/功能键，处理直接相关遗留项（最终加固构建运行时验证、Java live-probe logger 真机验证、Java 触摸指针前端缺陷修复与真机 fixture 验证）。

## 1. 任务范围与最终状态

**最终状态：`PASS WITH ISSUES — POLICY CONSOLIDATED; MRP INPUT VERIFIED; JAVA KEYBOARD + LOGGER + POINTER PATH VERIFIED; JAVA GAME-LEVEL TOUCH LIMITED`**

- **规范/权限整合（Part 1）：PASS**。提交 `4d3a700`；独立审查首轮 `NEEDS FIXES`（1 MUST_FIX：真实系统安全确认不得自动确认；2 SHOULD_FIX：`install-bar-136.sh` 仅安装、README 悬空 Phase 2 引用），全部修复后复审 `ACCEPTED WITH NOTES`（仅 1 项措辞可选已修）。
- **MRP 核心游戏输入：PASS**。直接在 Q10 用新构建启动《神兽传说》，验证方向（w/z/a/d 菜单与游戏内四向）、确认（Return、k）、取消（y）、功能键（q 打开游戏系统菜单、shift/F1 开关 RetroArch 菜单）与触摸（点击菜单按钮返回游戏）。
- **Java 核心游戏输入：PASS（键盘/按键），触摸核心通路 PASS（fixture），游戏级触摸受限**。`植物大战僵尸_240x320_中文版`、`贪吃蛇3`、`Pac-Man` 验证了启动、方向、确认、取消/软键、数字功能键、RetroArch 菜单热键；`多触点/指针`通路通过项目现有 `multitouchdemo.jar` fixture 在真机验证（点击后 `MPT events=2`，准星位于点击坐标 `(360,360)`）。
- **新发现的输入兼容性缺陷已修复**：RetroArch QNX `qnx_input` 未实现 `RETRO_DEVICE_ID_POINTER_COUNT`（Java core 读取为 0，导致 Java 触摸完全不可用）、按原始 slot 索引而非 `touch_map` 取指针、`MTOUCH_MOVE` 只扫描 `pointer_count` 个 slot 导致非连续释放后拖动丢失；`projects/retroarch` 提交 `bad00947c`，Host ASan/UBSan 回归与 Q10 构建/真机 fixture 验证 PASS。
- **直接相关遗留项**：
  - 最终加固构建运行时启动：旧 `build-20261226-125950` 的加固解析路径未重跑；本任务重新构建安装 `build-20261226-134618`（含加固 + 指针修复），成功 `q10ctl launch` 加载 MRP 与 Java 内容并完成上述测试（**PASS，新构建取代旧构建**）。
  - Java live-probe logger 真机：`[nano_j2me] ...` 日志已进入 `<appdata>/logs/retroarch-*.log` 持久文件（**PASS**）。
- **工具通用性**：`q10ctl` 1.6 未加入任何游戏专用路径/坐标/序列；Q10 操作全部通过显式 `launch --content/--core`、`key --key`、`click --x/--y` 参数与审计完成。

## 2. 授权、基线、构建与提交

- 任务开始根仓库 `main` HEAD `98e82f6`，工作区干净；`projects/retroarch` `bb10-adapt` HEAD `8e2122538`、`projects/java` `bb10-clean` `186afcc1`、`projects/mrp` `bb10-clean` `bf66fce` 均干净。
- 本任务本地提交（未 push，M11 正式 BAR 未改）：
  - 根仓库 `4d3a700` `docs: consolidate Q10 operational policy and permissions`（Part 1；`q10ctl` 1.6 元数据/文档、AGENTS/PROJECT-STATE/INDEX/AGENT-POLICY/Q10-DEVICE-OPERATIONS/README/BUILD-AND-VALIDATION）。
  - `projects/retroarch` `bad00947c` `fix(qnx): deliver pointer count and mapped touch indices`（`input/drivers/qnx_input.c`、`tests/qnx/input/test_qnx_input.c`）。
  - 本报告及最终状态/索引/README 更新随最终文档批次本地提交。
- 新 dev 构建：`./build.sh build` PASS，输出 `out/releases/build-20261226-134618/RetroArch-BB10-1.3.6.3-ES2-dev-g4d3a700-20261226-134618.bar`（84,053,482 B，SHA256 `d4dcea1228e530b4be1f2063105e48d29200a888b26a39394274d0fa3709c886`）；`out/cores/RetroArch` cksum `3575219213/1857130` / SHA256 `2281d3e3...`；`vmrp_libretro_qnx.so` cksum `4109155288/311782` / SHA256 `80bad63e...`；`nano_j2me_libretro_qnx.so` cksum `220144093/2961669` / SHA256 `b1006f88...`。
- Q10 安装/同步（经授权必要设备操作）：`install-bar-136.sh` 返回 `result::success`，安装后 app `native/RetroArch` cksum `3575219213/1857130`；appdata `vmrp` 同步为 `4109155288/311782`、`nano` 保持 `220144093/2961669`；native assets cores 一致；旧 BAR `build-20261226-121536` 与 `build-20261226-125950` 及其 cores 保留在 `out/`。

## 3. 输入实现与键位映射确认（源码事实）

### 3.1 RetroArch Q10 前端键位与事件

- `projects/retroarch/input/drivers/qnx_input.c`：键盘事件读取 `KEY_FLAGS`/`KEY_CAP`/`KEY_MODIFIERS`，`input_keymaps_translate_keysym_to_rk(cap)` 转换为 RETROK；触摸事件 `MTOUCH_TOUCH/RELEASE/MOVE` 维护 `pointer[]`/`touch_map[]`/`pointer_count`；`qnx_input_state` 提供 `JOYPAD`、`KEYBOARD`、`POINTER`。
- `projects/retroarch/input/input_keymaps.c` `rarch_key_map_qnx`：映射字母、数字（`KEYCODE_ZERO..NINE`）、方向、Return、Backspace、F1–F12、Shift/Ctrl/Alt、Home/End/PgUp/PgDn、Menu、`$` 等；**不含** `KEYCODE_ESCAPE`、`KEYCODE_TAB`、`KEYCODE_MINUS`、`KEYCODE_EQUALS`（因此经 `q10ctl key` 注入 `escape`/`tab` 等 cap 时，RetroArch 转为 `RETROK_UNKNOWN`，走键盘回调的 core 可能收不到这些键；`key` 注入仍会写入审计）。
- 设备 `retroarch.cfg`（`671725410/51449`，只读核实）：`input_driver=qnx_input`、`input_joypad_driver=qnx`、`input_player1_*` 映射为 `w=up, z=down, a=left, d=right, k=A, y=B, q=X, m=Y, l=L, o=R, u=L2, j=R2, n=L3, $=R3, rshift=START, i=SELECT`；`input_menu_toggle="shift"`；`input_remap_binds_enable="true"`、`input_remap_ids` 默认为绑定 identity。
- `tools/deploy/q10ctl` 1.6：`key` 支持字母/数字/return/backspace/arrows/home/menu/send/end/back/volume/... 及 `0xHEX`；设置 `KEY_CAP`/`KEY_SYM`/`KEY_FLAGS`；`click` 注入单指 MTOUCH down/up。Q10 实体键盘无方向键，测试使用 `w/z/a/d` 经 JOYPAD 路径及可注入的方向键组。

### 3.2 MRP / VMRP core（`projects/mrp/frontends/libretro/libretro.c`）

- JOYPAD：`UP/DOWN/LEFT/RIGHT -> MR_KEY_UP/DOWN/LEFT/RIGHT`；`A -> MR_KEY_5`；`B -> MR_KEY_SOFTRIGHT`；`X -> MR_KEY_SOFTLEFT`；`Y -> MR_KEY_STAR`；`L/R/L2/R2/L3/R3 -> 9/3/1/7/0/#`；`START -> MR_KEY_SEND`；`SELECT -> MR_KEY_POWER`。
- 直接键盘：箭头 -> 方向；Return -> `MR_KEY_SELECT`；数字 0–9 -> 数字；`-`/`=` -> `*`/`#`；Tab -> `MR_KEY_SEND`；Escape -> `MR_KEY_POWER`（其中 Tab/Escape/Minus/Equals 受 QNX keymap LUT 缺失限制，见 3.1）。
- 指针：`RETRO_DEVICE_POINTER` 的 X/Y/pressed 转为 `MR_MOUSE_DOWN/MOVE/UP`（经典指针 API，不依赖 `POINTER_COUNT`）。

### 3.3 Java / nano_j2me core（`projects/java/src/port/libretro/nj_port_libretro.c`）

- 键盘回调（`SET_KEYBOARD_CALLBACK`）：数字与 keypad 0–9 -> J2ME 0–9；`*`/`#` -> STAR/POUND；Return/Space -> `FIRE`；箭头 -> 方向；Backspace -> `SOFT_RIGHT`；Tab -> `SOFT_LEFT`；Escape -> `CLEAR`（Tab/Escape 同样受 QNX LUT 限制）。
- JOYPAD 实际默认（源码 `lr_button_default` 与真机日志一致）：D-pad 固定方向；`A=5, B=SOFT_RIGHT, X=SOFT_LEFT, Y=STAR, L=9, R=3, Select=0, Start=5, L3=0, R3=POUND, L2=1, R2=7`。**注意**：`projects/java/docs/libretro/nano_j2me.md` 表格仍列出 `A=FIRE, Y=CLEAR, L=GAME_A, R=GAME_B` 等旧默认，属于文档与当前代码/设备运行值不一致；本任务未修改 Java 源码/文档（非输入兼容修复必需），列为文档遗留项。
- 指针：`lr_read_pointer` 读取 `RETRO_DEVICE_ID_POINTER_COUNT`（Java 自带较新 `libretro.h` 定义为 3），再按逻辑索引读取 X/Y/pressed；这暴露了 RetroArch QNX 前端的指针缺陷（§5.1）。

## 4. Q10 真机验证

### 4.1 通用流程与备份

- 任务测试前只读备份（Host）：`.work/q10-phase2/backup/retroarch-userdata-prephase2.tar`（SHA256 `e321416d...`，包含 `retroarch.cfg`、`retroarch-core-options.cfg`、`content_history.lpl` 与完整 `saves/`，455 个条目）及 `.work/q10-phase2/backup/pre-cksums.txt`（SHA256 `dc1ffd19...`，375 个文件 cksum 清单）。
- 所有启动使用 `q10ctl launch`（显式 `Q10_PASSWORD` 环境变量，输出脱敏），所有输入使用 `q10ctl key`/`click`（每次写 `out/logs/input-events.jsonl`），所有截图使用 root libscreen `q10ctl screenshot`（不触发系统 Allow），全部归档在 `out/logs/test-runs/` 与 `.work/q10-phase2/`。
- 旧构建首测：`20261226T054134Z-p2-mrp-launch-d2a9a2`（PID `101994696`）启动并加载《神兽传说》，但随后设备屏幕进入休眠/冻结（连续截图返回 13:41 输入前的旧主屏画面、注入无效果）；未尝试解锁/绕过，停止该会话等待屏幕恢复。安装新构建后设备屏幕为活动应用网格（14:29），后续测试全部在新构建上完成。

### 4.2 MRP（《神兽传说》）

启动：`q10ctl launch --content /accounts/1000/removable/sdcard/ROMS/Mrp/角色扮演/神兽传说.mrp`，run `20261226T062954Z-p2-mrp-launch2-f1daf5`（PID `112562426`，日志 `retroarch-20261226-142959-112562426.log` 4,377 B，确认 VMRP 加载/guest started/请求消费）。

| 项目 | 输入 | 实际结果与证据（run/截图 SHA） |
|---|---|---|
| 声音提示确认 | `return` | 声音提示 `8d50b7e5...` → 标题画面 `f474df89...`（`20261226T063011Z-p2-mrp01-470fa2` → `20261226T063024Z-p2-mrp02-after-return-501942`） |
| 标题进入主菜单 | `k` (JOYPAD A→5) | 标题 → 主菜单（开始游戏/游戏选项/游戏帮助/关于/退出游戏）`34d6e559...` |
| 菜单方向 | `z` 下 / `w` 上 | 高亮 `开始游戏` → `游戏选项` → `开始游戏`（`20261226T063054Z...`、`20261226T063108Z...`） |
| 确认/取消 | `k` 进入，`y`(JOYPAD B→SOFTRIGHT) 返回 | `开始游戏` → 继续/新游戏对话框 `7e7c915e...`；`y` 返回主菜单 `34d6e559...` |
| 选项切换/返回 | `z`+`k` 进入选项，`k` 切换声音，`y` 返回 | 游戏选项屏幕 `aa221b29...`，`k` 声音关→开 `648b0ce4...`，再 `k` 关、`y` 返回 `1cab18a5...` |
| 继续游戏 | `return` (→SELECT) | 继续游戏对话框 → 游戏内地图 `1d1495d3...`（角色位于草地/存档加载） |
| 游戏内四向 | `a`左、`z`下、`w`上、`d`右 | 角色移动/朝向变化：`ca921e78...`→`7ca506e0...`→`f7ec2be1...`；`d` 在另一场景中右移（run `20261226T063520Z-p2-mrp21-after-d2-a95140`，SHA256 `ae7aa5bd...`；期间一次 `d` 触发游戏内大地图界面 `6830c541...`，`k` 返回新场景后复测右移成功） |
| 功能键 | `q`(JOYPAD X→SOFTLEFT) | 游戏内打开系统菜单（状态/装备/道具/材料/任务/系统/图鉴、继续/保存/帮助/设置/回主菜单）`472dc17c...` |
| RetroArch 菜单 | `shift` 开 / `0xF0BE`(F1) 关 | 开菜单 `10177a3f...`，关闭回游戏（`b73dd791...`） |
| 触摸辅助 | `click --x 360 --y 155 --hold-ms 100` | 在游戏系统菜单点“继续游戏”按钮（截图 `96367e30...`）→ 返回游戏画面；touch/release rc=0，审计写入 |

### 4.3 Java（植物大战僵尸 / 贪吃蛇3 / Pac-Man）

- **植物大战僵尸_240x320_中文版**（run `20261226T063734Z-p2-java-launch-7e9e20`，PID `119259386`，日志 `retroarch-20261226-143739-119259386.log`）：
  - Java live logger 确认写入持久日志（`[nano_j2me]` 行含 load/选项/heap/font/running/reanim 等）；启动画面 `891894cb...`（声音提示）→ `return`(FIRE) 进入主菜单 `47dd0ba0...`；`k`(JOYPAD A→5) 选择“冒险模式”→ 加载画面 `54dd20ce...` → 关卡 1-1；数字 `0` 打开商店 `ed1e4004...`。
  - 该游戏主菜单/商店中 `z/d/a/左方向` 未观察到选中变化；`y`、`backspace`、`0`、`q`、两次 `click` 对商店界面未产生可见变化（改变后截图仍 `ed1e4004...`）；不作为核心能力结论，归为游戏级交互/支持未确认（见 §9）。
- **贪吃蛇3**（run `20261226T065028Z-p2-java-snake-launch-2e4055`，PID `125882618`，日志 14,849 B）：菜单 `z` 下移动高亮 `9cfd67d6...`→`ecfc2fc6...`→`a08afd8d...`（High scores→Settings），`w` 返回 `9cfd67d6...`；`y` 在 Player name 屏幕返回主菜单（取消/Back）；`q` 在 Player name 触发 SOFT_LEFT 界面变化（`17754718...`）、在菜单触发软左“Exit”返回 RetroArch 菜单（`cdd5009c...`）；`k` 在菜单无效果而 `return`(FIRE) 进入 Player name（游戏选择键差异，见 §6）。
- **Pac-Man**（`content/J2ME/ETC/Pac-Man.jar`，run `20261226T070037Z-p2-java-pacman-launch3-131129`，PID `138039546`，日志 12,492+ B）：`return` 选择语言 → 声音提示；`q`(SOFT_LEFT SELECT) 接受默认并进入 Game Menu（`ed39ce4e...`）→ 1 PLAYER GAME（`f1bdec33...`）→ 迷宫开始（`934f2017...`）；游戏内 `d` 右移（`60395dbb...` Pac-Man 由左向右移动并吃豆、分数增加）、`w` 上移（`f47eecc8...` 至左上区域）、`z` 下移（`80f1d9ce...` 至底部）、`d` 后 `a` 左移回到起始位置（`240e48e0...`）；`y`(SOFT_RIGHT) 在声音提示触发 EXIT 返回 RetroArch 菜单（`cdd5009c...`）；标题界面 `k`（JOYPAD A→5）等价“中心键”开始（开始提示 → Game Mode）；`shift` 打开 RetroArch 菜单（`ef25cd82...`），`F1` 返回游戏标题（`292038c0...`）。
- 失败尝试记录：Pac-Man 首次 `launch` 使用不存在路径 `ROMS/J2ME/休闲益智/Pac-Man.jar`，`q10ctl launch` 返回 `ok=false`（run `20261226T065829Z-p2-java-pacman-launch-44c9eb`，日志 `[nano_j2me] cannot load local JAR or JAD`），确认设备实际文件在 `content/J2ME/ETC/Pac-Man.jar` 后以修正路径重试成功（非盲目重试）。

### 4.4 Java 指针/多点触控通路设备 fixture 验证

- 临时上传项目现有 fixture `projects/java/tests/fixtures/multitouchdemo.jar`（SHA256 `941d99bd...`，3,016 B）到 `/accounts/1000/shared/misc/retroarch/content/J2ME/p2-multitouchdemo.jar`（测试后删除），用 `q10ctl launch --core nano_j2me_libretro_qnx.so` 启动（run `20261226T070814Z-p2-java-mpt-launch-a1f009`，PID `144208122`，日志 `retroarch-20261226-150820-144208122.log`）。
- 启动后截图 `20261226T070835Z-p2-mpt01-6b04a5` 显示 `MPT events=0`；执行 `q10ctl click --x 360 --y 360 --hold-ms 150`（touch/release rc=0）；随后截图 `20261226T070855Z-p2-mpt02-after-click-c8cd83` 显示 `MPT events=2` 且白色准星位于点击坐标 `(360,360)`；日志确认 `MPT ready=true`。证明修复后的 QNX 前端已向 Java core/游戏交付指针计数与坐标（单指；多指注入不由 `q10ctl click` 提供）。

## 5. 发现、修复与审查

### 5.1 RetroArch QNX 触摸/指针修复（`projects/retroarch` `bad00947c`）

- 根因证据：Java core 使用 `RETRO_DEVICE_ID_POINTER_COUNT` 查询活动手指数；`projects/retroarch/input/drivers/qnx_input.c` 原先仅处理 X/Y/PRESSED，id=3 落入 default 返回 0 → Java `lr_read_pointer` 认为无触摸；`qnx_pointer_input_state` 用原始 `pointer[idx]` 而非 `touch_map[idx]`，释放低 slot 后逻辑索引错配；`MTOUCH_MOVE` 仅遍历 `pointer_count` 个 slot，非连续释放后无法更新仍在按下的手指。
- 修改：本地 fallback `RETRO_DEVICE_ID_POINTER_COUNT=3`（兼容旧 `libretro.h`）；`qnx_input_state` 对 `POINTER`/`POINTER_SCREEN` 的 count 查询返回 `pointer_count`；`qnx_pointer_input_state` 经 `touch_map[idx]` 映射并做 idx/slot 越界与负值保护；`MTOUCH_MOVE` 遍历 `MAX_TOUCH`。
- 回归：`tests/qnx/input/test_qnx_input.c` 新增 count/空闲=0、双指索引 0/1 的 X/Y/PRESSED、先释放 slot0 后逻辑索引 0 仍指向存活手指、非连续 slot 上 MOVE 更新、释放后归零等断言。
- 验证：`sh tests/qnx/run_host_regressions.sh` PASS（ASan/UBSan；`.work/q10-phase2/ra-host-regressions-pointer2.log`）；QNX 构建/安装 PASS；真机 `multitouchdemo` fixture PASS（§4.4）。
- 独立只读 Reviewer（复用会话 `ses_d4f2415aaffevg2f35KfSMVaWy`）审查源码 diff：**`ACCEPTED WITH NOTES`**，无 MUST_FIX/SHOULD_FIX；唯一 OPTIONAL 建议（双指同时活动时断言逻辑索引 1 的 X/Y/PRESSED）已采纳并重跑回归；NOT_VERIFIED：其只读审查未运行构建/设备，QNX 构建与真机由主 Agent 验证。

### 5.2 文档遗留/观察

- `q10ctl` 1.6：Part 1 更新版本与元数据；无功能性代码改动在 Phase 2 之后。
- Java 文档 `nano_j2me.md` 的按钮默认表与代码/设备运行值不一致（§3.3）；未改 Java 源或文档，列为后续文档维护项（不影响当前验证事实，以运行日志/代码为准）。
- 设备首测期间屏幕休眠产生旧帧；未尝试解锁或输入锁屏密码，待屏幕恢复后继续；无用户数据/系统安全操作。
- 系统 `screencapture` Allow 完整链路仍未测试；本任务均使用 root libscreen 截图，不需要 Allow。

## 6. 核心能力 vs 游戏支持 vs q10ctl 自动化能力

| 层面 | 结论 |
|---|---|
| MRP core 输入能力 | JOYPAD/键盘/经典指针路径完整；Q10 上方向/确认/取消/软左右键/RetroArch 热键/触摸均有真机证据 |
| MRP 游戏（《神兽传说》）支持 | 接受 `return`/`k`/`y`/`q`/`w z a d`/触摸点按；不同界面使用不同键（如 `k` 切选项、`y` 返回、`q` 系统菜单） |
| Java core 输入能力 | 键盘回调（Return/Space=Fire、箭头、数字、Backspace=SOFT_RIGHT、Tab=SOFT_LEFT、Escape=CLEAR 等）；JOYPAD 默认按键与数字键；修复后指针计数与映射可用（fixture 验证） |
| Java 游戏支持差异 | Snake：`return` 确认、`z/w` 菜单、`y` 返回，`k` 无效果；PvZ：`return` 确认/`k` 选模式/`0` 开商店，但商店界面方向/点击无可见变化；Pac-Man：`q`(SOFT_LEFT) 为 SELECT、`y`(SOFT_RIGHT) 为 EXIT、`k`(5) 中心键、`w/a/z/d` 方向移动有效，`return` 选择菜单 |
| q10ctl 自动化能力 | `launch` 直接加载 MRP/Java 内容；`key` 命名键/HEX/组合键注入；`click` 单指触摸注入；root 截图与审计；不支持 swipe/drag/多点注入（属工具限制） |

## 7. 用户数据保护与最终设备状态

- 测试后恢复：
  - `content_history.lpl` 从备份恢复为 `1424324192/8330`（测试期间 RetroArch 自动更新为 `4044406645/8883`）；
  - 删除本任务游戏新建的 `saves/nano_j2me/pac-man/` 与 `saves/nano_j2me/贪吃蛇3/`（测试前 manifest 无这些文件，均由本任务测试创建）；
  - 删除临时 fixture `/accounts/1000/shared/misc/retroarch/content/J2ME/p2-multitouchdemo.jar`（测试前不存在）；
  - `retroarch.cfg` 保持 `671725410/51449`；`retroarch-core-options.cfg` 保持 `2923845768/2959`；未修改设备系统/安全设置或既有备份。
- 最终校验（`.work/q10-phase2/final-device-state.txt` / `final-inventory.txt`）：saves 375 个文件 cksum 与测试前 100% 一致（含 MRP `gsscs` 146 文件与原 Java 存档）；无 RetroArch 进程；无 `q10-launch-request`；无 `q10*`/`.tmp` 残留；camera 12；PPS `state:c:none`；已安装 app `native/RetroArch` `3575219213/1857130`，appdata cores `vmrp 4109155288/311782`、`nano 220144093/2961669`。
- Host 备份与设备 Phase 0 备份 `.ra136-adapt-backup-20261226-105640-282986` 保留。

## 8. 测试与构建证据

| 检查 | 结果 | 证据 |
|---|---|---|
| `python3 tools/deploy/test-q10ctl.py`（q10ctl 1.6） | **PASS**：165 passed, 0 failed | `.work/q10-phase2/q10ctl-tests-final.log`（SHA256 `88ac24f4...`） |
| `tools/deploy/selfcheck.sh` | **PASS**：59 passed, 0 failed, 1 skipped（已知并发限制） | `.work/q10-phase2/selfcheck-part1.log` |
| `projects/retroarch` host regressions（含新指针回归，ASan/UBSan） | **PASS** | `.work/q10-phase2/ra-host-regressions-pointer2.log` |
| `./build.sh check` | **PASS**：`ENV_CHECK=PASS` | `.work/q10-phase2/build-check-precommit.log` |
| `./build.sh test`（最终） | **PASS**：`QNX_HOST_REGRESSIONS_PASS`、`HOST_GATES_PASS`、`BASIC_TESTS 19/0` | `.work/q10-phase2/build-test-phase2.log` |
| `./build.sh build`（最终 dev BAR） | **PASS** | `.work/q10-phase2/build-phase2.log`；BAR SHA256 `d4dcea12...` |
| Q10 安装 BAR + appdata core 同步 | **PASS**：`result::success`；app/cores cksum 与 `out/cores` 一致 | `.work/q10-phase2/install-bar-phase2.log`、`post-install-synced.txt` |
| Q10 真机输入验证 | **PASS（游戏级 Java 触摸见 §9）** | 见 §4 及各 run 目录；`.work/q10-phase2/*.json`、`out/logs/input-events.jsonl`、`.work/q10-phase2/final-inventory.txt` |
| 独立审查 Part 1 | 首轮 `NEEDS FIXES` → 修复后 `ACCEPTED WITH NOTES` | Reviewer 会话 `ses_d4f2415aaffevg2f35KfSMVaWy`；`/tmp/opencode/q10-part1-review2.diff` |
| 独立审查 Phase 2 源码 | `ACCEPTED WITH NOTES`（OPTIONAL 已采纳） | 同上会话；`/tmp/opencode/q10-phase2-ra-input-review.diff` |

## 9. 未测项、问题与后续建议

- **已发现并修复**：QNX 前端指针计数/索引/移动 bug（`bad00947c`）。
- **未验证/受限项**：
  - Java 游戏级触摸：PvZ 商店点击及方向未产生可见变化；原因可能是游戏本身不使用触摸/坐标映射或游戏交互模式，未进一步推断；Java 核心指针通路已由 `multitouchdemo` fixture 证明。需要专门触摸游戏/更完整坐标调查时再开任务。
  - `q10ctl click` 仅单指 down/up，无 swipe/drag/多点注入；多指触摸真机未测（Host 单测 `test_qnx_input` 覆盖映射逻辑）。
  - 未测试其他 MRP/Java 游戏或核心；未测试 Java `Tab/Escape`（QNX keymap LUT 缺失）与 `*`/`#` 注入；MRP 正常退出回空 Quick Menu 状态归一化、系统 `screencapture` Allow 链路、Java 文档默认表同步仍为遗留项。
  - 旧加固 BAR `build-20261226-125950` 未单独重跑运行时；其代码路径包含在已验证的新构建 `build-20261226-134618` 中（新增指针修复），旧构建已被取代。
- **状态定位**：仍为 `PROJECT-CLOSED / MAINTENANCE-ONLY`，不创建 M13；后续扩展真机测试继续遵守 Q10 规范权限分级、用户数据备份恢复、审计与限次。

## 10. 独立审查记录（最终整合）

- 最终整合审查（报告/状态/索引/README/Q10 规范更新）由同一 Reviewer 会话 `ses_d4f2415aaffevg2f35KfSMVaWy` 只读复核：**`ACCEPTED WITH NOTES`**（MUST_FIX：无；SHOULD_FIX：无；OPTIONAL：`PROJECT-STATE.md` 重复摘要标题与 `README-q10ctl.md` “whitespace-free direct launch” 措辞已按建议修正）。Reviewer `NOT_VERIFIED`：未运行测试/构建或设备操作；未独立核验 BAR SHA256、截图内容及全部 375 项存档逐项比较（设备与产物结论依据提供的文本证据，不代表 Reviewer 独立实测）。
