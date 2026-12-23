# JAVA-FONT-HD-DESIGN-FREEZE — 方案 A 正式实现设计冻结

日期：2026-12-20
状态：**DESIGN FROZEN（设计冻结完成，尚未修改正式源码、未构建 BAR、未操作 Q10）**
依据：
- `ra136-adapt/JAVA-FONT-ROOT-CAUSE.md`（根因与指标口径）
- `ra136-adapt/JAVA-FONT-FIX-PLAN.md`（审查修订方案）
- `ra136-adapt/JAVA-FONT-HD-PREIMPLEMENTATION-AUDIT.md`（HD 源码审计、host 原型与性能/内存数据）
- `ra136-adapt/JAVA-VS-MRP-FONT-PIPELINE.md`（MRP 同显示链对照，证明差异来自源栅格化）
- `ra136-adapt/experiments/java-font/proto/`（host 最小原型与验证数据）

本文件冻结的是**行为契约、几何、回调所有权、降级/状态语义、性能/内存预算与验收矩阵**；具体 C 代码风格、函数内局部辅助函数命名、循环展开方式属于实现细节，但不得违反本文件冻结项。

---

## 1. 冻结范围与边界

### 1.1 允许修改

正式实现阶段（需单独授权后执行）生产代码**仅修改 1 个文件**：

- `ra136-adapt/work/src/nano-j2me-src/src/port/libretro/nj_port_libretro.c`

测试侧允许同步更新既有断言与新增回归测试（不改变运行时行为）：

- 更新 `ra136-adapt/work/src/nano-j2me-src/tests/test_libretro_frontend.c` 中硬编码的 `av_base_geometry_240x320` 期望（HD 输出几何变为 `out_w × out_h`，默认 640×640；或按配置/旋转计算期望）。

### 1.2 明确不改

- 不改 `nj_gfx.c`、`nj_text.c`、`nj_font.c`、`nj_font_ttf.c`、`nj_ttf.c`、`nj_hd_surfaces.c`、`nj_lib_lcdui.c`、`nj_lib_m3g.c`、`nj_vm.c`。
- 不改 `bb10-mrp/`、MRP/VMRP 核心或运行时、RetroArch 前端源码/配置、其他核心、任何冻结 RC/BAR/ELF。
- 不新增用户可见核心选项（首批实现固定 `k=2`；若 Q10 真机性能不达标，增加开关/降档选项需另行评审，不能在本阶段擅自加入）。
- 不保留原型中的 `NJ_HD_PROTO_LOGICAL_PPM` 调试 dump、临时环境变量、调试输出。
- 不改 `nano_j2me_font` / `core_options_path` 配置问题（不在本修复范围）。
- 不进行 BAR 构建/安装、设备写入、git commit/push（均需单独授权）。

### 1.3 不变量（任何实现细节都不得破坏）

1. **逻辑布局不变**：逻辑帧 `fb_w × fb_h`（默认 240×320）和 `back`/`front` 保持逻辑分辨率/格式；Java API 语义、`Font.charWidth/stringWidth`、字体度量、行高、绘制坐标、布局、存档格式不变。
2. **逻辑帧逐字节不变**：受控静态帧逻辑 240×320 输出与基线 `diff_px=0`（原型已对 FontMatrix/TextDemo/Star600/TransformFontDemo/M3GStillDemo/PerfStaticText/PerfM3G 验证）。
3. **输出几何一次确定、会话内不变**：`out_w/out_h` 在 `lr_video_init()` 按 `k=2` 计算，加载后、HD 正常、动态降级、状态恢复期间都保持同一几何；不得从 640×640 中途切回 320×320。
4. **只影响呈现层**：TTF 物理栅格化通过现有 `port.display_hd` + `port.render_scale=2` 启用；`port.hd_present_any_surface=0` 保持，不走 `present_canvas_direct()`；不改 VM/GFX 源码。
5. **单文件实现**：核心改动仅在 `nj_port_libretro.c` 内闭环。

---

## 2. 冻结参数与几何契约

### 2.1 常量与缓冲

