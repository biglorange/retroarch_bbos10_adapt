# Q10 Java HD Present 优化跨标题兼容性、稳定性与生产核心验收报告（2026-12-27）

> 独立维护任务报告；项目保持 `PROJECT-CLOSED / MAINTENANCE-ONLY`，不创建 M13，不修改 M11 正式基线/历史证据，不 push。当前权威状态见 [`../../../PROJECT-STATE.md`](../../../PROJECT-STATE.md)；Q10 操作/权限唯一权威见 [`../../operations/Q10-DEVICE-OPERATIONS.md`](../../operations/Q10-DEVICE-OPERATIONS.md)。
>
> 本任务承接 [`Q10-JAVA-PERFORMANCE-OPTIMIZATION-20261227.md`](Q10-JAVA-PERFORMANCE-OPTIMIZATION-20261227.md)（`projects/java` 本地提交 `e27957c4`）。本轮**未修改任何源码**、未重新启用/合并 JIT、未改 M11 正式 BAR、未改全局 Host 配置；仅完成治理文档提交、完整回归/稳定性/CPU 对照/生产核心验收、设备恢复与文档归档。

## 1. 结论摘要

**整体验收：`PASS WITH ISSUES`。优化后生产核心验收（显示/呈现/兼容性/稳定性）：`PASS`。**

