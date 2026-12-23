# ChatGPT 审查记录（1.3.6 适配方案）

审查方式：沿用之前的“系统级强制约束”模板，禁止反问/索要文件/索要日志，
只从 libretro API/ABI、1.3.6 核心目录、QNX 输入、core options、字体/中文名、
部署风险角度审查。

## ChatGPT 结论（3 条）

### [阻断] `data/retroarch.cfg`: `input_driver` / `input_joypad_driver`

- 1.3.6 的 QNX 主输入驱动标识是 `qnx_input`；
- `qnx` 是独立的 joypad 驱动标识；
- `config_get_default_input(INPUT_QNX)` 返回 `qnx_input`，`input_qnx.ident` 也是 `qnx_input`；
- 计划中的 `input_driver = "qnx"` 会选错驱动，可能导致 Q10 完全没有输入；
- 必须改为：

```ini
input_driver = "qnx_input"
input_joypad_driver = "qnx"
```

- `input_device_p1 = "4"` 不是 1.3.6 对应配置项，应删除；
- 用 `input_player1_joypad_index = "0"` 选择首个控制器，保留 `input_libretro_device_p1 = "1"`。

### [高] `data/retroarch.cfg`: `input_player1_*` / 全局热键

- 1.3.6 的 `qnx_process_keyboard_event()` 将
  `SCREEN_PROPERTY_KEY_SYM & 0xff` 与 `binds[].joykey` 比较；
- 不能只写键名字符串，必须把数值写进 `_btn`；
- 当前配置已为方向、A/B/X/Y/L/R/L2/R2/L3/R3、START/SELECT 写 `_btn`；
- `input_menu_toggle = "shift"` + 112 不匹配：112 是 ASCII `p`，不是 Shift；
  已改为 `input_menu_toggle = "p"` + `input_menu_toggle_btn = "112"`；
- `input_frame_advance` 已补 `_btn = "107"`；
- 全局 `input_pause_toggle` 先设为 `"nul"`，避免 P 同时触发菜单和暂停；
- `input_toggle_fast_forward` 使用 `"space"` + `32`。

### [中] `data/cores/*` / `data/info/*` / `data/retroarch.cfg`

- 当前核心 `retro_api_version() == 1`，依赖为 QNX 系统库；
- 没有因前端升级而必须重编译的依据；
- nano_j2me 的 v2 Core Options 在 1.3.6 不可用，但源码会回退到
  `SET_VARIABLES` / `GET_VARIABLE`；
- `.info` 文件名需匹配 1.3.6 的构建分支：RARCH_MOBILE/RARCH_CONSOLE
  会剥离 `_qnx`，对应 `*_libretro.info`；当前 `vmrp_libretro.info`、
  `nano_j2me_libretro.info` 符合；
- 替换 vmrp 前备份现有 922,716 B 版本；
- `xmb_font` 用于 XMB 菜单字体，`video_font_path` 用于 OSD 字体；OSD 还需
  `video_font_enable`；字体覆盖决定中文字形；
- 前端 UTF-8 文件名支持不等于核心一定正确打开中文 ROM 路径，需要上机验证；
- 部署到 appdata 的 `data/cores`、`data/info` 不需要重打 BAR 或重签；
- 复制时沿用现有核心的 owner/权限；
- 编辑配置前先退出前端并备份 `retroarch.cfg`，因为 `config_save_on_exit=true`
  会在退出时重写配置。

## 已按审查修正

| 项目 | 修正 |
|---|---|
| `input_driver` | `"qnx"` → `"qnx_input"` |
| `input_joypad_driver` | 保持 `"qnx"` |
| `input_device_p1` | 删除 |
| 控制器选择 | `input_player1_joypad_index="0"` + `input_libretro_device_p1="1"` |
| 菜单键 | `"shift"`/112 → `"p"`/112 |
| 帧步进 | 补 `_btn="107"` |
| 全局暂停 | `"p"` → `"nul"`（避免 P 双触发） |
| 备份 | 部署脚本备份旧 config/旧 vmrp |
| 权限 | cores 0755、info 0644、config/per-core 0660，owner 101861000:10186 |
| BAR 重签 | 不需要（只写 appdata） |

## 第二轮复审与源码核对

第二轮 ChatGPT 复审中对 `_btn` 的表述是“手柄按钮号，不是 ASCII 值”。
这与 1.3.6 QNX 前端源码不符：

```c
/* input/drivers/qnx_input.c: qnx_process_keyboard_event() */
settings->input.binds[controller->port][b].joykey
    == (unsigned int)(sym & 0xFF)
```

1.3.6 的 QNX 键盘事件处理直接把 `_btn`（`binds[].joykey`）和
`SCREEN_PROPERTY_KEY_SYM & 0xFF` 比较。因此在 `qnx_input` 驱动下，
`_btn` 必须是 QNX key sym（字母即 ASCII），不是普通手柄按钮号。

同样：

```c
settings->input.binds[0][RARCH_MENU_TOGGLE].joykey
    == (unsigned int)(sym & 0xFF)
```

所以 `input_menu_toggle_btn = "112"` 就是 P；键名写 `"p"` 或 `"shift"`
不影响这个数值路径。

结论：保留数值 `_btn` 绑定；`input_driver = "qnx_input"`、
`input_joypad_driver = "qnx"`、删除 `input_device_p1`。

## 仍需上机确认（UNVERIFIED）

1. 1.3.6 的 `qnx_input` 在 Q10 上是否使用 `input_player1_joypad_index="0"` 和
   `_btn` keycode。
2. 1.3.6 的 per-core 路径是否就是 `data/fceumm_libretro_qnx.so.cfg`。
3. nano_j2me v2 options 回退到 legacy 后是否影响默认运行。
4. 当前 vmrp/nano 核心在 1.3.6 的完整 ABI/环境回调兼容性。
5. 中文 ZIP 内层文件名 UTF-8/GBK、中文存档/截图路径。
6. `config_save_on_exit=true` 是否保留手工输入配置。