| 项目 | 冻结值 | 说明 |
|---|---|---|
| `HD_SCALE` (`s->hd_scale`) | **2** | 编译期语义固定；`lr_read_config()` 在 `lr_video_init()` 之前设置；不来自用户选项 |
| `s->port.render_scale` | 2 | 与 `s->hd_scale` 同值；`vm_setup()` 据此设置 `vm->render_quality.scale=2` |
| `s->port.display_hd` | `lr_display_hd` | 仅当 `hd_scale>1` 时注册 |
| `s->port.render_ssaa` | 1（保持默认） | 不启用 ssaa=2；避免额外 `resolve` 缓冲和性能风险 |
| 逻辑 `back`/`front` | `fb_w × fb_h × bpp` | 默认 240×320 RGB565 = 153,600 B/个，大小与现有一致 |
| 输出 `send` | `out_w × out_h × bpp` | 默认 640×640 RGB565 = 819,200 B（现 320×320 = 204,800 B） |
| 新增 `hd_front` | `out_w × out_h × bpp` | 默认 819,200 B；HD 呈现中转，与 `front` 角色对应 |
| 像素格式 | `lr_video_init()` 既有选择逻辑 | 优先 `RETRO_PIXEL_FORMAT_RGB565`（bpp=2），前端不支持时回退 `XRGB8888`（bpp=4）；`hd_front/send` 使用同一 `bpp`，不得假设永远 2bpp |

`lr_video_init()` 分配失败规则：`back/front/send/hd_front` 任一分配失败，记录错误并清理，`lr_load` 失败（**不能**以半分配/改变几何继续运行）。

### 2.2 输出几何公式（冻结）

定义：
- `fb_w/fb_h`：逻辑画布（`nano_j2me_screen`，默认 240×320）。
- `native_w/native_h`：应用 rotation 后的逻辑输出尺寸；`rotation=90/270` 时交换 `fb_w/fb_h`。
- `letterbox`：`nano_j2me_letterbox` 开关（Q10 默认 enabled）。
- `k = 2`。

冻结公式：

```
letterbox:
  side   = max(native_w, native_h)
  out_w  = out_h = side * k
  game_w = native_w
  game_h = native_h
  game_x = (side - native_w) / 2   // 逻辑单位，不是输出单位
  game_y = (side - native_h) / 2

非 letterbox:
  out_w  = native_w * k
  out_h  = native_h * k
  game_w = native_w
  game_h = native_h
  game_x = game_y = 0
```

输出游戏中区域物理偏移 = `game_x * k`, `game_y * k`；默认 240×320 + letterbox：
- `out_w=out_h=640`
- 游戏区 `480×640`，`game_x=80, game_y=0`；左右各 80 px 黑边。

各 `nano_j2me_screen` 选项（rotation 0/180，letterbox enabled）冻结几何：

| 逻辑尺寸 | `native_w×native_h` | 输出几何 | 游戏区 | 黑边 |
|---|---|---|---|---|
| 240×320 | 240×320 | 640×640 | 480×640 | 左右 80 px |
| 176×208 | 176×208 | 416×416 | 352×416 | 左右 32 px |
| 128×160 | 128×160 | 320×320 | 256×320 | 左右 32 px |
| 320×240 | 320×240 | 640×640 | 640×480 | 上下 80 px |

rotation 90/270 交换 `native_w/native_h`，输出仍按上述公式；例如 240×320 → native 320×240 → 640×640 游戏区 640×480（上下 80 px）。
非 letterbox：240×320 → 480×640；176×208 → 352×416；128×160 → 256×320；320×240 → 640×480。

### 2.3 Rotation 映射（冻结）

`frame`/逻辑源坐标 `(x,y)` 到旋转后游戏坐标 `(dx,dy)`：

| rotation | 映射 | 尺寸关系 |
|---|---|---|
| 0 | `dx=x, dy=y` | native_w=fb_w, native_h=fb_h |
| 90 | `dx=(fb_h*k)-1-y, dy=x`（`display_hd` 用物理 H；`lr_hd_from_logical` 用逻辑 H 再乘 k 展开） | native_w=fb_h, native_h=fb_w |
| 180 | `dx=(fb_w*k)-1-x, dy=(fb_h*k)-1-y` | native_w=fb_w, native_h=fb_h |
| 270 | `dx=y, dy=(fb_w*k)-1-x` | native_w=fb_h, native_h=fb_w |

输出坐标 = `game_x*k + dx + i`, `game_y*k + dy + j`（fallback 从逻辑源时先得到 `dx,dy` 逻辑坐标，再按 `k×k` 展开：`game_x*k + dx*k + i`, `game_y*k + dy*k + j`）。rotation 实现必须在 0/90/180/270 均与现有 `lr_blit()` 的方向语义一致；原型已验证四方向非黑内容边界正确。

