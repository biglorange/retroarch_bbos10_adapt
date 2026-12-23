# JAVA-FONT-ROOT-CAUSE — BB10 RetroArch 1.3.6.3-ES2 Java (nano_j2me) 字体模糊专项调查报告

日期：2026-12-20  
范围：仅调查 RetroArch 1.3.6.3-ES2 + `nano_j2me` 核心运行 J2ME 游戏时的字体模糊问题。未连接 Q10，未修改正式源码/构建产物/配置/存档，未构建或安装 BAR，未执行 git commit/push。

证据标记：**FACT**（源码、配置、文件、实测数据直接支持）；**INFERENCE**（由事实推导）；**HYPOTHESIS**（待验证）；**UNKNOWN**（现有证据不足）。离线模拟结果不表述为 Q10 真机验收结果。

---

## 0. 结论摘要

### 主因（已由源码 + 离线对照实验支持）

**FACT**：Q10 上的 Java 画面链路是：

```text
J2ME 游戏（240x320 逻辑画布，RGB565）
  -> nano_j2me 在 240x320 软件画布上直接栅格化/混合字形
  -> 核心 letterbox：240x320 不缩放，1:1 拷贝到 320x320（左右各 40px 黑边）
  -> RetroArch 1.3.6 GLES2：320x320 -> 720x720 全屏，GL_NEAREST，缩放 2.25x
  -> Q10 720x720 面板
```

- **主因 1：字形在 240x320 逻辑分辨率上就带有抗锯齿覆盖边缘，且实际 Q10 路径使用 TTF 光栅化器，字号极小（SMALL em=10px、MEDIUM em=12px、LARGE em=16px），未做 hinting。** 在受控测试中，TTF 的 MEDIUM 中文字形只有 **4.9%** 的墨迹像素达到 ≥90% 满覆盖，平均覆盖率仅 **0.467**；换算到 720x720 后（2.25x 最近邻），一个带 1px 灰度边的逻辑像素被放大成 2~3 个物理像素宽的灰边，表现为明显的灰色毛边、低对比度和“发虚”。真实游戏《星辰变-四九天劫》第 600 帧同样显示：TTF 路径峰值只有 **222/255**，没有像素达到 ≥90% 满覆盖。
- **主因 2：核心输出的 320x320 被前端按非整数 2.25x 最近邻放大。** 320 个源像素映射为 720 个输出像素时，每个源像素被复制为 **2px 或 3px**（240 个 2px run + 80 个 3px run，平均 2.25）；1px 宽的竖笔画会因相位变成 3px 或 2px，笔画粗细不均匀。最近邻本身不会把黑白变灰（合成实验 binary stem 的峰值为 1.0、无中间灰），但它把源画布中已有的 1px 灰边放大成 3~4px 的物理灰边，使模糊更明显。
- **过滤不是主因**：`video_smooth=false`、无 shader 多 pass、单 pass 的 filter 为 `RARCH_FILTER_UNSPEC` 回落到 `settings->video.smooth=false`，实际是 **`GL_NEAREST`**。反事实实验打开 `GL_LINEAR` 后明显更模糊（TTF MEDIUM 满覆盖比例 0.042→0.002，过渡宽度 8.63→13.12px），因此关闭线性过滤已经是正确方向，但不能消除源画布自身的低分辨率抗锯齿模糊。
- **O1 历史结论需要修正**：O1 以“切到 builtin 无可见变化”推断字体资源差异不重要。但源码/配置显示 RetroArch 1.3.6 的 `core_options_path` 指向 `data/core.dat`，且核心的 legacy `SET_VARIABLES` 字符串格式与 1.3.6 解析器不匹配（生成 `key; 描述; 值列表`，而 1.3.6 期望 `描述; 值列表`）。O1 修改 `retroarch-core-options.cfg` 很可能没有实际进入核心的 `GET_VARIABLE`。离线实测 TTF 与 builtin 画面逐像素不同，且 builtin 2bpp AA 的满覆盖比例显著高于 TTF（MEDIUM 0.145 vs 0.042），内置 1bpp 则完全硬边。因此 O1 的“字体选项无影响”不能作为“字体路径无差异”的证据。

### 证据强度

| 项目 | 结论 | 级别 |
|---|---|---|
| 实际前端过滤 | `GL_NEAREST`，单 pass，无 FBO，无 mipmap | FACT（源码 + 配置 + O1 设备配置记录） |
| 核心输出与 letterbox | 240x320 RGB565 画布，320x320 输出，1:1 拷贝，无缩放 | FACT（源码 + 本地核心捕获） |
| Q10 显示缩放 | 320x320 -> 720x720，2.25x 非整数 | FACT（源码 + 配置 + 文档） |
| Q10 实际字体源 | 默认 auto 加载 `system/nano_j2me/font.ttf`（7,673,868 B / cksum 545619318 = MHeiM.ttf 字节） | FACT（O1 文件证据 + 部署脚本 + 本地字节核对） |
| TTF em 拟合值 | SMALL=10，MEDIUM=12，LARGE=16；无 hinting | FACT（实际 `nj_ttf.c`/`nj_font_ttf.c` 代码运行导出） |
| 主因判定 | 低分辨率 AA 字形 + 2.25x 最近邻放大；TTF 小字号 unhinted 使满覆盖不足 | INFERENCE（源码 + 多组离线对照） |
| Q10 真机逐像素截图复核 | 未执行（按规则不操作设备） | UNKNOWN |

---

## 1. Q10 显示参数与模拟基准

### 1.1 已确认参数（FACT / 项目资料）

| 项目 | 值 | 来源 |
|---|---|---|
| 面板原生分辨率 | **720 × 720** | `ra136-adapt/KNOWN-ISSUES.md` §7；`bb10-mrp/docs/NANO_J2ME_PORT.md` “Q10 scaling”；`../docs/archive/management/MIGRATION_HANDOFF.md` 第 278 行 |
| 核心画布 | 240 × 320 | `nj_port_libretro.c:2208-2212`，`NJ_SCREEN_WIDTH/HEIGHT` 默认值；`docs/LIBRETRO.md` |
| 核心 letterbox 输出 | 320 × 320，游戏区 540 × 720 @ Q10，左右各 90px 黑边 | `nj_port_libretro.c:2218-2233`、`2318-2339`；`KNOWN-ISSUES.md` §7 |
| 前端视口 | `aspect_ratio_index=4`（`ASPECT_RATIO_1_1`，比例 1.0），`video_aspect_ratio_auto=false`，`video_force_aspect=true` | `ra136-adapt/config/retroarch-1.3.6-misc.cfg`；`gfx/video_defines.h:34-38`；`gfx/video_driver.c:145-169` |
| 前端过滤 | `video_smooth=false` → `GL_NEAREST`；`video_shader_enable=false`；`video_scale_integer=false` | 同上配置；`gfx/drivers/gl.c:2024-2037`；`gfx/drivers/gl.c:2166-2224`；`gfx/drivers_shader/shader_glsl.c:1476-1487` |
| 设备配置状态（O1 只读记录） | `video_smooth=false`、`video_scale_integer=false`、`aspect_ratio_index=4`、`custom_viewport_*` 不生效、`video_driver=gl` | `ra136-adapt/logs/P2-20261210/O1-JAVA-FONT-20261210.md` §事实 |
| 核心选项文件路径 | `core_options_path = "data/core.dat"` | `ra136-adapt/baseline-20261207/config/retroarch.cfg:3`；`ra136-adapt/config/retroarch-1.3.6-misc.cfg:3` |

