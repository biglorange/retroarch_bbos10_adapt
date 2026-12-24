# 已知问题与限制（1.3.6.3-ES2 / Q10）

> **历史技术参考（2026-12-24 文档治理）**：本文件记录历史问题与限制，**不代表当前项目状态或待办清单**。当前状态唯一以根 [`../../PROJECT-STATE.md`](../../PROJECT-STATE.md) 为准（`PROJECT-CLOSED / MAINTENANCE-ONLY`，M11 为最终验证基线；不创建 M13，不重开历史调查）。文中提到的 `PAUSED / RC BASELINE FROZEN`、2026-12-07 RC BAR 及旧节号/旧路径均为当时历史快照；LFS64 已集成并默认开启（历史实验记录见归档的 `PROJECT-STATE-HISTORY-20261224.md` 第 4 节），遗留事项分类以根 `PROJECT-STATE.md` 为准。

更新：2026-12-08（历史记录；新增 `KI-JAVA-002` 音频观察）

## 1. SD 卡 FAT32 + 32 位 readdir（2026-12-09 历史实验记录；当前源码基线已集成 LFS64）

- 前端 `RetroArch` 与核心都导入 32 位 `readdir`；SD 卡为 FAT32。
- 这是**通用 ABI 坑**，不是 RA 特有：本工作区 97 个会枚举目录的 ARM 二进制
  全部是 32 位 `readdir`、0 个 `readdir64`（含旧 1.0.2 前端、`bbtunneld`、
  `q10_installer.bin`）；QNX 系统工具 `/base/bin/ls` 反而是 `readdir64`，
  所以同一目录 `ls` 能列、RA 不能列。详见证据文档 §1.1。
- `ROMS/Mrp`、`ROMS/J2ME`、`ROMS/Java` 的子项 inode/offset 超出 32 位
  `readdir` ABI，浏览器只显示 “No Items”。
- 当前部署仍用 qnx6 规避：
  `/accounts/1000/shared/misc/retroarch/content/`。
  **注意**：SD 卡上任意目录都可能复发（目前证据指向：目录数据簇落在 2 GiB
  之后时会失效，与目录名/内容无关；`ROMS/Mrp`、`J2ME`、`Java` 是命令行后写入的，
  簇靠后，所以恰好是这三个——这条因果链的最后一步仍需设备实测确认）。
  qnx6 `content/` 仍是当前唯一稳定规避。
- **2026-12-09 服务端闭环（PASS，未上设备）**：
  - 修复只有一个编译参数：`-D_FILE_OFFSET_BITS=64`（QNX 由它推导
    `__OFF_BITS__=64`，`readdir/stat/lseek/open/fopen` 头文件别名到 `*64`）。
    不需要手写 `-D__OFF_BITS__=64`。
  - 前端源码：`ShiftyAxel/RetroArch@f6ebcebf`（1.3.6.3-ES2 最近公开快照）；
    原始构建命令取自线上二进制 `.GCC.command.line`（单 TU `griffin.c`、
    gcc 4.6.3、`-O2 -fPIE -mcpu=cortex-a9 -mfpu=neon`）。
  - ABI 前后对比：只 5 个导入符号变化（`readdir→readdir64` 等），
    导出符号与 `DT_NEEDED` 不变。行为复现：FUSE 大 `d_off` 目录下
    32 位构建只回 `.`/`..` + `EOVERFLOW`，64 位构建全部列出。
  - 核心 VMRP / nano_j2me 也导入 32 位 `readdir`，已按同一 flag 重建 verify
    通过（ABI 仅 off_t 家族），**但本轮不部署**。
  - 脚本：`scripts/build-retroarch-136.sh`、`scripts/check-offbits-abi.sh`、
    `scripts/build-cores-off64.sh`、`tests/offbits-fuse/`。
  - 证据：`logs/P2-20261209/FAT32-READDIR64-EVIDENCE.md`（一页总结：
    `FAT32-READDIR64-SUMMARY.md`）。
  - 2026-12-09 已请 ChatGPT 外部复核（`logs/P2-20261209/chatgpt-consult-20261209.md`）：
    QNX 官方文档确认 32 位 `readdir` 会 `EOVERFLOW`，
    `-D_FILE_OFFSET_BITS=64` 是官方正确路径；但 `fs-dos.so` 的 `d_offset`
    编码仍未证实，需设备侧探针实测。