---

## 3. 回调与缓冲所有权契约（冻结）

### 3.1 `lr_display_hd(void *ud, const nj_surface *frame)`

调用方：VM worker 线程在 `nj_midp_hd_present()` 取得完整屏幕物理镜像时调用；`frame` 为 `ARGB8888`（默认 `480×640`，`width=fb_w*k, height=fb_h*k, stride=width*4`）。

冻结行为：

1. 前置校验：`s && frame && s->hd_front && s->hd_scale>1 && frame->format==NJ_PIXFMT_ARGB8888 && frame->width==fb_w*k && frame->height==fb_h*k`；任一不符直接返回，不修改 `hd_front`/`posted`（保持上一帧安全）。
2. `lr_mutex_lock(&s->lock)` 内：
   - 清空 `hd_front` 为黑（或至少确保所有黑边为黑；允许全帧 `memset`，但不得遗漏上一次残留）。
   - 将物理镜像 `frame` 按 rotation 映射、以 **1:1 物理像素**（不再缩放）写入 `hd_front` 游戏区；黑边保持黑色。
   - 按 `s->bpp` 输出像素：bpp=2 将 `0xAARRGGBB` 转为 RGB565（截断转换：`((a>>19)&0x1F)<<11 | ((a>>10)&0x3F)<<5 | ((a>>3)&0x1F)`，与原型及现有 `nj_gfx.c:nj_565_row_from_argb()` 公式一致）；bpp=4 按现有 `NJ_PIXFMT_ARGB8888`/XRGB8888 字节约定写 32-bit 像素（与基线 `lr_blit` 同格式语义），不得把 RGB565 写入 4bpp 缓冲。
   - 调用 `lr_blit(s, 0, 0, s->fb_w, s->fb_h)` 更新逻辑 `front`（保持 save-state 语义）。
   - `s->posted++`，`lr_cond_broadcast(&s->cond)`，解锁。
3. `display_hd` 调用期间不会同时调用 `display_present` 产生第二帧；一次呈现只递增一次 `posted`。

### 3.2 `lr_display_present(void *ud, int x, int y, int w, int h)`

用途：HD 未启用、`hd_prepare_screen()` 失败后 `render_quality.scale` 降为 1、或其他逻辑帧呈现路径。**必须保留为兜底**。

冻结行为：

1. 加锁。
2. 始终执行原逻辑 `lr_blit(s, x, y, w, h)`（保持原 dirty-rect 语义与逻辑 `front` 一致）。
3. 若 `s->hd_scale > 1 && s->hd_front`：调用内部 `lr_hd_from_logical_locked(s)` 从当前完整逻辑 `s->back` 生成 `hd_front`（2× nearest + 同 rotation + 同 letterbox；输出几何与正常路径完全相同）；否则维持原 k=1 行为。
4. `s->posted++` 仅一次；广播；解锁。
5. 降级期间输出仍为 `out_w × out_h`（默认 640×640），**不允许黑屏、旧帧残留、几何跳变或 pointer 坐标漂移**；清晰度下降为逻辑 2× nearest 是降级预期代价。
6. 状态恢复/复位后的首帧若走 `display_present`，同样经该路径生成正确 `hd_front`。

### 3.3 `lr_hd_from_logical_locked(nj_lr *s)`（内部 helper）

冻结行为：
- 仅在 `s->lock` 内调用；源为逻辑 `s->back`（`fb_w × fb_h`，格式 `fb_format`），输出 `s->hd_front`（`out_w × out_h`，bpp 同 `s->bpp`）。
- 清黑/黑边与 rotation 规则同 2.2/2.3；逻辑每像素按 `k×k` 最近邻展开到物理输出；不引入插值/新颜色。
- 必须读取完整逻辑 `back`（不能只读 `front` 的 dirty 区域），保证降级/恢复帧完整。
- 该函数同时用于 `display_present` 兜底和 `lr_apply_state()` 重建。

### 3.4 线程/双缓冲所有权（冻结）