### 1.2 显示密度与物理尺寸（证据边界）

- **FACT（项目源码）**：QNX 视频上下文补丁 `ra136-adapt/patches/retroarch-136-es2/0002-qnx-platform-parity.patch:149-190` 查询 `SCREEN_PROPERTY_DPI`，查询失败时的 shipped fallback 为 **345**。
- **UNKNOWN**：项目文档没有记录 Q10 设备实际返回的 `SCREEN_PROPERTY_DPI` 数值或面板物理对角线；本轮不连接设备。
- **INFERENCE（以 345 DPI 基线模拟）**：720px / 345 ppi = 2.087 in = **53.0 mm**（方形面板边长），单个物理像素约 0.0737 mm；1 个逻辑像素 = 2.25 物理像素 = **0.1657 mm**。
- 按此基线的物理字高模拟（见离线工具）：
  - SMALL 字格 13 逻辑 px → 29.25 物理 px → **2.15 mm**
  - CJK 12×16 字格高度 16 逻辑 px → 36 物理 px → **2.65 mm**
  - MEDIUM 16 逻辑 px → 36 物理 px → **2.65 mm**
  - LARGE 20 逻辑 px → 45 物理 px → **3.31 mm**
- 若真机 DPI 与 345 不同，以上毫米值按反比线性变化；像素级结论不变（720 物理 px 对应 320 核心 px 的 2.25 倍是分辨率事实）。

---

## 2. 完整字体实现链路（源码级）

### 2.1 API → MIDP 原生 → 字体注册表

**FACT**，按调用顺序：

| 层 | 源码位置 | 关键行为 |
|---|---|---|
| MIDP `Font` API | `ra136-adapt/work/src/nano-j2me-src/src/midp/nj_lib_lcdui.c:2989-3160` | `Font.getFont(style/size)` → `font_intern`；`getFace/getStyle/getSize/getHeight/getBaselinePosition/charWidth/stringWidth/substringWidth` 全部走 `nj_midp_font_for()` |
| MIDP `Graphics` 字体设置 | `nj_lib_lcdui.c:1494-1503` | `setFont` 仅保存 Font 引用 |
| MIDP `Graphics` 文本绘制 | `nj_lib_lcdui.c:1752-1863` | `drawString`/3参 `drawString`/`drawSubstring`/`drawChars`/`drawChar` 全部调用 `nj_gfx_draw_text()` |
| 字体槽解析 | `nj_lib_lcdui.c:842-860`，`nj_font.c:415-435` | 8→SMALL，16→LARGE，其余→MEDIUM；每个尺寸仅 plain/bold 两槽；italic/underline 通过 style 位在绘制时合成/装饰 |
| 字宽/行高查询 | `nj_font.c:495-528` | `nj_font_char_width` / `nj_font_string_width`；未命中回退链后返回占位 cell 宽 |
| 文本绘制入口 | `src/gfx/nj_text.c:288-379` | 根据 anchor 算 pen/baseline；逐字符 `glyph_lookup` → `blit_glyph`；pen += glyph.advance；下划线单独画 1px 线 |
| 单字符绘制 | `src/gfx/nj_text.c:381-384` | `nj_gfx_draw_char` 复用 `nj_gfx_draw_text` |

### 2.2 字体来源与选择（Q10 实际路径）

**FACT**：

1. 核心二进制 `ra136-adapt/cores/nano_j2me_libretro_qnx.so`（2,895,899 B，SHA256 `98872a93…`）与 `ra136-adapt/work/build/nano-letterbox/libretro/nano_j2me_libretro.so` 逐字节相同；`work/build/nano-letterbox/CMakeCache.txt`：
   - `NJ_ENABLE_TTF=1`
   - `NJ_ENABLE_FONT_CJK=1`
   - `NJ_ENABLE_FONT_CJK_AA=1`
   - `NJ_LIBRETRO_LETTERBOX=enabled`
2. `nm`/`strings` 确认核心包含 `nj_ttf_open`、`nj_fontset_use_ttf`、`nj_cjk_12_bitmap`、`nj_cjk_16_bitmap`、`nj_font_small_p` 以及 `Square-screen letterbox`、`font: loaded %s (crc %08x)` 字符串。
3. 字体加载逻辑：`src/port/libretro/nj_port_libretro.c:2048-2150`
   - `lr_read_config()`（1958-2045）：`nano_j2me_font` 默认 fallback 为 `auto`；读取值 `builtin`→模式2，`system`→模式1，其他→自动模式0。
   - `lr_load_font()`（2072-2150）：模式2 直接使用内置 OFL 位图字体；否则按顺序尝试：
     1. `<system_dir>/nano_j2me/font.ttf`、`font.ttc`、`FZPingXYSJW.TTF`
     2. `<system_dir>/font.ttf` 等、`<system_dir>/assets/fonts/...`
     3. `RETRO_ENVIRONMENT_GET_CORE_ASSETS_DIRECTORY` 下 `fonts/FZPingXYSJW.TTF`、`fonts/font.ttf` 等
     4. auto 模式才尝试 OS 字体路径
   - 加载成功调用 `nj_vm_use_font_data()` → `nj_fontset_use_ttf()`；失败日志并回退内置位图。
4. 设备端 `system_directory=/accounts/1000/shared/misc/retroarch/system`，`deploy-136.sh:645-650` 会把 `FZPingXYSJW.TTF`（若存在）或 `MHeiM.ttf` 复制为 `system/nano_j2me/font.ttf`。O1 实测设备该文件为 **7,673,868 B，cksum 545619318**，与仓库 `ra136-adapt/baseline-20261207/MHeiM.ttf` 完全相同（`cksum` 校验一致）。
5. **所以 Q10 默认路径是：TTF 加载成功，走 `nj_ttf.c` 光栅化**，而不是内置位图。

**O1 字体选项实验的问题**（**FACT + INFERENCE**）：

- **FACT**：源码 `nj_port_libretro.c:1760-1810` 构造 1.3.6 使用的 legacy 变量字符串：
  ```c
  snprintf(lr_legacy_buf[i], ..., "%s; %s;", m->key, m->desc); // key; desc; val1|val2
  ```
