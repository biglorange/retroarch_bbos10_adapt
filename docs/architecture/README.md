# RetroArch 1.3.6 + 当前 VMRP / nano_j2me 核心适配

> **历史技术参考（2026-12-24 文档治理）**：本文件是 2026-12-06/08 适配阶段的历史技术记录，**不代表当前项目状态或当前操作规范**。当前状态唯一以根 [`../../PROJECT-STATE.md`](../../PROJECT-STATE.md) 为准；构建/验证见 [`../BUILD-AND-VALIDATION.md`](../BUILD-AND-VALIDATION.md)；Q10 真机操作见 [`../operations/Q10-DEVICE-OPERATIONS.md`](../operations/Q10-DEVICE-OPERATIONS.md)。下文中的“当前状态”“需要上机验证的点”、旧包/旧 cores 数值与旧目录路径均为当时历史记录（文中早期描述的 `bb10-mrp/`、`bb10-nanocoat/` 已迁移，不是当前路径）。

本目录是独立适配目录。**不修改** `bb10-mrp/`、`bb10-nanocoat/` 等原有代码目录。

目标：

- 放弃当前 1.0.2 Cascades/QML 前端（中文 ROM 路径在 `QString::toAscii()` 处损坏，且无 FreeType/TTF）。
- 使用设备上已安装的 **RetroArch 1.3.6 原生 C 前端**：
  - 包 ID：`com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas`
  - 版本：1.3.6 build 3，2017-01-07
  - 前端：`native/RetroArch`，1,841,654 B
  - 依赖：`libfreetype.so.1`、EGL/GLES、libscreen
  - 支持 UTF-8 文件名，已有中文字体 `FZPingXYSJW.TTF`
- 保留当前 **VMRP（MRP）** 和 **nano_j2me（Java ME）** 核心。
- 先只做部署/兼容性验证；如果 1.3.6 前端不能加载当前核心，再在本目录内做源码适配或重编译，绝不动原代码目录。

## 目录内容

```text
ra136-adapt/
  README.md
  source-inventory.md
  docs/archive/tests.md
  docs/archive/CHINESE-PATH-FIX.md
  BAR-PACKAGING.md
  cores/
    vmrp_libretro_qnx.so
    vmrp_libretro.info
    nano_j2me_libretro_qnx.so
    nano_j2me_libretro.info
  config/
    retroarch-1.3.6.cfg
    fceumm_libretro_qnx.so.cfg   # 现有方案 C per-core，可选
  runtime/
    cfunction.ext
    mythroad/
  scripts/
    deploy-136.sh
    migrate-content-136.sh
    repack-bar-136.py
  work/
    src/    # 编译用源码副本，不修改 bb10-mrp 原目录
    build/  # 构建产物
```

## 当前核心兼容性依据

| 项目 | VMRP | nano_j2me |
|---|---|---|
| 源码 | `bb10-mrp/vmrp-miyooflip` | `bb10-mrp/third_party/nano-j2me-src` |
| 当前二进制 | `300,204 B` | `2,895,867 B` |
| libretro API | `retro_api_version()` 返回 1 | `retro_api_version()` 返回 1 |
| 依赖 | `libsocket.so.3`, `libm.so.2`, `libc.so.3` | 同左 |
| info | `vmrp_libretro.info` | `nano_j2me_libretro.info` |
| core options | 无 | v2；1.3.6 不支持 v2 时源码会回退到 legacy `SET_VARIABLES` |

> **VMRP 源码身份补充（2026-12-22 核验）**：上表中的 `bb10-mrp/vmrp-miyooflip` 是历史/另一受保护源码副本；311,359 B 实验产物来自该副本的 `-O2` 构建，不是当前正式源码仓库的构建结果。截至 2026-12-22 的正式源码仓库为 `projects/mrp`（当时基线 `bb10` / `fd7d7949999ef942efcd668c05797536e1a4b8e4`，D1 路径解耦修改当时未提交），含 `br_exit`/`mr_exit` 退出回调修复；306,639 B 历史生产核心（`93f7635a…` / cksum `2524938555`）含退出修复并有生产记录支持，二者分类 `DIFFERENT SOURCE`。不要误把两个目录视为同一当前源码树；当前维护基线见根 [`../../PROJECT-STATE.md`](../../PROJECT-STATE.md)。

1.3.6 前端二进制包含：

```text
input_qnx
qnx_input_state / qnx_input_poll
qnx_joypad / qnx_joypad_button / qnx_joypad_poll
frontend_ctx_qnx
```

字符串里有：

```text
input_driver = "qnx"
input_qnx
qnx_joypad
```

