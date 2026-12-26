# Q10 Phase 0 游戏自动化前置验证报告（2026-12-26）

> 独立维护任务报告；项目保持 `PROJECT-CLOSED / MAINTENANCE-ONLY`，不创建 M13，不修改 M11 正式基线/历史报告，不 push。当前权威状态见 [`../../../PROJECT-STATE.md`](../../../PROJECT-STATE.md)。本任务按用户明确授权执行 Q10 连接/状态检查、备份、最新 dev BAR 安装、指定 MRP 测试内容 `神兽传说.mrp` + `gsscs` 存档的真机验证、有限非破坏性输入验证、日志/截图归档与必要的最小修复；未自动解锁设备、未输入密码、未确认系统授权弹窗、未自动打开游戏、未实现通用 UI 自动化或 benchmark 框架。

## 1. 任务范围与最终状态

目标：验证当前 `q10ctl` 与最新 dev BAR 是否具备后续受控游戏自动化所需的基础能力，包括最新 dev BAR/cores 部署、游戏运行期间 root 截图、有限按键响应、日志采集/归档、MRP 正常退出后返回 RetroArch 菜单行为、用户数据保护/恢复及独立复核。

最终状态：**`PASS WITH ISSUES — PHASE 0 PREREQUISITES VERIFIED; TWO Q10CTL DEFECTS FIXED; MRP AUTO-EXIT LANDS ON EMPTY QUICK MENU BEFORE MAIN MENU`**。

- **Phase 1 前置条件：条件性 GO**。截图、输入、日志、MRP 自动退出、归档、备份恢复能力已验证；但 Phase 1 必须处理两个现实行为：① `q10ctl key` 修复后的 `shift` 会打开 RetroArch 快捷菜单，而菜单存活时 `shift` 不能关闭（需 F1 `0xF0BE` 或后续专用控制逻辑）；② MRP 自动退出后先落在空 `快捷菜单 (VMRP 1.0)`，一次 `backspace` 才到 `主菜单 (VMRP 1.0)`（不是直接主菜单）。Java live-probe logger、其他游戏/core、连续输入/异常恢复/性能 benchmark 仍为 `NOT TESTED`。

## 2. 基线、备份与最新 dev BAR 安装

- 任务开始状态：根仓库 `main` HEAD `cdbd056`（工作区干净）；Q10 `BLACKBERRY-3959`（QNX 8/BB10 10.3.3.3216）在线，RetroArch 未运行；设备原 app `native/RetroArch` `1279189316 / 1,852,482`，appdata cores `vmrp 870779460 / 311809`、`nano_j2me 105237146 / 2961723`；`retroarch.cfg` `671725410 / 51449`，`content_history.lpl` `1424324192 / 8330`。
- **最新 dev BAR（未重新构建，既有最后 dev 构建）**：
  - `out/releases/build-20261226-030257/RetroArch-BB10-1.3.6.3-ES2-dev-g6435714-20261226-030257.bar`
  - version `dev-g6435714`，84,051,619 B，SHA256 `beebfdc8172e2c6e8c61c8d07cf0f2a2ef7195a1bb34ccc5f27408a8fa510ea8`
  - source integration root `6435714`，RetroArch `f83e210`，MRP `bf66fce`，Java `186afcc`（见 `out/manifests/build-20261226-030257.json`）。
- **设备备份**（按现有 deploy/install 流程先行）：
  - 设备备份目录 `/accounts/1000/shared/misc/retroarch/.ra136-adapt-backup-20261226-105640-282986/`，包含旧 `RetroArch.native`、旧 `vmrp`/`nano_j2me` core、`info`、per-core cfg、`retroarch.cfg`、`retroarch-core-options.cfg`、`content_history.lpl` 及 `saves-vmrp/gsscs`；保留作为恢复路径。
  - Host 副本 `.work/q10-phase0/backup/`（`RetroArch.before` SHA256 `f1bd3e19...`，`vmrp_libretro_qnx.so.before` `5214a345...`，`nano_j2me_libretro_qnx.so.before` `b3d2bdc1...`，`retroarch.cfg.before` `93f848c1...`，`content_history.lpl.before` `3d73984c...` 等；证据 `.work/q10-phase0/backup-device.log`）。