- **FACT**：RetroArch 1.3.6 `managers/core_option_manager.c:31-82` 解析：
  - `option->key = strdup(var->key)`；
  - 对 `var->value` 找第一个 `"; "` 作为 `desc` 结束，后面按 `|` 切值。
  因此核心注册的 value 第一段含 `key; desc; val1`，O1 观察到的条目格式异常（键名/描述/值错位）与此完全吻合。
- **FACT**：当前配置 `core_options_path = "data/core.dat"`（`baseline-20261207/config/retroarch.cfg:3`、`config/retroarch-1.3.6-misc.cfg:3`）；`runloop.c:611-650` 优先使用 `settings->path.core_options`，不会自动读取 `retroarch-core-options.cfg`。
- **INFERENCE**：O1 修改 `retroarch-core-options.cfg` 并将 `nano_j2me_font` 改为 `builtin` 后“无可见变化”，不能证明字体路径无影响；极可能是修改的文件未被 1.3.6 加载，或格式错位/重启加载链路未生效。离线使用真实核心源码、直接向核心传入 `builtin` 时，`FontMatrix`/`TestDemo`/《星辰变》帧均与 TTF 路径逐像素不同（见第 4 节）。

### 2.3 非 OpenGL 字体路径：软件混合到 RGB565 画布

**FACT**：nano_j2me libretro 端口没有任何字体纹理/图集/GPU 字形上传；字体是逐像素覆盖混合进软件 framebuffer：

- `src/port/libretro/nj_port_libretro.c:2173-2245` `lr_video_init()`：
  - 首选 `RETRO_PIXEL_FORMAT_RGB565`（失败才 XRGB8888）；
  - `s->back`/`s->front` 大小 `fb_w * fb_h * bpp`（240×320×2 = 153,600 B）；
  - `s->send` 大小 `out_w * out_h * bpp`（320×320×2 = 204,800 B）；
  - port 的 `display_init` 返回 `s->back`（`lr_display_init()` 3388-3398）。
- `src/gfx/nj_text.c:134-203` `blit_glyph()`：
  - coverage=0：1bpp 位图，按水平 run 调用 `nj_gfx_fill_rect()`；
  - coverage=2（builtin AA 2bpp）：解包为 0/85/170/255，逐像素调用 `nj_gfx_blend_coverage()`；
  - coverage=1（TTF 8bpp）：逐像素调用 `nj_gfx_blend_coverage()`。
- `src/gfx/nj_gfx.c:918-934` `nj_gfx_blend_coverage()`：coverage>=255 走 `nj_plot` 直接写入，否则 `nj_gfx_blend_pixel()`；
- `src/gfx/nj_gfx.c:513-568` `nj_gfx_blend_pixel()`：源 over 目的 8-bit 公式混合，再 `nj_surface_format_color()`（436-452）打包为 RGB565（R5/G6/B5，舍去低位）。
- `src/port/libretro/nj_port_libretro.c:3400-3422` `lr_display_present()`：`lr_blit()` 从 `s->back` 拷贝到 `s->front`（旋转支持；默认 rotation=0 是逐行 memcpy），`posted++`；
- `retro_run()`（4656-4860）：`lr_present_copy()` 把 `front` 的 240×320 不缩放拷贝到 `send` 的 320×320 中央（x=40, y=0），`video_cb(send, 320, 320, 320*2)`；
- `retro_get_system_av_info()`（4617-4632）：base/max 宽高=320×320，aspect=1.0；`retro_run()` 第一次运行时发送 `SET_SYSTEM_AV_INFO`（4682-4691）让旧 BB10 前端从初始 240×320 切到 320×320。

**没有使用/未激活的机制**：

- 图集/字符纹理：不存在；唯一 GPU 纹理是整个 320×320 帧。
- 字体缓存：builtin 表为 `.rodata` 常量，无缓存；TTF 每张 face 有 128 槽位图缓存 `TTF_CACHE_GLYPHS 128`（`nj_font_ttf.c:54`），`ttf_glyph_lookup()`（`nj_ttf.c:1594-1689`）线性查找并按 gid 缓存，池满时 `ttf_cache_reset()` 整体清空重画；重画结果确定，**缓存容量不会改变字形尺寸/清晰度**（只影响命中率）。
- HD 镜像路径：`src/gfx/nj_text.c:233-283` 的 `blit_filtered_bitmap`/`blit_outline`、`src/gfx/nj_font_ttf.c` 的 `scaled_face`、`src/midp/nj_hd_surfaces.c` 的物理分辨率镜像只在 `port.display_hd != NULL && port.render_scale >= 2` 时启用（`nj_vm.c:131-133`）。libretro 端口 `lr_port_init()` 只设 `s->port.scale = 1`（`nj_port_libretro.c:3534`），没有 `display_hd`/`render_scale`，因此 Q10 走的是 `render_quality.scale=1` 的逻辑分辨率路径。

### 2.4 字体栅格化细节

#### 2.4.1 内置位图字体（builtin）

- `src/gfx/nj_font.c:32-36`：`NJ_ENABLE_FONT_CJK_AA=1` 时包含 `nj_font_data_aa.h`（Latin）与 `nj_font_cjk_aa.h`（CJK）。
- `nj_font.c:174-292` 定义三档固定 cell：
  - SMALL：Latin **6×13**，ascent10/descent3，height13；CJK provider **12×16**，`glyph_ascent=12`；
  - MEDIUM：Latin **8×16**，ascent12/descent4，height16；CJK 同用 **12×16**，`glyph_ascent=12`；
  - LARGE：Latin **12×20**，ascent16/descent4，height20；CJK **16×20**，`glyph_ascent=16`。
- Latin 表覆盖 `U+0020..U+00FF`（224 格，含 0x7F..0x9F 空白），CJK 表由 Source Han Sans CN Regular 生成，覆盖 GB2312 7445 码点（`tools/gen_cjk_font.py`，见 `docs/notes/2026-10-20-builtin-font-baseline.md`）。
- 两种表均为 **每像素 2 bit 覆盖（4级：0/85/170/255）**，由 4× 超采样 + Lanczos 下采样后量化（`tools/gen_fonts.py --bpp 2`，`docs/notes/2026-10-20-latin-font-aa.md`）。`blit_glyph()` 对 85/170 做 alpha 混合，不是 1bpp 硬边。
- 源码注释与字体表头确认：`NJ_ENABLE_FONT_CJK_AA=0` 的构建才是 1bpp 单色。

#### 2.4.2 TTF 字体路径（Q10 默认实际路径）

