# MIGRATION_HANDOFF — BB10 RetroArch 1.0.2.10 → RetroArch-1_3_6_3-ES2

> **历史文档说明（2026-12-22 审计）**：本文件记录 2026-12-06 的迁移阶段状态与计划（例如当时的 source HEAD、未执行的 deploy），其后续状态已由根目录 `PROJECT-STATE.md` 更新；当前 RC 基线已冻结并完成 Q10 验收，LFS64 已集成正式源码基线，D4 已完成并存在于 nano-j2me `bb10`。本文件仅作历史参考，不代表当前待办。

Date: 2026-12-06
Repository: `$PROJECT_ROOT`
Current source HEAD: `b985083` (working tree has uncommitted changes)
Target device: BlackBerry Q10, SQN100-2, BB10 10.3, QNX ARMv7le

---

## 1. 项目与移植背景

### 1.1 两个核心

本迁移只涉及两个已经在 BB10/QNX 上落地的 Libretro 核心：

| 核心 | 源码 | 产物 | 状态 |
|---|---|---|---|
| VMRP / MRP | `bb10-mrp/vmrp-miyooflip/` | `vmrp_libretro_qnx.so`（formal 300,204 B） | 可运行；native ARM 后端为设备默认 |
| nano_j2me / Java ME | `bb10-mrp/third_party/nano-j2me-src/` | `nano_j2me_libretro_qnx.so`（2,895,867 B） | 可运行；Libretro 端口、MIDP 运行时完整 |

两个核心都返回 Libretro API v1（`retro_api_version() == RETRO_API_VERSION`），因此理论上可以加载到 1.3.6。当前 1.0.2 前端没有源码，只有设备二进制和 DWARF 信息；1.3.6 目标前端是原生 C 前端，带 FreeType/TTF 和 UTF-8 文件路径支持。

### 1.2 当前 1.0.2.10 状态

旧前端包：

```text
Package: com.emulator.RetroArch
Version: 1.0.2.10
App ID:  com.emulator.RetroArch.gYABgGbiAsHyL2aFoZigjT1w8pA
```

已知限制：

- Cascades/QML 前端，中文路径在 `RetroArch-Cascades.cpp::initRASettings()` 的 `QString::toAscii()` 处被转成 ASCII，中文文件名损坏；
- 无 FreeType/TTF，只有 RGUI 位图字体，中文菜单/文件名无法正常显示；
- 旧前端在 `init_libretro_sym()` 时强制查找 `retro_load_game_special`，核心必须导出该符号；
- 旧前端可能在 `retro_run()` 内卸载核心（`RETRO_ENVIRONMENT_SHUTDOWN` 重入风险），nano_j2me 用 `NJ_LIBRETRO_NO_SHUTDOWN` 规避；
- 旧前端固定 240×320 / RGB565 与 Q10 面板缩放由前端处理。

当前设备状态需要特别区分：

- 旧 1.0.2 app 当前安装的是 C2-A/B 实验核 rev2（`2925083654`, 311,297 B），不是日常 formal 核；C2-C 尚未启动。
- `ra136-adapt/cores/vmrp_libretro_qnx.so` 使用的是日常 formal 核 `958ad235…`（300,204 B），不要误把 C2 rev2 当作迁移基准。
- 旧 1.0.2 app 的配置/核心路径与 1.3.6 的 appdata 路径完全不同，迁移不能直接复用旧 app 的 data 目录。

### 1.3 目标 1.3.6.3-ES2 状态

目标前端：

```text
Package: com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas
Version: 1.3.6 build 3 (2017-01-07)
App dir:  /apps/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/
Data dir: /accounts/1000/appdata/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/data/
Frontend: native/RetroArch (1,841,654 B)
Deps:     libfreetype.so.1, EGL/GLES, libscreen
Font:     data/assets/fonts/FZPingXYSJW.TTF
```

1.3.6 已有：

```ini
libretro_directory = ".../data/cores"
libretro_info_path = ".../data/info"
xmb_font = ".../FZPingXYSJW.TTF"
video_font_path = ".../FZPingXYSJW.TTF"
video_font_enable = "true"
config_save_on_exit = "true"
```

`ra136-adapt/` 已经准备好一套**未执行**的适配目录：

```text
ra136-adapt/
  README.md
  source-inventory.md
  ../../../ra136-adapt/docs/archive/tests.md
  ../../../ra136-adapt/docs/archive/CHATGPT-REVIEW.md
  cores/
    vmrp_libretro_qnx.so          # formal 958ad235…, 300,204 B
    vmrp_libretro.info
    nano_j2me_libretro_qnx.so     # 7dbe1443…, 2,895,867 B
    nano_j2me_libretro.info
  config/
    retroarch-1.3.6.cfg
    fceumm_libretro_qnx.so.cfg
  scripts/
    deploy-136.sh
```

当前状态：**未执行 `deploy-136.sh --apply`，未修改 1.3.6 appdata**。新会话应先审查该目录，不要直接部署。

---

## 2. 核心源码与文件清单

### 2.1 VMRP / MRP 源码

主目录：`bb10-mrp/vmrp-miyooflip/`

#### 2.1.1 核心运行时