- **设备验证（2026-12-09，第三版前端）PASS**：SD 卡 `ROMS/Mrp`(23)、
  `J2ME`(13)、`Java`(1) 直接浏览正常列出，不再 No Items；语言/GLUI 布局/
  字号正常；音量键正常。已安装前端 1,841,998 B / cksum `925758116`。
  未验证：从 SD 卡直接启动 MRP/JAR、syskey 专项特性。
- **前两版失败原因（与 readdir 无关）**：公开快照的
  `platform_qnx.c` 配置路径是相对 `app/native/retroarch.cfg`，读不到真实
  `shared/misc/retroarch/retroarch.cfg`（语言/菜单/字体回默认）；并且
  vtable 的 `get_metrics` 为 NULL，缺 DPI（GLUI 字号 = DPI/9 → 小字）。
  已用 `patches/.../0002-qnx-platform-parity.patch` 修好：按 BB10 sandbox
  cwd 拼路径、严格校验、补 `SCREEN_PROPERTY_DPI` 查询（回退 345）。
- 启动弹窗 `Blackberry keypad (82/66) not configured.`：新 `qnx_joypad.c`
  把内置键盘当手柄枚举，已设 `input_autodetect_enable = "false"`。
- **未解决/未验证（2026-12-09 历史记录）**：设备上真实 FAT32 SD 浏览、驱动无回归；
  发布用的源码缺 BB10 navigator 侧键事件（`libbps` 的
  `navigator_event_get_syskey_key`）的**调用点**，公开仓库没有，上设备前需确认
  或补回。该阶段记录为“服务端 PASS / 设备待验证”；后续 2026-12-09 第三版前端设备验证 PASS 记录保留于上文，2026-12-07 冻结 RC BAR 不包含 LFS64（当前状态与 LFS64 默认开启见根 `PROJECT-STATE.md`）。
- 任务提示词见 `docs/archive/NEXT-TASK-READDIR64.md`。

## 2. 结束游戏后 RA 闪退并自动打开语音助手（已修复并真机验证）

- **根因**：VMRP 的 guest `exit` / `mr_exit` 最终走到
  `bridge.c::br_exit()` 或 `mr_exit` 的 NULL handler；前者 `exit(0)`，
  后者被 `bridge_dispatch()` 以 `exit(1)` 终止，均会杀掉整个 RetroArch
  进程，BB10 回桌面并可能唤起 Voice Assistant。不是 SHUTDOWN。
- **修复（采用既有 mrp-exit-v4 设计并补 0xD8）**：
  - `br_exit()` 通过 `bridge_set_exit_callback()` 通知 libretro 层；
  - `mr_exit`（0xD8）映射到 `br_mr_exit`，不再走 NULL handler 的 `exit(1)`；
  - `retro_run()` 在 guest 退出后跳过 guest/timer，输出黑屏 + 静音帧；
  - 继续 `input_poll_cb()`，保持 BB10 输入事件和菜单热键可用；
  - 只发一次 `SET_MESSAGE`；**不发送 SHUTDOWN**。
- 新核心（2026-12-07 重新构建，移除键盘 E/Q 软键别名）：306,639 B，
  `cksum 2524938555`，SHA256 `93f7635a…`。行为仍是 host callback +
  黑屏/静音帧，不发送 SHUTDOWN。
- **真机验证（2026-12-07）**：游戏内退出后 RA 保持运行、黑屏 +
  “Game ended…”，左 Shift 打开菜单 → Close Content → 重新加载游戏 →
  再次退出，全程无 assistant。