- `src/gfx/nj_font_ttf.c:79-115` `em_for_box()`：从 `box->height` 出发迭代打开 TTF，使 TTF 的 `ascent+descent` 尽量等于内置 bitmap 的 `height`。
- 用实际核心的 `nj_ttf.c`/`nj_font_ttf.c` 编译独立工具 `tools/font_metrics` 对设备同字节 MHeiM.ttf 实测（`outputs/font_metrics_MHeiM.txt`）：

| 槽位 | 内置 box 高 | 选定 TTF em | TTF 实测 height | ascent / descent | CJK `中` 位图盒 |
|---|---:|---:|---:|---|---|
| SMALL | 13 | **10** | 13 | 10 / 3 | 9×13 |
| MEDIUM | 16 | **12** | 16（实际 glyph_h=15） | 12 / 3 | 11×15 |
| LARGE | 20 | **16** | 20 | 16 / 4 | 14×20 |

- `nj_font_ttf.c:186-215`：仅把 `height`/`leading` 设为内置 box，保留 TTF 的 ascent/descent（注释明确说明避免 glyph 移位）；把内置 bitmap 设为 `dst->fallback`（TTF 缺字时回退内置位图）。
- `src/gfx/nj_ttf.c:36-42` 注释与实现：**不支持 TrueType hinting**，`ttf_raster()`（1494-1585）用 16 条子扫描线做精确面积覆盖率（0..255 8bpp），`ttf_glyph_lookup()`（1594-1689）返回 `coverage=1` 的 8-bit 覆盖位图。
- TTF 与内置字体的度量差异：TTF 是比例字体（`glyph_advance` 返回 hmtx 宽度），如 SMALL `i` 宽2、`W` 宽8、CJK `中` 宽9；内置 SMALL Latin 固定6、CJK 固定12。因此切换 TTF/builtin 会改变 `Font.charWidth/stringWidth` 与游戏布局排布，不只是换字形。
- 中文、英文、数字、标点的路径关系：
  - 内置模式：Latin/数字/ASCII 标点来自 `nj_font_data_aa.h` 固定表；中文与全角标点（`U+FF0C` 等）经 `glyph_lookup` provider 来自 `nj_font_cjk_aa.h`；两者最终都进同一个 `blit_glyph` 覆盖混合；
  - TTF 模式：全部字符都走同一个 `ttf_glyph_lookup()`；TTF 无覆盖字符才回退到内置表/CJK provider；
  - 没有中英文独立渲染路径，只有字形数据源与 cell 尺寸差异。

---

## 3. 最终显示链路（RetroArch 前端）

### 3.1 纹理与采样（FACT）

- 核心输出 320×320 RGB565；`retro_get_system_av_info` 报告 `max_width=max_height=320`，aspect=1.0。
- `gfx/video_driver.c:731-732` 把 `settings->video.smooth` 传给 `video.smooth`；
- `gfx/drivers/gl.c:1836-2074` `gl_init()`：
  - `RARCH_SCALE_BASE=256`（`libretro-common/include/retro_miscellaneous.h:84`）；
  - `scale = next_pow2(max_dim)/256`：max_dim=320 → next_pow2=512 → scale=2；
  - `gl->tex_w = gl->tex_h = 256 * video->input_scale`（`gl.c:2015`）→ **512×512**；
  - 过滤：`video_smooth=false` → `gl->tex_min_filter = gl->tex_mag_filter = GL_NEAREST`（`gl.c:2024-2037`，`gl_update_tex_filter_frame()` 2166-2224 同样逻辑）；
  - `gl_init_textures_reference()`（589-612）设置 `GL_TEXTURE_WRAP_S/T`、`GL_TEXTURE_MAG_FILTER`、`GL_TEXTURE_MIN_FILTER`；
  - GLES2 RGB565 纹理上传使用 `GL_RGB` / `GL_UNSIGNED_SHORT_5_6_5`（`gfx/drivers/gl_symlinks.h:130-134`），`gl_frame()` → `gl_copy_frame()`（`gl.c:676-810`）用 `glTexSubImage2D` 更新左上 320×320 区域；
  - 纹理坐标：`gl_update_input_size()`（518-566）设置 `xamt=width/tex_w=320/512=0.625`，`yamt=320/512`，顶点纹理坐标从 0 到 0.625；**没有半像素偏移错误**，游戏区四周有 40px 黑边，GL 纹理边界/图集采样不影响游戏区。
  - `gl_shader_init()`（400-452）在 `video_shader_enable=false` 时加载 stock GLSL 单 pass；`gl_glsl_filter_type()`（`shader_glsl.c:1476-1487`）在 `filter==RARCH_FILTER_UNSPEC(0)` 时返回 false，故 smooth 回落到 `settings->video.smooth=false`；`gl_renderchain_init()`（`render_chain_gl_legacy.c:738-739`）在 `shader_info.num==1 && !scale.valid` 时直接返回，**不创建 FBO**，没有额外中间渲染/二次缩放。
  - 无 mipmap：stock shader 的 `mipmap_input` 返回 false，`gl->tex_mipmap` 为 false，未调用 `glGenerateMipmap`。

### 3.2 视口与缩放（FACT）

- `aspect_ratio_index=4` → `asp_ratio_lut[4]=1.0`（`gfx/video_driver.c:145-169`）；
- `gl_set_viewport()`（`gfx/drivers/gl.c:295-393`）：`video_scale_integer=false`，`keep_aspect=true`，device_aspect = 720/720 = 1.0，desired_aspect=1.0，差值 <1e-4 → 不裁剪，`glViewport(0,0,720,720)`；
- 因此 320×320 输出映射到 720×720 面板：**scale_x = scale_y = 720/320 = 2.25**，最近邻采样。
- 采样映射公式（输出像素中心 `(x+0.5,y+0.5)`）：`src_x = floor((x+0.5)*320/720)`；实测 720 列映射由 **240 个长度 2 的 run + 80 个长度 3 的 run** 组成（`outputs/sim/mapping_320_to_720.csv`、`summary.json`），严格 2.25 平均但每个源像素物理宽度在 2/3 之间交替。
- 结论：**只有一次 2.25x 前端缩放**；核心 letterbox 是 `memcpy` 1:1，不存在核心内放大或多次缩放。

---

## 4. Q10 离线模拟环境与实验

### 4.1 实验工具与可重复性

独立实验目录：`ra136-adapt/experiments/java-font/`

- `params.json`：Q10/前端/字体/缩放/ROI 参数及来源。
- `build_fixtures.sh`：用 MIDP stub 编译 `FontMatrix`、`TextDemo` 测试 JAR。
- `run_captures.sh`：从当前 nano_j2me 源码构建隔离的 host Linux libretro core（正常 AA 与 `NJ_ENABLE_FONT_CJK_AA=0` mono 两套），用 `tools/libretro_harness` 捕获真实 320×320 输出（TTF auto / builtin / mono / 真实游戏）；并捕获 CLI `--render-scale 1/2/3` 参考帧。
- `tools/simulate.py`：Q10 720×720 显示模拟与量化分析。实现严格按 GL 像素中心约定：
  - `GL_NEAREST`：`src = floor((out+0.5)*src_size/out_size)`；
  - `GL_LINEAR`：中心坐标 `(out+0.5)*src/out - 0.5` 双线性 + clamp；
  - letterbox/视口映射按 320→720 完整模拟；高分辨率参考按 2x/3x 目标尺寸和 540×720 同目标尺寸比较。
