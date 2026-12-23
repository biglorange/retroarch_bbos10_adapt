# JAVA-FONT-HD-PREIMPLEMENTATION-AUDIT — 方案 A 实现前源码审查与最小原型验证

日期：2026-12-20  
范围：只读源码审查 + 独立实验目录内最小 HD 原型（host Linux 构建），未修改正式源码/正式构建产物，未连接 Q10，未生成或安装 BAR，未执行 git commit/push。

原型位置：`ra136-adapt/experiments/java-font/proto/`
- `hd-prototype.patch`：仅改 `src/port/libretro/nj_port_libretro.c` 的 349 行原型补丁（含实验用逻辑帧 dump 调试代码；正式修复不得保留该调试代码）
- `memory_breakdown.json`：精确内存拆分
- `logical_validation.json`、`pointer_map_check.json`、`prototype_q10_metrics.json`
- `outputs/`：原型捕获帧、日志、旋转/状态验证输出

---

## 1. 审查结论总表

| 项目 | 当前结论 | 证据/边界 |
|---|---|---|
| Java 字体模糊根因 | **成立（源码 + 离线实验支持）** | 低分辨率 AA 字形 + 2.25× 最近邻放大；Q10 真机截图仍未做 |
| 2× TTF 栅格化方向 | **成立；原型已离线验证有效** | 原型 MEDIUM core 0.042→0.319、ramp 8.63→3.11px；真实游戏 SMALL core 0→0.224、ramp 8.94→3.27px |
| HD 框架复用可行性 | **可行，但需补齐 4 处边界** | 完整画面镜像已核对；必须处理 `display_present` 兜底/几何一致、动态降级、pointer 缩放、状态恢复；不能只设 `render_scale=2` |
| 单文件修改是否足够 | **host 原型验证：是** | 仅改 `nj_port_libretro.c` 即可完成 HD 输出、双缓冲、状态恢复、旋转、pointer 公式；仍需 mock test 更新几何断言 |
| 字体布局不变 | **逻辑帧逐字节不变已验证（离线）** | FontMatrix/TextDemo/Star600/TransformFontDemo/M3GStillDemo/Static/M3G 全部 diff_px=0；滚动/动态游戏受异步帧相位影响，不作为逐字节同帧比较对象 |
| 完整画面输出正确 | **主要路径通过原型验证；广泛回归未完成** | 2D 图元/Canvas/GameCanvas/文字/翻译裁剪/下划线/图片合成/M3G mesh+Sprite+2D 文字均核对；MMAPI 视频/可透明图片/Nokia item/动态降级需补回归 |
| Q10 性能 | **风险明确，不能默认认为可接受** | host 原型 CPU 为基线 **3.2–3.6×**（5 类场景，含未优化逐像素转换）；Q10 真机未测 |
| 可以直接部署 | **否** | 无授权；需先完成正式实现、优化/回归和 Q10 授权真机验证 |

---

## 2. HD 输出回调语义与完整画面核实

### 2.1 `display_hd` / `display_present` 调用关系（FACT）

源码位置：`src/midp/nj_lib_lcdui.c:735-829`，`src/midp/nj_hd_surfaces.c:282-350`。

- `nj_midp_present()` 在完成当前 Canvas buffer → screen 的 blit、direct video overlay 之后：
  - 若 `render_quality.scale > 1 || ssaa > 1`（808 行）：
    1. 若 `direct` 且 `nj_midp_hd_present_image(vm,&direct_view)` 成功 → 调用 `display_hd` 后直接返回；
    2. 否则 `nj_midp_hd_present(vm)`：`nj_midp_hd_target(vm,&vm->screen)` 取得屏幕物理镜像；有效则 `hd_present_frame()` 调用 `port->display_hd(port->ud, frame)` 并返回 1 → `nj_midp_present()` 直接返回，**不会调用 `display_present`**；
    3. 若 `nj_midp_hd_present()` 返回 0（无 mirror、sync 失败、或 `render_quality` 已降为 1）→ 落到 825 行 `port->display_present(port->ud,0,0,screen.width,screen.height)`，传入逻辑 `vm->screen`。