| 路径 | 功能 |
|---|---|
| `vmrp.c` | VMRP 主入口、`startVmrp`/`freeVmrp`、游戏生命周期 |
| `bridge.c` | Mythroad API → 模拟器桥接：文件、内存、字符串、定时器、网络、SMS、音频；`br_mr_playSound` 等 |
| `memory.c` | 模拟器/guest 内存辅助与 API 内存访问 |
| `fileLib.c` | MRP 文件 API 封装 |
| `network.c` | MRP socket/网络 API |
| `utils.c` | 通用工具 |
| `rbtree.c` / `header/rbtree.h` | 红黑树；QNX 下 `RB_ROOT` 改为普通 `{ NULL, }` 初始化 |
| `cJSON.c` / `cJSON.h` | JSON 解析（keymap.cfg 等） |
| `debug.c` / `trace.c` | 调试与 trace |
| `compat_qnx.c` | QNX 缺失的 `vasprintf` 兼容实现 |
| `header/*.h` | `vmrp.h`, `bridge.h`, `audio.h`, `types.h`, `memory.h`, `fileLib.h`, `network.h`, `utils.h`, `debug.h`, `posix_sockets.h`, `guest_memory.h`, `arm_runtime.h`, `native_lowpage_decode.h` |

#### 2.1.2 CPU 后端 / Guest 内存

| 路径 | 功能 |
|---|---|
| `arm_runtime.c` / `arm_runtime_internal.h` | ARM 运行时抽象，选择 native/Unicorn/Dynarmic |
| `header/arm_runtime.h` | 后端接口 |
| `guest_memory.c` / `header/guest_memory.h` | Guest 低区/主区映射、translate/read/write |
| `backend_native_arm.c` | BB10 默认后端：信号驱动 native ARM 执行、低页读取模拟、诊断 |
| `backend_native_arm.S` | `vmrp_native_arm_call` 汇编入口 |
| `header/native_lowpage_decode.h` | 低页 ARM 寄存器偏移解码/地址校验纯函数 |
| `backend_unicorn.c` | 可选 Unicorn 后端（QNX 上 Play 崩溃，非默认） |
| `backend_dynarmic.cpp` | 可选 Dynarmic 后端（桌面/其他平台） |

#### 2.1.3 Libretro 前端

| 路径 | 功能 |
|---|---|
| `frontends/libretro/libretro.c` | 核心入口：RGB565 视频、音频批处理、输入、runtime 目录、`retro_load_game`、AV info、低页诊断 |
| `frontends/libretro/libretro.h` | 随核心使用的 Libretro API 头 |
| `tests/lowpage_decode_test.c` | 低页解码/地址/对齐主机测试 |
| `tests/libretro_harness.c`（上层 `bb10-mrp/tests/`） | 主机 Libretro 加载/截图/输入/音频测试工具 |

#### 2.1.4 Mythroad 运行时（提取/适配）

目录：`bb10-mrp/vmrp-miyooflip/mythroad/`

| 路径 | 功能 |
|---|---|
| `mythroad.c` / `mythroad_mini.c` | Mythroad 核心运行时 |
| `dsm.c` / `include/dsm.h` | DSM 容器/资源 |
| `encode.c` / `include/encode.h` | 编码转换 |
| `fixR9.c` / `include/fixR9.h` | ARM R9 修复/重定位 |
| `mem.c` / `include/mem.h` | 内存 API |
| `mr_base64.c`, `mr_graphics.c`, `mr_inflate.c`, `mr_pluto.c`, `mr_unzip.c` | 基础库、图形、解压、Lua/Pluto |
| `other.c`, `printf.c`, `string.c`, `strtol.c`, `strtoul.c` | 运行时辅助 |
| `md5.c` / `include/md5.h` | MD5 |
| `include/mrporting.h` | Mythroad API/声音类型/按键类型（含 `MR_GET_KEYPAD_MAP 1210`） |
| `include/mr*.h`, `include/tables.h`, `include/type.h` | Mythroad 类型/API/表 |
| `src/` | Mythroad VM：`mr_api.c`, `mr_do.c`, `mr_func.c`, `mr_gc.c`, `mr_mem.c`, `mr_object.c`, `mr_opcodes.c`, `mr_state.c`, `mr_string.c`, `mr_table.c`, `mr_tm.c`, `mr_undump.c`, `mr_vm.c`, `mr_zio.c` |
| `src/parser/` | `mr_code.c`, `mr_lex.c`, `mr_noparser.c`, `mr_parser.c` |
| `src/lib/` | `mr_auxiliar.c`, `mr_auxlib.c`, `mr_baselib.c`, `mr_iolib_target.c`, `mr_socket_target.c`, `mr_strlib.c`, `mr_tablib.c`, `mr_tcp_target.c` |
| `asm/` | `globalValue.s`, `mr_setjmp.s`, `mr_setjmp.h`, `genR9R10.js`, `genGBK2Unicode.js` |
| `luadec/` | Lua 反编译辅助（可选） |

#### 2.1.5 音频/MIDI

| 路径 | 功能 |
|---|---|
| `bb10-mrp/midi-synth/src/midi_player.c` | MIDI 解析/合成 |
| `bb10-mrp/midi-synth/include/midi_player.h` | MIDI 接口 |
| `bb10-mrp/midi-synth/tools/midi_render.c` | 主机 MIDI 渲染测试 |
| `bb10-mrp/midi-synth/tests/state_test.c` | MIDI 状态测试 |