- **与 Java 的差异（遗留优化）**：Java/nano 游戏退出后正常回到 RA 界面；
  VMRP 目前停留在黑屏，需要左 Shift → Close Content。当前设计优先保证
  不杀前端；后续可参考 nano 的 SHUTDOWN + dummy core 路径评估对齐，
  但不要把“已安全退出”回退成 `exit(0)`/`exit(1)`。
- nano 的 SHUTDOWN 是另一条路径；若 J2ME 结束游戏异常，再单独做
  `NJ_LIBRETRO_NO_SHUTDOWN=ON` 单变量实验（暂未改）。




## 3. 键位

- 已修复：`k` 只攻击（帧步进移到 `v`）、`p` 暂停/恢复、`o` 不再触发录像。
- FC（FCEUmm）：RShift → `input_player1_start_btn="226"` 已能 START；
  `input_probe` CSV 记录 `303 → PAD,3 START`、`k → PAD,8 A`。
- Java（nano_j2me）：RShift 在测试程序中得到数字 `5`。
- VMRP：RShift 有响应；源码 `map_joypad(START) = MR_KEY_SEND`，核心发的
  确实是 `MR_KEY_SEND`。`gxcb` 把 SEND 表现为攻击，属于该游戏行为，不据此
  修改核心映射。
- 2026-12-07 未找到 SEND/接听语义明确且可复现的 MRP 游戏；暂按“可能正常”
  记录，相关验证延后，不阻塞当前发布回归。后续可写一个最小 MRP 探针显示
  `mr_event` 收到的键值，或静态扫描 MRP 库中显式使用 SEND 的游戏。
- Enter（`13`）在测试程序中没有产生 `PAD,2 SELECT`；Select 仍沿用
  `i`/`105` 映射。
- **热键冲突修正（2026-12-07）**：MRP 的 `E` 是游戏右软键，Java 的
  `Space` 是普通攻击；RA 热键改为 `G = 快进`、`B = 慢动作`，
  `E`/`Space` 不再绑定 RA 热键。
- **VMRP 软键别名清理（2026-12-07）**：删除 `RETROK_e -> 右软键`、
  `RETROK_q -> 左软键` 两条键盘别名；保留 `Y/B -> 右软键`、
  `Q/X -> 左软键` 的手柄映射。E 完全空闲，避免按 W 时误触。
  新核心 `cksum 2524938555`。nano 的
  `RETROK_SPACE -> NJ_KEY_FIRE` 保持不变。
- Java 的 `Backspace -> SOFTRIGHT` 先记录（`JAVA-KEY-001`），暂不修改。
- `H` 仍是 RA 的 reset 热键；用户要求先记录、暂不处理。

## 4. 中文文件名

- UTF-8 中文 MRP/JAR 已验证可加载。
- 非 ASCII MRP 的 Mythroad `PackName` 会映射为 `game_<hash>.mrp`；
  普通商业 MRP 不使用该字段。
- GBK 文件名在日志/菜单中可能显示乱码，但 `fopen` 仍按字节工作。

## 5. UI / 字体

- 中文启动、MaterialUI 中文字体已通过替换
  `data/assets/glui/font.ttf` 修复。
- 若以后更换菜单驱动（XMB/GLUI），需要同时设置 `xmb_font`；
  `video_font_path` 只覆盖 OSD。
- 1.3.6 BB10 的真实配置目录是
  `/accounts/1000/shared/misc/retroarch/`，不是 `appdata/data/`；
  配置解析为 **首个同名键优先**。

## 6. 缺失的 stock 核心 info

- 已补：`fceu_next_libretro.info`、`snes9x_next_libretro.info`
  （放入 `appdata/data/info/`），否则核心列表显示 `.so` 文件名。

## 7. Java 游戏画面铺满全屏（已修复并真机验证）