- **安装与 core 同步**：
  - `Q10_PASSWORD="$(cat /tmp/opencode/q10-password)" install-bar-136.sh 192.168.123.108 <BAR>`（密码未回显/未写入日志；`.work/q10-phase0/install-bar.log` 扫描无密码）**rc=0，`result::success`**，耗时 218 s。
  - 安装后设备 app `native/RetroArch`：`3573972749 / 1,852,482`（与 BAR/`out/cores/RetroArch` 一致）；`native/assets/cores/vmrp_libretro_qnx.so` `1760131243 / 311782`、`nano_j2me_libretro_qnx.so` `220144093 / 2961669`。
  - 显式将 `out/cores/` 两个 core 以 `.tmp` 上传、核对 cksum、`chown 89:10192`、`chmod 755`、原子 `mv` 到 appdata `data/cores/`；同步后 appdata：`vmrp 1760131243 / 311782`、`nano_j2me 220144093 / 2961669`；`.tmp` 已不存在。证据：`.work/q10-phase0/post-install-before-sync.txt`、`core-sync-verify.txt`。
  - 安装/同步前后 `retroarch.cfg` `671725410 / 51449` 未变；`content_history.lpl` 由用户手工打开测试游戏正常更新，测试后已从备份恢复为 `1424324192 / 8330`。

## 3. 真机验证结果（按验收项）

| 项目 | 结果 | 证据/说明 |
|---|---|---|
| 设备识别/状态/进程 | **PASS** | `q10ctl status` 固定地址 `192.168.123.108`、hostname `BLACKBERRY-3959`、SSH/profile/logs 正常；游戏运行中 `retroarch.running=true` PID `38305849`；退出后 `not_running`。`.work/q10-phase0/pre-status.json`、`game-loaded-status.json`、`final-status.json` |
| 最新 dev BAR/cores 安装 | **PASS** | 见 §2；app/core identity 校验一致；旧状态备份保留。`device/backup`、`core-sync-verify.txt` |
| 游戏运行期间 root 截图 | **PASS（结构/过程）；颜色问题已修复** | 《神兽传说》运行中成功捕获 720×720 PNG（run `20261226T031407Z-q10-phase0-game-before-ce43d7`、`20261226T032144Z-q10-phase0-game2-before-e42428`），浏览器可见游戏场景/状态栏；未触发系统 Allow。发现旧实现红/蓝通道交换（见 §4.2），Phase 0 修复后在主屏幕验证正确蓝色（最终 run `20261226T034037Z-q10-phase0-final-home-clean-194603`），**修复后游戏内颜色未重新打开游戏复测**（`NOT TESTED`），但转换逻辑为全局固定字节序交换 |
| 游戏内按键响应（有限、非破坏） | **PASS（修复后）** | 旧 `q10ctl key`（仅 `KEY_SYM`）首次 `shift` 注射后 RetroArch 意外退出（证据支持的机制解释见 §4.1；未做隔离 A/B 证明唯一因素）；修复 CAP/SYM 后重开游戏，`shift` tap 打开 `快捷菜单 (VMRP 1.0)`（run `20261226T032215Z-q10-phase0-game2-after-key-7193d3`），`0xF0BE`(F1) tap 关闭菜单回到同一游戏画面（run `20261226T032401Z-q10-phase0-game2-menu-closed-f1-d7d817`），RetroArch PID 38305849 持续运行；所有按键均通过 `q10ctl key` 单次显式 tap 并写本地审计 |
| 游戏期间 `live` 日志采集 | **PASS** | run1 `20261226T030330Z-q10-phase0-mrp-game-8e8ba9`：63 polls/624.94 s/0 errors，自动识别新 PID 日志轮转，采到 `Loading dynamic libretro core`、`Environ SET_SUPPORT_NO_GAME: no`、`Environ GET_LOG_INTERFACE`、`正在加载内容文件`、`[VMRP] startVmrp` 等；run2 `20261226T032443Z-q10-phase0-mrp-exit-5dbe99`：8 polls/73.75 s/0 errors，采到退出闭环事件 |
| 游戏阶段完整日志/最终归档 | **PASS** | `q10ctl live` 运行后用户确认测试结束，`finalize --run-id 20261226T032443Z-q10-phase0-mrp-exit-5dbe99 --user-confirmed --compression host --stability-wait 2 --json` **rc=0，status=complete，evidence_complete=true**；raw `logs/log` 18,373 B cksum `627285425` SHA256 `670e01f275f47a24781995312f9fec7f4c285baaa269fb6b27f25126703731cc`，`logs/log.gz` 2,252 B SHA256 `d173385bcd8633075e6cb290a7d177e5b03caf544fa1f4a9a4c5fc5d44e874e2`；所有 checks true，6 项 SHA256SUMS 全 OK；日志包含菜单启动→VMRP init/load/start→游戏→guest exit→unload/freeVmrp/deinit→dummy core→退出；见 §5 |
| MRP 正常退出行为 | **PASS WITH NOTE** | 用户手工触发游戏自身正常退出：日志 247–255 行 `bridge: guest exit()` → `game exit requested` → `game ended; requesting frontend shutdown` → `Environ SHUTDOWN` → `No content, starting dummy core` → `unload`/`freeVmrp`/`deinit`；RetroArch 未崩溃、无新 core dump、PID 保持运行；截图显示返回 `快捷菜单 (VMRP 1.0)` 空列表，**不是直接主菜单**；一次 `backspace` 后到达 `主菜单 (VMRP 1.0)`（run `20261226T032834Z-q10-phase0-post-exit-backspace-195901`）。用户随后手工退出 RetroArch |
| 用户数据保护/恢复 | **PASS** | `content_history.lpl` 已从备份恢复，设备/备份 cksum 均 `1424324192 / 8330`；`retroarch.cfg` 始终 `671725410 / 51449`；gsscs 目录 146 个文件 cksum 全量与备份一致（`.work/q10-phase0/gsscs-current-cksums.txt` vs `gsscs-backup-cksums.txt`）。**证据时序**：`userdata-compare.txt` 为恢复前观察（测试后 `content_history.lpl` 为 `1584985914 / 8330`）；`restore-content-history.txt` 为随后恢复操作（恢复为 `1424324192 / 8330`）；最终在全部测试/退出/停止后复核 `userdata-final-verify.txt`（2026-12-26 11:45 HKT）：`retroarch.cfg` `671725410/51449` 与备份一致、`content_history.lpl` `1424324192/8330` 与备份一致、`gsscs-final-cksums.txt` 与备份 146 文件完全一致（`GSCS_FINAL_IDENTICAL`）、RetroArch 未运行、q10 临时文件计数 0、camera 12、PPS `state:c:none`。`saves/vmrp/game_69e6208e.mrp` 与 `saves/vmrp/mythroad/game_69e6208e.mrp` 为指定测试内容运行时副本，加载时更新，非用户进度；其他文件未修改 |
| 清理/设备最终状态 | **PASS** | RetroArch 未运行；最终 Q10 正常主屏幕（无测试残留开发模式面板）蓝色截图 run `20261226T034037Z-q10-phase0-final-home-clean-194603`（720×720，630,312 B，SHA256 `b2be2e873e7c620eb27496b14514bee30438379b2952e3632f4f98ff18ca12ff`）；`/dev/shmem`、`/var/tmp`、`/accounts/1000/shared`、`/apps` 中 `q10*` 文件计数 **0**；camera 12 个既有文件未变；PPS `state:c:none`；无残留 helper/plink/RetroArch 进程。备份目录保留为恢复路径 |