- **治理文档提交**：根仓库 `main` 本地 commit **`deb330a`**（`docs(governance): clarify review material package and full-diff coverage rules`），仅包含 `AGENTS.md`、`docs/operations/AGENT-POLICY.md`；未 push，未混入其他文件。
- **生产核心身份**：本轮从干净的 `projects/java` `bb10-clean` HEAD `e27957c4dc28e1f1320c1aa5b5df737f69417d5f80` 重新执行官方 `build-nano-136.sh` 构建，产物 cksum/size **`1992997825 2961850`**、SHA256 **`a8dd0a134f421fb511e0a0b4384280ffe153097b7668c30010a9ab0f98d92c9d`**，与上一轮生产核心身份一致；`build-info.json` 记录 `dirty=false`。设备端所有真机验收均使用该核心（每阶段写入后校验 cksum）。
- **主机完整回归**：优化核心完整 `ctest` **174 项中 170 通过、0 失败、4 项 skipped**（`check_sf2_loader`、`check_paint_pump`、`test_client_ui`、`check_libretro_3d_keys`），涵盖 `test_canvas_direct`、`test_hd_surfaces`、`test_libretro_frontend`、`check_libretro_determinism`、`check_libretro_multitouch`、`check_libretro_cheat`、`test_display_serially`、`test_gfx`、`test_clip`、`test_fullscreen`、`test_save`、`test_lifecycle`、`test_canvasitem`、`no_statics` 等。
- **主机像素回归矩阵**：基线与优化核心在 **117 个场景 / 每侧 873 帧**（11 种配置 × 多标题夹具）上所有 PPM 帧 **SHA256 逐字节一致（0 差异）**，117/117 场景 harness PASS。覆盖：默认、旋转 0/90/180/270、letterbox 开/关、RGB565/XRGB8888、屏幕 240×320/176×208/128×160/320×240、Canvas/Form/GameCanvas/延迟 Graphics/局部重绘/透明混合/Nokia overlay/字体/图像/尺寸行为/M3G/输入变色/特征夹具等。
- **直接呈递策略与公式**：外部只读策略测试 **60 checks / 0 failures**（全屏不透明 Canvas 走自身伴生表面；首/中/末像素 alpha<255 强制回退屏幕镜像；`hd_present_gpu=1` 与 `hd_present_any_surface=0` 回退；无关 Image 被 `nj_midp_hd_present_image` 拒绝）；RGB565 旧 64 位 pair / 新 32 位 pair / NEON 等价公式 **100,081 组样本 0 不一致**；`--cycle`（两次 load/run/unload）+ `--serialize-timing 2` 帧仍与基线逐字节一致。
- **Q10 真机像素等价**：默认配置的 **10 个夹具模式**（不透明 Canvas、透明混合、局部更新 3 状态、GameCanvas 2 状态、Nokia overlay、Form 及返回）基线 vs 优化核心 **raw source SHA256、PNG SHA256、解码 RGB 像素全部逐字节一致**；**6 个变体配置**（旋转 90/180/270、letterbox 关闭、屏幕 176×208、320×240）基线 vs 优化核心也全部逐字节一致（共 **16 组 baseline/optimized 图片对**，0 差异）；变体画面标记位置/哈希随 `data/core.dat` 选项实际变化，确认选项生效。
- **跨标题功能**：优化核心下 Pac-Man、贪吃蛇3、植物大战僵尸 240×320 中文版、Galaga 四个真实标题均成功加载/显示真实游戏画面（不可与锁屏页面混淆）、关键输入产生画面变化、日志 **0 ERROR / 2 条原有 GLSL WARN**、正常 `unload`/`run ended`/`deinit`。PvZ 启动提示截图哈希 `891894cb...` 与 Phase 2 已知提示一致；Snake 菜单/返回哈希 `9cfd67d6...`/`ecfc2fc6...` 与 Phase 2 已知一致。
- **长时间稳定性**：FlashDemo 高负载 soak 约 5.1 分钟（180 s 稳定负载期；26/26 poll 成功；CPU 中位单核 55.9%，0 error，2 原有 WARN，内存稳定于 19,668,992 B，前后截图不同，正常退出）；Pac-Man 约 **14.3 分钟** soak（79 次 live poll 中 6 次 SSH 超时已记录；71 个有效进程样本覆盖 750.6 s；CPU 78.2% 单核，内存全程恒定 19,668,992 B；0 error，2 原有 WARN；正常退出；起步截图处于迷宫玩法 `8f14d9...`，中/末截图回到标题画面 `292038c0...`）。均无崩溃、卡死、泄漏趋势或错误日志。
- **生产核心 CPU 对照**：同一确定性 FlashDemo 负载、同一匹配的 40 s gameplay 窗口内，基线核心 **92.8% 单核（46.4% 双核总能力）** → 优化核心 **53.4% 单核（26.7% 双核）**，下降 **39.4 个百分点（-42.5% 相对）**；两核心均 0 error/2 WARN、完整 unload/deinit、物理内存恒 19,668,992 B。方向与上一轮确定性 82.4%→40.8% 一致（不同 run 的设备/SSH 负载与音频/VSync 抖动造成绝对值偏差，保留原值）。
- **设备恢复**：优化核心/测试夹具/配置选项已全部恢复并核验：375 项用户数据清单 **100% 一致（mismatch 0）**、saves 372 文件、86 目录与备份完全一致；`content_history.lpl` `1424324192/8330`、`retroarch.cfg` `671725410/51449`、`retroarch-core-options.cfg` `2923845768/2959`、实际 core options `data/core.dat` `2677866620/747`（SHA256 `9cfe1efe...`）、app `3888707383/1857176`、appdata/native cores `nano 1377884008/2961669`、`vmrp 430869504/311782`；3 个临时测试 jar 删除；无 RetroArch/helper/请求文件；独立查询 `KEEP_AWAKES=0`；camera 12；PPS `state:c:none`；设备 `screenLocked`。
- **主要 issues/限制**：Host libretro frontend 在 CanvasItem 挂载时执行 save-state 请求会挂起（基线/优化主机核心均复现；CLI `test_canvasitem` 与真机 overlay 显示正常；判定为**既有问题、与本次优化无关、未扩大范围修复**）；Q10 SSH/live 轮询存在间歇超时与延迟启动；设备 2 分钟自动锁屏导致若干失败尝试（均已保留并按新证据重测）；设备实际 core options 文件为 `appdata/data/core.dat`，其基线快照在首批默认配置运行后才单独捕获（内容确认为默认值，初始未单列备份）；未做全量真实标题/3D/视频/XRGB 真机覆盖；未重新运行完整主机 200+ 全部测试，4 项 skipped；`Average monitor Hz` 受环境音频/VSync 抖动影响存在偏差。

## 2. 任务范围、基线与设备状态