- **根因**：nano 的 CMake 选项 `NJ_LIBRETRO_LETTERBOX` 默认 `auto`；
  只有显式传 `enabled` 才定义 `NJ_LR_DEFAULT_LETTERBOX="enabled"`，
  源码在未定义时默认 `"disabled"`。
- 旧构建没有传该选项，核心输出 240×320，前端 `video_aspect_ratio=1.0`
  把它拉成 720×720，所以星辰变铺满全屏。
- **修复**：`scripts/build-nano-136.sh` 使用独立的
  `work/build/nano-letterbox`，显式传
  `-DNJ_LIBRETRO_LETTERBOX=enabled`，不 clone/reset/clean 源码。
  构建缓存已确认 `NJ_LIBRETRO_LETTERBOX:STRING=enabled`，编译参数包含
  `NJ_LR_DEFAULT_LETTERBOX="enabled"`。
- 预期输出：核心 320×320，内部 240×320 居中，左右各 40 px 黑边；
  按 1:1 放大 2.25 倍后游戏区 540×720，左右各 90 px 黑边。
- 设备 `retroarch-core-options.cfg` 含 v2/legacy 混写行；
  `deploy-136.sh` 会保留原文件并追加精确的
  `nano_j2me_letterbox = "enabled"`，避免旧值覆盖编译默认。
- 2026-12-07 已部署新 nano（2,895,899 B，`cksum 2370928065`）。
- **真机验证（2026-12-07）**：Java《星辰变》显示正常，左右黑边，
  不再铺满全屏。
- 设备上精确键 `nano_j2me_letterbox = "enabled"` 只有一份；重复 apply
  不会追加。`retroarch-core-options.cfg` 的 v2/legacy 混写格式保持现状，
  不做整体转换，避免破坏其他核心选项。

## 8. 配置部署路径（已修复）

- `scripts/deploy-136.sh` 之前写 `appdata/data/retroarch.cfg`，该文件不是
  1.3.6 实际加载的配置，导致部署“成功”但设置不生效。
- 现改为真实目录 `/accounts/1000/shared/misc/retroarch/`：
  - 主配置按首个同名键就地合并，不整份覆盖；
  - per-core 配置部署到同一目录；
  - cores/info/assets 仍走 `appdata/data`；
  - 修改前带 PID 时间戳备份，临时文件 + `mv` 原子替换，保留原元数据；
  - 重复 `--apply` 对内容未变的配置不重写；`--restore` 可回滚。
- 已验证：真实 apply 成功；隔离目录中 apply → 重复 apply → restore
  全部通过。

## 9. Java 存档无法保存/加载（已修复并真机验证）

- **现象**：Java《星辰变》设置能保存，但游戏进度存档不生成；退出再进入
  显示“没有存档”。
- **根因**：`saves/nano_j2me`、`saves/nano_j2me/xcb_49tj` 属主为
  `devuser:1000_shared`、权限 `2755`；RA 实际运行用户对目录没有写权限。
  它能改写已存在且为 `0666` 的 `start1_seting.rms`（设置），但不能新建
  `start1_game*.rms`、`start1_role.rms`、`start1_time.rms`（游戏进度）。
  游戏保存 UI 在调用保存函数后无条件提示“保存成功”，异常被吞掉，所以
  表面看是成功的。
- **诊断证据**：给 nano RMS 加临时日志后确认中文 RecordStore 名本身正常：
  `start1_game存档一` 的 UTF-8 字节为
  `7374617274315f67616d65e5ad98e6a1a3e4b880`，open/save/load 均成功。
- **修复**：
  - 存档目录改为 `apps:10188`，目录 `2775`（SetGID），文件 `0664`；
  - `deploy-136.sh` 只递归修正 `saves/nano_j2me`、`saves/vmrp` 的
    **目录**属组/权限，不递归改用户存档文件；
  - 正式 release nano 核心重新构建并部署，`cksum 2370928065`。
- **真机验证（2026-12-07）**：保存后生成
  `start1_game存档一.rms`（1406 B）、`start1_role.rms`（82 B）、
  `start1_time.rms`（56 B）；退出 RA 后重新进入，存档加载成功，进度恢复。