#### 2.1.6 构建/打包

| 路径 | 功能 |
|---|---|
| `Makefile.qnx.native` | BB10 默认 native ARM 构建，`qcc -Vgcc_ntoarmv7le`，`-shared -fPIC -lsocket -lm` |
| `Makefile.qnx` | 可选 Unicorn 静态构建 |
| `Makefile.libretro` | Linux Libretro 构建 |
| `Makefile.arm32`, `Makefile.aarch64` | 其他 ARM 构建 |
| `bb10-mrp/tools/build_qnx.sh` | 选择 native/Unicorn，构建并刷新 `dist/vmrp_qnx/` |
| `bb10-mrp/tools/repack_bar.py` | 重新打包 BAR、写 manifest、注入 core/info、追加 config |
| `bb10-mrp/dist/vmrp_qnx/vmrp_libretro.info` | 核心 info |
| `bb10-mrp/dist/vmrp_qnx/vmrp_libretro_qnx.so` | formal 核心 300,204 B |
| `bb10-mrp/dist/vmrp_qnx/runtime/` | `cfunction.ext` 等运行时文件 |

### 2.2 nano_j2me / Java ME 源码

主目录：`bb10-mrp/third_party/nano-j2me-src/`

#### 2.2.1 当前工作树中修改过的 Java 核心文件

| 路径 | 功能/改动 |
|---|---|
| `CMakeLists.txt` | QNX 链接 `socket`；profile timing、测试 FPS/FASTLOAD、letterbox 等选项 |
| `src/midp/nj_lib_midlet.c` | 每帧 Java 预算按 FPS 缩放（30/60 fps 调度修正） |
| `src/port/libretro/nj_port_libretro.c` | 大幅扩展：Q10 pacing、睡眠/空闲、输入、选项、加载重试、保存状态、诊断、字体/路径 |
| `bb10-mrp/tools/build_nano_j2me.sh` | QNX CMake/Ninja 构建、profile 变体、复制到 `dist/nano-j2me/`、重打 BAR |
| `bb10-mrp/dist/nano-j2me/nano_j2me_libretro.info` | 核心 info（v2 options、need_fullpath、savestate 等） |

#### 2.2.2 运行时源码目录

| 路径 | 功能 |
|---|---|
| `src/core/` | VM、解释器、类/堆/线程、内置库、JIT 框架：`nj_vm.c`, `nj_interp.c`, `nj_class.c`, `nj_heap.c`, `nj_thread.c`, `nj_lib_*.c`, `nj_jit*.c` |
| `src/midp/` | MIDP 2.0 API：LCDUI、RMS、IO、HTTP、媒体、PIM、M3G、Nokia/Siemens/Samsung/Sprint 扩展、MIDlet 生命周期 |
| `src/gfx/` | 软件光栅、字体、PNG/JPEG/GIF、TTF |
| `src/client/` | 客户端配置/UI/库 |
| `src/port/libretro/nj_port_libretro.c` | 唯一使用的 BB10 Libretro 端口 |
| `src/port/posix/` | POSIX headless、网络、目录、时钟、SDL2 前端（非 BB10 主路径） |
| `src/runner/nj_run.c` | 命令行 runner |
| `src/zip/nj_inflate.c`, `nj_zip.c` | ZIP/JAR |
| `include/nj2me/` | 公共头：`nj_vm.h`, `nj_jit.h`, `nj_gfx.h`, `nj_port.h`, `nj_config.h`, `nj_types.h` 等 |
| `tests/` | 63 个测试目录（`bench`, `jitperf`, `keychardemo`, `mididemo`, `locationdemo`, `m3g*` 等） |
| `docs/` | 上游文档，包括 JIT/架构说明 |

#### 2.2.3 JIT 调研

| 路径 | 功能 |
|---|---|
| `bb10-mrp/jit-research/README.md` | ARMv7 JIT 研究范围/交付物说明 |
| `bb10-mrp/jit-research/REPORT.md` | 可行性、架构选项、风险与工作量 |
| `bb10-mrp/jit-research/PLAN.md` | 分阶段实现计划/最小原型 |

调研结论：ARMv7 JIT 当前端到端比解释器慢 16–21%，保持实验性、默认关闭；不要继续扩 opcode 覆盖。

#### 2.2.4 备选 SquirrelJME Java 核心（非本次主路径）

| 路径 | 说明 |
|---|---|
| `bb10-nanocoat/` | SquirrelJME NanoCoat QNX 移植 |
| `bb10-mrp/dist/java/squirreljme_libretro_qnx.so` | 备选 Java 核心 |
| `bb10-mrp/dist/java/runtime/squirreljme-0.3.1-fast.jar` | 类库 |
| `bb10-mrp/tools/build_java.sh` | 构建/打包 |

已知：该 SquirrelJME 快照的 standalone MIDlet JAR 启动未实现（`sjme_nvm_rom_zipSingleSuiteInit()` 返回 `SJME_ERROR_NOT_IMPLEMENTED`）；实际 J2ME 游戏请用 nano_j2me。