- **授权范围**：必要的源码检查、构建、测试、Q10 有界测试操作、测试数据备份/恢复、日志和截图采集、必要的最小兼容性修复、安装本任务构建并验证身份的生产 BAR/核心（实际使用 appdata 核心替换并在结束时恢复，未安装新 BAR）、本地文档提交（不 push）。不修改无关系统配置、不重启、不卸载、不超出测试范围永久修改数据。
- **开始状态**：根仓库 `main` 完成 Part 1 治理提交 `deb330a` 后工作区干净；`projects/java` `bb10-clean` 干净 HEAD `e27957c4`；`projects/retroarch` `bb10-adapt` 干净 `c18ac95df`；`projects/mrp` `bb10-clean` 干净 `bf66fce`。本轮未修改任何子仓库源码。
- **正式/设备基线**：M11 正式 BAR `out/releases/m11-20261223/RetroArch.bar` 未触碰。设备基线 dev BAR 恢复状态：app `/apps/.../native/RetroArch` `3888707383/1857176`；native assets cores `vmrp 430869504/311782`、`nano 1377884008/2961669`；appdata `data/cores` 两者同 cksum（uid 89 / gid 10192 / 755）。
- **用户数据备份**：`.work/q10-java-verify/backup/retroarch-userdata-pre-verify.tar`（20,244,480 B，SHA256 `f1cb5ad04a802e2f1775cb613be07505722d8ce408363b9817d09b5c6f6a11fa`）、`pre-cksums-rel.txt`（375 项：372 saves + `retroarch.cfg` + `retroarch-core-options.cfg` + `content_history.lpl`）；`device-core-baseline.so`（`1377884008/2961669`）；新增 `.work/q10-java-verify/backup/core.dat.baseline`（`2677866620/747`，SHA256 `9cfe1efe2a237a584ebf6e9e88e837dcce143cbffc6e49e1d61e3dbfc1ecaa9e`）。
- **实际 core options 文件发现**：设备 `retroarch.cfg` 配置 `core_options_path = "data/core.dat"`，真实生效文件是 `<appdata>/data/core.dat`，而不是旧 `retroarch-core-options.cfg`（后者仍保持原 cksum 不变）。首次变体尝试误改了旧文件（未生效，截图全同默认配置，已作为失败尝试保留）；随后改用正确 `data/core.dat` 重跑并通过。`core.dat` 基线快照在首批默认配置运行后捕获，内容确认为默认选项（`device=generic`、`rotation=0`、`screen=240x320`、`letterbox=enabled` 等）+ `nes_palette`，测试结束恢复至该快照并校验。
- **设备锁屏与安全边界**：设备为图片/无凭据上滑锁屏 + 2 分钟自动锁定；所有解锁均为**无凭据上滑单次 `q10ctl swipe`**（每次锁屏事件前先 `screenshot` 确认锁屏画面；每事件 1 次，未超过 2 次上限），未输入/尝试任何密码或凭据，未修改锁屏/安全设置；未处理任何真实系统权限/安全确认弹窗。

## 3. 构建与代码身份

- **Host 基线与优化核心**：从 `git archive e27957c4^` / `e27957c4` 复制工作树并补齐被 `.gitignore` 忽略的生成夹具/桩后构建（Release，`NJ_BUILD_TESTS=ON`、`NJ_BUILD_CLI=ON`、`NJ_BUILD_LIBRETRO=ON`、`NJ_BUILD_SDL2=OFF`、`NJ_BUILD_POSIX_NETWORK=OFF`、`NJ_BUILD_WEB=OFF`、`NJ_BUILD_EMBEDDED_PORTS=OFF`、`NJ_LIBRETRO_LETTERBOX=enabled`）：
  - baseline `.so` cksum `230461312 5941744`，SHA256 记录于 `.work/q10-java-verify/host/host-evidence-summary.json`；
  - opt `.so` cksum `1936156640 5945840`。
- **QNX 生产核心**：`OUT_ROOT=.work/q10-java-verify/out-prod sh projects/java/bb10-adapt/scripts/build-nano-136.sh` PASS；产物 `.work/q10-java-verify/out-prod/cores/nano_j2me_libretro_qnx.so` = `1992997825 2961850`，SHA256 `a8dd0a13...`；`build-info.json`：branch `bb10-clean`、head `e27957c4...`、dirty=false、version `dev-ge27957c`；产物与上一轮任务构建逐字节同身份。
- **源码变更**：无。`projects/java`、`projects/retroarch`、`projects/mrp` 工作区保持干净；未修改 `.gitignore`、未改 Host 图片压缩/全局配置。

## 4. Host 验证

### 4.1 完整 ctest（优化后 Host 构建）

- 命令：`ctest --test-dir .work/q10-java-verify/host-build-opt -j4 --output-on-failure`；日志 `.work/q10-java-verify/host/ctest-opt-full.log`。
- 结果：**174 total，170 passed，0 failed，4 skipped**，39.71 s。skipped：`check_sf2_loader`、`check_paint_pump`、`test_client_ui`、`check_libretro_3d_keys`（均因前置条件/夹具未提供，保持原测试语义）。
- 关键通过项：`test_canvas_direct`、`test_hd_surfaces`、`test_libretro_frontend`、`check_libretro_determinism`、`check_libretro_multitouch`、`check_libretro_cheat`、`check_libretro_devices`、`test_libretro_log`、`test_display_serially`、`test_gfx`、`test_gfx_hd`、`test_clip`、`test_directgraphics`、`test_fullscreen`、`test_save`、`test_lifecycle`、`test_canvasitem`、`test_sizeorder`、`check_libretro_option_docs`、`no_statics`（37.59 s）。

### 4.2 基线 vs 优化像素矩阵