- **VM worker 线程**：只写逻辑 `back`、逻辑 `front`（通过 `lr_blit`）和 `hd_front`（`lr_display_hd` 或 `lr_display_present`），全部在 `s->lock` 内；从不写 `send`。
- **前端线程 `retro_run()`**：在 `s->lock` 内，若 `s->hd_scale>1 && s->hd_front` 则 `memcpy(s->send, s->hd_front, out_w*out_h*bpp)`，否则保持 `lr_present_copy(s)`；随后 `s->consumed = s->posted`；解锁后由同一线程用 `send` 调 `video_cb`。`send` 是前端快照，不被 worker 线程写。
- `posted`/`consumed` 语义不变：任一回调产生一帧只 `posted++` 一次；`retro_run` 消费后同步 `consumed`。
- 首批实现保留独立 `hd_front` 与 `send`（不合并/交换缓冲），保持所有权简单与状态恢复一致；如后续为性能合并缓冲，需单独评审并重新验证所有路径。
- `lr_release_buffers()` 必须 `free(s->hd_front); s->hd_front=NULL;` 与现有 `back/front/send` 清理一致；load/unload/reset/cycle 后无旧 HD 帧残留。

### 3.5 Pointer 映射（冻结）

沿用原型公式，输入为归一化 `int16`：

```
dx = ((long)(px + 0x8000) * out_w) >> 16
dy = ((long)(py + 0x8000) * out_h) >> 16
if (letterbox) { dx -= game_x * k; dy -= game_y * k; }
if (dx < 0) dx = 0; if (dy < 0) dy = 0;
dx /= k; dy /= k;
if (dx >= native_w) dx = native_w - 1;
if (dy >= native_h) dy = native_h - 1;
// 之后按现有 rotation 分支映射回 fb 坐标并 clamp
```

- 必须与旧 k=1 公式在相同逻辑位置上的结果一致（原型 0/90/180/270 各 1024 样本 **0 mismatch**）。
- 必须覆盖 letterbox on/off、四个屏幕尺寸、rotation 0/90/180/270、边界/四角/中心；公式不得用浮点或依赖 2.25× 前端。

### 3.6 AV Info 与首帧 geometry 更新（冻结）

- `retro_get_system_av_info()` 在 `lr_video_init()` 后返回 `out_w/out_h`（默认 640×640）、`base=max=out_w/out_h`、`aspect_ratio = out_w/out_h`。
- 保留现有 `av_info_sent` 机制：不在 `retro_load_game()` 中发送 `SET_SYSTEM_AV_INFO`；在第一次 `retro_run()` 发送 `SET_SYSTEM_AV_INFO`（旧 BB10/Android 前端安全点）。
- 动态降级/状态恢复**不得再次发送 `SET_SYSTEM_AV_INFO`**，几何在会话内固定。
- 未加载前的 `retro_run()` 黑色帧路径保持现有语义；加载后的错误/退出黑帧路径按 `out_w/out_h` 尺寸清 `send`（不能只清逻辑尺寸）。

---

## 4. 动态降级与状态恢复（冻结）

### 4.1 HD 动态降级触发与表现

- 触发条件（已有机制）：`nj_hd_surfaces.c:hd_prepare_screen()` 在超过 96 MiB pool / 16384 side 限制或 host 分配失败时，将 `vm->render_quality.scale` 降为 1（`hd_quality()`）；此时 `nj_midp_hd_present()` 返回 0，`nj_lib_lcdui.c:825` 落到 `port->display_present()`。
- 端口侧 `s->hd_scale` **不随 VM 降级改变**（仍为 2）；只是从 `display_hd` 切到 `display_present` 的 2× logical 重建路径。输出几何/pointer/AV info 不变。
- 降级在会话内可持续；`retro_reset()`/新 load/状态恢复创建新 VM 时，`vm_setup()` 会按 `port.render_scale=2` 再次尝试 HD（`hd_store` 为新 VM 空）；不得复用旧 VM 的 `hd_store`/旧 `hd_front` 造成悬空或旧帧。
- 端口自身启动分配失败（`hd_front/send/back/front`）不是运行时降级：直接 fail load（见 §2.1）。
- 需要独立故障注入测试验证（原型尚未做 OOM 注入）：强制 `hd_prepare_screen()` scale→1 后 `display_present` 独立输出 640×640 正确内容且无黑屏/旧帧；查看日志中 `HD 2x SSAA=1 -> 1x SSAA=1` 与 `display_present` 兜底。

### 4.2 状态保存/恢复（冻结）