---

## 3. BB10 平台专属适配与魔改点

### 3.1 交叉编译环境

统一入口：

```sh
. $PROJECT_ROOT/bb10-nanocoat/toolchain/bb10-env.sh
```

关键变量：

```text
BBNDK_ROOT=$PROJECT_ROOT/bb10-nanocoat/toolchain/bbndk
QNX_HOST=.../host_10_3_1_12/linux/x86
QNX_TARGET=.../target_10_3_1_995/qnx6
```

CMake toolchain：

```text
bb10-nanocoat/toolchain/bb10-qnx.cmake
```

固定：

```cmake
set(CMAKE_SYSTEM_NAME QNX)
set(CMAKE_SYSTEM_VERSION 7.1)
set(CMAKE_SYSTEM_PROCESSOR arm)
set(CMAKE_C_FLAGS_INIT "-Vgcc_ntoarmv7le -D_QNX_SOURCE")
set(CMAKE_ASM_FLAGS_INIT "-Vgcc_ntoarmv7le -D_QNX_SOURCE")
set(CMAKE_SHARED_LINKER_FLAGS_INIT "-Vgcc_ntoarmv7le")
```

QNX 目标使用 GCC 4.6.3（BBNDK 10.3.1），必须兼容 `-std=gnu99`、`-fPIC`、`-shared`。

### 3.2 渲染

- VMRP：核心不直接使用 GLES/Screen API；`retro_run()` 通过 `video_cb` 输出 240×320 RGB565（`SET_PIXEL_FORMAT = RETRO_PIXEL_FORMAT_RGB565`）。1.0.2 Cascades 前端负责 QML/GL 显示；1.3.6 原生前端负责 EGL/GLES 显示和缩放。
- nano_j2me：软件光栅输出，默认 letterbox；QNX 构建启用 `nano_j2me_letterbox=enabled`，240×320 MIDlet 画布放入 320×320 输出，前端再缩放到 Q10 720×720 面板，形成 540×720 游戏区 + 黑边。首次 `retro_run()` 发送 `SET_SYSTEM_AV_INFO`（旧前端/Android 上在 `retro_load_game` 发送会导致第二次 EGL 初始化失败）。
- 1.0.2 BAR 配置追加 `video_smooth=false`, `video_aspect_ratio_auto=true`, `video_scale_integer=false`, `video_crop_overscan=false`, `video_shader_enable=false`。
- 1.3.6 config 也保留清晰/正确比例设置；迁移时需要确认 1.3.6 的 `video_aspect_ratio`、`video_scale_integer` 行为。

### 3.3 音频

- VMRP：Libretro `audio_batch_cb`，44,100 Hz stereo，60 fps；每次 `retro_run` 产生 `44100/60 = 735` 帧。
- WAV：`play_wav`；PCM：guest 为 8 kHz signed 16-bit mono，`wav_convert` 到输出采样率。
- MIDI：`midi-synth` 集成，`mj_load`/`mj_start`；`VMRP_ENABLE_MIDI=1` 默认。
- MP3/AMR 未实现；`vmrp_audio_play` 对未实现类型返回 `MR_FAILED`。
- **声音 ABI 风险**：guest `mrporting.h` 的 `MR_SOUND_TYPE` 为 `MIDI, WAV, MP3, PCM, M4A, AMR, AMR_WB`，而 `bridge.c` 本地枚举/`header/audio.h` 为 `MIDI, WAV, MP3, AMR, PCM`；PCM/AMR 数值不一致。当前 `br_mr_playSound` 直接把 guest type 传给 `vmrp_audio_play`，存在类型错位风险。迁移时不要顺手“修正”枚举而破坏已有游戏，先做映射表/回归。
- nano_j2me：内置合成器输出 PCM；实测 30 s stereo 峰值 11324/32767、RMS 1971、无削波；剩余“噪声”更可能来自游戏 MIDI/BGM。
- 1.3.6 音频驱动/采样率配置需确认与核心 `retro_get_system_av_info` 一致。

### 3.4 输入

- 两个核心都使用 Libretro Joypad + Keyboard 两路输入。
- 1.0.2 配置使用 QNX keycode（`_btn` 数值）和键名；1.3.6 的 QNX 输入路径会比较 `SCREEN_PROPERTY_KEY_SYM & 0xff` 与 `binds[].joykey`，因此**必须同时写字符串键名和 `_btn` 数值**。
- 1.3.6 修正：
  - `input_driver = "qnx_input"`
  - `input_joypad_driver = "qnx"`
  - 删除 1.0.2 的 `input_device_p1 = "4"`
  - 使用 `input_player1_joypad_index = "0"` + `input_libretro_device_p1 = "1"`
  - 菜单键 `"p"` / `112`（不是 `"shift"`/112）
  - 全局暂停先设 `nul`，避免 P 同时开菜单和暂停
  - `input_frame_advance` 补 `_btn="107"`
- 共享 Q10 物理键布局（详见 `docs/PORTING.md`）：