- 脚本/日志：`.work/q10-java-verify/scripts/run-host-matrix.sh`、`matrix-resume.log`、`matrix-extras.log`、`matrix-analysis.json`、`matrix-summary.txt`。
- 配置（11）：`default`、`rot90`、`rot180`、`rot270`、`noletterbox`、`xrgb`、`xrgb_rot90`、`screen176`（176x208）、`screen128`（128x160）、`screen320`（320x240）、`screen320_rot90`。
- 每配置夹具：`PresentVerifyDemo`（自建、仅 `.work`，覆盖不透明 Canvas / 半透明混合 / 局部 `repaint(x,y,w,h)` / GameCanvas / Form 返回）、`staticdemo`、`flashdemo`、`cvdemo`、`savedgfx`、`flushdemo`、`repaintdemo`、`sizedemo`、`featuredemo`；额外 `clipdemo`、`imagesdemo`、`textdemo`、`alphademo`、`m3gdemo`、`keysdemo`（在 `default`/`rot90`/`xrgb`）。
- 结果：**117 场景，base 873 帧 vs opt 873 帧，diff 0；117/117 日志 PASS；无零帧场景**。每场景都使用 `--set nano_j2me_deterministic=enabled --pace-us 16667`，dump 帧保留在 `.work/q10-java-verify/host/matrix/<cfg>.<fixture>/{base,opt}/frame-*.ppm`。
- `PresentVerifyDemo` 行为核对（默认配置，base 与 opt 日志/帧一致）：
  - 日志覆盖 `VFY show mode=0/1/2/3/5`、`VFY partial repaint x=20 y=96 w=88 h=32`、`x=68 ...` 与 `VFY form back`；
  - alpha 帧物理像素 (136,126) = `(189,186,0)`（约等于 50% 半透明图叠加黄色的 RGB565 量化结果），默认不透明帧同点为 `(123,130,197)`；
  - 局部更新帧 40/50/60 的洋红标记包围盒分别为 `[120,192,199,255]`、`[216,192,295,255]`、`[312,192,391,255]`（每块 4864 像素）；帧 40→50 差异只落在 `[120,192,295,255]` 的旧/新标记区域（10207 像素），帧 50→60 同理落在 `[216,192,391,255]`，背景与其余像素不变。
- 额外：`--cycle`（load/run/unload 两次）+ `--serialize-timing 2` 在 `PresentVerifyDemo` 上 baseline/opt 均 PASS 且 4 个 dump 帧 SHA256 一致（`.work/q10-java-verify/host/cycle/`）。

### 4.3 直接呈递策略测试与公式核对

- 外部只读 C 测试 `.work/q10-java-verify/host/test_present_policy.c`（链接优化 Host `libnj2me.a`，源码来自当前快照；不修改仓库）：**60 checks，0 failures**（日志 `.work/q10-java-verify/host/test_present_policy.log`）。验证：不透明全屏 Canvas 收到自身 480×640 伴生表面而非屏幕镜像；仅在逻辑 Canvas 中央或最后一行最后一像素设置 alpha<255 时均回退到屏幕镜像；恢复不透明后重新走直接呈递；`hd_present_gpu=1`/`hd_present_any_surface=0` 回退；无匹配伴生表面的普通 Image 被 `nj_midp_hd_present_image` 返回 0。
- RGB565 公式独立对照（Python 模拟旧 64 位 pair、新 32 位 pair 及 NEON 逐 lane 表达式）：**100,081 组（100,000 随机 + 边界组合）0 不一致**（`.work/q10-java-verify/host/convert-formula.json`）。Host x86 帧矩阵验证标量回退路径，Q10 真机截图验证 NEON 路径。

### 4.4 Host 既有问题记录（非本轮引入）

- Host libretro frontend 在 Nokia `CanvasGraphicsItem` 挂载时执行默认 save-state 往返会挂起在 `serialize_writes_state`（`--timeout` 报 watchdog）：使用自建 `PresentVerifyDemo` mode4 与既有 `canvasitemdemo.jar` 在**基线与优化 Host 核心均复现**，已 dump 的 2 帧基线与优化逐字节一致（`overlay-base/overlay-opt`）；CLI `test_canvasitem` 通过，Q10 真机 overlay 模式显示与基线逐像素一致。结论：**既有 Host/libretro save-state 交互问题，与本次显示优化无关，未扩大范围修复**（保留为 issue/后续独立事项）。

## 5. Q10 真机验证

所有真机操作使用 `.work/q10-java-verify/scripts/` 主机侧有界脚本；`q10ctl launch` 均在 `Q10_PASSWORD` 环境变量下使用（未记录/回显凭据）；每次输入/截图写 `out/logs/input-events.jsonl` 与 `out/logs/test-runs/` 归档。设备测试期间因 2 分钟自动锁屏/会话间隙锁定、SSH 间歇超时/启动延迟发生了若干失败尝试（详见 §6），均保留原始 run/日志；有效测试均以基线 vs 优化或独立有效 run 记录。