- 存档格式/大小不变：`pixels = fb_w * fb_h * bpp`（逻辑 240×320×2=153,600 B）仍保存在状态 blob 中，头部魔数/版本/CRC/字段解析（`lr_apply_state()` 现有校验）不变；基线 k=1 逻辑状态与 HD 状态**字节布局兼容**（HD 不把 `hd_front` 写入存档）。
- `lr_apply_state()` 恢复流程冻结：
  1. 校验失败/拒绝坏状态/构造 candidate VM 失败：不改 live `back/front/send/hd_front`、不递增 `posted`。
  2. 成功替换 VM 后，在锁内恢复 `back`/`front`（逻辑大小）；若 `hd_scale>1 && hd_front`，调用 `lr_hd_from_logical_locked(s)` 从恢复后的 `back` 重建 `hd_front`，再按 `out_size = out_w*out_h*bpp` 拷入 `send`；否则原逻辑路径。
  3. `posted++`、`consumed=0`、清音频/事件/按键/指针状态（保持现逻辑），解锁。
  4. 新 VM 无旧 `hd_store`；其首次绘制从新逻辑 `back` 建立物理镜像；恢复首帧及后续多帧都必须正确，不能花屏/留旧帧。
- `f` 存档立即后 `retro_run` 应看到重建的 HD 帧；重复加载/拒绝坏状态后 live HD 帧不被破坏。

### 4.3 Reset / Unload / Cycle

- `retro_reset()` 走 `lr_unload` + `lr_load`：重新 `lr_read_config`→`lr_video_init` 分配新 `hd_front`→`lr_port_init` 注册 `display_hd`/`render_scale=2`；确认 `hd_scale`/`hd_front/out_w/out_h` 状态在 load 路径正确初始化（原型在 load 内设置 `s->hd_scale=2` 与默认 out 初始值，正式实现需保持 reset 后一致）。
- `lr_release_buffers()` 释放并清空 `hd_front`；重复 load/unload/cycle 无泄漏、无旧帧、无悬空 `display_hd` 回调（port 注册随 load 重建）。

---

## 5. 性能与内存冻结预算

### 5.1 内存预算（默认 240×320、k=2、RGB565、letterbox 640×640）

依据 `proto/memory_breakdown.json`：

| 部分 | 当前 k=1（320×320） | 方案 A k=2（640×640） | 增量 |
|---|---:|---:|---:|
| 前端 RetroArch 1.3.6 GLES2：4 个纹理 | 2,097,152 | 8,388,608 | +6,291,456 |
| 前端：2 个 1024² uint32 空转换缓冲 | 2,097,152 | 8,388,608 | +6,291,456 |
| 前端合计 | 4,194,304 | 16,777,216 | **+12,582,912（12.00 MiB）** |
| 核心：`send` | 204,800 | 819,200 | +614,400 |
| 核心：`hd_front` 新增 | 0 | 819,200 | +819,200 |
| VM 物理屏幕镜像（480×640×4 ARGB8888） | 0 | 1,228,800 | +1,228,800 |
| 核心小计（不含 TTF scaled face） | — | — | **+2,662,400** |
| TTF scaled faces（每个 157,696 B，最坏 6 个） | — | — | +0 ～ +946,176 |
| **总计增量（不含 faces）** | — | — | **+15,245,312 B（约 14.54 MiB）** |
| **总计增量（最坏含 faces）** | — | — | **+16,191,488 B（约 15.44 MiB）** |

- 以上为设计预算与 host 推导拆分；Q10 RSS/前端实际增量需真机测量确认（UNKNOWN）。
- 前端 640×640 会触发 `SET_SYSTEM_AV_INFO` → RetroArch 1.3.6 `video_driver_reinit` 全驱动 UNINIT/INIT，`tex_w/tex_h=1024`；Adreno200 `GL_MAX_TEXTURE_SIZE`/1024 纹理兼容性仍为 UNKNOWN，必须真机验证。
- 内存验收：load/unload/reset/状态恢复循环后无泄漏；核心堆/缓冲区不得超过上表对应量级；若 q10 实测 RSS/纹理失败，停止发布并重新评审方案，不得悄悄改几何回退。

### 5.2 性能优化冻结（正式实现必须完成）

原型 host 五类场景 CPU 为基线 **3.20–3.62×**（含未优化逐像素 ARGB→RGB565 转换），不能代表正式版。正式实现冻结以下优化要求：

