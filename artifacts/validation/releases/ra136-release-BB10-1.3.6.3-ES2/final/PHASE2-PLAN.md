# Phase 2：稳定性收敛与可分发版本准备

日期：2026-12-07
综合来源：ChatGPT 手动返回的计划 + reviewer 审核 + 本地源码/设备日志核对。
基线快照：`baseline-20261207/`（含 SHA256SUMS）。

## 0. 决策（已确定）

| 问题 | 决定 |
|---|---|
| A 退出闪退/语音助手 | 优先处理；但**不预设 SHUTDOWN 根因**，先取证再决定核心侧/前端侧 |
| B 键位 | 建立 QNX key sym → RA → 核心 三层映射表，先修 FC START |
| C FAT32 readdir | 暂不重编译前端；长期使用 qnx6 内容目录 |
| D 分发 | BAR 负责程序主体；qnx6 持久化目录负责配置/字体/内容/存档 |
| E 回归 | 发布前必须完成存档/读档、音频/MIDI、视频/UI 回归 |

## 1. A：退出稳定性（P0）

### 1.1 已完成的静态追踪（A2）

- VMRP 源码中**没有** `RETRO_ENVIRONMENT_SHUTDOWN` 调用；只有
  `retro_unload_game()` → `freeVmrp()` 的正常释放路径。
- nano 在 `nj_port_libretro.c:4892-4910` 有 SHUTDOWN 调用；当前 CMake 选项
  `NJ_LIBRETRO_NO_SHUTDOWN=OFF`。
- RetroArch 1.3.6 `dynamic.c:1032` 收到 SHUTDOWN 后只设置
  `RUNLOOP_CTL_SET_SHUTDOWN` / `SET_CORE_SHUTDOWN`；
  `runloop.c:786` 在 `retro_run()` 返回后的安全点处理；
  主配置 `load_dummy_on_core_shutdown = "true"`。
- 设备 slog 最近多次退出均为 navigator 下发 `msg:exit` 后 RA 正常停止
  （PPS/BPS shutdown），**没有 SIGSEGV/SIGBUS/SIGILL，也没有 RA core dump**。
- 因此“闪退 + 语音助手”目前不能归因于 VMRP SHUTDOWN 重入；需要复现取证，
  判断是：
  1. RA 正常退出（用户手势/窗口关闭）后被 BB10 唤起 Assistant；
  2. nano SHUTDOWN → dummy core 加载失败 → 退出；
  3. 真正的 core unload 崩溃（需 core dump）。

### 1.2 执行顺序

| 步骤 | 操作 | 状态 |
|---|---|---|
| A1 | 保存当前稳定基线（cores/config/font/frontend + SHA256） | **已完成**（`baseline-20261207/`、`baseline-20261207-rc1/`） |
| A2 | 静态追踪 SHUTDOWN 调用链 | **已完成**：VMRP 不调用 SHUTDOWN；nano 会 |
| A3 | 复现并记录；抓 slog/core dump | **已完成**：3:55–3:57 MRP `gxcb`；无 SIGSEGV/core dump；根因是 `br_exit exit(0)` 与 `mr_exit` NULL handler `exit(1)` |
| A4 | 核心侧退出修复 | **已实施 v4 + 0xD8 拦截**；未采用 SHUTDOWN |
| A5 | 卸载崩溃排查 | **不适用**：未观察到 unload 崩溃 |
| A6 | 前端 runloop 时序修复 | **不需要**：核心侧已闭环 |
| A7 | 重复加载/退出/重新加载 | **VMRP 已通过**：退出→黑屏提示→左 Shift 菜单→Close Content→重新加载→再次退出均正常，无 assistant |

**验收**：VMRP 已通过；nano 结束游戏路径仍未单独验证（其 SHUTDOWN 选项保持
现状，后续回归时再做 `NO_SHUTDOWN=ON` 单变量实验）。


## 2. B：键位兼容（P1）

建立三层映射表：