```text
K -> A -> MRP 5 / Java 5
U -> L2 -> MRP 1 / Java 1
O -> R  -> MRP 3 / Java 3
J -> R2 -> MRP 7 / Java 7
L -> L  -> MRP 9 / Java 9
M -> Y  -> MRP * / Java *
$ -> R3 -> MRP # / Java #
N -> L3 -> MRP 0 / Java 0
Y/Q -> B/X -> soft right/left
I -> Select -> MRP POWER / Java 0
RShift -> Start -> MRP SEND / Java 5
```

- 已知缺口：Joypad 路径没有 `MR_KEY_SELECT`；`Select` 映射到 `MR_KEY_POWER`，`Start` 映射到 `MR_KEY_SEND`。键盘直读路径的 `Return` 才映射 `MR_KEY_SELECT`。
- 触摸/鼠标：VMRP `poll_pointer` 将 pointer 映射为 `MR_MOUSE_DOWN/MOVE/UP`；Java MIDP pointer 由 Libretro pointer 提供。

### 3.5 路径、沙盒与运行时

1.0.2：

```text
App dir:  /apps/com.emulator.RetroArch.gYABgGbiAsHyL2aFoZigjT1w8pA/
Data dir: /accounts/1000/appdata/com.emulator.RetroArch.gYABgGbiAsHyL2aFoZigjT1w8pA/data/
System:   /accounts/1000/removable/sdcard/ROMS/system
Games:    /accounts/1000/removable/sdcard/ROMS/
```

1.3.6：

```text
App dir:  /apps/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/
Data dir: /accounts/1000/appdata/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/data/
Cores:    .../data/cores/
Info:     .../data/info/
Config:   .../data/retroarch.cfg
Fonts:    .../data/assets/fonts/FZPingXYSJW.TTF
System:   /accounts/1000/shared/misc/retroarch/system（ra136 建议值）
```

VMRP runtime：

- `choose_runtime_dir(save_dir, system_dir)` 选择可写目录（优先 save，其次 system）；
- `prepare_runtime(system_dir)` 复制 `cfunction.ext` 和 `mythroad/`；
- `chdir(runtime_dir)` 后把内容复制为 `<runtime>/<game_name>`，并复制到 `<runtime>/mythroad/<game_name>`；
- 依赖 QNX6 文件系统 UTF-8 文件名；核心使用 `fopen/stat/mkdir`，没有 VFS 转码。

nano_j2me：

- `need_fullpath=true`，直接 `fopen(info->path, "rb")`；
- `lr_save_directory()` 优先 `GET_SAVE_DIRECTORY`，回退 `GET_SYSTEM_DIRECTORY`，最后 `.`；
- 保存/文件系统目录：`<save>/nano_j2me/<JAR stem>/` 和 `.../files`；
- 字体：`nano_j2me_font=auto` 先找 `<system>/nano_j2me/font.ttf`，再找 OS 字体；1.3.6 的 `FZPingXYSJW.TTF` 需要复制/链接到该位置或改为 `system` 模式并放对路径。

### 3.6 `.so` 编译/依赖

VMRP native：

```text
qcc -Vgcc_ntoarmv7le -D_QNX_SOURCE
-O2 -g -Wall -Wextra -std=gnu99 -fPIC
-DNETWORK_SUPPORT -DVMRP -DVMRP_LIBRETRO -DVMRP_ENABLE_NATIVE_ARM
-shared -lsocket -lm
```

nano_j2me：

```text
CMake + Ninja
-DNJ_BUILD_LIBRETRO=ON
-DNJ_BUILD_POSIX_NETWORK=OFF -DNJ_BUILD_WEB=OFF
-DNJ_BUILD_EMBEDDED_PORTS=OFF
QNX: target_link_libraries(nano_j2me_libretro PRIVATE socket)
```

预期 `NEEDED`：

```text
libsocket.so.3
libm.so.2
libc.so.3
```

### 3.7 其他 QNX 魔改

- `compat_qnx.c`：BB10 libc 无 `vasprintf`。
- `header/rbtree.h`：QNX GCC 4.6.3 不支持文件作用域复合字面量，`RB_ROOT` 改为 `{ NULL, }`。
- `guest_memory.c`：低区/主区固定 `mmap`；`MAP_FIXED_NOREPLACE` 失败（EINVAL）回退 `MAP_FIXED`；ARM32 主程序非 PIE，保证主映射在可执行文件之上。
- `backend_native_arm.c`：SIGSEGV/SIGBUS/SIGILL handler；低页 `[0,0x80000)` 读取模拟；信号期间三个 fault 信号屏蔽；`sigsetjmp/longjmp` 回 Run 边界。
- nano_j2me `NJ_LIBRETRO_NO_SHUTDOWN`：避免 MIDlet `notifyDestroyed()` 在 `retro_run()` 内触发前端卸载核心。
- Java Q10 pacing：`nano_j2me_sleep=realtime`、1 ms idle yield、按 FPS 缩放 Java 预算、`fastload`、默认 60 fps。

---

## 4. Libretro API 耦合与版本敏感点（迁移重点）

### 4.1 API 版本

两个核心都编译自 Libretro API v1；1.3.6 支持 API v1。迁移第一步应确认 1.3.6 的 `retro_api_version` 兼容窗口和核心导出符号。

VMRP 导出：