因此 1.3.6 可以使用 QNX 键盘/手柄输入。ChatGPT 审查修正后的驱动标识是：

```ini
input_driver = "qnx_input"
input_joypad_driver = "qnx"
```

`qnx` 是 joypad 驱动标识，不是主输入驱动。`input_device_p1 = "4"` 不是 1.3.6 的对应配置项，已删除；用：

```ini
input_player1_joypad_index = "0"
input_libretro_device_p1 = "1"
```

另外，1.3.6 的 `input/drivers/qnx_input.c` 在
`qnx_process_keyboard_event()` 中把 `binds[].joykey` 和
`SCREEN_PROPERTY_KEY_SYM & 0xFF` 比较。因此在 `qnx_input` 下，`_btn`
必须写 QNX key sym（字母就是 ASCII 值），不能只写键名字符串。当前配置里的
`107/121/112/32` 等数值是必要的。

选择首个控制器并指定核心端为 RetroPad。

## 1.3.6 的目录

设备上 1.3.6 已经安装：

```text
/apps/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/
/accounts/1000/appdata/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/data/
```

关键路径：

```text
data/retroarch.cfg
data/cores/
data/info/
data/assets/fonts/FZPingXYSJW.TTF
```

`data/retroarch.cfg` 当前已经有：

```ini
libretro_directory = ".../data/cores"
libretro_info_path = ".../data/info"
xmb_font = ".../FZPingXYSJW.TTF"
video_font_path = ".../FZPingXYSJW.TTF"
video_font_enable = "true"
video_font_size = "32"
config_save_on_exit = "true"
```

`data/cores` 里已经有一个旧 VMRP（922,716 B）和 `vmrp_libretro.info`；没有 nano_j2me。  
本适配会备份旧 VMRP，替换为当前 300,204 B 的 native 版本，并增加 nano_j2me。

## 部署脚本

默认只读检查：

```sh
cd $PROJECT_ROOT/ra136-adapt
./scripts/deploy-136.sh --check
```

真正写入 1.3.6 app data（会先备份 config/旧 vmrp）：

```sh
./scripts/deploy-136.sh --apply
```

回滚：

```sh
./scripts/deploy-136.sh --restore /accounts/1000/appdata/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/data/.ra136-adapt-backup-YYYYmmdd-HHMMSS
```

脚本只写 1.3.6 的 `data/`，不写 `bb10-mrp/` 原代码目录。

## 输入映射

`config/retroarch-1.3.6.cfg` 保留现有 MRP/Java 全局映射：

```ini
input_player1_up = "w" / 119
input_player1_down = "z" / 122
input_player1_left = "a" / 97
input_player1_right = "d" / 100
input_player1_a = "k" / 107
input_player1_b = "y" / 121
input_player1_x = "q" / 113
input_player1_y = "m" / 109
input_player1_l = "l" / 108
input_player1_r = "o" / 111
input_player1_l2 = "u" / 117
input_player1_r2 = "j" / 106
input_player1_l3 = "n" / 110
input_player1_r3 = "dollar" / 36
input_player1_start = "enter" / 13
input_player1_select = "i" / 105
```

热键：

```ini
input_menu_toggle = "p" / 112
input_toggle_fast_forward = "space" / 32
input_frame_advance = "v" / 118
input_pause_toggle = "nul"
input_save_state = "f2"
input_load_state = "f4"
input_exit_emulator = "escape"
input_enable_hotkey = "nul"
```

1.3.6 的 QNX 键盘事件处理会比较 `SCREEN_PROPERTY_KEY_SYM & 0xff` 和
`binds[].joykey`，所以游戏键和热键不能只写字符串键名，必须同时写数值
`_btn`。菜单键改为 `"p"` / `112`，不再使用 `"shift"` / `112` 的不一致配对；
全局暂停在 1.3.6 适配里先设为 `nul`，避免 P 同时触发菜单和暂停。

### 菜单键盘操作（1.3.6 MaterialUI / RGUI 通用）

RetroArch 菜单使用 RetroPad 的 D-pad / A / B / X / Y / Start / Select / L / R，
所以按上面的 `input_player1_*` 映射后，Q10 键盘对应：

| 菜单操作 | Q10 键 |
|---|---|
| 上 / 下 / 左 / 右 | `w` / `z` / `a` / `d` |
| 确认 / A | `k` |
| 返回 / B | `y` |
| 搜索 / X | `q` |
| 删除绑定 / Y | `m` |
| 切页 L / R | `l` / `o` |
| 重置选项 / Start | `Enter` |
| 显示提示 / Select | `i` |
| 打开/关闭菜单 | `p` |
| 快进 | `space` |
| 帧步进 | `v` |