- `tools/font_metrics.c`：直接调用核心的 `nj_font.c`/`nj_font_ttf.c`/`nj_ttf.c` 导出实际描述符、em、位图盒与覆盖格式。
- `outputs/`：原始 320 帧、720 模拟图、`metrics.csv`/`metrics.json`、映射 CSV/PNG、对比图。
- 所有输入来自 `ra136-adapt/work/src/nano-j2me-src`；核心二进制像素/符号与 Q10 构建一致。离线模拟不等于真机截屏，见 `README.md` 的 Evidence limits。

### 4.2 字体资源/尺寸实验（A、B、G）

#### A. 原始字体位图/字形对比（同一 240×320 逻辑尺寸，Q10 2.25x 最近邻）

测试条件：`FontMatrix`（`字体清晰Ab12,.` / `开启音乐?是否`），TTF=设备同字节 MHeiM.ttf，builtin=核心内置 4级 2bpp AA，mono=重新编译的 `NJ_ENABLE_FONT_CJK_AA=0` 1bpp 参考（仅离线对照，不是正式产物）。

指标定义：
- `core`：墨迹中覆盖 ≥90% 的像素占比（接近实心笔画）；
- `mid`：覆盖 10%–90% 的像素占墨迹比例；
- `mean`：墨迹平均覆盖率（0=背景，1=满墨）；
- `ramp`：从背景进入笔画到首次达到 90% 覆盖的平均像素宽度（物理 px，越大越软）。
- `grad`：ROI 内梯度 RMS（归一化对比度）。

| 方案（FontMatrix Q10 720×720） | 字号 | core | mid | mean | ramp(px) | grad |
|---|---:|---:|---:|---:|---:|---:|
| TTF auto（实际路径） | SMALL | **0.003** | 0.884 | 0.422 | **9.29** | 0.220 |
| TTF auto | MEDIUM | **0.042** | 0.818 | 0.467 | **8.63** | 0.257 |
| TTF auto | LARGE | 0.113 | 0.763 | 0.509 | **8.10** | 0.283 |
| builtin 2bpp AA | SMALL | 0.084 | 0.916 | 0.542 | 7.05 | 0.252 |
| builtin 2bpp AA | MEDIUM | 0.145 | 0.855 | 0.573 | 6.48 | 0.272 |
| builtin 2bpp AA | LARGE | 0.261 | 0.739 | 0.641 | 5.10 | 0.290 |
| builtin 1bpp mono（参考） | SMALL/MED/LARGE | **1.000** | 0.000 | 1.000 | **1.00** | 0.420–0.444 |
| TTF + `GL_LINEAR`（反事实） | SMALL | 0.000 | 0.802 | 0.310 | 13.89 | 0.148 |
| TTF + `GL_LINEAR` | MEDIUM | 0.002 | 0.831 | 0.348 | 13.12 | 0.174 |
| TTF + `GL_LINEAR` | LARGE | 0.013 | 0.847 | 0.395 | 14.15 | 0.192 |

结论：
- **FACT/INFERENCE**：TTF 路径在 SMALL/MEDIUM 的逻辑 240×320 源头就已经极度依赖部分覆盖：只有 0.3%/4.2% 墨迹像素满覆盖，平均仅 0.42–0.47；2.25x 最近邻放大后 ramp 达 8~9 物理像素宽度。**模糊在核心 240×320 画布中已经形成**，不是前端插值后才产生。
- builtin 2bpp AA 的实心比例更高、笔画更粗/更实（中文 cell 12×16 vs TTF SMALL 9×13），但仍是 4级灰度抗锯齿，ramp 5~7px；1bpp mono 完全硬边（core=1，ramp=1），证明 **抗锯齿覆盖本身是灰边来源**，但 1bpp 会带来字体/布局/覆盖范围变化（见第 5 节风险）。
- 同样的常驻 240×320 数据在真实游戏《星辰变-四九天劫》第 600 帧复现：
  - TTF auto：`core=0.000, mean=0.384, ramp=8.94px`，游戏区最大亮度仅 **222/255**（白色文字在 SMALL em10 下没有任何一像素达到接近满白）；
  - builtin AA：`core=0.045, mean=0.533, ramp=7.55px`；
  - TTF + `GL_LINEAR`：`core=0.000, mean=0.290, ramp=13.09px`。
  见 `outputs/figures/fig_star600_ttf_vs_builtin_vs_linear.png`。

#### B. 字体栅格化分辨率（同一目标尺寸的对照）

CLI `--render-scale` 使用同一份 `nj_ttf.c`/`nj_font_ttf.c` 与 MHeiM.ttf；`--render-scale 2` 实际创建 `ttf_scaled_face(scale=2)`（em 20/24/32），并与 1x 字形在同一目标尺寸比较（FontMatrix MEDIUM）：

| 方案 | core | mid | mean | ramp(px) | grad |
|---|---:|---:|---:|---:|---:|
| 1x 栅格（em=12）原始 240×320 | 0.049 | 0.808 | 0.467 | 4.36（逻辑px） | 0.300 |
| 1x 栅格再 2x 最近邻（480×640 目标） | 0.049 | 0.829 | 0.475 | 7.72 | 0.270 |
| 2x 原生物理栅格（em=24，480×640） | **0.302** | 0.598 | **0.613** | **2.88** | **0.425** |
| 2x 物理栅格 → Q10 540×720（前端 1.125x 最近邻） | **0.317** | 0.584 | **0.620** | **3.12** | **0.408** |
| 3x 原生物理栅格（em=36，720×960） | **0.472** | 0.458 | **0.702** | **2.57** | **0.453** |
| 3x 物理栅格 → Q10 540×720（0.75x Lanczos 代理） | 0.300 | 0.618 | 0.581 | 3.10 | 0.424 |

结论：**同一个字体、同一个最终显示尺寸下，把 TTF 栅格化分辨率从 em10/12/16 提高到物理尺寸（2x）后，满覆盖像素比例约提高 6~7 倍，笔画过渡宽度从 ~8.6px 降到 ~3px，梯度明显提高**。这直接证明“低分辨率栅格化”是模糊的主要来源，且修复方向应是提高字形栅格化分辨率，而不是简单改过滤/字型外观。