```text
retro_set_environment / retro_set_video_refresh / retro_set_audio_sample /
retro_set_audio_sample_batch / retro_set_input_poll / retro_set_input_state /
retro_init / retro_deinit / retro_api_version / retro_get_system_info /
retro_get_system_av_info / retro_set_controller_port_device / retro_reset /
retro_run / retro_load_game / retro_load_game_special / retro_unload_game /
retro_serialize_size / retro_serialize / retro_unserialize /
retro_cheat_reset / retro_cheat_set
```

nano_j2me 导出更完整（含内存映射、区域、cheat、serialize）：

```text
retro_get_region / retro_get_memory_data / retro_get_memory_size /
retro_serialize_size / retro_serialize / retro_unserialize ...
```

### 4.2 环境回调清单

VMRP：

```text
SET_SUPPORT_NO_GAME
SET_PIXEL_FORMAT (RGB565)
GET_SYSTEM_DIRECTORY
GET_SAVE_DIRECTORY
GET_LOG_INTERFACE
```

nano_j2me：

```text
GET_CORE_OPTIONS_VERSION
SET_CORE_OPTIONS_V2（不支持时回退 SET_VARIABLES）
GET_VARIABLE
GET_LOG_INTERFACE
GET_SAVE_DIRECTORY
GET_SYSTEM_DIRECTORY
GET_RUMBLE_INTERFACE
GET_INPUT_BITMASKS
GET_FASTFORWARDING
GET_PREFERRED_HW_RENDER
SET_HW_RENDER（可选 GLES2）
SET_INPUT_DESCRIPTORS
SET_KEYBOARD_CALLBACK
SET_MEMORY_MAPS
SET_MESSAGE
SET_PERFORMANCE_LEVEL
SET_PIXEL_FORMAT
SET_SERIALIZATION_QUIRKS
SET_SYSTEM_AV_INFO
SET_SUPPORT_NO_GAME
SHUTDOWN（QNX 构建由 NJ_LIBRETRO_NO_SHUTDOWN 关闭）
```

### 4.3 路径 / 编码 / VFS（最关键的迁移点）

#### VMRP