- `display_hd` 的 `frame` 是**完整屏幕物理镜像**（`mirror->target`，ARGB8888，默认 `240*k × 320*k` = 480×640，stride=`width*4`），不是单个字形或单个 Surface；ssaa=2 时会先 resolve 到 `hd_store->resolve`，本方案 ssaa=1 不涉及。
- `present_canvas_direct()`（`nj_lib_lcdui.c:696-733`）只有在 `port->hd_present_any_surface != 0` 时才可能让 Canvas companion 直接呈现。**原型保持 `hd_present_any_surface=0`**，因此 `direct=0`，始终由屏幕镜像（entry 0）完整帧输出；避免只有 Canvas companion 而没有屏幕其他图层时的边界问题。

### 2.2 完整画面如何进入物理镜像（FACT + 源码索引）

| 绘制类型 | 进入物理镜像的机制 | 源码位置/核查结果 |
|---|---|---|
| 清屏/像素/线/矩形/圆/弧/多边形 | `nj_gfx.c` 各原语先 `if (g->mirror) hd_*`，再画逻辑帧 | `nj_gfx.c:1290-1403`、`1511-1750`、`1835-1850`：clear 两侧 fill、fill_rect `hd_block`、line/polygon `hd_polygon`、arc/round `hd_curve`、triangle 两侧绘制 |
| 文本 TTF | `nj_gfx_draw_text()` 为物理面调用 `blit_outline()`（`scaled_face(scale)`）并同时画逻辑字形 | `nj_text.c:268-283, 350-371`；下划线走 `nj_gfx_fill_rect(g)`，其 `hd_block` 按缩放绘制物理线 |
| 文本 builtin 位图 | `scale>1` 走 `blit_filtered_bitmap()` 进物理面，再画逻辑字形 | `nj_text.c:233-263, 365-370`；原型实测 scale=2 与 1× overlay 组成一致 |
| 图片/Region/变换/alpha/mask/XOR | `nj_region_draw()` 调 `hd_blit()`；有物理 companion 的源图走物理快路径，否则按最近邻展开到物理目标 | `nj_gfx.c:2271-2390, 2409-2414`；`hd_blit` 处理 mask、transform、alpha、XOR、ROPP |
| Canvas / LCDUI 临时 buffer | Canvas/内置界面画入 ARGB8888 buffer 图片，该图片经 `nj_midp_gfx_init()` 获得物理 companion；`nj_midp_present()` 再把 buffer 画到 screen 物理镜像（通常走源 companion 快路径） | `nj_lib_lcdui.c:769-785, 6192-6330`；`nj_hd_surfaces.c:86-98, 178-233`（`hd_owner` 识别 VM int[] 图片） |
| GameCanvas | `getGraphics()`/paint 在 buffer 图片上带 mirror 绘制；`flushGraphics()` 经 `gc_blit()` → `nj_midp_gfx_init(vm,&g,dst)`（dst=screen）画到屏幕镜像 | `nj_lib_game.c:2520-2562, 2564-2637` |
| MMAPI 直接视频 overlay | `nj_media_video_overlay()` → `video_blit_rgb565()` 调用 `nj_midp_gfx_init(vm,&g,scr)`，同尺寸 `nj_gfx_draw_image`、缩放路径 `nj_gfx_pixel` 均带 mirror | `nj_lib_media.c:2285-2364, 2367-2408` |
| M3G（Clear/Background） | `m3g_clear` 先初始化物理 clear/fill，再逻辑填充；背景图分别以 `mirror=NULL` 和 `mirror` 各画一次 | `nj_lib_m3g.c:4293-4426`；`m3g_background_image` 4194-4199, 4416 |
| M3G（Mesh/World） | `jr_hd_target()` 建物理 mirror；`jr_hd_mesh()` 走物理 `jr_draw_walk(&hd)`，Q10 无 GFX_ACCEL 路径再走逻辑 `jr_draw_walk(r)` | `nj_lib_m3g.c:16435-16572` |
| M3G Sprite3D | `jr_sprite()` 在 `render_quality.scale>1` 时建立 `hd` copy 并调用 `jr_triangle_v(&hd,...)`，然后画逻辑帧 | `nj_lib_m3g.c:16800-16816` |
| 无屏内容时的纯黑帧 | `nj_midp_paint_body` 直接 `nj_surface_fill(scr,黑)` 后立即 `nj_midp_hd_invalidate(vm,scr)`；下次 `nj_midp_hd_target` 从逻辑 `hd_seed` 重建物理镜像 | `nj_lib_lcdui.c:6184-6187`；`nj_hd_surfaces.c:100-113, 232` |
| Nokia CanvasItem | 对 buffer 图片调用 `nj_midp_image_graphics()`，其 Graphics 的 mirror 在 `gfx_load()/nj_midp_gfx_init()` 挂到 buffer companion | `nj_lib_nokia.c:1919-1998`；`nj_lib_lcdui.c:907-918` |