- **遗留但独立**：nano 的 `System.currentTimeMillis()` 仍返回运行时长
  （RMS trailer `last_modified` 是 2358/27443 这类值），不是 Unix epoch；
  不影响本次存档保存/加载，单独记录后续处理。

## 10. 发布前已知问题（不阻塞当前 P2）

| ID | 现象 | 影响 | 状态 |
|---|---|---|---|
| MRP-EXIT-001 | MRP 游戏退出后停在黑屏，需左 Shift → Close Content | 退出体验与 Java 不一致 | 遗留优化；当前设计避免杀 RA/语音助手 |
| MRP-AUDIO-001 | 切到无 BGM 场景时旧 MIDI BGM 约 1 秒后停止 | 短暂音乐延迟，无持续残留 | N/A — 待归因（游戏淡出或 RA 输出缓冲） |
| MRP-AUDIO-002 | `mj_stop()` 使用 hard kill，停止归因未完成 | 仅影响上述 1 秒现象的定位 | 代码已确认 hard kill，暂不改 |
| JAVA-TIME-001 | `System.currentTimeMillis()` 返回 uptime 而非 Unix epoch | 依赖真实墙上时间的 Java 应用可能异常 | 独立问题，后续评估 |
| JAVA-FF-001 | Java 游戏内 `G` 快进不生效（MRP 正常） | Java 快进不可用 | 用户暂不关心，记录不处理 |
| JAVA-KEY-001 | Java 中 Backspace 映射到 `SOFTRIGHT` | 额外软键入口，未发现冲突 | 记录，暂不修改 |
| KI-JAVA-001 | Assassin's Creed 持续运行一段时间后音频消失 | BGM 丢失、SFX 正常；循环夹具未复现 | OBSERVED / OPEN，已归档；剩余 AC 自身换曲序列；见第 14 节 |
| KI-JAVA-002 | Metal Slug 4 测试过程中全程未观察到音频输出，原因未确定 | 单游戏音频缺失；同批 NFS 音频正常 | OBSERVED / OPEN；通用 MIDI/单 Player/双 Player 交接已验证；设备日志受 1.3.6 限制，转 KI-JAVA-001；见第 14 节 |
| MRP-GID-001 | 干净安装后 app GID 变化，旧 `saves/vmrp`/`system/vmrp` 组未更新，MRP 载入失败 | MRP 无法启动 | **已修复并 release 复验通过**：deploy 动态检测 GID，修正 `saves/*`、`system/vmrp` |
| MRP-CORE-001 | 误把 `libretro_path` 当作运行中核心 | 容易误判实际加载核心 | **已确认并记录**：`pidin mem` 显示 `rp_libretro_qnx.so`（VMRP）；规则见第 11 节 |

## 11. 核心身份判断（避免再次误判）

- `retroarch.cfg` 的 `libretro_path` 只是**保存的当前/上次核心配置**，不能单独证明
  运行中的核心。
- `Load Core` 选择核心；`Load Content` 把内容交给**当前已加载核心**。
- `content_history.lpl` 的 `core_path` 只用于历史记录重新加载；不能代替进程检查。
- 确认实际核心的优先级：
  1. `pidin mem -p <RA pid>` 查看已映射的核心 `.so`；
  2. 核心自身诊断日志；
  3. RetroArch 日志；
  4. 最后才参考 `libretro_path`/history。
- 2026-12-08 实测：手动 Load Core 选 VMRP 后，`pidin mem` 显示
  `rp_libretro_qnx.so`（QNX 截断名，对应 `vmrp_libretro_qnx.so`），
  证明 VMRP 已加载；MRP 失败属于 VMRP runtime/启动流程，不是选错 nano。
- 诊断核心 L1–L9 已成功闭环：`L3 runtime=/.../system/vmrp`、
  `L4 prepare_runtime OK`、`L5 chdir OK`、`L7 have_game=1`、
  `L8 startVmrp rc=0`、`L9 loaded OK`；MRP《星辰变》成功运行。