| 位置 | 行为 | 迁移风险 |
|---|---|---|
| `retro_get_system_info()` | `need_fullpath=false`，`valid_extensions="mrp"` | 1.3.6 可能传 `game->data` 而非 path；核心仍用 `game->path` 取文件名 |
| `retro_load_game()` | 取 `GET_SYSTEM_DIRECTORY`/`GET_SAVE_DIRECTORY`，`choose_runtime_dir()`、`prepare_runtime()` | 1.3.6 的 system/save 目录值与 1.0.2 不同，必须复制 runtime 到新 system 目录 |
| `retro_load_game()` 相对路径 | `original_cwd + game->path`，`chdir(runtime_dir)` | 1.3.6 可能传绝对路径；相对路径回退需验证 |
| `game_name` 提取 | 从 `game->path` 取最后一个 `/` 或 `\` 后的 basename，`snprintf` 原样保留字节 | 不做 UTF-8/GBK 转码；依赖前端传入当前文件系统编码 |
| `read_game_file()` / `fopen(game_path,"wb")` | 用 stdio 读写 | 无 VFS；QNX6 文件名是 UTF-8，GBK 路径会失败 |
| `prepare_runtime()` | `stat/mkdir/fopen` 复制 `cfunction.ext`、`mythroad/` | 1.3.6 的 system 目录需有这些文件；不能从旧 1.0.2 目录直接假定 |

1.0.2 中文问题根因：`RetroArch-Cascades.cpp::initRASettings()` 的 `QString::toAscii()` 把 UTF-16 文件名转成 ASCII，核心收到的已经是损坏字节。1.3.6 原生 C 前端直接传 UTF-8，理论上核心不需要改；但必须验证 `game->path` 字节和 `fopen` 在 QNX6 上确实可用。

#### nano_j2me

| 位置 | 行为 | 迁移风险 |
|---|---|---|
| `retro_get_system_info()` | `need_fullpath=true` | 1.3.6 必须传 path，不能只传 data |
| `lr_read_file(info->path, ...)` | 直接 `fopen(path,"rb")` | 无 VFS/无转码；UTF-8 路径应工作，GBK 路径不行 |
| `lr_stem_from_path()` | 从 `info->path` 取 basename 生成保存目录 | 中文 stem 会进入 `<save>/nano_j2me/<stem>/`，需验证 UTF-8 目录创建 |
| `lr_prepare_directories()` | `lr_mkdir_p` 创建 save/base/fs 目录 | QNX `mkdir` 对 UTF-8 字节应工作；路径长度/字符集需测试 |
| `lr_save_directory()` | `GET_SAVE_DIRECTORY` → `GET_SYSTEM_DIRECTORY` → `.` | 1.3.6 的 save 目录配置需确认 |
| `lr_font_path` / `lr_try_font` | 优先 `<system>/nano_j2me/font.ttf`，再 OS 字体 | 1.3.6 的 `FZPingXYSJW.TTF` 不在该路径；需复制/链接或改选项 |
| `lr_read_config` | core options `nano_j2me_*` | 1.3.6 不支持 v2 时核心回退 legacy `SET_VARIABLES` |

### 4.4 其他版本敏感点

- `retro_load_game_special`：1.0.2 强制要求该符号；VMRP 提供 stub，nano 也提供。1.3.6 可能不需要，但保留无害。
- `SET_SYSTEM_AV_INFO`：nano 只在首次 `retro_run()` 发送，注释明确说 `retro_load_game` 内发送会让 Android/BB10 第二次 EGL 初始化失败。1.3.6 是否仍适用需验证。
- `SHUTDOWN`：nano QNX 构建关闭；1.3.6 的卸载行为不同，迁移时应保持“游戏结束不自动退出前端”，由用户手动 Close Content。
- Core Options：nano info 声明 `core_options_version = "2.0"`；1.3.6 若不支持 v2，源码回退 legacy。默认值必须与 1.0.2 行为一致。
- 输入：1.3.6 的 `qnx_input`/`qnx` 双驱动标识、`_btn` keycode、per-core 路径都与 1.0.2 不同。
- 像素格式：VMRP 必须确认 1.3.6 接受 RGB565；nano 使用软件帧缓冲，`SET_PIXEL_FORMAT` 路径需确认。
- 音频：1.3.6 的 audio driver/采样率/延迟配置与核心 `retro_get_system_av_info` 要一致；VMRP 44.1 kHz stereo，nano 按运行时采样率。

---

## 5. 打包与部署配置（BAR 结构）

### 5.1 1.0.2 BAR 结构

原始 BAR 是已签名 BB10 包；`repack_bar.py` 修改后会使签名失效，因此脚本：

- 删除 `META-INF/AUTHOR.EC`, `AUTHOR.SF`, `RDK.EC`, `RDK.SF`；
- 设置 `Application-Development-Mode: true`；
- 重新生成 `MANIFEST.MF` 的资产 SHA-512；
- 输出 unsigned/development BAR，需开发者模式侧载或自行重签。

核心/ INFO 布局：

```text
native/lib/vmrp_libretro_qnx.so
native/info/vmrp_libretro.info
native/lib/nano_j2me_libretro_qnx.so
native/info/nano_j2me_libretro.info
native/lib/squirreljme_libretro_qnx.so     # 可选
native/info/squirreljme_libretro.info      # 可选
native/retroarch.cfg
```

`repack_bar.py` 还会向 `native/retroarch.cfg` 追加：

```ini
video_smooth = false
video_aspect_ratio = 1.0
video_aspect_ratio_auto = false
video_force_aspect = true
video_scale_integer = false
video_crop_overscan = false
video_shader_enable = false
video_filter =
input_menu_toggle = m
```

注意：这里追加的 `input_menu_toggle = m` 与设备 data 配置中的 `m` 映射（Y/`*`）可能冲突；1.0.2 实际以 data 配置为准。迁移时不要盲目复用该行。

### 5.2 1.3.6 部署（当前准备方式）

1.3.6 不需要重打 BAR 来加核心；直接写 appdata：

```text
.../data/cores/
.../data/info/
.../data/retroarch.cfg
```

`ra136-adapt/scripts/deploy-136.sh`：

- `--check`：只读检查 app 二进制、config、cores/info、FC per-core；
- `--apply`：备份旧 config/旧 vmrp/info，复制新 cores/info/config/per-core，设置 owner/mode，校验 cksum；
- `--restore <backup>`：恢复 config/旧 vmrp，删除 nano 和 FC per-core；
- 默认参数：

```text
APP_ID=com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas
DATA=/accounts/1000/appdata/$APP_ID/data
CORE_DIR=$DATA/cores
INFO_DIR=$DATA/info
OWNER=101861000:10186
cores 0755, info 0644, config/per-core 0660
```

风险：

- 脚本使用 `plink ... sh -s` 的 stdin 脚本方式；若目标 shell/网络行为异常，需先单独验证；
- `--apply` 会覆盖 `data/retroarch.cfg`；`config_save_on_exit=true` 可能在退出时重写，部署前必须退出前端；
- 部署后要验证 owner/mode 与 1.3.6 现有文件一致；
- 旧 1.3.6 data/cores 里已有 922,716 B 的旧 VMRP，脚本会备份再替换。

当前 `ra136-adapt` 仅完成目录/配置/核心复制，**尚未执行 `--apply`**。

---

## 6. 已踩过的坑与遗留 Bug

### 6.1 交叉编译/链接

- QNX GCC 4.6.3 对 `-std=gnu99` 文件作用域复合字面量报错 → `rbtree.h` 的 `RB_ROOT` 改为普通初始化。
- BB10 libc 无 `vasprintf` → `compat_qnx.c`。
- QNX socket API 在 `libsocket.so.3`，不在 libc → 两个核心都显式 `-lsocket`/CMake `socket`。
- Unicorn QNX 构建需要 `UNICORN_TARGET_ARCH`、`QEMU_TARGETOS=QNX`、`<signal.h>` 修正；但 Unicorn 核心在 Q10 按 Play 会崩，已改用 native ARM。
- ELF 依赖必须只有 `libsocket/libm/libc`；只允许 weak unwind 符号未解析。

### 6.2 运行时/内存

- native 后端依赖 guest 低区/主区固定 `mmap`；QNX 可能禁止映射 0，低页读取通过 SIGSEGV/SIGBUS 模拟。
- ARM32 主程序必须非 PIE，否则主 guest 映射冲突。
- `MAP_FIXED_NOREPLACE` 在旧内核返回 EINVAL → 回退 MAP_FIXED。
- 1.0.2 旧前端会从 `retro_run()` 内卸载核心 → nano 使用 `NJ_LIBRETRO_NO_SHUTDOWN`。
- 旧前端要求 `retro_load_game_special` 符号，否则 `Failed to load symbol` 并崩溃。
- 1.0.2 中文路径 `QString::toAscii()` 损坏；1.0.2 无 FreeType/TTF。

### 6.3 功能遗留

- Mahjong（`wavtest_mahjong`）在 1.0.2 + native formal 核上仍因 guest NULL 字符串 `LDRB r0,[r6,r4]` 崩溃；C2 rev2 低页实验只在旧 1.0.2 app 上安装，C2-C 尚未运行；**不能把 C2 rev2 当作 Mahjong 根因修复**。
- VMRP MIDI 已合成；MP3/AMR 未实现；WAV/8 kHz PCM 可用。
- VMRP 网络已链接但未做真实服务器测试；SMS 是本地 stub。
- 输入：无 Joypad `MR_KEY_SELECT`；Start→SEND，Select→POWER；键盘 Return→SELECT；7/9 未在游戏测试；键盘和弦未验证。
- nano_j2me 解释器约 9 M bytecodes/s；ARMv7 JIT 端到端更慢，默认关闭；AC 加载约 75 s。
- nano_j2me 音频“噪声”大概率是游戏 MIDI/BGM；已排除削波/不连续。
- Q10 Wi-Fi 可能停止关联（2026-12-04）；USB CDC/MDLM 在当前 Arch 内核缺模块，不能作为可靠回退。
- 旧 1.0.2 前端退出游戏会关闭 RetroArch（已知限制，exit fix v3/v4 未提交）。
- SquirrelJME standalone JAR 启动未实现（`SJME_ERROR_NOT_IMPLEMENTED`），所以 nano_j2me 才是实际 Java 路径。

### 6.4 1.3.6 迁移特有未验证项

- 1.3.6 能否列出/加载中文名 ROM（UTF-8）。
- 核心 `fopen(game->path)` 是否收到 UTF-8 原文；中文 ZIP 内层文件名 UTF-8/GBK 是否可打开。
- `input_driver="qnx_input"` / `input_joypad_driver="qnx"` 是否在 Q10 生效。
- `_btn` keycode 与 1.3.6 `qnx_process_keyboard_event` 的匹配。
- nano core options v2 回退 legacy 后默认值是否一致。
- 1.3.6 per-core 路径是否为 `data/fceumm_libretro_qnx.so.cfg`。
- 1.3.6 的 `config_save_on_exit=true` 是否保留手工输入配置。
- 1.3.6 的 system/save 目录与 VMRP runtime/nano font 路径。
- 1.3.6 加载当前 300,204 B VMRP / 2,895,867 B nano 的完整 ABI/回调兼容性。
- 1.3.6 中文存档/读档/截图路径。
- BAR 内当前 VMRP 仍是旧的 922,716 B；`dist` 已是 300,204 B，二者不一致。迁移以 `ra136-adapt/cores` 的 formal 958ad235 为准，不要从旧 BAR 复制。

---

## 7. 新会话启动指令（Ready-to-use Prompt）

把下面整段作为新会话的第一条消息：

```text
先读取 $PROJECT_ROOT/docs/archive/management/MIGRATION_HANDOFF.md，完整理解
BB10 RetroArch 1.0.2.10 -> RetroArch-1_3_6_3-ES2 的迁移背景、两个核心
（VMRP/MRP 与 nano_j2me/Java ME）的源码清单、BB10/QNX 适配点、Libretro
路径/编码/VFS 关键位置、BAR/部署结构和遗留 Bug。