### 5.1 生产核心部署身份

- 写入 `appdata/data/cores/nano_j2me_libretro_qnx.so` 后设备 cksum `1992997825 2961850`（owner `89/10192`、mode 755），与 Host 重新构建产物 SHA256 一致；测试过程中基线与优化核心切换均核验 cksum；结束时恢复基线核心 `1377884008 2961669`。

### 5.2 夹具模式矩阵（默认配置，基线与优化核心）

- 默认配置（rotation 0、letterbox enabled、屏幕 240x320）下 `vfy-PresentVerifyDemo.jar` 10 个截图检查点，优化与基线各自独立运行；**10/10 raw source SHA256、PNG SHA256、解码 RGB 像素全部一致**：

| 模式/检查点 | 优化/基线 raw source SHA256（前 12 位） | PNG SHA256（前 12 位） |
|---|---|---|
| m0-opaque | `b3e617ac88a1` | `47b506a6a1f3` |
| m1-alpha | `cf4f3f2fd0e2` | `570112c024fd` |
| m2-partial0 | `bb30512d2df5` | `c2dc2befb04b` |
| m2-partial1 | `cd2f614cd7e6` | `9442cccec846` |
| m2-partial2 | `6e37396edf22` | `2f83e161df66` |
| m3-gamecanvas0 | `6281681cf6d6` | `01ab811d65b8` |
| m3-gamecanvas1 | `330cd43ef766` | `7d2bd8e6001d` |
| m4-overlay | `795d18d05835` | `2eb21b0650e3` |
| m5-form | `65952d55ab93` | `a643a1b98de9` |
| m5-back | `b3e617ac88a1` | `47b506a6a1f3` |

- 优化核心日志记录 `running PresentVerifyDemo`，各键位切换/mode 生效；局部更新标记在真机截图中随 select 移动；overlay 绿色 item 显示正常；Form→返回恢复不透明 Canvas。
- 默认配置前后设备像素等价、alpha 混合/局部更新/GameCanvas/overlay/Form 生命周期全部通过；`m5-back` 与 `m0-opaque` raw SHA256 一致。

### 5.3 旋转 / letterbox / 屏幕尺寸变体（基线 vs 优化）

- 通过正确文件 `<appdata>/data/core.dat` 修改并核验 cksum 后运行 `vfy-PresentVerifyDemo.jar` mode0（静态不透明图案，含四角/中心色块与文字）；每个变体基线与优化各独立 run，**6/6 raw source SHA256、PNG SHA256 与解码像素逐字节一致**：

| 变体 | core.dat 值 | 优化/基线 raw source SHA256（前 12 位） | 画面标记/几何确认 |
|---|---|---|---|
| rot90 | rotation=90 | `0badba5a4d17` | 红/绿标记位置旋转，与默认不同 |
| rot180 | rotation=180 | `cc960b978559` | 红/绿标记位置 180° 变化 |
| rot270 | rotation=270 | `6331564c9ce4` | 标记位置反向旋转变化 |
| noletterbox | letterbox=disabled | `0c8db43a1709` | 画面填充几何与 letterbox 不同 |
| screen176 | screen=176x208 | `a0d7502cbaca` | 输出几何/标记位置变化 |
| screen320 | screen=320x240 | `c85c91f7a9d8` | 横屏几何/标记位置变化 |

- 变体截图 raw 哈希彼此不同且均与默认配置 `b3e617ac88a1` 不同，证明选项实际生效；基线/优化完全等价。设备端未测试 XRGB8888（Host 矩阵已覆盖）。

### 5.4 真实 Java 标题兼容性（优化生产核心）

| 标题 | 内容路径（设备） | MIDlet/log | 检查点截图（PNG SHA256 前 12 位） | 日志/生命周期 |
|---|---|---|---|---|
| Pac-Man | `content/J2ME/ETC/Pac-Man.jar` | `running Pacman` | s01-title `af76802fb3e7`；s02-gameplay `f1bdec331875`（1 PLAYER GAME 模式菜单）；s03/s04 同 `f1bdec331875` | 0 error / 2 原有 WARN；完整 unload/deinit；短会话 d/w/a/z 未进入迷宫（沿用菜单画面），见 §6 |
| 贪吃蛇3 | `ROMS/J2ME/休闲益智/贪吃蛇3.jar` | `running GameMIDlet` | s01-menu `9cfd67d67a6d`；s02-menu-z `ecfc2fc6c3ba`；s03-after-return `030085906148`；s04-after-y `9cfd67d67a6d` | 0 error / 2 WARN；unload/deinit；z/return/y 画面变化与 Phase 2 已知哈希一致 |
| 植物大战僵尸 240x320 中文版 | `ROMS/J2ME/休闲益智/植物大战僵尸_240x320_中文版.jar` | `running Game` | s01-prompt `891894cb4704`（与 Phase 2 提示一致）；s02-menu `524c2b4d8bc1`；s03-after-k `bb1014fc11c6` | 0 error / 2 WARN；unload/deinit；return/k 画面变化 |
| Galaga | `content/J2ME/ETC/Galaga.jar` | `running gaplus` | s01-title `916106d12bef`；s02-after-start `a2f671d45563` | 0 error / 2 WARN；unload/deinit；return/5 画面变化 |