- 根因是 `system/vmrp` 仍是旧 GID/权限；已 `chown -R 89:10190`、
  目录 `2775`、文件 `0664`，并把 `system/vmrp` 加入 deploy 安装后修正。
  诊断核心已恢复为正式 release VMRP（`2524938555 / 306639`）。

## 12. VMRP Runtime / 实际存档路径

- 在 Q10 / RetroArch 1.3.6.3-ES2 上，`GET_SAVE_DIRECTORY` 返回空字符串。
- VMRP 的实际 runtime 和存档目录是：
  `/accounts/1000/shared/misc/retroarch/system/vmrp`
- `saves/vmrp` 仍保留（含历史文件），但**不是当前已验证的 VMRP 默认
  写入目录**；不要在没有调用链证据时把空 `save_dir` 自动映射到
  `saves/vmrp`。
- 干净安装后 app GID 会变化（已观察到 `10188`、`10190`、`10192`），
  deploy 必须动态读取并同时修正 `saves/nano_j2me`、`saves/vmrp`、
  `system/vmrp` 的属主/权限；不能写死 GID。
- 诊断当前核心/路径的优先级见第 11 节；不要仅凭 `libretro_path` 判断。

以上均不阻塞 P2 存档/音频/切换回归；正式发布前只需在测试记录中明确写出。

## 13. 历史发布状态（2026-12-08 记录；当前状态见 PROJECT-STATE.md）

- P2：PASS
- Release Candidate：ACCEPTED（当时记录“冻结已解除”，仅指当轮发布冻结；2026-12-08 当时状态为 `PAUSED — RC BASELINE FROZEN`；当前状态见根 `PROJECT-STATE.md`，本轮不重建 BAR）
- 最终 BAR：`dist/RetroArch-1_3_6_3-ES2-ra136-20261207.bar`
  SHA256 `73a063e79286b79d2c7b430ec2b296126a328afb5a377124a06098221f3730c3`
- 部署脚本：`scripts/deploy-136.sh`
- 干净安装后 GID 实测为 `10192`；deploy 动态识别并修正
  `saves/nano_j2me`、`saves/vmrp`、`system/vmrp` 为 `89:10192`、
  目录 `2775`、文件 `0664`。
- 最终验收：Java/MRP《星辰变》启动、存档、该游戏音频、B 慢动作、
  MRP 退出后重新读取全部通过；不代表其他 Java 游戏的音频兼容性已全面验证。
- 兼容性抽样证据：batch 1（4 样本）+ batch 2（5 样本），共 9 样本；
  batch 2 35 项 = PASS 30 / FAIL 1 / NOT VERIFIED 4，无崩溃、卡死、退出失败。
  见 `logs/P2-20261208/`，索引 `logs/INDEX.md`。
- 发布遗留（非阻塞）：`KI-JAVA-001`、`KI-JAVA-002`（见第 14 节）。

## 14. 发布后音频跟进（2026-12-08）

两条均仅有现象记录，没有根因证据；不要写成已确认的核心缺陷。

### KI-JAVA-001 — AC 运行后音频消失（batch 1）

- 现象：Assassin's Creed 启动音频正常，持续运行一段时间后消失；退出正常。
- 离线准备（2026-12-09）：JAR 626,894 B / cksum `4052680843`；音频为 11 个 MIDI
  + 5 个 WAV，共用一个 Player `cZ`；`V(int)` 在 `realize()` 后立即关闭
  InputStream，`g(int,int)` 负责 start/stop。详见
  `logs/P2-20261208/audio-kijava001-retest-plan.md`。