## 4. 发现的问题与最小修复

### 4.1 `q10ctl key` 缺少 `KEY_CAP`/`CAP_VALID` 导致游戏内输入异常退出（已修复）

- **现象**：在第一次《神兽传说》运行中（PID `34168889`，日志 `retroarch-20261226-111232-34168889.log`），执行显式单次 `q10ctl key --key shift --label q10-phase0-in-game-menu-open` 后，RetroArch 退出回到 BB10 主屏幕（并出现系统“开发模式/设置”面板）。日志为正常配置保存/卸载序列（无崩溃/新 core dump）：`已保存新配置` → `[VMRP] unload` → `freeVmrp` → `deinit`，**没有** `[VMRP] game exit requested`/`requesting frontend shutdown`；说明并非 MRP 自身退出路径，而是按键事件被 RetroArch 当作退出/系统动作。对比 `game-exit-session.log` 与 `.work/q10-phase0/key-menu-open.json` 审计，时间为同一时刻。
- **机制解释/根因证据（未做隔离 A/B 证明唯一因素）**：旧 `KEY_SCRIPT` 只设置 `SCREEN_PROPERTY_KEY_SYM`（28）和 `KEY_SYM_VALID`（0x40），未设置 `SCREEN_PROPERTY_KEY_CAP`（24）与 `KEY_CAP_VALID`（0x80）；QNX Screen 文档列出 `KEY_CAP` 为 keyboard event 可设置属性，而 RetroArch `projects/retroarch/input/drivers/qnx_input.c:367-382` 实际读取 `SCREEN_PROPERTY_KEY_CAP` 作为 keycode（并读取 `KEY_MODIFIERS`）。缺失/未初始化的 CAP 与事件不能被可靠解释、进而触发意外退出/系统 UI 的事件序列一致；修复同时发送有效 `KEY_CAP||KEY_SYM` 后同一游戏内 `shift` 测试正常打开菜单、未再退出。旧系统 UI 测试只验证 `a`/`back` 等事件 rc=0/界面变化，未验证 RetroArch/game 内按键，故未暴露；本任务未执行旧事件/其他变量的受控对照实验，因此不声称已证明该 CAP 缺失是唯一触发因素。
- **修复**：
  - `tools/deploy/q10ctl` `KEY_SCRIPT` 每个键盘事件设置：`TYPE=7`、`KEY_CAP=sym`、`KEY_FLAGS=SYM_VALID|CAP_VALID|KEY_DOWN`（up 省略 `KEY_DOWN`）、`KEY_MODIFIERS=0`、`KEY_SYM=sym`、`SEQUENCE_ID`；保留 tap/combo finally 释放与审计。
  - `tools/deploy/test-q10ctl.py` fake runtime 记录 cap/flags/mod，新增断言所有事件 `cap==sym`、flags 含 `0xC0|down` 且无 repeat、mod==0。