同时发现现有 HD 位图路径（`nj_text.c:223-263` `glyph_filter_weight` + `blit_filtered_bitmap`）在 **scale=3** 时对内置 2bpp 字形会生成 91 级混合覆盖（core 0.041，比 1x 的 0.145 更软），scale=2 时才接近像素复制（builtin 2x 与 1x 的 core/mid 一致 0.141/0.859）。因此如果将来同时改善 builtin 字体，不能直接把 3x 位图路径当作“变清晰”；需要对 `glyph_filter_weight` 的相位/整数映射单独修正。

#### G. 不同字体尺寸

- 同一 TTF 下 SMALL/MEDIUM/LARGE 的 core 0.003/0.042/0.113，ramp 9.29/8.63/8.10；内置 0.084/0.145/0.261，ramp 7.05/6.48/5.10。字号越大，源字形本身像素越多，满覆盖比例越高、相对边缘过渡越窄；但即使 LARGE 在 2.25x 放大后仍有 5~8px 的灰度过渡。
- 真实游戏《星辰变-四九天劫》关键调用（`javap`）：静态初始化 `Font.getFont(0,0,8)` = **SMALL**，并用 `Font.charWidth(23485)` 取宽度。SMALL 正是 TTF 最小 em=10 的档位，因此该游戏的字形满覆盖比例接近 0，是问题最严重的档位。
- 注意：不同尺寸的绝对 ramp 不能直接互判；上述比较仅用于说明同一字体下尺寸趋势，B 实验已在相同目标尺寸/相同字体下单独验证了栅格化分辨率的影响。

### 4.3 过滤/缩放/位置/多步/输出分辨率实验（C、D、E、F、H）

#### C. 纹理过滤方式（真实前端参数对照）

- 当前 `video_smooth=false` 时纹理过滤确实是 `GL_NEAREST`（源码 + `gl_glsl_filter_type` UNSPEC 路径 + `gl_init` 初始化）。
- 保留 2.25x 将过滤改成 `GL_LINEAR`：TTF MEDIUM `core 0.042→0.002`，`mean 0.467→0.348`，`ramp 8.63→13.12px`；内置 MEDIUM `core 0.145→0.021`，`ramp 6.48→12.00px`。**线性过滤会显著加重模糊，不是本问题的原因**。
- 合成 1px 竖线：binary nearest 输出 3/2/2/2px 硬边，峰值 1.0；AA nearest 输出 6~7px 宽，其中两侧各 1~2px 为 0.5 灰；AA linear 扩散到 9px 且峰值 0.916~0.972；线性过滤周期 2/3 条纹调制度由 1.0 降至 0.889/0.895。

#### D. 整数/非整数缩放

- 当前 2.25x 最近邻：320→720 映射 run 长度统计为 240×2px + 80×3px（`summary.json`）。
- `video_scale_integer=true` 对应 320×320→640×640（2x）居中，再放进 720×720（40px 黑边）：TTF MEDIUM core 0.049（vs 0.042）、ramp 7.72px（vs 8.63px，按比例与 scale 2.0/2.25 对应），但 **core/mid 比例、字形相对软化程度没有改善**（源 1x 字形没变），且游戏画面缩小 11%。结论：整数缩放只能消除 2/3px 交替和减少绝对物理边宽，**不能修复低分辨率字形本身**，不是充分修复。

#### E. 字符绘制坐标/采样相位

- 核心 MIDP 坐标为整数，`nj_gfx_draw_text` 的 pen/baseline 均为整数，`blit_glyph` 将 glyph `top=baseline-ascent`、`x=pen+x` 整数放置，**不存在亚像素字形栅格化或半像素字体坐标**；
- 前端 UV 坐标精确 `0..320/512`，无半像素偏移；问题出在 2.25x 映射本身：相同 1px 源竖线在逻辑 x=10/17/24/31 时分别映射为 **3/2/2/2** 物理像素宽（合成测试），说明非整数缩放让笔画宽度依赖屏幕相位。
- 合成 AA 1px 竖线（中心 1.0，两侧 0.5 覆盖）在 2.25x 最近邻下变成 6~7px 总宽：**两侧各 2~3px 的 50% 灰边**；这正是“边缘不清晰/灰边”的像素级来源。相位变化只改变 2/3 宽度分配，不改变灰边比例。

#### F. 单次/多次缩放

- 实际链路只有一次 2.25x（核心 letterbox 1:1 memcpy，前端单 pass），**不存在核心内二次缩放**（FACT：`lr_present_copy` 2333-2339，`gl_renderchain_init` 单 pass 返回）。
- 作为对照，模拟 320→480(1.5x)→720(1.5x) 两步最近邻：TTF MEDIUM core 0.038、mean 0.451、ramp 8.67，与单步 2.25x（0.042/0.467/8.63）接近但略差，说明多步缩放会累积误差；当前实现没有走这条路。

#### H. 不同输出分辨率

同一 320×320 源、最近邻：
- TTF MEDIUM：720×720（2.25x）core 0.042/ramp 8.63；1080×1080（3.375x）core 0.052/ramp 12.11；1440×1440（4.5x）core 0.048/ramp 16.13；game-only 480×640（2x）core 0.049/ramp 7.72；720×960（3x）core 0.049/ramp 11.08。
- builtin MEDIUM：720×720 core 0.145/ramp 6.48；1080×1080 core 0.149/ramp 8.89；1440×1440 core 0.138/ramp 11.79；480×640 0.141/7.72；720×960 0.141/8.18。
- **结论**：单纯提高前端输出分辨率只会按比例放大已有软边（ramp 随输出像素尺寸线性增长），`core/mid/mean` 基本不变，不能创造字形细节；真正的分辨率必须是**核心字形栅格化分辨率**（B 实验的 HD 路径）。

### 4.4 清晰度/像素指标汇总（可量化验收基线）

以下为 `outputs/sim/metrics.csv` 中可直接复核的关键条目（字号 MEDIUM，深色文字白底）：

| 变体 | core_frac_ink | mid_frac_ink | mean_cover_ink | grad_rms | edge_ramp_px |
|---|---:|---:|---:|---:|---:|
| `fontmatrix_ttf__source320`（核心原始 240×320） | 0.049 | 0.808 | 0.467 | 0.300 | 4.36 |
| `fontmatrix_ttf__q10_nearest720`（当前 Q10 路径） | 0.042 | 0.818 | 0.467 | 0.257 | 8.63 |
| `fontmatrix_ttf__q10_linear720` | 0.002 | 0.831 | 0.348 | 0.174 | 13.12 |
| `fontmatrix_builtin__q10_nearest720` | 0.145 | 0.855 | 0.573 | 0.272 | 6.48 |
| `fontmatrix_mono__q10_nearest720` | 1.000 | 0.000 | 1.000 | 0.444 | 1.00 |
| `hd_ttf_2x_to_q10_nearest` | 0.317 | 0.584 | 0.620 | 0.408 | 3.12 |
| `hd_ttf_3x_to_q10_downsample`（代理） | 0.300 | 0.618 | 0.581 | 0.424 | 3.10 |
| `hd_builtin_3x_to_q10_downsample` | 0.057 | 0.867 | 0.454 | 0.236 | 8.99 |