- 设备复测（2026-12-09，当前 RC）：SOUND ON 后起始有声；约 30 秒加载过场静音
  （可能正常）；约 1.5–2 分钟第二次加载/进度条时 BGM 丢失。此后 SFX 一直正常，
  画面/输入正常；60 秒、菜单/切场景均不恢复；SOUND 关开只恢复约 3 秒；回菜单
  界面 BGM 又恢复；退出无残留。见
  `logs/P2-20261208/audio-kijava001-retest-result.md`。
- 代码事实：`g(int,int)` 换曲时 stop/deallocate、close 旧 Player、`System.gc()`，
  再由 `V(int)` 重新 createPlayer、realize 后关流、`setLoopCount`/start；BGM 是
  循环 MIDI，SFX 走另一条短音路径。与 nano_j2me Round 93 的循环 MIDI 失源/重启
  失败形态高度相似。
- 判定：BGM 特定的 Player 生命周期/循环问题，SFX 和全局音频输出未受影响；
  仍为 OBSERVED / OPEN，不阻塞发布，未修改核心。
- 最小循环夹具（2026-12-09）：`loop_midi.jar` 按
  createPlayer→realize→关流→`System.gc()`→`setLoopCount(-1)`→start，运行中每
  5 秒再 GC 一次；Q10 上连续 3 分钟、两次均未丢失，屏幕计时正常、退出正常。
  **核心循环/GC 路径未复现**；剩余差异更可能在 AC 自身的换曲序列
  （close 旧 Player + `System.gc()` + 重新 createPlayer）。
- 决定：用户要求本轮记录到此为止，不再继续查；KI-JAVA-001 归档为
  OBSERVED / OPEN，后续如需再开专项。

### KI-JAVA-002 — Metal Slug 4 未观察到音频输出（batch 2）

- 现象：`Java/en/Metal_Slug_4_Mobile.jar` 从启动到退出全程无声；载入、运行、
  `B` 慢动作、退出正常。同批 Need for Speed Most Wanted 音频正常。
- 离线取证（2026-12-08，只读）：JAR 内音频全部为 9 个标准 MIDI（type 0/1），
  无 WAV/AMR/MP3/AAC；游戏走 `createPlayer("audio/midi")`；当前核心能识别资源
  并创建 MIDI Player，无解码错误。1.0.2 与 RC 核心的导出符号、依赖一致，字符串
  差异仅见按键描述与 `Fast loading`，无音频/MIDI 相关项。**未验证** `Player.start()`、
  PCM 生成和设备端输出，不能据此认定“播放正常”。详见
  `logs/P2-20261208/audio-kijava002-offline.md`。
- 未验证：同 JAR 在旧 1.0.2 构建上的 A/B（1.0.2 包仍在设备上，其核心是另一个
  0.5.65 构建）；游戏内是否实际调用了 `Player.start()`、音量是否为零。
- 设备基线（2026-12-09，当前 RC）：进入第一关，主菜单与第一关 BGM 均无、第一关
  SFX 无；设备媒体音量 100%、扬声器输出，同会话 NFS 阳性对照有声；JAR cksum 与
  离线副本一致；游戏 RMS `b.rms` 中 sound/music 均为开。菜单 SFX、退出残留
  NOT VERIFIED。见 `logs/P2-20261208/audio-kijava002-device-baseline.md`。
- 1.0.2 对照（2026-12-09）：同一 JAR、同样步骤，1.0.2 也无声，options 显示
  MUSIC/SOUND ON。两种前端均复现，**1.3.6 前端回归已排除**；详见
  `logs/P2-20261208/audio-kijava002-ab-result.md`。
- 离线渲染（2026-12-09）：9 个 MIDI 全部经同一 nano_j2me 渲染器输出非零 PCM
  （peak ≈ 13k–20k，RMS ≈ 0.6k–5k）；其中 654400 / 13665 帧正好对应游戏创建的
  菜单 BGM / 菜单 SFX Player。失败点在播放启动或输出，不是 MIDI 解码。