键盘确认走 RetroPad A 路径，不需要触摸双击；触摸双击是触摸路径的行为。
MaterialUI 在 Q10 上可能偏卡，RGUI 更轻、键盘操作更直接。可以在配置里启用：

```ini
menu_driver = "rgui"
```

当前适配配置里这行是注释状态，按需取消注释。

FC per-core 文件 `config/fceumm_libretro_qnx.so.cfg` 仍是方案 C：

```ini
input_player1_b = "h"
input_player1_b_btn = "107"
input_player1_a = "j"
input_player1_a_btn = "108"
```

1.3.6 的 per-core 路径可能不是 1.0.2 的 `data/<core>.cfg`。部署脚本先按：

```text
data/fceumm_libretro_qnx.so.cfg
```

放置。如果第一次测试发现 FC 仍是全局 `y/k`，说明 1.3.6 使用了别的 per-core 路径；下一步只调整路径，不改核心。

## 历史需要上机验证的点（2026-12-07 阶段记录，已由后续验收/当前状态取代）

1. 1.3.6 能否列出并启动中文名 ROM。
2. `input_driver = "qnx_input"`、`input_joypad_driver = "qnx"` 是否有效。
3. `input_player1_joypad_index = "0"` 和 `_btn` keycode 双写在 1.3.6 是否仍适用。
4. 当前 VMRP 300,204 B 能否在 1.3.6 加载并运行 MRP 游戏。
5. 当前 nano_j2me 2,895,867 B 能否在 1.3.6 加载并运行 JAR。
6. nano_j2me 的 v2 core options 在 1.3.6 是否回退到 legacy；是否影响默认运行。
7. FCEUmm per-core 方案 C 在 1.3.6 的实际路径和是否生效。
8. 中文保存/读档/截图路径是否正常。
9. 1.3.6 的 `config_save_on_exit=true` 是否覆盖手工输入配置。
10. 1.3.6 与当前核心的 ABI/环境回调是否完全兼容。

## 如果 1.3.6 不能加载当前核心

在本目录内做源码适配，不动原目录：

1. 复制需要的源码到 `ra136-adapt/work/src/`（例如 `vmrp-miyooflip`、`nano-j2me-src`）。
2. 在副本里改 `libretro` 环境回调、输入、core options 或依赖。
3. 用现有 BBNDK 10.3.1 工具链构建到 `ra136-adapt/work/build/`。
4. 只把产物复制到 `ra136-adapt/cores/`，再部署。
5. 原 `bb10-mrp/` 目录保持不动。

## 历史状态（2026-12-07/08 阶段记录；当前状态见根 PROJECT-STATE.md）

- 适配目录已创建。
- 核心已按中文路径适配重新编译（BBNDK 10.3.1，ARMv7le），诊断代码已移除：
  - `cores/vmrp_libretro_qnx.so`：305,466 B，
    `frontends/libretro/libretro.c` 增加非 ASCII MRP 名的 ASCII 稳定 id；
  - `cores/nano_j2me_libretro_qnx.so`：2,895,899 B，
    `src/port/libretro/nj_port_libretro.c` 保留 UTF-8 保存目录 stem、扩展字体搜索；
  - 两者 NEEDED 仍只有 `libsocket.so.3` / `libm.so.2` / `libc.so.3`。
- 中文路径分析与补丁说明：`docs/archive/CHINESE-PATH-FIX.md`。
- **FAT32/readdir 根因**：SD 卡上 `ROMS/Mrp`、`ROMS/J2ME`、`ROMS/Java` 对
  32 位 `readdir` 不可见；已迁移到 qnx6：
  `/accounts/1000/shared/misc/retroarch/content/`。
  迁移脚本：`scripts/migrate-content-136.sh`。
- BAR 打包与真机步骤：`BAR-PACKAGING.md`；
  重新打包脚本：`scripts/repack-bar-136.py`。
- 已在本机对 Q10 执行 `--apply` 并完成真机验证：
  - `gxcb_n.mrp` 与 `中文测试.mrp` 均可启动；
  - `中文测试.jar` 可启动；
  - 配置已设置 save/state/screenshot 到 qnx6 可写目录；
  - **MRP 游戏内退出已修复并验证**：RA 保持运行、黑屏提示、
    Close Content 后可重新加载，不再出现 assistant。
- RC1 基线：`baseline-20261207-rc1/`（含核心、配置、per-core、info、补丁）。
- 已知问题与限制：`KNOWN-ISSUES.md`（SD 32 位 readdir、FC 启动键位等）。