- **修复后真机验证**：用户手工重新加载同一 MRP 游戏/存档后，`q10ctl key --key shift` 成功打开 `快捷菜单 (VMRP 1.0)`（run `20261226T032215Z...`）；菜单存活时第二次 `shift` 未关闭（RetroArch `input_menu_keys_pressed` 在菜单存活时排除普通键盘绑定，符合源码行为），使用 `q10ctl key --key 0xF0BE`（QNX `KEYCODE_F1`，RetroArch 菜单 F1 关闭路径）成功关闭菜单回到游戏（run `20261226T032401Z...`），进程持续运行；随后 `backspace` 从空 Quick Menu 回到 Main Menu（run `20261226T032834Z...`）。离线测试 `144 passed, 0 failed`。

### 4.2 截图红/蓝通道交换（用户观察，已修复）

- **现象**：用户指出 Q10 主屏幕/RetroArch 界面实际为蓝色，而 `q10ctl screenshot` 输出为橙色。
- **根因**：设备 `screen_read_display` 使用 `SCREEN_FORMAT_RGBA8888`（enum `8`）写入 pixmap，但在 Q10/armle 上回读字节序为**小端 BGRA**（首字节 B，末字节 A）。旧 `q10ctl`（包括旧 PPM 实现与 1.4 raw 实现）把 `row[0::4]` 当 R、`row[1::4]` 当 G、`row[2::4]` 当 B，造成 R/B 交换；旧 PPM-vs-raw 像素一致比较只能证明新旧实现彼此一致，不能证明颜色顺序正确。实测当前主屏幕像素原始/转换前为橙色 `(191,100,9)`，交换后为蓝色 `(9,100,191)`，与 Q10 实际蓝色主屏一致。
- **修复**：
  - 设备 helper 元数据增加 `pixel_order: "BGRA"`；Host `capture_root_screenshot` 校验 `format=RGBA8888` 且 `pixel_order=BGRA`（不符 fail closed）。
  - `rgba_raw_to_rgb` 重命名/改为 `bgra_raw_to_rgb`：R=`row[2::4]`、G=`row[1::4]`、B=`row[0::4]`，继续裁掉 stride padding/丢弃 alpha；元数据 `source.format` 记录 `raw BGRA8888 stride ... (QNX RGBA8888 little-endian); Host crop+BGRA->RGB+PNG`，`byte_order=BGRA`。
  - 离线测试改为 BGRA 样本并校验红/绿/蓝/白映射，增加异常 `pixel_order` 拒绝回归；当前 `144 passed, 0 failed`。