```text
物理键 -> QNX key sym (SCREEN_PROPERTY_KEY_SYM & 0xff)
       -> RA input_player1_* / hotkey
       -> 核心 RETRO_DEVICE_JOYPAD / KEYBOARD
```

### 2.1 诊断核心 input_probe

- 临时 libretro 核心，不改前端、不改现有核心。
- 分别记录：
  - `KBCB`：`SET_KEYBOARD_CALLBACK` 事件；
  - `KBPOLL`：`RETRO_DEVICE_KEYBOARD` 的 RETROK 轮询；
  - `PAD`：`RETRO_DEVICE_JOYPAD` ID 0..15。
- 输出 `<save>/input_probe.csv`，仅状态变化。
- 探针 per-core 配置：Start→RShift（`_btn=226`），Select→Enter
  （`_btn=13`），一次扫描同时验证两个 QNX key sym，不污染主配置。

### 2.2 已知 QNX key sym

```text
KEYCODE_PC_KEYS      = 0xF000
KEYCODE_RETURN       = 0xF00D -> &0xFF = 13
KEYCODE_LEFT_SHIFT   = 0xF0E1 -> &0xFF = 225
KEYCODE_RIGHT_SHIFT  = 0xF0E2 -> &0xFF = 226
```

当前 `input_player1_start_btn = "13"` 实际绑定 Return；RShift 应为 **226**。

### 2.3 执行

1. 部署 input_probe core/info/per-core/dummy `.probe`。
2. 一次扫描：RShift、Enter、字母、数字、方向、Space/Esc、k/p/o/v。
3. 读 CSV，确认：
   - RETROK 是否出现（前端转换）；
   - JOYPAD_START/SELECT 是否出现（RA 绑定）；
   - 226→START、13→SELECT 是否成立。
4. 只改主配置 + FC per-core 的 `_btn`，再做一轮 FC/VMRP/JAR 验证。
5. 删除 input_probe 及 dummy 内容。

### 2.4 真机结果（2026-12-07）

- `input_probe` CSV：RShift（`303`）→ `PAD,3 START`；`k`（`107`）→
  `PAD,8 A`；Enter（`13`）未产生 `PAD,2 SELECT`。
- 主配置已改为 `input_player1_start_btn = "226"`。
- FC《魂斗罗》：RShift 可开始游戏。
- Java 测试程序：RShift 得到数字 `5`。
- VMRP `gxcb`：RShift 有响应，但表现为攻击；核心源码确认
  `map_joypad(START) = MR_KEY_SEND`，因此不改映射。
- 未找到 SEND/接听语义明确且可复现的 MRP 游戏；该项暂按“可能正常”记录，
  验证延后，不阻塞当前回归。后续可写最小 MRP 按键探针或静态扫描 MRP 库。
- 磁贴 `p` 暂停/恢复、`v` 帧步进已验证；`o` 不再触发录像。
- `input_probe` 核心/info/per-core/内容尚未删除，待确认是否还需要按键探针后清理。
  CSV 已留档：`work/src/input_probe/results-20261207.csv`。

### 2.5 MRP SEND 应用层探针（延后，不阻塞发布）

- 现状：核心映射已确认 `START -> MR_KEY_SEND`；`gxcb` 把 SEND 表现为攻击
  只说明该游戏的解释，不能证明全局映射错误。
- ChatGPT 结论：不要静态扫描 MRP 二进制来替代运行时验证；做一个最小 MRP
  应用，进入事件循环后显示收到的原始 `mr_event` 类型和键值。
- 探针至少显示：十进制、十六进制、编译时 `MR_KEY_SEND` 的实际数值；
  区分按下/释放/重复；RShift 与至少一个已知键做对照；探针内不绑定攻击/接听。
- 该项作为独立验证，不阻塞 nano 正式打包。


## 3. C：FAT32 目录（P4，暂缓）

- 现方案：内容统一放 qnx6 `shared/misc/retroarch/content/`；
  SD 卡只作为导入/备份介质。