1. **移除逐像素 helper/`memcpy` 调用**：原型 `lr_hd_put565()` 每像素调用 + 每像素 `memcpy` 读 ARGB；正式实现改为行/块处理：
   - 按 `s->bpp` 分支（bpp=2 快速路径为主，bpp=4 正确性回退）；
   - rotation 0 连续输出行；rotation 180 反向输出行；90/270 按目标列步长写；避免每像素函数调用；
   - RGB565 转换采用寄存器 shift/mask 算术，参考 `nj_gfx.c:2122-2165 nj_565_row_from_argb()` 的 2-pixels/64-bit 打包写法或等价行级实现（在 `nj_port_libretro.c` 内实现，不修改 `nj_gfx.c`）；
   - 允许保留每帧一次黑底/黑边清空（`memset`），但不得再每像素调用 `lr_hd_put565`/`memcpy`。
2. **`lr_hd_from_logical_locked()` 同样优化**：按行/列直接写 `hd_front`，2× nearest 展开按 `k=2` 显式复制；bpp=2 直接拷贝 16-bit，bpp=4 拷贝 32-bit；不引入额外缩放/插值。
3. **输出精确性**：优化后输出必须与原型/参考转换**逐像素一致**（同 ARGB 输入→同 RGB565；转换公式不得改动、不得引入抖动/不同舍入）；逻辑帧仍与基线逐字节一致。
4. **基准门槛**：
   - 正式实现后必须记录完整对比：基线 1×、未优化原型、优化后正式版，覆盖同一五类场景（静态文字、滚动文字、M3G+2D、2D RPG《星辰变》、动态 3D《职业拉力赛3D》），记录 wall/CPU/多帧均值；
   - 优化后相对原型的 wall/CPU 必须有可复现下降，且不得劣化于原型；若优化后仍远高于基线（如明显 >2.5× 且无进一步空间），在进入 Q10 真机前先完成性能评审，不直接带病部署；
   - Q10 真机性能目标另行在授权验收阶段判定：至少 2D RPG 与 3D/M3G 代表场景不出现明显掉帧/卡顿，否则触发降档/选项评审。
5. **不改变既有优化开关/统计**：`NJ_LR_PROFILE_TIMING` 统计路径保留；`pf_blits` 等计数语义不因 HD 分支改变帧/呈现计数（`display_hd` 不计入 `pf_blits` 或按新增明确字段统计，不伪造）。

---

## 6. 字体与呈现验收阈值（冻结）

沿用 `JAVA-FONT-FIX-PLAN.md §3.1` 的离线指标阈值；正式实现输出在 Q10 720×720 模拟（640→720 1.125× nearest）下必须满足：

| FontMatrix 指标 | 当前 1× TTF | 原型 2× | 正式验收阈值 |
|---|---:|---:|---:|
| MEDIUM `core_frac_ink` | 0.0422 | 0.3187 | **≥ 0.25** |
| MEDIUM `mean_cover_ink` | 0.4671 | 0.6211 | **≥ 0.58** |
| MEDIUM `edge_ramp_px_mean` | 8.63 | 3.11 | **≤ 4.0** |
| MEDIUM `grad_rms` | 0.2572 | 0.4099 | **≥ 0.35** |
| SMALL `core_frac_ink` | 0.003 | 0.1747 | **≥ 0.12** |
| SMALL `mean_cover_ink` | 0.422 | 0.5639 | **≥ 0.52** |
| SMALL `edge_ramp_px_mean` | 9.29 | 3.88 | **≤ 5.0** |
| SMALL `grad_rms` | 0.220 | 0.3667 | **≥ 0.30** |

《星辰变》600 帧复核：`core_frac_ink` 0.000→≥0.15（原型 0.2239）、`mean` ≥0.50（原型 0.5555）、`edge_ramp` ≤4.5 px（原型 3.27 px）；所有受控中英数标点样本无断笔/缺字/重影。
说明：MRP 1bpp 的 `core=1.0/ramp=1.0` 不是方案 A 验收目标（路线不同）；方案 A 验收以相对原 1× TTF 的改善 + 布局/语义不变为准。

---

## 7. 验收矩阵（冻结，正式实现阶段必须逐项记录）

标记：PASS = 实际执行通过；FAIL = 实际执行失败；NOT TESTED = 未执行；BLOCKED = 外部依赖未授权。

### 7.1 构建与既有单测
- Host `NJ_BUILD_TESTS=ON` 全量核心测试；`check_libretro_fonts.sh`、`check_libretro_option_matrix.py`、`check_libretro_determinism.sh`、`test_libretro_frontend`、state/cheat/input 检查。
- 更新 `test_libretro_frontend.c:1882` 的 AV geometry 断言：默认预期 640×640；覆盖各 screen/rotation/letterbox 组合（或按实际公式计算）。
- 构建无新增 warning；正式补丁 diff 仅限约定文件，无调试 dump/环境变量。