- 四个标题均实际渲染游戏画面（非黑屏/非锁屏），并在结束后由 `escape` 正常关闭应用、核心 unload/deinit；各会话设备状态前后正常、keep-awake 清理 `cleanup_confirmed=true`。
- Pac-Man 14 分钟 soak 的起始截图 `8f14d9...` 处于迷宫玩法（score 70，PAUSE 提示），中/末截图 `292038c0...` 为回到标题画面；说明游戏在长时运行中发生玩法→标题画面切换后继续稳定运行，而非仅运行静态黑屏。

### 5.5 长时间稳定性

- **FlashDemo 高负载 soak（优化核心）**：会话 `java-verify-opt-soak-flash2`（run `20261227T074915Z-java-verify-opt-soak-flash2-cc77cf`）总时长 307.3 s（含启动/退出；180 s 稳定负载窗口）；26/26 live poll 成功；24 个进程样本覆盖 236.77 s：CPU **55.89% 单核（27.95% 双核）**，区间中位 58.87%（40.79–72.25%）；`map_phys` 加载期 13,025,280 B 后稳定 19,668,992 B 至结束；日志 0 ERROR / 2 原有 GLSL WARN、完整 unload/deinit；首/末截图 raw `d9c66676...` / `9ca0c0f2...` 不同（画面持续更新）；`Average monitor Hz: 54.725551 (18.878% deviation)`（环境音频/VSync 抖动，保留原值）。
- **Pac-Man 14 分钟 soak（优化核心）**：会话 `java-verify-opt-soak-pacman3`（run `20261227T080706Z-java-verify-opt-soak-pacman3-9a9bb5`）总时长 858.0 s；live 79 次（73 成功、6 次 SSH timeout 已记录，未影响设备本地日志）；71 个进程样本覆盖 750.62 s：CPU **78.20% 单核（39.10% 双核）**，区间中位 80.36%（52.32–96.81%）；`map_phys` 全程恒定 **19,668,992 B（min=max=first=last）**，无增长趋势；0 ERROR / 2 原有 WARN、完整 unload/deinit；正常退出；起始迷宫画面、中/末标题画面；2 条 `BluetoothStateException` 为设备无蓝牙 radio 的已知预期日志；`Average monitor Hz: 53.008216 (46.310% deviation)`（保留原值）。
- 后台 `keep-awake` helper 与各会话 cleanup 均 `cleanup_baseline_confirmed=true`、独立查询结束态 `KEEP_AWAKES=0`、无 helper/RetroArch 残留。

### 5.6 生产核心 CPU A/B（FlashDemo，同一确定性夹具）

- 同夹具 `vfy-flashdemo.jar`、同 40 s gameplay 窗口、同 `--pace-us`/实时 60Hz 运行；采用 live `process_metrics` 的累计 `cpu_user_s+cpu_sys_s` 差分；窗口来自各自 `timeline.log` 的 `GAMEPLAY_START→GAMEPLAY_END`：

| 指标 | 基线核心 | 优化生产核心 | 变化 |
|---|---:|---:|---:|
| 有效样本 / 覆盖时间 | 6 / 35.2 s | 9 / 41.85 s | SSH poll 间隔/超时导致窗口采样数不同（均只取成功样本） |
| CPU 单核% | **92.80%** | **53.37%** | **-39.43 pp（-42.5% 相对）** |
| CPU 双核总能力% | 46.40% | 26.68% | -19.72 pp |
| 区间 CPU 中位/范围 | 93.70%（90.02–95.04） | 51.95%（49.99–60.37） | — |
| `map_phys` | 19,668,992 恒定 | 19,668,992 恒定 | 一致 |
| 日志 ERROR / WARN | 0 / 2 | 0 / 2 | 一致 |
| 运行名称 / unload+deinit | FlashDemo / 是 | FlashDemo / 是 | 一致 |
| `Average monitor Hz` | 52.246604（37.021% dev） | 54.074515（23.289% dev） | 环境抖动；不以单次 Hz 差异判回归 |