- 不重编译前端 `readdir64`，避免引入视频/输入/音频回归。
- 未来确实需要 SD 直接浏览时再立 L3 项目。

## 4. D：正式交付（P3）

推荐：

```text
BAR：前端、cores、info、必要默认资源
qnx6 shared/misc/retroarch/：
  retroarch.cfg
  assets/glui/font.ttf
  content/{Mrp,J2ME,FC,...}
  saves/ states/ screenshots/
```

注意：

- 真实配置目录是 `shared/misc/retroarch/`，不是 `appdata/data/`；
- 配置解析**首个同名键优先**；
- `deploy-136.sh` 已改为合并真实配置、部署 per-core、修正存档目录权限；
  连接按 USB(`169.254.0.1`) → 内网(`192.168.123.108`) →
  Tailscale(`100.74.248.99`) 自动探测，USB 重试 2 次；
  打包前仍需用最终包路径再跑一次 `--check/--apply` 验证；
- BAR 重打包需补充 `fceu_next_libretro.info`、`snes9x_next_libretro.info`。

首次初始化：

- 目录不存在则创建；
- 配置不存在才复制默认配置，不覆盖用户配置；
- 检查字体、cores/info、内容/存档目录可写；
- 保留 `user_language=11`、`video_aspect_ratio=1.0`、键位、movie 禁用、
  save/state/screenshot 路径、MaterialUI 字体路径。

版本：Baseline（已保存）→ RC1（A/B 修复后）→ Release（E 回归后）。

## 5. E：回归矩阵（P2）

- 中文 UTF-8 MRP/JAR、basename 映射、GBK 映射；
- VMRP/nano 存档写入 → 退出 → 重新加载 → 读档；
- VMRP 音频/MIDI、nano 音频；
- 320×320 输出、540×720 游戏区、左右黑边；
- 中文 UI 无方框、无 overlay；
- 结束游戏返回菜单、连续加载/退出。

## 6. 审核记录

- reviewer 初审：计划顺序 PASS；BLOCKER = 部署脚本路径未更新。
- 本地定点核查：nano SHUTDOWN、VMRP letterbox/pointer、部署路径已确认。
- reviewer 复审：PASS（计划层面）。
- ChatGPT：网页端多次 180s 超时；本次采用用户手动带回的计划，并结合源码
  证据修正了“VMRP SHUTDOWN”假设。

## 7. 下一步

P2 当前进度：

- nano 生命周期/SHUTDOWN：用户实测通过（退出后 RA 保持运行，无闪退/
  语音助手；可再次加载并退出）。
- Java《星辰变》letterbox：通过。
- Java RMS 存档：已修复存档目录权限，保存/退出/重启/加载通过。
- 待做：正式 release nano 的一次存档加载复验；MRP 存档；音频/MIDI；
  Round A/B 完整回归。

## 8. P2 执行结果（2026-12-07）

- Java 存档根因：`saves/nano_j2me` 目录属主/权限不允许 RA 运行用户新建
  RMS 文件；已有 `start1_seting.rms` 为 666，所以设置能存，进度不能存。
- 修复：目录 `apps:10188` + `2775`，文件 `0664`；deploy 只递归修正存档
  **目录**，不改用户文件。
- 真机生成并加载成功：`start1_game存档一.rms`、`start1_role.rms`、
  `start1_time.rms`。
- MRP 存档：`xingchenbian.mrp` 主动保存 → 完全退出 → 冷启动 → 主动读取，
  进度恢复，通过。
- MRP 音频：`xingchenbian` 的 MIDI BGM 主界面/游戏内播放正常，单场景
  超过 1 分钟正常；场景切换本来无 BGM。切到无 BGM 场景时旧 BGM 约 1 秒
  后停止，`mj_stop()` 已是 hard kill，暂记为 N/A — 待归因（游戏淡出或
  RA 输出缓冲），不阻塞 P2。
- 音频/切换：nano 音频、VMRP 音频、退出无残留、VMRP↔nano 双向切换
  均通过（2026-12-07）。