- 主机受控实验（2026-12-09）：首次进入有 `PLAY SOUNDS? <SOUND WILL DEFAULT TO
  OFF IN 8>` 提示；`SOUND OFF` 时只创建 Player、不启动、无 PCM；把 OPTIONS 的
  `SOUND` 改为 ON 后立即出现 `media: started Player ... frames=654400` 并产生
  PCM。见 `logs/P2-20261208/audio-kijava002-host-sound-gate.md`。
- 设备复核（2026-12-09）：操作者确认设备 options 为 `SOUND ON`，但 1.3.6/1.0.2
  仍无 BGM/SFX；SOUND OFF→ON 后菜单 BGM 仍不出现。因此“选项关闭”只能解释主机
  实验，**不能解释设备静音**。
- NFS 判别（2026-12-09）：NFS 菜单/比赛 BGM 有声、引擎/碰撞 SFX 无声；NFS BGM
  确为 MIDI（`z.class` 按首字节 `M` 选 `audio/midi`，`n.class` 加载 4 个 `.mid`）。
  说明 QNX 上至少有一条 MIDI 播放链路可出声，**不是通用 MIDI 失效**；问题更像
  Metal Slug 的 MIDI 内容或调用序列特有。见
  `logs/P2-20261208/audio-kijava002-device-nfs-midi.md`。
- 判定：游戏门控、MIDI 解码、设备输出、前端版本、默认存档、通用 QNX MIDI 路径
  均已排除或削弱；剩余怀疑 Metal Slug 特有的 MIDI/启动交互，或该文件在 QNX 上的
  特有问题。仍不修改核心或映射。
- 隔离结果（2026-12-09）：由 `musicStageSelect.mid` 生成的 `mididemo_ms4.jar` 在
  Q10/1.3.6 上连续播放约 30 秒后正常结束，重复两次结果一致。**通用 MIDI 解码、
  单 Player 设备端播放和扬声器路径已验证正常**；但游戏创建了菜单 BGM 与菜单
  SFX 两个 Player，单 Player 夹具不能证明多 Player/PCM 交接正常。见
  `logs/P2-20261208/audio-kijava002-midi-isolation-result.md`。
- 判定：通用 MIDI 解码、单 Player 路径、扬声器输出已排除；剩余候选为 Metal Slug
  的 Player 生命周期/多 Player 交互/音频状态机，以及 nano_j2me 多 Player 或 PCM
  交接缺陷。**不能写死为“游戏自身问题”**；仍不修改核心或映射。
- 双 Player 设备结果（2026-12-09）：open/closed 两版一致。阶段 2 只有 SFX、
  阶段 3 停 SFX 后 BGM 恢复；阶段 5 同样只有 SFX，切换处有一声 BGM。与核心
  Round 94 的单 PCM 设备仲裁设计一致（后启动者接管，停止后交还），**交接本身
  正常，不支持 BGM+SFX 同时混音**；closed 与 open 无差异，关流不是此处原因。
  见 `logs/P2-20261208/audio-kijava002-two-player-plan.md`。
- 设备日志限制（2026-12-09）：RetroArch 1.3.6 二进制只有 `log_verbosity`，没有
  `log_to_file` / `log_dir`；`slog2info` 也没有核心 `media:`/`started Player`
  日志。临时日志配置已恢复。要拿 per-Player/PCM 设备日志需临时诊断核心，本轮
  不做。
- 判定：通用 MIDI、单 Player、双 Player 交接均已验证；剩余差异是 Metal Slug 自身
  的 Player 启动/停止序列，或夹具未覆盖的 QNX 交互。不能写死为“游戏 bug”，但
  核心交接缺陷的可能性已降低；不修改核心或映射。
- 后续：本轮到此为止，转 `KI-JAVA-001`（AC 音频消失）按独立 retest plan 复测；
  KI-JAVA-002 保持 OBSERVED / OPEN。

### 两条的关系

触发条件与故障层次未证明相同（前者是运行期状态变化，后者是从启动即缺失），
**分开跟进**，不合并为一条缺陷；如需汇总，只在发布说明里归入"音频兼容性"类别。