### 7.2 逻辑帧不变量
- FontMatrix、TextDemo、Star600、TransformFontDemo、M3GStillDemo、PerfStaticText、PerfM3G、M3G+2D 同帧：逻辑 240×320 帧与基线 `diff_px=0`。
- 动态异步场景（PerfScrollText、动态 3D/M3G 非静态）不要求跨速度逐帧一致，但需检查功能/视觉/无坐标错误，记录原因。

### 7.3 HD 输出完整性与画面路径
- 2D 图元、Canvas/GameCanvas/LCDUI buffer、文字/翻译/裁剪/下划线/粗体、图片/透明/mask/XOR/旋转、MMAPI 视频直接输出与 `video_blit_rgb565`（原尺寸与缩放）、Nokia CanvasItem/TextEditor、Mascot、M3G clear/background/mesh/sprite/skinned/morphing/Sprite3D。
- 每个画面核对：游戏区几何/黑边正确、前后景完整、无旧帧/花屏、与逻辑帧内容对应；可对静态帧比较“HD 输出下采样/映射后的逻辑内容”。

### 7.4 几何/旋转/屏幕尺寸
- 240×320、176×208、128×160、320×240 × rotation 0/90/180/270 × letterbox on/off：输出尺寸符合 §2.2、游戏区位置/黑边正确、无越界/内容裁剪错误。
- `nano_j2me_screen` 配置变更（load+reset）与 `rotation` 选项变更后几何一致。
- 输出像素格式：强制前端支持 RGB565 主路径；另强制 XRGB8888 回退路径，验证 `hd_front`/`send` 4bpp 输出正确（不能写 2-byte 565）。
- pointer：四角/中心/边缘/黑边区域 × 4 rotation × 4 screen × letterbox on/off；与旧 k=1 公式对比 0 mismatch；实际点击游戏内按钮命中一致。

### 7.5 动态降级故障注入
- 构造/注入 `hd_prepare_screen()` 分配失败或超限，触发 `render_quality.scale 2→1`：
  - 日志确认降级；
  - 后续 `display_present` 输出仍为 640×640（同几何），画面内容完整、无黑屏/旧帧；
  - pointer/AV info 不变；`SET_SYSTEM_AV_INFO` 不重发；
  - 状态恢复/新 load 后重新尝试 HD 行为正确；反复降级/恢复无泄漏。

### 7.6 状态/存档/生命周期
- HD 模式下中途保存/读取；拒绝坏状态；reset 后读取；读取后连续多帧绘制；读档首帧逻辑/HD 一致。
- 基线 k=1 逻辑 state blob 在 HD 模式下加载兼容（同 153,600 B 逻辑像素布局 + VM）；HD 不写 `hd_front` 入档。
- 重复 load/unload/reset/cycle、多次状态恢复：无泄漏/悬空指针/旧帧；`lr_release_buffers()` 释放 `hd_front`。
- `nj_hd_surfaces` 分配/释放（VM destroy/state load）无旧 `hd_store` 引用。

### 7.7 字体/回退
- `nano_j2me_font=auto/system/builtin`、缺失/损坏 TTF 回退内置 CJK；TTF 中文/英文/数字/标点/全角标点；粗体/下划线/裁剪/翻译。
- builtin 模式 scale=2 不引入 scale=3 `glyph_filter_weight` 缺陷；TTF scaled_face 内存释放无泄漏。
- 指标达 §6 阈值；所有样本无断笔/缺字/重影/重影错位。

### 7.8 内存/性能
- 记录核心分配（back/front/send/hd_front/physical mirror/scaled faces）与前端增量，对照 §5.1；循环后无增长。
- 五类 host 性能对比（基线/原型/正式优化版），记录 wall/CPU；验证输出逐像素一致；性能优化有效且无回退。
- 图片/视频/字体所有已有测试与新增测试通过；`NJ_LR_PROFILE_TIMING` 计数正常。