完整数据见 `ra136-adapt/experiments/java-font/outputs/sim/metrics.csv`、`metrics.json`；图像见 `outputs/figures/`：
- `fig_star600_ttf_vs_builtin_vs_linear.png` — 真实游戏 TTF/builtin/linear
- `fig_fontmatrix_ttf_builtin_mono_linear.png` — 受控样例 TTF/builtin AA/1bpp mono/linear
- `fig_hd_raster_comparison.png` — 1x vs 2x vs 3x 物理栅格化
- `fig_synthetic_stems.png` — 1px 竖线与 AA 竖线的像素采样/灰边

---

## 5. 根因归纳

### 5.1 主要根因

1. **字形在逻辑分辨率（SMALL/MEDIUM 约 10~16px em）上以抗锯齿覆盖生成，然后整体画布被 2.25x 最近邻放大。**
   - 源码路径确定：TTF `remaining` 8-bit coverage (`nj_ttf.c:1494-1585`, `1594-1689`) 或 builtin 2bpp coverage (`nj_text.c:148-172`) → `nj_gfx_blend_coverage/pixel` 混合入 240×320 RGB565 → `lr_present_copy` 1:1 放入 320×320 → GLES2 2.25x nearest。
   - 实验证据：TTF MEDIUM 在核心源画布中仅 4.9% 墨迹满覆盖、平均 0.467；放大后 1px 软边变成 2~3px 物理灰边（ramp 8.63px）；SSAA/物理尺寸 TTF 2x 可把满覆盖比例升到 0.317、ramp 降到 3.12px。
   - 真实游戏：使用 SMALL（em=10），峰值亮度只有 222/255，core=0，ramp 8.94px。
2. **实际 Q10 走 TTF 小字号 unhinted 路径，使主因更严重。**
   - `em_for_box()` 把 MHeiM 拟合到 SMALL/MEDIUM/LARGE = 10/12/16 px；`nj_ttf.c` 明确不支持 hinting；小字号 CFF/glyf 笔画多数落在 1px 的亚像素覆盖里，无法达到满覆盖。
   - builtin 2bpp AA 虽然仍软，但笔画更实（core 0.145 vs TTF 0.042，mean 0.573 vs 0.467），且中文 cell 12×16 比 TTF SMALL 9×13 更大。
   - 这同时解释了 O1 中“1.0.2 整体 UI 更大更清楚”的现象：1.0.2 独立 core 的 system 目录没有 `font.ttf`，走内置字体；RC 的 system 有 `font.ttf`（MHeiM 字节）走 TTF。

### 5.2 次要因素

1. **非整数 2.25x 最近邻缩放**：映射 run 2px/3px 交替，笔画宽度依赖 x 相位（合成阶段 1px 源线宽 3/2/2/2）；它把已有的 AA 软边绝对宽度进一步放大；不是“线性模糊”的原因，但会造成不均/锯齿感。
2. **O1 配置/选项路径问题**：RetroArch 1.3.6 读取 `data/core.dat`，且 legacy 变量解析与核心注册格式错位；O1 的 font 选项切换很可能未生效。这是调查障碍/未证实项，不是画面模糊的渲染算法原因。
3. **RGB565 混合/量化**：核心在 RGB565 画布上用 8-bit 覆盖混合后截断到 5/6/5，会带来轻微色阶/对比度损失；与主因相比量级小，且受限于核心既定像素格式，单独修复不会消除模糊。
4. **内置位图 HD 过滤路径的潜在问题**：`blit_filtered_bitmap()` 的 `glyph_filter_weight()` 在 scale=3 会产生多级混合（我们的离线数据 core 0.041），若后续用 HD 路径改善 builtin 字体，需要另行修正；当前 Q10 默认 TTF 路径不使用它。

### 5.3 已排除或非原因

- **不是前端线性过滤**：当前就是 `GL_NEAREST`（源码/配置/O1 记录）；改成线性更差。
- **不是前端二次缩放/多 pass/FBO**：单 pass stock GLSL，`gl_renderchain_init` 跳过 FBO；核心 letterbox 1:1 memcpy；只有一次 2.25x。
- **不是纹理 UV 半像素偏移/图集 bleed**：UV 精确 0..320/512，游戏区周围 40px 黑边隔离，无字符图集。
- **不是 mipmap 或纹理格式 alpha 丢失**：无 mipmap；帧纹理是 RGB565 全不透明，alpha 已在核心合成。
- **不是字体缓存大小导致模糊**：TTF 缓存只决定缓存命中/重建，重建同一 em 得到相同字形；builtin 无缓存。
- **不是缺少中英文路径**：中文/英文/数字/标点均经过同一 `blit_glyph` 混合；只是字形来源/尺寸/覆盖不同。

---

## 6. 验收问题回答（12 项）

1. **Java 核心究竟使用什么字体资源？**
   - 默认 auto 在 Q10 上加载 `system/nano_j2me/font.ttf`（7,673,868 B / cksum 545619318，字节等同 `ra136-adapt/baseline-20261207/MHeiM.ttf`）；失败/选择 builtin 时使用 Core 内置 Liberation Mono + Source Han Sans CN 生成位图（Latin 4级2bpp、CJK 4级2bpp）。Q10 当前实际是前者（FACT）。
2. **字符最初以什么尺寸生成？**
   - TTF：SMALL em=10px、MEDIUM em=12px、LARGE em=16px，8bpp 覆盖、无 hinting；内置位图：Latin 6×13 / 8×16 / 12×20，CJK 12×16（SMALL/MEDIUM）或 16×20（LARGE），4级2bpp（FACT，`font_metrics` 输出）。
3. **字体经过了哪些缩放？**
   - 核心画布 240×320 上无字形缩放；letterbox 到 320×320 是 1:1 拷贝；前端把 320×320 以 `GL_NEAREST` 放大到 720×720（2.25×）；仅一次缩放（FACT）。
4. **字体最终以什么方式绘制？**
   - 软件逐像素覆盖 alpha 混合到 240×320 RGB565 帧缓冲，随后前端将整帧作为 512×512 GL 纹理上传，用 stock GLSL 单 pass 绘制到 720×720 视口；没有字体纹理/图集/GPU 字形渲染（FACT）。
5. **Q10 上实际经过几次缩放？**
   - 一次 2.25x（320→720）；核心 letterbox 无缩放；不是多次缩放（FACT/INFERENCE）。