- **验证**：修复后重截当前主屏幕 run `20261226T033326Z-q10-phase0-color-fixed-home-d8240c`（蓝色，面板仍在）及清理后最终 run `20261226T034037Z-q10-phase0-final-home-clean-194603`（蓝色正常主屏，SHA256 `b2be2e87...`）；`.work/q10-phase0/color-fixed-home.json`、`final-home-clean.json`。历史旧截图（`out/logs/test-runs/20261226T03...` 及之前任务截图）保留原始字节作为发现过程证据，颜色通道为修复前旧值；历史报告不重写，本报告及活跃文档更新正确规则。修复后未重新打开游戏复测游戏内颜色（`NOT TESTED`），但转换为固定字节序，主屏实测确认。

### 4.3 MRP 自动退出落点为 Quick Menu 而不是直接 Main Menu（记录，不扩大修改）

- 日志确认 MRP `RETRO_ENVIRONMENT_SHUTDOWN` 自动卸载内容、加载 dummy core（`Environ SHUTDOWN` / `No content, starting dummy core.` / unload/freeVmrp/deinit；无 `SET_MESSAGE: Game ended...` 旧提示），RetroArch 进程保持运行，用户手工确认后正常退出。
- 但退出后屏幕为 `快捷菜单 (VMRP 1.0)`、内容“没有条目”；执行一次 `backspace` 后到达 `主菜单 (VMRP 1.0)`。根因与 RetroArch 1.3.6 菜单栈/`menu_driver_pending_quick_menu` 语义一致（从菜单加载内容后菜单栈保留 Content Settings；dummy core 下强制 menu running 但未重置到 Main Menu）。未修改大范围 RetroArch 菜单逻辑/MRP 代码；作为 Phase 1 必须纳入的状态处理（识别空 Quick Menu → 一次 backspace 进入主菜单，或按状态机决策），不判定为崩溃/黑屏。

## 5. 证据归档与设备清理

- 完整日志归档：`out/logs/test-runs/20261226T032443Z-q10-phase0-mrp-exit-5dbe99/`
  - `logs/log` 18,373 B，cksum `627285425`，SHA256 `670e01f275f47a24781995312f9fec7f4c285baaa269fb6b27f25126703731cc`（含 247–255 退出闭环行与 256 之后 dummy core 初始化）
  - `logs/log.gz` 2,252 B SHA256 `d173385bcd8633075e6cb290a7d177e5b03caf544fa1f4a9a4c5fc5d44e874e2`
  - `final.json` SHA256 `efcfdf2f...`；`meta.json` SHA256 `184826a2...`；`SHA256SUMS` 7 项全部 `OK`
  - `live/live-polls.jsonl` / `live-events.jsonl` / `live-state.json`；`finalize` 6 项 checks 全部 true（`size_match_device`、`cksum_match_device`、`compressed_ok`、`post_status_ok`、`device_log_unchanged_after_transfer`、`log_stable_between_pre_checks`）
- Phase 0 截图/归档 runs：
  - 预检主屏（修复前颜色）`20261226T024929Z-q10-phase0-pre-ui-c14f58`
  - 第一次游戏/错误按键退出 `20261226T031407Z-q10-phase0-game-before-ce43d7`、`20261226T031429Z-q10-phase0-game-menu-open-45fa69`
  - 第二次游戏/修复后按键 `20261226T032144Z-q10-phase0-game2-before-e42428`、`20261226T032215Z-q10-phase0-game2-after-key-7193d3`、`20261226T032401Z-q10-phase0-game2-menu-closed-f1-d7d817`
  - MRP 自动退出/菜单恢复 `20261226T032603Z-q10-phase0-after-mrp-exit-832d7d`、`20261226T032834Z-q10-phase0-post-exit-backspace-195901`
  - 颜色修复/最终主屏 `20261226T033326Z-q10-phase0-color-fixed-home-d8240c`、`20261226T034037Z-q10-phase0-final-home-clean-194603`
- 设备最终状态：RetroArch 未运行；主屏幕恢复正常蓝色无面板；任务临时文件计数 0；camera 12；PPS `state:c:none`；备份目录保留；无后台 helper/slog2info 残留；未安装 M11 正式 BAR/未改 M11 基线/未提交远端。
- 用户数据恢复：`content_history.lpl` 从备份恢复（cksum `1424324192 / 8330`，恢复前测后值 `1584985914` 的记录见 `userdata-compare.txt`；恢复操作与最终复核见 `restore-content-history.txt`、`userdata-final-verify.txt`）；`retroarch.cfg` 未变；`gsscs` 146 文件与备份完全一致（最终 `GSCS_FINAL_IDENTICAL`）；只有指定测试游戏的运行时副本 `game_69e6208e.mrp` 被游戏加载刷新，未改动其他游戏/存档。