### 7.9 Q10 真机（BLOCKED，需单独授权）
- 不阻塞本次设计冻结；正式实现/离线回归完成并评审后，另行申请授权：
  - 只读确认 `GL_MAX_TEXTURE_SIZE`、640×640→`tex_w=1024` 纹理初始化、`SET_SYSTEM_AV_INFO` 全驱动 reinit 正常；
  - 同一文本画面 720×720 截屏对照，确认视觉/指标方向；
  - 2D RPG 与 3D/M3G 场景帧率/卡顿、RSS/显存增量；
  - 触摸 pointer、四方向旋转、letterbox、各 `nano_j2me_screen`、存档/读档、字体回退、退出/重载；
  - MRP/VMRP、GLUI、其他核心无回归；任何安装/设备写入/ BAR 构建单独授权。

---

## 8. 实施顺序与门禁（冻结）

1. **设计冻结（本文件）**：完成；不改正式源码。若需改动任何冻结项，先更新本文件并评审。
2. **正式源码实现（待用户单独授权）**：
   - 从当前正式源树建立独立工作副本/补丁；
   - 仅改 `nj_port_libretro.c` 与测试断言；
   - 移除原型调试代码；实现 §3/§4/§5 契约与优化；
   - 不直接照搬 `hd-prototype.patch`（其中含调试 dump 与未优化逐像素转换，仅作行为参考）。
3. **离线回归与构建**：按 §7.1–7.8 执行并记录 PASS/FAIL/NOT TESTED；构建 host 与 QNX 交叉编译检查；输出指标/性能/内存 JSON 与日志。
4. **静态审查**：最终 diff 审查接口、锁边界、错误路径、资源释放、bpp=4、状态/降级；评审通过后才进入真机申请。
5. **Q10 真机验收（单独授权）**：按 §7.9；通过且获明确授权前不生成/安装 BAR、不发布 RC。
6. **提交/发布**：git commit/push、正式 BAR、RC 制品均另行授权，不在本阶段自动执行。

---

## 9. 明确保留的 UNKNOWN / 风险

| 项 | 状态 | 处理 |
|---|---|---|
| Q10 真机帧率/CPU（2D RPG、3D/M3G） | UNKNOWN | 正式实现先完成 host 优化与回归；真机授权后测；不达标则评审降档/开关 |
| Q10 Adreno200 `GL_MAX_TEXTURE_SIZE` / 1024 纹理兼容 | UNKNOWN | 真机只读日志/启动验证；不兼容则停止发布并重新评审几何方案 |
| Q10 RSS/显存实际增量 | UNKNOWN（host 预算约 14.5–15.4 MiB） | 真机测 RSS/前端日志；对照 §5.1 |
| 正式版 XRGB8888 回退路径 | 未测（原型只跑 RGB565） | 必须新增强制 XRGB8888 测试（§7.4），否则视为回归 |
| 动态降级独立 OOM 注入 | 原型未做 | 正式实现必须补故障注入测试（§7.5） |
| 广泛画面（MMAPI/透明图/Nokia/Mascot/M3G 动态） | 部分未覆盖 | 正式实现按 §7.3 补齐回归后再申请真机 |
| 内置字体清晰度 | 本方案只保证 scale=2 不引入 scale=3 缺陷，清晰度提升主要来自 TTF | 内置位图 HD 过滤另立任务，不混入本修复 |
| 个别 MRP 自定义字库/`gb12.uc2` 直接使用 | UNKNOWN | 与 Java 方案 A 无关；MRP 对照已收口，不再扩展调查 |

---

## 10. 冻结签字要点（实现前检查清单）

- [ ] 已确认正式实现仅改允许文件，无 MRP/RetroArch/frozen 产物变更。
- [ ] 已确认 `HD_SCALE=2`、`out_w/out_h` 固定、`display_hd`/`display_present` 双回调几何一致。
- [ ] 已确认 `hd_front/send/back/front` 所有权、锁边界、`posted/consumed` 语义。
- [ ] 已确认 bpp=2 与 bpp=4 输出路径、rotation 0/90/180/270、4 个 screen 尺寸、letterbox on/off。
- [ ] 已确认 pointer 公式与旧逻辑等价、降级不改变几何/pointer/AV info。
- [ ] 已确认 state 格式/逻辑像素布局不变，恢复后从 `back` 重建 `hd_front` 并拷入 `send`。
- [ ] 已确认性能优化移除逐像素 helper/`memcpy`，输出与原型逐像素一致，host 基准有改善记录。
- [ ] 已确认已移除 `NJ_HD_PROTO_LOGICAL_PPM` 等原型调试代码。
- [ ] 已确认 §7.1–7.8 全部执行并如实记录，Q10 项标记 BLOCKED 等待单独授权。