**结论**：在 `hd_present_any_surface=0`、屏幕 mirror 为唯一呈现面时，所有游戏画面绘制路径都有逻辑/物理同步或屏幕镜像合成；不是“只有 TTF 字形进 HD Surface”。但仍有必须覆盖的边角/回归项（见 §7）：
- `hd_prepare_screen()` 在内存分配失败/尺寸超限时会把 `render_quality.scale` 降为 1（`nj_hd_surfaces.c:144-175`），此时 `display_hd` 不再调用而走 `display_present`；libretro 必须让两条回调产生**相同输出几何**（见 §3.3 原型设计），否则会 640/320 几何错配或旧帧残留。
- 直接 `nj_surface` 写入目前只发现 6185 行黑屏分支，已有 invalidate；新增代码若直接写 `vm->screen` 必须同步 mirror 或 invalidate。

---

## 3. 文字/坐标一致性与双缓冲原型设计

### 3.1 文字坐标/缩放核实（FACT + 原型验证）

重点检查了审查提到的重复缩放风险：

- `nj_gfx_draw_text()`（`nj_text.c:350-356`）在进入 HD 路径时：
  ```c
  scale = nj_gfx_mirror_context(g, &physical);
  if (scale) {
      physical.translate_x = physical.translate_y = 0;   // 清掉物理面平移
      logical = *g; logical.mirror = NULL;
  }
  ```
  `physical.translate_x/y` 被清零；`blit_outline()`（271-272 行）和 `blit_filtered_bitmap()`（237-238 行）使用 `(pen + logical->translate_x)*scale` / `(baseline - ascent + logical->translate_y)*scale` 显式计算物理坐标，因此不会重复平移/**不会重复乘 2**。
- `blit_outline()` 用 `f->scaled_face(f->glyph_ud, scale)` 得到物理字号 face；`glyph_lookup(face,ch)` 返回物理 ascent/位图；`blit_glyph(physical,...)` 的 `top = scaled_baseline - physical_glyph_ascent` 正确；**pen 仍使用外层逻辑字形的 advance**（`pen += gl.advance`，371 行），物理 face 的 advance 不参与布局，所以字符位置/间距保持逻辑语义。
- `nj_gfx_mirror_context()`（`nj_gfx_hd.inc:10-34`）把 clip 矩形按 `scale` 放大并换算到物理像素；字形覆盖混合经过 `nj_gfx_blend_coverage()` 的裁剪检查，和逻辑面使用同一逻辑 clip 语义。
- 下划线：`nj_gfx_draw_text()` 末尾 `nj_gfx_fill_rect(g, pen-w, baseline+1, w, 1)` 使用带 mirror 的逻辑 `g`；`fill_rect` 用已含 translate 的设备坐标调用 `hd_block()` 物理绘制，同时逻辑面也绘制；不会只在逻辑帧出现。
- 缺字回退：TTF 的 `scaled_face` face 没有 fallback，但外层逻辑 `glyph_lookup()` 会回退到内置 bitmap face；fallback glyph 的 `outline=NULL`，在 `scale>1` 时走 `blit_filtered_bitmap()` 物理路径并同步逻辑路径；scale=2 时保持内置位图覆盖级数。

**原型验证**：`TransformFontDemo` 包含 `Graphics.translate(40,60)` 前后相同文本、`setClip` 裁剪文本、下划线、多字号、填充矩形、圆角矩形、线；原型逻辑帧与基线 **逐字节相同（diff_px=0）**，HD 输出中位置、裁剪、下划线、形状均正常（见 `proto/outputs/tf_proto_hd.png`）。`M3GStillDemo` 将 M3G 三角形与 Graphics 文本/矩形画在同一 Canvas，逻辑帧同样 **diff_px=0**，HD 输出包含完整绿色 M3G 区域（基线 25,628 个绿色像素 vs 原型 102,914，约 4× 物理像素）。

### 3.2 线程与帧所有权（原型实现，FACT 对照现有模型）

现有模型（`nj_port_libretro.c`）：

- VM worker 线程：`nj_midp_present()` → `lr_display_present()` / 新 `lr_display_hd()` → 只写 `s->front`（逻辑）或 `s->hd_front`（物理输出中转），在 `s->lock` 内更新 `posted++`。
- 前端线程：`retro_run()` 在 `s->lock` 内把已完成帧复制到 `s->send` 并 `consumed = posted`；解锁后 `video_cb(s->send, out_w, out_h, pitch)`；`video_cb` 期间 VM 线程不会写 `send`（只写 front/hd_front），`send` 仅由 `retro_run()` 修改。
- 原型完全沿用现有 `back/front/send` 所有权模型：新增 `hd_front` 的角色等同于 `front`，只是物理分辨率 640×640 RGB565；`lr_display_hd()` 在锁内转换并更新 `hd_front` 与逻辑 `front`（`lr_blit` 保持状态兼容），`retro_run()` 在锁内 `memcpy(send, hd_front, out_size)`；`posted/consumed` 不需要区分逻辑帧/HD 帧，因为任一帧都由两个回调之一产生且 `posted` 仅在锁内递增。
- 逻辑帧 `back`/`front` 保持 240×320；`send`/`hd_front` 为 640×640；不存在共享写竞争；`video_cb` 看到稳定快照。
- **状态恢复修正（原型已验证）**：原 `lr_apply_state()`（`nj_port_libretro.c:3745-3750`）直接 `memcpy(s->send, s->front, pixels)`，其中 `pixels` 是逻辑大小，HD 输出下会写错大小/留旧帧。原型改为在锁内从恢复后的 `s->back` 重新生成 `hd_front`（2× logical → 640×640），再按输出大小拷入 `send`；`test_libretro_frontend` 的 46 项检查中所有序列化/恢复检查（restore/refuse/resigned-state/reset-after-restore/memory-map）均 PASS，唯一失败是它仍硬编码 `av_base_geometry_240x320` 期望（HD 输出几何变为 640×640，需同步更新 mock test 断言）。
- 退出/重载：原型在 `lr_release_buffers()` 释放 `hd_front` 并置空；`lr_video_init()` 每次 load 重新分配并 `calloc` 清零；`retro_unload_game`/重载由 mock test `--cycle` 及多次 harness 捕获验证无崩溃/无旧帧。

### 3.3 动态降级 / 双回调几何一致性（修订后设计要点）

- `display_hd` 正常时接收 480×640 ARGB8888 物理屏幕镜像，转换为固定 640×640 RGB565（默认 letterbox：游戏区 480×640 居中 `game_x=80`，左右各 80px 黑边；同时支持 rotation 0/90/180/270 和 `nano_j2me_screen` 其他尺寸）。
- `display_present` 在 HD 不可用/降级到 scale=1 时仍被调用，传入 240×320 逻辑帧。原型在 `hd_scale>1` 时用同一输出几何把逻辑帧按 2× nearest 渲染进 640×640（bars/rotation 同时处理），因此 **`out_w/out_h` 始终为 640×640**，pointer 映射和 `video_cb` 不因降级突然改变几何；代价是降级路径丢失 HD 锐度但没有黑屏/拉伸/坐标错位。
- `retro_get_system_av_info()` 在 `lr_video_init()` 后返回 640×640；首次 `retro_run()` 仍发送 `SET_SYSTEM_AV_INFO`（现有旧前端路径）。输出几何变化从 240×320→320×320 变为 240×320→640×640；旧 RetroArch 1.3.6 走 `driver_update_system_av_info` → `CMD_EVENT_REINIT` → `video_driver_reinit` → `CMD_EVENT_RESET_CONTEXT`（drivers UNINIT/INIT），`init_video()` 按新 `max_width/max_height=640` 重新计算 `scale=4`、`tex_w=1024` 并重建 GL 纹理/缓冲（FACT，见 §4）。
- **pointer 更新**：原型 `lr_pointer_map()` 对 `letterbox` 先减 `game_x/y * k`，再除以 `k`，最后按 rotation 映射；用 0/90/180/270 × 1024 个归一化输入点比较 k=1 旧公式与 k=2 新公式，**0 mismatch**（`proto/pointer_map_check.json`）。
- **仍需单测的边界**：强制 HD 分配失败/动态 scale 降级到 1 时的 `display_present` 路径独立触发（原型目前通过状态恢复调用同一 `lr_hd_from_logical_locked()` 验证了转换函数，未做 OOM 注入）；M3G/mascot/MMAPI 视频/可透明图片/大面积 XOR 更广回归。

---

## 4. 旧 RetroArch 1.3.6 几何更新与精确内存拆分

### 4.1 几何更新路径（FACT）

- `driver.c:268-273`：`SET_SYSTEM_AV_INFO` → `memcpy(av_info, info, ...)`；`command_event(CMD_EVENT_REINIT,NULL)`。
- `command.c:1957-1966` `CMD_EVENT_REINIT` → `video_driver_reinit()`（`gfx/video_driver.c:1762-1775`）→ `command_event(CMD_EVENT_RESET_CONTEXT,NULL)`（`command.c:2261-2278`）→ `driver_ctl(RARCH_DRIVER_CTL_UNINIT/INIT)` with `DRIVERS_CMD_ALL`。
- `driver.c:392-425` `uninit_drivers()`：菜单/相机/音频/视频/输入驱动按 flags 反初始化并销毁数据；`init_drivers()`（约 330-365）重新 `video_driver_init()`。`gfx/video_driver.c:654-656` 重新计算 `max_dim=MAX(max_width,max_height)=640`、`scale=next_pow2(640)/256=1024/256=4`、`gl->tex_w=gl->tex_h=256*4=1024`。
- 这与设备已验证的 240×320→320×320 更新走同一条 `video_driver_reinit` 路径（`KNOWN-ISSUES.md` / `NANO_J2ME_PORT.md` 记录过首次 `retro_run()` 更新），但 **320→640 是新的尺寸/full GL context reinit，仍必须真机验证**；设备日志只有 `Adreno200-EGL` / `EGL 1.4 QUALCOMM`（`logs/P2-20261207/live-slog.txt`），没有 `GL_MAX_TEXTURE_SIZE` 记录 → 对 1024 纹理的硬件上限为 **UNKNOWN**，需要真机日志确认。

### 4.2 精确内存拆分（默认 240×320、k=2、RGB565、letterbox 640×640）

数据来自 `proto/memory_breakdown.json`（字节）：

| 部分 | 当前（k=1，320×320） | 修复原型（k=2，640×640） | 增量 |
|---|---:|---:|---:|
| Core `back` 逻辑帧（240×320×2） | 153,600 | 153,600 | 0 |
| Core `front` 逻辑帧 | 153,600 | 153,600 | 0 |
| Core `send` 前端帧 | 204,800 | 819,200 | +614,400 |
| Core `hd_front` 新输出中转 | 0 | 819,200 | +819,200 |
| VM 物理屏幕 mirror（480×640×4 ARGB8888） | 0 | 1,228,800 | +1,228,800 |
| HD store 结构（32 entries + resolve） | 0 | 约几 KB | 约几 KB |
| TTF scaled face（`nj_ttf_sizeof(512)`） | 0 | 157,696 / 使用槽位 | 最坏 6 槽 +946,176 |
| **Core 增量小计（不含 TTF scaled face）** | — | — | **2,662,400 B（2.54 MiB）** |
| **Core 增量最坏（含 6 槽 TTF scaled face）** | — | — | **3,608,576 B（3.44 MiB）** |
| 前端 GL 纹理（4 × 2^N × 2^N × RGB565 2B） | 4×512²×2 = 2,097,152 | 4×1024²×2 = 8,388,608 | +6,291,456 |
| 前端 `empty_buf` + `conv_buffer`（2 × uint32 RGB 缓冲） | 2×512²×4 = 2,097,152 | 2×1024²×4 = 8,388,608 | +6,291,456 |
| **前端增量小计** | — | — | **12,582,912 B（12.00 MiB）** |
| **前端修复后总量** | 4,194,304 B | 16,777,216 B | +12.00 MiB |
| **总计增量（不含 TTF scaled face）** | — | — | **15,245,312 B（14.54 MiB）** |
| **总计增量最坏（含 6 槽 scaled face）** | — | — | **16,191,488 B（15.44 MiB）** |

说明：
- 原型把 `hd_front` 与 `front` 分开是为保持逻辑状态/旧 `lr_blit` 路径；正式实现可选择只在 HD 输出下把 `send` 与 `hd_front` 合并/交换以减少一次 819,200 B 拷贝/分配，但会改变现有缓冲同步实现，属于优化选项，不先纳入最小方案。
- 前端 `gl->conv_buffer` 在非 PSGL 的 GLES2 构建中分配（`gl.c:2068`）；`gl->textures=4`（`gl.c:1995`）；RGB565 内部格式按 `gl_symlinks.h:130-134` 2B/px 估算；若驱动内部转成 4B/px，消耗会更大，真机需测 RSS/显存。
- 这份拆分说明审查指出的“约 12MB”只覆盖了前端增量，**没有包含核心镜像/缓冲/`hd_front`/TTF scaled face**；总计约 14.5–15.4 MiB 额外内存。

---

## 5. 最小 HD 原型验证结果（host Linux，未部署）

### 5.1 覆盖范围与逻辑帧一致性

原型仅修改 `proto/src/src/port/libretro/nj_port_libretro.c`（相对正式源码的补丁见 `proto/hd-prototype.patch`），在独立目录构建 host libretro core，使用同一 MHeiM `font.ttf`。

| 测试输入 | 帧数 | 逻辑帧（240×320，与基线 1× 裁剪对比） | HD 输出/结果 |
|---|---:|---|---|
| `FontMatrix`（多字号中英数标点/黑底白字） | 30 | **diff_px=0** | 640×640，bars max=0；文字指标见 §5.2 |
| `TextDemo`（多字号/基线/粗体） | 20 | **diff_px=0** | 640×640 |
| 《星辰变-四九天劫》第 600 帧 | 600 | **diff_px=0** | 640×640；指标见 §5.2 |
| `TransformFontDemo`（translate/clip/underline/形状） | 20 | **diff_px=0** | 位置/裁剪/下划线/形状完整 |
| `M3GStillDemo`（M3G mesh + Graphics 文字/矩形同帧） | 20 | **diff_px=0** | HD 绿色像素 102,914 vs 基线 25,628（≈4×）；画面完整 |
| `PerfStaticText`（静态多行字） | 200 | **diff_px=0** | 640×640 |
| `PerfM3G`（每帧 M3G+文字，静态场景） | 200 | **diff_px=0** | 640×640 |
| `PerfScrollText`（异步帧循环滚动） | 200 | diff 15,906（竖向最佳平移 −3px 后仅 480 px 差异） | 帧节拍相位不同；非坐标/渲染差异 |
| `职业拉力赛3D.jar`（动态 3D 游戏） | 200 | 841 px 差异（异步 VM 帧进度不同） | 原型较慢导致帧进度差异；静态 M3G/2D 用例已验证合成完整 |

**旋转与 letterbox**：`FontMatrix` 在 rotation 0/90/180/270 下原型输出均为 640×640；非黑内容边界分别为 `x=80..559`（90/270 为 `y=80..559`），四方向有效像素数均 251,286，符合 2× letterbox 几何。

**状态保存/恢复**：`test_libretro_frontend` 46 项检查中 45 项 PASS（包括 serialization 大小稳定、拒绝坏状态、同字体状态恢复、reset 后恢复、内存映射重发布、视频每帧一次/几何一致/非黑）；唯一失败为测试自身硬编码 `av_base_geometry_240x320`，而 HD 原型输出 640×640。该测试断言在正式修复时必须更新为新的输出几何（或按选项分支判断）。

**关键代码路径已在原型中被实际触发**：
- `lr_display_hd()` 正常物理帧输出（所有捕获）；
- `lr_display_present()` HD fallback/状态重建路径：状态恢复调用 `lr_hd_from_logical_locked()` 并验证 `send` 输出正确（mock state 测试通过）；
- `lr_pointer_map()` 缩放公式：0/90/180/270 各 1024 个样本，新 k=2 映射与旧 k=1 映射结果 **0 mismatch**（`proto/pointer_map_check.json`）；
- 旋转转换代码路径（0/90/180/270 输出均通过）。

### 5.2 原型 Q10 输出（640→720，1.125× 最近邻）字体指标

`prototype_q10_metrics.json`（与基线 Q10 模拟同 ROI/同口径）：

| 指标 | 基线 TTF 1×→2.25× | 原型 2×→1.125× | 预期（离线模拟 §4） |
|---|---:|---:|---:|
| FontMatrix MEDIUM `core_frac_ink` | 0.0422 | **0.3187** | 0.3168 |
| FontMatrix MEDIUM `mean_cover_ink` | 0.4671 | **0.6211** | 0.6197 |
| FontMatrix MEDIUM `edge_ramp_px` | 8.63 | **3.11** | 3.12 |
| FontMatrix MEDIUM `grad_rms` | 0.2572 | **0.4099** | 0.4083 |
| FontMatrix SMALL `core_frac_ink` | 0.003 | **0.1747** | 0.171 |
| FontMatrix SMALL `edge_ramp_px` | 9.29 | **3.88** | 3.91 |
| FontMatrix LARGE `core_frac_ink` | 0.113 | **0.4073** | 0.402 |
| 《星辰变》600 帧 `core_frac_ink` | 0.000 | **0.2239** | — |
| 《星辰变》600 帧 `mean_cover_ink` | 0.3841 | **0.5555** | — |
| 《星辰变》600 帧 `edge_ramp_px` | 8.94 | **3.27** | — |
| 《星辰变》600 帧 `grad_rms` | 0.2126 | **0.3618** | — |

原型真实输出指标与离线 2× 模拟高度一致，说明模拟链路和 HD 原型均按预期工作；同样明确的是：**这是 host 离线输出指标，不是 Q10 真机截屏**。

---

## 6. 性能评估（host 相对测量，非 Q10 结果）

方法：同一 host、同一 `libretro_harness`，`nano_j2me_deterministic=enabled`、`nano_j2me_sleep=frame`、`nano_j2me_font=auto`；记录进程 wall time 与 `ru_utime+ru_stime` CPU（含加载）。基线=1× 核心，原型=同一源码 + `hd-prototype.patch`。原型 `lr_display_hd()` 的 ARGB→RGB565 转换是**未优化逐像素循环**，会高估正式实现可能的转换开销，但 2× 物理镜像绘制本身的开销真实存在。

| 场景 | 帧数 | 基线 wall / CPU | 原型 wall / CPU | 倍数（wall / CPU） |
|---|---:|---:|---:|---:|
| 静态多行文字（`PerfStaticText`） | 200 | 0.098s / 0.143s | 0.270s / 0.465s | 2.76× / **3.25×** |
| 滚动多行文字（`PerfScrollText`） | 200 | 0.099s / 0.146s | 0.270s / 0.467s | 2.73× / **3.20×** |
| 每帧 M3G+2D（`PerfM3G` 静态场景） | 200 | 0.100s / 0.125s | 0.267s / 0.453s | 2.67× / **3.62×** |
| 2D RPG《星辰变》 | 600 | 0.224s / 0.334s | 0.702s / 1.194s | 3.13× / **3.57×** |
| 动态 3D《职业拉力赛3D》 | 200 | 0.101s / 0.125s | 0.278s / 0.410s | 2.75× / **3.28×** |

结论：
- 审查中“不能仅用 FontMatrix 推断性能”的判断正确：**五类场景均出现约 3.2–3.6× CPU 增长**（host）；Q10 的 Cortex-A9/Krait 1.5GHz 与 2GB RAM 条件下，2× 默认启用前必须：
  1. 优化 HD 输出转换（当前原型逐像素 `memcpy`/函数调用；可按行批量处理/直接合成到目标缓冲/避免重复 `front` 拷贝）；
  2. 明确性能预算：至少测 2D RPG 与 3D/M3G 真机帧率；若 2× 掉帧明显，加入可关闭/降档选项（但默认值需基于真机数据决定，不能猜测）。
- 原型测量没有覆盖 Q10 硬件、实际 Adreno GL 上传 1024 纹理的代价、以及实际游戏全部场景；这些仍属 UNKNOWN。

---

## 7. 正式实现前仍需补齐的验证/设计项

1. **HD 动态降级独立测试**：构造 `hd_prepare_screen()` 分配失败/限制触发 scale→1，验证 `display_present` 仍输出 640×640 并更新 `hd_front/send`，不黑屏、不几何跳变。原型已有转换函数，但尚未做故障注入。
2. **更广画面回归**：MMAPI 直接视频/`video_blit_rgb565`（原尺寸与缩放路径）、可透明/带 mask/XOR/旋转的图片、Nokia CanvasItem/TextEditor、Mascot 场景、M3G Skinned/Morphing/Sprite3D 动态场景、低分辨率 `nano_j2me_screen` 其他尺寸（176×208/128×160/320×240）和 rotation 90/270 下 pointer/状态。
3. **状态恢复后首帧**：原型已修复逻辑帧→HD 重建；验证读取状态后连续多帧绘制、物理镜像与逻辑帧一致、旧状态/错误状态拒绝路径不破坏 live HD 帧；更新 mock frontend 的 `av_base_geometry` 断言。
4. **Q10 真机（需单独授权）**：只读确认 Adreno200 的 `GL_MAX_TEXTURE_SIZE`/1024 纹理初始化和 `SET_SYSTEM_AV_INFO` 全驱动 reinit 正常；测试 2D/3D 帧率、内存 RSS、字体截图、触摸 pointer、旋转、builtin 回退、退出/重载、MRP/GLUI 无回归。
5. **移除原型调试代码**：`nj_port_libretro.c` 中 `NJ_HD_PROTO_LOGICAL_PPM` dump 仅用于验证，正式补丁不得包含。

---

## 8. 修订结论

- **方案 A 保留**，不退回方案 B。
- 下一阶段按“正式实现前审查 → host 最小原型 → 回归/性能优化 → 单独授权 Q10 验证”的节奏执行；当前原型证明 **单文件 `nj_port_libretro.c` 可完成 HD 输出、双缓冲、完整画面合成、旋转、pointer 缩放、状态恢复**，并且逻辑帧保持不变；但正式实现必须加入上述降级/状态/pointer 细节并移除调试代码。
- 目前不建议直接部署：正式源码未改、BAR 未构建、Q10 未操作；Q10 性能与 1024 纹理兼容仍需授权后验证。