6. **是否存在非整数倍率采样？**
   - 是，2.25x；320 像素映射为 240 个 2px run + 80 个 3px run（FACT）。
7. **是否存在不合理的纹理过滤？**
   - 否；`video_smooth=false` 确保 `GL_NEAREST`，无 mipmap、无 FBO；线性过滤才会更糟（FACT/实验）。
8. **模糊最主要发生在哪一个环节？**
   - 字形在核心 240×320 逻辑分辨率上的抗锯齿栅格化环节（尤其是 TTF SMALL em=10 / MEDIUM em=12，unhinted、满覆盖不足）；2.25x 最近邻放大把已有的软边放大成 2~3 物理像素灰边（INFERENCE，源码 + 对照实验支持）。
9. **是否存在次要原因？**
   - 有：非整数 2.25x 最近邻造成的 2/3px 相位不均；TTF 小字号度量/无 hinting；RGB565 混合量化；O1 选项文件路径误导（调查层面）；内置字体 HD 路径在 scale3 的过滤问题（仅潜在修复路径）。
10. **哪一种修复方案能够改善清晰度？**
   - 在核心内使用物理分辨率字形栅格化（复用现有 HD mirror/`ttf_scaled_face`，2x 优先）并输出对应分辨率/letterbox 帧，可把 TTF MEDIUM core 0.042→0.317、ramp 8.63→3.12px；具体见 `JAVA-FONT-FIX-PLAN.md`。仅改过滤/整数前端缩放/提高前端输出分辨率不足以恢复细节。
11. **修复是否会改变游戏文字尺寸、布局或兼容性？**
   - 物理分辨率渲染保持逻辑 MIDP 字体度量、字符 advance、行高、坐标和字节级逻辑帧不变，因此布局/存档/指针逻辑不变（设计目标）；需验证输出几何从 320×320 变 640×640 的 `SET_SYSTEM_AV_INFO`/指针/存档兼容，以及性能。若改为 builtin/1bpp 则会改变字宽/字形/覆盖范围，不作为首选。
12. **如何通过离线实验证明修复有效？**
   - 使用本目录 `simulate.py` 的同尺寸 ROI 指标：同等字体/目标尺寸下比较 `core_frac_ink`、`mean_cover_ink`、`edge_ramp_px`、`grad_rms`、合成 1px/AA 竖线宽度与灰边，并保留所有输入/参数/输出（见 `metrics.csv`、`figures/`）；最终真机截图和性能必须在单独授权后用 Q10 采集，当前未执行。

---

## 7. 当前未知与需要真机确认的最小项（停止条件）

本次通过源码 + 离线对照已经足以确定根因和最小修复方向，**不需要为了形式继续增加实验**。以下仍为 UNKNOWN，若后续授权上 Q10 才需最小验证：

1. **Q10 实际 `SCREEN_PROPERTY_DPI` 返回值**：项目仅有 fallback 345 的源码证据，物理毫米值为按 345 的推导；不影响像素级/缩放级根因。真机采集：打印/读取 `gfx_ctx_qnx_get_metrics` 的 DPI 返回值，或无必要不采集。
2. **Q10 真机截图级确认**：受规则限制未连接设备。最小验证（授权后）：在 Q10 上运行同一《星辰变-四九天劫》文本画面截原图 720×720，用离线工具同口径计算 `core/ramp`，确认当前路径与离线预测一致；修复候选还需同一画面截屏对比。
3. **2x 物理渲染的 Q10 性能上限**：离线无法测 Q10 CPU/GPU；修复方案必须保留 1x 回退或先在授权真机测 2D/3D 代表游戏的帧率、内存、发热，再决定默认档位。此项属于修复验证阶段，不是根因不确定。

除上述外，无需 Q10 连接、无需推送文件、无需修改设备。

---

## 8. 交付物索引

- 本报告：`ra136-adapt/JAVA-FONT-ROOT-CAUSE.md`
- 修复方案：`ra136-adapt/JAVA-FONT-FIX-PLAN.md`
- 离线实验工具：`ra136-adapt/experiments/java-font/`
  - 说明：`README.md`、`params.json`
  - 脚本：`build_fixtures.sh`、`run_captures.sh`、`tools/simulate.py`、`tools/font_metrics.c`、`tools/libretro_harness.c`
  - 测试输入：`fixtures/FontMatrix.java`、`fixtures/fontmatrix.jar`、`fixtures/textdemo.jar`、`fixtures/system/nano_j2me/font.ttf`
  - 数据/图像：`outputs/base320/`、`outputs/hd/`、`outputs/sim/`、`outputs/figures/`
  - 字体度量导出：`outputs/font_metrics_MHeiM.txt`

---

## 9. 补充：实现前源码审查与 host 最小原型验证（2026-12-20）

应审查要求，在不修改正式源码、不构建 BAR、不操作 Q10 的前提下完成方案 A 的实现前审查与独立 host 原型验证，详见 `ra136-adapt/JAVA-FONT-HD-PREIMPLEMENTATION-AUDIT.md` 和 `ra136-adapt/experiments/java-font/proto/`：

- 已核实 `display_hd`/`display_present` 调用关系与完整画面合成路径（Canvas/GameCanvas/LCDUI buffer、2D 图元、文字、图像、MMAPI 视频、M3G clear/background/mesh/sprite）；原型输出 640×640，M3G+2D 同帧完整。
- 文字坐标无重复缩放：`nj_gfx_draw_text()` 清空物理面 translate，`blit_outline`/`blit_filtered_bitmap` 计算 `(pen+translate)*scale`，advance 来自逻辑字形；translate/clip/underline 夹具逻辑帧与基线逐字节一致。
- host 原型逻辑帧与基线逐字节一致（FontMatrix/TextDemo/Star600/TransformFontDemo/M3GStillDemo/静态文字/静态 M3G，diff_px=0）；状态保存/恢复检查通过（仅 mock 测试旧 240×320 几何断言需更新）。
- 原型真实 640 输出在 Q10 720×720 模拟下指标与离线预测一致：MEDIUM core 0.0422→0.3187、ramp 8.63→3.11px；SMALL core 0.003→0.1747；《星辰变》core 0→0.2239、ramp 8.94→3.27px。
- 新发现与风险：`SET_SYSTEM_AV_INFO` 在 1.3.6 触发全驱动 `CMD_EVENT_REINIT`，640 输出使前端纹理升为 1024×1024，总增量内存约 14.5–15.4 MiB（拆分见 `proto/memory_breakdown.json`）；host 原型 CPU 约基线 3.2–3.6×（5 类场景，含未优化逐像素转换），Q10 性能与 Adreno200 1024 纹理兼容仍需单独授权后真机验证。
- 因此原报告根因结论不变，方案 A 保留，但不得直接按原简版方案实施；修订后的实现要求与顺序见 `JAVA-FONT-FIX-PLAN.md`。