- 结论：优化核心在生产构建（无诊断/无 profile）下真实减少约四成单核负载，保持 60fps 目标渲染负载与像素等价；绝对值与上一轮（82.4%→40.8%）有 run-to-run 偏差，但降幅方向/量级一致，原始数据保留。

## 6. 失败/异常尝试记录（保留，不隐藏）

1. **Host 包装脚本参数遗漏**（`java-verify-opt-fixtures`）：包装脚本未传递 `opt` 参数，脚本立即因 `$1` 未设置退出，未执行任何设备应用操作；修正后 `java-verify-opt-fixtures2` 执行。
2. **`cvdemo` 单独真机启动晚就绪**：`dev-opt-cvdemo` 启动时 `q10ctl launch` 进程检查返回 `RetroArch process is not running after launch`，但请求已消费、进程随后启动并因会话退出残留；按测试期应用停止方式清理。未作为产品失败；Form 显示已由 `PresentVerifyDemo` mode5 与 Host `cvdemo` 全面覆盖。
3. **设备自动锁屏导致失败尝试**：设备 2 分钟自动锁定/会话间隙锁定导致若干会话启动时屏幕已锁定、按键落在锁屏页，应用未退出或被拒绝启动（`RetroArch is already running`）。涉及：`opt-variants2`（锁定开始）、`title-snake`/`title-galaga`/`soak-flash`/`base-*` 等早期运行；所有失败 run、截图与日志保留在 `out/logs/test-runs/` 与 `.work/q10-java-verify/device/runs-invalid-*`。处理：每次解锁前用 `screenshot` 确认无凭据上滑锁屏并单次上滑（每锁屏事件最多 1 次，未超限）；随后用无 RetroArch/核心绑定的 `ctrl` 保活输入并按会话分组；重测均产生有效内容截图与正常退出。
4. **旧 core options 路径误用尝试**：首次变体脚本修改 `retroarch-core-options.cfg`，设备实际读取 `appdata/data/core.dat`，导致变体截图实际均为默认画面（全部保留为 `runs-invalid-options-v1`）；诊断 `retroarch.cfg` 中 `core_options_path = "data/core.dat"` 后改用正确文件重跑，旧文件恢复原 cksum。
5. **`q10ctl launch` 间歇延迟/超时**：设备/SSH 偶发使启动流程超过固定检查窗口（`RetroArch process is not running after launch` 或 60 s 超时，如 `rot270`/`screen176`/`screen320`/base FlashDemo）。处理：在测试脚本中对“应用已消费请求但进程晚出现”做有界晚启动确认（`LAUNCH_LATE_START`），或按新证据重跑；最终所有有效 baseline/opt 结果均来自内容截图确认的正常运行会话。未据此修改产品源码/工具。
6. **Pac-Man soak 脚本启动路径错误**：初版把绝对路径拼接为 `content/...//accounts/...` 导致 `invalid --content path`（run `java-verify-opt-soak-pacman` 失败）；修正为相对 jar 名后重跑，`soak-pacman2` 又因启动检查超时失败，`soak-pacman3` 成功完成 14.3 分钟 soak。
7. **SSH/live poll timeout**：Pac-Man soak 79 次中 6 次、`base-last` 33 次中 8 次、早期 opt-fixture 66 次中 11 次等；均已记录在会话 JSON/err，未重试原 run，未掩盖；CPU 统计仅使用成功样本。
8. **Pac-Man 短会话未进入迷宫**：短会话（4 张截图）到达 `1 PLAYER GAME` 模式菜单后 d/w/a/z 未改变菜单画面（输入时序/菜单状态限制，不作为显示回归）；同日 14 分钟 soak 起始截图 `8f14d9...` 明确处于迷宫 gameplay（score 70），显示/运行正常。
9. **既有 Host CanvasItem save-state 挂起**：见 §4.4，基线/优化均复现，非本次优化引入，未扩大修复。
10. **设备实际 core options 备份时序**：见 §2，`data/core.dat` 初始未列入备份清单，在首批默认配置运行后捕获（内容确认默认值），最终恢复校验一致；后续同类任务应将 `appdata/data/core.dat` 纳入设备数据备份清单。

## 7. 设备恢复与最终状态

恢复脚本 `.work/q10-java-verify/scripts/restore-device.sh` + 收尾目录清理；最终证据 `.work/q10-java-verify/device/final-device-state.txt`、`final-keep-awakes.json`、`.work/q10-java-verify/backup/post-cksums-rel.txt`、`post-saves-dirs.txt`：