- 退出差异（遗留优化）：Java 游戏退出正常回 RA 界面；MRP 退出黑屏，需
  左 Shift 呼出菜单 → Close Content。当前 VMRP 用 host callback + 黑屏/
  静音帧、不发送 SHUTDOWN，是为避免杀掉 RA/唤起语音助手；后续可参考
  nano 的退出路径评估对齐，暂不阻塞 P2。
- 下一项：Round A/B 完整回归、正式打包前检查。
- 热键冲突修正：`E` 保留给 MRP 右软键，`Space` 保留给 Java 攻击；
  RA 快进 `G`、慢动作 `B`。真机：MRP E/G/B 通过；Java Space/B 通过，
  G 快进不支持（用户暂不关心，记录 `JAVA-FF-001`），H reset 先记录不处理。
- 后续根据误触反馈，删除 VMRP 键盘别名 `E→右软键`、`Q→左软键`；
  保留 `Y/B`、`Q/X` 手柄映射，E 空闲。VMRP release 更新为
  `cksum 2524938555`；真机 E/Y/Q/W 全部 PASS。
- Java `Backspace -> SOFTRIGHT` 记录为 `JAVA-KEY-001`，暂不修改。
- 发布门禁审计：诊断 core/log 已清除；`content_history.lpl` 中重新出现的
  probe 条目已再次清理；核心 cksum、热键唯一性、存档目录权限均符合；
  连接自动探测 USB→LAN→Tailscale 已在真机验证。
- 待办：Round B 重复启动/退出、重复覆盖存档、重启设备持久化；最终 BAR
  安装验收。
- **P2 结果（2026-12-07）：PASS**。Round B 五项全部通过；日志检查无
  崩溃/新 core dump，存档/权限/核心 cksum 正确。进入正式 BAR 打包与
  Q10 干净安装验收。
- **正式 BAR（2026-12-07）**：release-mode BAR 已用
  `blackberry-deploy`（Java 8 + TLSv1）完成干净卸载/干净安装，
  `result::success`；post-install deploy 已恢复配置/核心/热键/存档权限。
  dev-mode BAR 会触发 `550 ApplicationModeMismatchError`，不要使用。
- 安装辅助：
  `scripts/install-bar-136.sh` + `scripts/java8-legacy.security`。
- 最终 BAR SHA256：
  `73a063e79286b79d2c7b430ec2b296126a328afb5a377124a06098221f3730c3`。
- **干净安装后 MRP 载入失败（`MRP-GID-001`）**：新 app GID 会变化
  （已见 10188/10190/10192），旧 `saves/vmrp`/`system/vmrp` 组未更新；
  `deploy` 的 `detect_ids` 未去 CR 回退旧 GID。已改为去 CR、解析失败
  即报错，并用 `chown -R 89:<detected-gid>` 修正存档目录、文件及
  `system/vmrp`。
- 诊断核心 L1–L9 已闭环：实际 runtime 是 `system/vmrp`，`L4 OK`、
  `L8 rc=0`、`L9 loaded OK`，MRP《星辰变》成功运行；正式 release
  VMRP 已恢复。
- **最终状态（2026-12-08）**：P2 功能验收 PASS；RC ACCEPTED；
  发布冻结。最终 BAR + `deploy-136.sh` 完成干净安装回归：
  Java/MRP《星辰变》启动、存档、音频、B 慢动作、MRP 重新进入读取
  全部通过。干净安装后 GID 实测 `10192`，deploy 动态修正
  `saves/*`、`system/vmrp` 为 `89:10192`（2775/0664）。
- BAR SHA256 保持
  `73a063e79286b79d2c7b430ec2b296126a328afb5a377124a06098221f3730c3`；
  不再重新打包或修改核心。
- 诊断日志、诊断核心已清理；正式 release nano（`cksum 2370928065`）
  已重新部署，现有存档加载成功。
- 独立遗留：`System.currentTimeMillis()` 返回 uptime 而非 Unix epoch，
  不影响本次存档，另单处理。