任务：做一次“源码差异与中文路径兼容性”静态审查，先不要连接设备、不要部署、
不要修改 bb10-mrp 原目录。重点对比 RetroArch 1.0.2.10 前端行为与
RetroArch 1.3.6.3-ES2 源码在以下方面的差异：
1. retro_load_game 传入的 game->path 编码与 need_fullpath 行为；
2. GET_SYSTEM_DIRECTORY / GET_SAVE_DIRECTORY / VFS 接口；
3. 中文 UTF-8 路径、GBK 文件名的处理；
4. 输入驱动 qnx_input/qnx、_btn keycode、菜单/暂停键冲突；
5. core options v2 与 legacy 回退；
6. SET_SYSTEM_AV_INFO / SHUTDOWN / retro_load_game_special 的时序；
7. 1.3.6 的 appdata cores/info/config 部署与权限。

工作目录优先使用 ra136-adapt/；需要改代码时复制到
ra136-adapt/work/src/，产物放 ra136-adapt/work/build/，不要覆盖原目录。
先输出差异/风险清单和最小改动方案，不执行任何设备写入；部署脚本
ra136-adapt/scripts/deploy-136.sh 只允许先做 --check，--apply 必须另行授权。
```

---

（本文件由当前会话生成，作为迁移交接快照；设备操作与部署均未在本文件中执行。）