- **用户数据**：`retroarch.cfg` `671725410/51449`、`retroarch-core-options.cfg` `2923845768/2959`、`content_history.lpl` `1424324192/8330`、实际 `data/core.dat` `2677866620/747`（SHA256 `9cfe1efe...`）；`saves/` 372 文件、86 目录；375 项清单与测试前 **逐行一致（mismatch 0）**；PvZ 存档 `PvZ.rms` 与 `content_history.lpl` 已从备份恢复字节一致；测试新增的 11 个新存档文件、12 个新目录已清除。
- **应用/核心**：app `3888707383/1857176`；appdata cores `nano 1377884008/2961669`（owner 89/gid 10192/755）、`vmrp 430869504/311782`；native assets cores 二者同 cksum。
- **临时测试内容**：`vfy-PresentVerifyDemo.jar`、`vfy-flashdemo.jar`、`vfy-cvdemo.jar` 已删除；无 `q10-launch-request`；无 RetroArch/helper/q10ctl 残留进程。
- **设备状态**：独立 root libscreen 查询 `keep_awakes=0`（`ok:true`）；`isDeviceLocked=screenLocked`、`idleMode=idle`；camera 文件数 12；PPS `state:c:none`；设备锁屏/安全配置未改。
- **保留证据**：Host 帧、截图、日志、设备日志 48 个新文件（1.3 MB，全部 0 ERROR、每条 2 条原有 GLSL WARN，其中 35 个含成功 unload+deinit；其余为失败/中途尝试保留）在 `.work/q10-java-verify/` 与 `out/logs/test-runs/`；未清理旧 run 归档。

## 8. 文档、证据与提交

- 根仓库 Part 1 提交：`deb330a`（仅 `AGENTS.md`、`docs/operations/AGENT-POLICY.md`）。
- 本报告：`docs/archive/management/Q10-JAVA-PRESENT-COMPATIBILITY-STABILITY-20261227.md`；同步更新 `PROJECT-STATE.md`、`docs/INDEX.md`，本地提交记录见交付记录（不 push）。
- 关键证据索引：
  - Host：`.work/q10-java-verify/host/host-evidence-summary.json`、`matrix-analysis.json`、`matrix-summary.txt`、`ctest-opt-full.log`、`test_present_policy.log`、`convert-formula.json`、`cycle/`、`matrix/<scenario>/{base,opt}/`。
  - Device：`.work/q10-java-verify/device/device-analysis.json`、`.work/q10-java-verify/final-evidence-summary.json`、`device/runs/`（有效与失败尝试）、`device/logs-new/` + `SHA256SUMS`、`device/final-device-state.txt`、`device/final-keep-awakes.json`、`backup/`；所有 q10ctl run 原始归档在 `out/logs/test-runs/`。
  - 自建夹具/脚本：`.work/q10-java-verify/fixtures/PresentVerifyDemo.jar`、`.work/q10-java-verify/scripts/`（全部仅在 git-ignored `.work`，不修改仓库源码）。
- 源码未改，因此不触发源码类独立只读 Reviewer 门槛；本轮文档/归档由主 Agent 自检最终 diff 与证据。

## 9. 未测项 / 遗留问题（明确分类）

- **未测/未覆盖（`NOT TESTED`）**：设备端 XRGB8888 输出（Host 已覆盖）、设备端完整 3D/视频/多分辨率标题语料、超过本次 14 分钟的更长 soak/发热功耗、全量真实标题回归、QNX 目标 ctest（本轮仅 QNX 生产核心构建与真机测试）、Host 全部 ctest 中的 4 个 skipped 项；未重跑/合并/启用 JIT。
- **已确认但非阻断问题**：Host libretro save-state 在 CanvasItem 挂载时挂起（基线/优化均复现，既有问题，未修复）；设备 SSH/live 轮询间歇超时、启动偶发延迟、2 分钟自动锁屏造成的环境不稳定；`Average monitor Hz` 的音频/VSync 抖动延续（未归因于本次优化）；`data/core.dat` 备份清单需在未来测试任务纳入。
- **未验证项（`NOT VERIFIED`）**：Host 端 CanvasItem save-state 挂起的具体收敛根因/修复影响（未扩大范围）；设备端其他未测试标题/模式下的行为；NEON 转换在非 4 倍数宽度上的尾像素真机路径（当前所有屏幕尺寸宽度×2 为 4 的倍数，Host 标量路径与公式已覆盖）。
- **生产核心验收结论**：优化后生产核心在本轮覆盖的显示/呈递/透明/局部/尺寸/方向/生命周期/跨标题/长时间稳定性上 **PASS**；整体任务因上述既有/环境 issues 与未测范围记为 **`PASS WITH ISSUES`**，无阻断性缺陷证据，无需回退优化。