## 6. 测试、构建与验证

| 检查 | 结果 | 证据 |
|---|---|---|
| `tools/deploy/test-q10ctl.py` | **PASS**：144 passed, 0 failed（CAP/SYM、BGRA 颜色顺序、pixel_order 拒绝、既有 raw/key/archive 回归） | `.work/q10-phase0/q10ctl-tests-final.log`（SHA256 `11e0cd92...`） |
| `tools/deploy/selfcheck.sh` | **PASS**：59 passed, 0 failed, 1 skipped（既有并发 prune 限制） | `.work/q10-phase0/selfcheck-final.log`（SHA256 `339b152e...`） |
| `./build.sh check` | **PASS**：`ENV_CHECK=PASS` | `.work/q10-phase0/build-check-final.log`（SHA256 `39901d51...`） |
| `./build.sh test` | **PASS**：`HOST_GATES_PASS` / `QNX_HOST_REGRESSIONS_PASS` / `BASIC_TESTS 19 passed, 0 failed` | `.work/q10-phase0/build-test-final.log`（SHA256 `7177bced...`） |
| Q10 真机 Phase 0 | **PASS WITH ISSUES**：见 §3；2 项 q10ctl 缺陷已修复并真机复测；MRP 自动退出落点 Quick Menu 记录为 Issue；Java/其他内容等未测 | 本报告 §2–§5 及 `.work/q10-phase0/`、`out/logs/test-runs/` |

未测项（明确保留）：
- Java Core live-probe logger 修复在 Q10 真机的运行日志验证（本次仅按用户指定测试内容验证 MRP 神兽传说 + gsscs；未加载 Java 游戏）。
- 修复后游戏内截图的颜色目视复核（颜色修复已在当前蓝色主屏实测；旧游戏内截图保留为修复前证据，未重新打开游戏重拍）。
- 其他游戏/核心/异常卡死/崩溃/黑屏/无响应恢复、连续按键序列、自动完成判定、无人工干预的游戏启动、性能/FPS benchmark、系统 `screencapture`/Allow 链路。
- M11 正式 BAR 未改；未安装正式 BAR；未 push。

## 7. 进入 Phase 1 的条件判断

**结论：具备进入 Phase 1 的受控半自动前提（条件性 GO）。**

- 已满足：最新 dev BAR `dev-g6435714` 已安装并同步最新 MRP/Java cores；`q10ctl` 游戏内截图/按键/日志/live/finalize 基础能力在 Q10 实测；MRP 自动退出已实际触达 RetroArch 菜单并可经 `backspace` 到主菜单；用户数据已保护/恢复；设备/归档清理完成；离线/构建门禁通过。
- Phase 1 必须纳入：
  1. 菜单状态机要识别空 Quick Menu 并发送一次 `backspace`（或按测试计划回归到 Main Menu），不要假设 auto-exit 直接落到 Main Menu；如需改变直接回主菜单行为，另行授权修改/评估 RetroArch 菜单栈（超出本任务范围）。
  2. 对 `shift` 菜单开关采用修复后的 `q10ctl key`；菜单存活时 `shift` 不会关闭菜单，需 F1 (`0xF0BE`) 或按 RetroArch 菜单路径操作；`backspace` 已实测从 Quick Menu 回 Main Menu。
  3. 继续使用显式授权、人工打开游戏/系统弹窗、`--user-confirmed` 归档等现行边界；Phase 1 若需要自动序列/自动游戏打开/自动恢复，必须另行获取 policy 与任务授权。
- 修复/文档改动目前为**未提交工作区修改**（本任务未收到明确 Git commit 授权；按仓库规则留待用户批准提交）。
- 最终用户数据/设备状态复核：`.work/q10-phase0/userdata-final-verify.txt`（SHA256 `c05123fe...`）、`gsscs-final-cksums.txt`（SHA256 `9f3d1d6c...`）、`final-device-clean3.txt`（SHA256 `9b5c871b...`）。

## 8. 独立只读审查记录

- **审查者/会话**：独立只读 Reviewer（OpenCode 子 Agent `reviewer`，会话 `ses_d4f8cbc39ffechnRcPmzsvZlfg`），未修改文件、未执行 shell/构建/设备操作。
- **首轮结论**：**`NEEDS FIXES`**。
- **审查范围**：`tools/deploy/q10ctl`/`test-q10ctl.py` diff、`README-q10ctl.md`/`Q10-DEVICE-OPERATIONS.md`/`PROJECT-STATE.md`/`docs/INDEX.md` diff、本报告、RetroArch QNX input 处理、Q10 操作规范、指定设备/归档/截图证据；未独立复算全部 SHA/cksum、未独立查询 Git 状态、未运行测试/构建/设备操作。
- **问题与处理**：
  - `MUST_FIX`（1）：首轮时本报告 §8 为待审占位符。**已修复**：本节填入实际审查记录、问题处理与复审记录。
  - `SHOULD_FIX`（1）：报告声明 `content_history.lpl` 已恢复为 `1424324192/8330`，但 `userdata-compare.txt` 记录的 `1584985914` 与恢复记录先后顺序未说明。**已修复**：报告补充明确时序（恢复前观察 → 恢复操作 → 全部测试/退出后最终复核 `userdata-final-verify.txt` 为 `1424324192/8330`、gsscs 146 文件与备份一致），并保留证据文件引用。
  - 首轮审查建议（非阻断）：旧按键缺陷应表述为“证据支持的机制解释”而非已证明唯一触发因素；报告 §4.1 已相应收敛措辞（明确未做隔离 A/B 对照）；同时更新活跃文档/状态说明的对应措辞。
- **首轮已核查通过项**：CAP/SYM 事件属性与 RetroArch `qnx_input.c` 读取一致、测试覆盖 down/up/属性；BGRA 转换/pixel_order/fail-closed 与蓝色主屏证据一致；MRP `SHUTDOWN → dummy core → unload/deinit` 与空 Quick Menu→`backspace` Main Menu 截图证据一致；BAR 安装日志无密码、core 同步/备份/finalize/清理证据相互支持；测试/构建日志与报告结论一致；未提交状态与 diff 快照一致。
- **首轮 NOT_VERIFIED**：Reviewer 未运行 shell/构建/设备操作，未独立复算 SHA/cksum、未独立查询 Git 状态、未读取 QNX SDK `screen.h`（主 Agent 已从 `toolchain/bbndk/target_10_3_1_995/qnx6/usr/include/screen/screen.h` 核对 `SCREEN_FORMAT_RGBA8888=8` 与 `KEY_CAP=24`/`KEY_SYM=28` 等常量）。
- **定向复审**：同会话 Reviewer `ses_d4f8cbc39ffechnRcPmzsvZlfg` 对报告 §3/§4.1/§5/§8、最终用户数据复核文件、README/Q10-OPS/PROJECT-STATE 定向复审，结论 **`ACCEPTED WITH NOTES`**；`MUST_FIX: 无`；`SHOULD_FIX`（2，纯文档）：① 报告 §3 旧按键表述仍写“导致”与 §4.1 谨慎归因不一致；② §8 末句待更新为复审结论。主 Agent 已修正两处表述（§3 改为事件关联+机制解释，§8 填入最终复审结论）；无代码/测试变更，无需再次审查。复审 `NOT_VERIFIED`：Reviewer 未独立复算校验和、未执行 shell/构建/设备操作。

## 9. 修改文件与 Git 状态

- `tools/deploy/q10ctl`：`KEY_CAP`/`CAP_VALID`/`KEY_MODIFIERS` 键事件修复；BGRA→RGB 颜色转换、`pixel_order` 元数据与校验。
- `tools/deploy/test-q10ctl.py`：对应回归（144 passed）。
- `tools/deploy/README-q10ctl.md`、`docs/operations/Q10-DEVICE-OPERATIONS.md`：当前截图颜色字节序、按键事件属性、Phase 0 验证结果与测试数量更新。
- `docs/archive/management/Q10-PHASE0-AUTOMATION-PREREQUISITES-20261226.md`（本报告）、`PROJECT-STATE.md`、`docs/INDEX.md`。
- 未修改 `projects/*` 源子仓库、正式 M11 BAR、历史报告、`.work/`/`out/` 运行证据；未 push；未 commit（等待当前任务明确授权）。
- 设备保留备份：`/accounts/1000/shared/misc/retroarch/.ra136-adapt-backup-20261226-105640-282986/`。
