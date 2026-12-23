# Java 与 MRP/VMRP 字体渲染链路对照

日期：2026-12-20
范围：只读源码/二进制审计 + 离线 host 捕获与离线 Q10 显示模拟。未连接 Q10，未修改正式源码/配置/构建产物，未生成或安装 BAR，未 commit/push。

结论标记：**FACT**（源码/二进制/离线实跑可直接验证）、**INFERENCE**（由已证实事实推导）、**HYPOTHESIS**（未验证）、**UNKNOWN**（当前证据不足）。

---

## 1. 直接回答

| 问题 | 结论 | 级别 |
|---|---|---|
| MRP/VMRP 是否使用位图字库？ | **是**。系统文本 API `_DrawText` / `_DrawTextEx` / `mr_platDrawChar` 使用 `system/gb16.uc2` 的 **16×16 1bpp** 位图；实际捕获的 `asm.mrp` 与《神兽传说2》文本与 `gb16.uc2` 字形**逐位 0 差异**。 | FACT |
| 是否使用 `gb12.uc2`？ | **运行时系统字体路径不用**。`gb12.uc2` 随运行时部署（12×12 1bpp，65535×18 B），但 VMRP 源码只打开 `system/gb16.uc2`，预编译 `cfunction.ext` 中只有 `system/gb16.uc2` 字符串、没有 `gb12` 引用；三个本地 MRP 文件也未检出 `gb12` 字符串。个别 MRP 是否自行 `mr_open("system/gb12.uc2")`：**UNKNOWN**。 | FACT / UNKNOWN |
| MRP 字体是否有缩放？ | **核心内没有缩放**。guest 以 1:1 像素写入 240×320 `mr_screenBuf`；QNX libretro core 将 240×320 **1:1 拷贝**到 320×320 输出缓冲（左右各 40 px 黑边），无缩放/滤镜。唯一缩放是前端 RetroArch 1.3.6 将 320×320 以 `GL_NEAREST` 2.25× 放到 720×720，**与 Java 当前默认路径相同**。 | FACT |
| MRP 字体是否有抗锯齿？ | **没有**。`xl_font_sky16_drawChar` 只对位图为 1 的像素调用 `_DrawPoint(... color)`，前景色直接覆盖，没有 alpha/coverage 混合。实际捕获文本区只有纯色（`asm` 全屏仅黑/白/红 3 色，`gs2` 提示画面仅黑/白 2 色）。 | FACT |
| 相同显示条件下 Java 与 MRP 差异是否仍存在？ | **是，且差异来自源栅格化，不是缩放链**。两者当前都走 `320×320 → 720×720 GL_NEAREST 2.25×`；Java 是 TTF 8bpp 抗锯齿、em=10/12/16、无 hinting，MRP 是固定 16×16 1bpp 硬边位图。同等 Q10 模拟下 MRP `core=1.0 / mid=0 / ramp=1.0`，Java TTF MEDIUM 默认 `core=0.0422 / mid=0.8183 / ramp=8.63`。 | FACT / INFERENCE |
| 是否因 MRP 更清晰就放弃 Java 方案 A？ | **不应放弃**。MRP 的清晰来自完全不同的 1bpp 位图字体通路与固定 16 px 字格，不是前端缩放差异；Java 方案 A 保持 TTF 字形/度量/布局，把 2× 物理栅格化，模拟可把 MEDIUM `core 0.042→0.319`、`ramp 8.63→3.11`。它仍比 1bpp 硬边软（`0.319/3.11` vs `1.0/1.0`），这是保留 TTF 抗锯齿语义的预期差异，而不是方案 A 无效。 | INFERENCE |

---

## 2. MRP/VMRP 字体链路（源码 + 实际二进制）

### 2.1 实际运行的是预编译 `cfunction.ext`，不是 QNX core 直接编译 `mythroad/*.c`

- **FACT**：`ra136-adapt/work/src/vmrp-miyooflip/Makefile.qnx.native:22-24` 的 `SOURCES` 只含 VMRP 主体 + `frontends/libretro/libretro.c`，**不包含** `mythroad/mythroad.c`、`mythroad_mini.c`、`dsm.c`。
- **FACT**：`vmrp.c:128-156` 启动时把 `cfunction.ext` 读入 guest `CODE_ADDRESS=0x80000`（`header/vmrp.h:16`）并执行；`cfunction.ext` 是预编译的 Mythroad 运行时（头部 `MRPGCMAP` + ARM 代码），负责 `dsm_init`、字体加载与 `_DrawText` 等。
- **FACT**：`ra136-adapt/runtime/cfunction.ext`、`bb10-mrp/dist/vmrp_qnx/runtime/cfunction.ext`、`bb10-mrp/tests/runtime/cfunction.ext` 三个文件 SHA256 完全相同：`8f85e3cf8f0ed4a8e09eb658f9daba566989fbc06c510e4e76cd474dd275cad5`（332,116 B）。
- **FACT**：实际 `cfunction.ext` 只含 `system/gb16.uc2` 字体路径字符串（偏移 325708），日志字符串为 `font load fail` / `[INFO]font load suc fd=%d`，与旧版 `bb10-mrp/vmrp/mythroad/dsm.c` 一致；仓库 `ra136-adapt/work/src/vmrp-miyooflip/mythroad/dsm.c` 是带内存预加载的参考版本（字符串为 `font preload suc size=%d`）。两者字形解码/绘制算法相同，实际运行行为以 `cfunction.ext` + 捕获画面为准。
- **FACT**：`cfunction.ext` 中**没有** `gb12` / `gb12.uc2` 字符串。
- **FACT**：`mythroad/Makefile:1-4` 的完整目标使用 `-DMR_PLAT_DRAWTEXT` 编译 `mythroad.c`；`mythroad.c:629-757, 766-953` 在 `MR_PLAT_DRAWTEXT` 下调用 `mr_platDrawChar`，非该宏分支则逐位读 `mr_getCharBitmap` 位图并调用 `_DrawPoint`。两条分支都只是 1bpp 硬像素写入，不引入缩放或抗锯齿。实际捕获结果与 `gb16.uc2` 逐位一致，说明无论预编译 `cfunction.ext` 用哪条分支，输出都是同一 1bpp 字形。

### 2.2 `gb16.uc2` 格式、取字与绘制

源码参考 `ra136-adapt/work/src/vmrp-miyooflip/mythroad/dsm.c`（旧版语义相同）：

- `dsm.c:83-85`：`CHAR_H=16`、`EN_CHAR_W=8`、`CN_CHAR_W=16`。
- `dsm.c:93-121`：`xl_font_sky16_init()` 调用 `mr_open("system/gb16.uc2", MR_FILE_RDONLY)`；`dsm.c:957` 在 `dsm_prepare()` 调用。
- `dsm.c:135-142`：字符位图按 `id * 32` 偏移读取 32 字节。
- `dsm.c:145-169`：`xl_font_sky16_drawChar()` 每个字符 16 行，每行 2 字节按大端组成 16 位 `data = byte[2i+1] | byte[2i]<<8`；从 `data & 0x8000` 开始逐位左移；仅在位为 1 时调用 `_DrawPoint(ix+x, iy+y, color)`。没有部分覆盖/alpha 混合。
- `dsm.c:173-181`：`xl_font_sky16_charWidthHeight()` 中 `id < 128` 宽 8、否则宽 16，高均为 16；**`fontSize` 参数未参与**。
- `dsm.c:520-526`：`mr_getCharBitmap(ch, fontSize, ...)` 直接返回 `xl_font_sky16_getChar(ch)` 和上述宽高，忽略 `fontSize`；`mr_platDrawChar` 直接调用 `xl_font_sky16_drawChar`。
- **FACT（文件格式）**：`gb16.uc2` 大小 2,097,152 B = 65536 × 32 B；每个 Unicode 码点对应 16 行 ×16 位 1bpp 字形。解码 `A/中/大` 等与位图布局一致。
- **FACT（绘制目标）**：`mythroad.c:434-438` 的 `_DrawPoint` 做屏幕边界裁剪后写入 `mr_screenBuf[y * MR_SCREEN_W + x]`（RGB565）；`dsm.c:509-513` / 运行时日志显示屏幕为 240×320、16bpp。文本是 1:1 写入 240×320 逻辑画布，没有文本层缩放。
- **FACT（gb12.uc2）**：大小 1,179,630 B = 65535 × 18 B；解码 `中` 可得到 12×12、每行 12 bit 连续打包的 1bpp 字形。VMRP 运行时源码/预编译 `cfunction.ext` 均无引用，因此系统文本不会使用它。

### 2.3 `_DrawText` / `_DrawTextEx` 的坐标与字宽

- **FACT**：`_DrawText`（`mythroad.c:629-757`）先按 `is_unicode` 决定是否 `c2u`，然后逐字符取 `mr_getCharBitmap`，每个字符 `chx += width`；`_DrawTextEx`（`mythroad.c:766-953`）增加自动换行/裁剪矩形，但绘制仍用同一 1bpp 位图和 `mr_platDrawChar`/`_DrawPoint`。无任何字形缩放、旋转或平滑。
- **FACT**：ASCII 字距 8 px、CJK 字距 16 px、高 16 px；`MR_FONT_SMALL/MEDIUM/BIG` 在 `mrporting.h:134-138` 定义，但在实际系统字库路径中均落到同一 16×16 `gb16.uc2`（`fontSize` 被忽略）。
- **FACT（离线实测）**：`asm.mrp` 的四行文本与 `gb16.uc2` 逐位比较均为 0 差异（`mrp_runtime_verification.json`）：
  - `hello LittleEndian!` @ (0,0)
  - `65539 * 65539 = 65542` @ (0,22)
  - `code=5001, p0=2808188, p1=0` @ (0,50)（红色前景）
  - `hello cLittleEndian!` @ (0,100)
  - 全屏只有 3 种颜色（黑/白/红），无抗锯齿灰阶。

### 2.4 实际游戏画面验证

- **FACT（离线 host 捕获）**：`神兽传说2.mrp` 第 360 帧（标题后弹出提示）文本 `是否开启声音?` @ (68,152)、`开启` @ (5,299)、`关闭` @ (203,299)，与 `gb16.uc2` 逐位比较均为 0 差异；画面只有黑/白 2 种颜色，无 AA 灰阶。`gs2_title_320.ppm` 的标题图含美术资源，不用作字体验证。
- **证据边界**：这是 host Linux VMRP libretro core（`bb10-mrp/build/libretro-linux/vmrp_libretro.so`）的 240×320 guest 帧捕获，不是 Q10 真机截图；使用的 `cfunction.ext` 与 `gb16.uc2` 与部署版本字节相同。QNX core 只在外层做 320×320 letterbox（见第 3 节）。

---

## 3. MRP 最终 framebuffer / 输出 / 缩放链路

### 3.1 guest → bridge → QNX libretro core

1. **guest 绘制**：`_DrawPoint` 写入 guest `mr_screenBuf`（240×320 RGB565，`mythroad.c:434-438`；`dsm.c:509-513`）。
2. **刷新到 host**：`_DispUpEx` / `_DispUp` / 错误屏等调用 `mr_drawBitmap(...)`（`mythroad.c:1129,1554-1557,1572-1580`）；`dsm.c:516-518` 的 `mr_drawBitmap` 调 `dsmInFuncs->drawBitmap`。
3. **bridge 映射**：`bridge.c:1335` 将 `dsm_require_funcs_funcMap` 的 `0x68 drawBitmap` 映射到 `br_mr_drawBitmap`；`bridge.c:240-254` 读出 bmp 指针并调用 `guiDrawBitmap(getMrpMemPtr(bmp), x, y, w, h)`。
4. **QNX core 输出（`ra136-adapt/work/src/vmrp-miyooflip/frontends/libretro/libretro.c`）**：
   - `:64-66`：`OUT_WIDTH=320`、`OUT_HEIGHT=320`、`OUT_XOFF=(320-240)/2=40`；`:75` `video_buffer[320*320]`。
   - `:332-348`：`guiDrawBitmap` 忽略 x/y/w/h 脏矩形参数，把完整 240 行复制到 `video_buffer[row*320 + 40]`，每行 240 个 uint16（480 B），**no scale/no filter**。
   - `:882-894`：`retro_get_system_av_info` 返回 `base_width=base_height=max_width=max_height=320`、`aspect_ratio=1.0`。
   - `:942-943`：`video_cb(video_buffer, 320, 320, 320*2)`，RGB565。
5. **二进制核实**：`ra136-adapt/cores/vmrp_libretro_qnx.so` 与 `ra136-adapt/work/build/vmrp-release2/vmrp_libretro_qnx.so` SHA256 相同（`93f7635a…eab82b4`），调试信息路径指向 `ra136-adapt/work/src/vmrp-miyooflip`。`llvm-objdump`：
   - `retro_get_system_av_info` 将 `0x140`(320) 写入 base_width/base_height/max_width/max_height，aspect 写 `0x3f800000`(1.0f)；
   - `retro_run` 调用 `video_cb` 前设置 `r1=0x140`(320)、`r2=0x140`(320)、`r3=0x280`(640 B pitch)；
   - `guiDrawBitmap` 每行拷贝 `0x1e0`(480 B=240 px)、目标行步长 `0x280`(640 B=320 px)、共 320 行；源/目标偏移 80 B（40 px）。核心内无缩放/插值。
   - 对照：`bb10-mrp/vmrp-miyooflip/frontends/libretro/libretro.c`（host Linux 捕获所用构建）输出原生 240×320（`:754-758` base_width=240/base_height=320/aspect=0.75；`:796` video_cb 240×320）；捕获日志 `av: 240x320` 证实。QNX core 在此基础上加 320×320 letterbox。

### 3.2 前端 RetroArch 1.3.6 链路（与 Java 默认完全相同）

- **FACT**：`ra136-adapt/config/retroarch-1.3.6-misc.cfg:10,20,30,41`：`video_smooth = "false"`、`video_aspect_ratio = "1.0"`、`video_driver = "gl"`、`aspect_ratio_index = "4"`；`config/per-core/vmrp_libretro_qnx.so.cfg` 只有目录/overlay 设置，无视频过滤/缩放覆盖。
- **FACT/INFERENCE（引自已审计的 Java 根因报告）**：`JAVA-FONT-ROOT-CAUSE.md` 已按 RetroArch 1.3.6 GLES2 源码核实：当前配置为单 pass、`GL_NEAREST`，320×320 RGB565 输出在 Q10 720×720 面板上按 1:1 viewport 最近邻放大 2.25×。
- **FACT**：Java 当前默认核心同样输出 320×320 square letterbox RGB565（`nj_port_libretro.c`），因此 **Java 与 MRP 在最终显示阶段的几何、像素格式、过滤和 2.25× 缩放完全一致**。

---

## 4. 相同 Q10 显示条件下的离线对照

实验目录：`ra136-adapt/experiments/mrp-font/`（输入、脚本、输出与复现命令见该目录 `README.md`）。
模拟链路与 Java 实验一致：`240×320 游戏区 → 320×320 letterbox（x=40）→ 720×720 最近邻 2.25×`。指标定义沿用 Java 调查的 `simulate.py`：`core` 为墨迹中覆盖 ≥90% 的像素比例，`mid` 为 10%~90% 过渡比例，`mean` 为墨迹平均覆盖率，`ramp` 为背景进入笔画到 ≥90% 覆盖的边沿宽度（物理 px），`grad` 为归一化梯度 RMS。

| 方案（Q10 720×720 模拟） | 样本/ROI | core | mid | mean | ramp(px) | grad |
|---|---|---:|---:|---:|---:|---:|
| Java TTF auto（默认，8bpp AA，em=10） | FontMatrix SMALL `small_dark` | 0.0026 | 0.8843 | 0.4218 | 9.29 | 0.2200 |
| Java TTF auto（默认，8bpp AA，em=12） | FontMatrix MEDIUM `med_dark` | **0.0422** | **0.8183** | **0.4671** | **8.63** | 0.2572 |
| Java TTF auto（默认，8bpp AA，em=12） | 同 MEDIUM 第二行 `开启音乐?是否` (`med_line2`) | **0.0000** | **0.9166** | **0.4174** | **10.06** | 0.2209 |
| Java TTF auto（默认，8bpp AA，em=16） | FontMatrix LARGE `large_dark` | 0.1126 | 0.7633 | 0.5094 | 8.10 | 0.2827 |
| Java builtin 2bpp AA（参考） | FontMatrix MEDIUM `med_dark` | 0.1447 | 0.8553 | 0.5727 | 6.48 | 0.2715 |
| Java builtin 1bpp mono（参考） | FontMatrix MEDIUM `med_dark` | **1.0000** | **0.0000** | **1.0000** | **1.00** | 0.4444 |
| Java 方案 A host 原型（2× TTF HD，640→720 1.125×） | FontMatrix MEDIUM `med_dark` | 0.3187 | 0.5798 | 0.6211 | 3.11 | 0.4099 |
| MRP `gb16.uc2`（受控夹具，16×16 1bpp） | 同 FontMatrix MEDIUM 第一行 `med_dark` | **1.0000** | **0.0000** | **1.0000** | **1.00** | 0.4999 |
| MRP `gb16.uc2`（受控夹具，16×16 1bpp） | 同 MEDIUM 第二行 `开启音乐?是否` (`med_line2`) | **1.0000** | **0.0000** | **1.0000** | **1.00** | 0.5065 |
| MRP 真实捕获《神兽传说2》提示 `是否开启声音?` | `prompt`（白字黑底） | **1.0000** | **0.0000** | **1.0000** | **1.00** | 0.4827 |

说明：

- `ramp=1.0` 对 1bpp 硬边在 2.25× 最近邻后仍成立：最近邻只复制整像素，不产生中间覆盖率；每个逻辑边缘在 720 画面上是 2~3 物理像素宽的**二值**台阶（实心、无灰边）。它看起来比 TTF 更硬/更像素块，但不会“发虚”。
- 关键同字符串对照：`开启音乐?是否`（MEDIUM 12px TTF）`core=0 / ramp=10.06 px` vs MRP 16px 1bpp `core=1.0 / ramp=1.0 px`；两者经过完全相同的 320→720 最近邻 2.25× 前端链路。
- 对照图：`ra136-adapt/experiments/mrp-font/outputs/java_vs_mrp_med_dark_720.png`（上：Java TTF 默认；中：Java 方案 A 原型；下：MRP `gb16.uc2` 硬边；同一 `med_dark` 区域裁切）。
- `mrp_metrics.json` / `mrp_metrics.csv` 保存完整数据；`mrp_runtime_verification.json` 保存逐位验证结果。

---

## 5. 为什么“相同显示条件下差异仍存在”

1. **FACT**：MRP 和 Java 当前核心输出都是 320×320 RGB565 square letterbox；RetroArch 1.3.6 配置与 GLES2 路径相同，最终 2.25× 最近邻到 720×720。
2. **FACT**：MRP guest/core 内文本为 16×16 1bpp 位图，直接 `_DrawPoint` 写前景色，无过滤、无覆盖混合；实际捕获与 `gb16.uc2` 逐位一致且屏幕只有纯色。
3. **FACT**：Java 当前默认走 `MHeiM.ttf` TTF auto，SMALL/MEDIUM/LARGE em=10/12/16、8bpp 抗锯齿、无 hinting；在 240×320 源头大部分笔画像素只是部分覆盖。
4. **INFERENCE**：因此 MRP 的“清晰”不是前端缩放或过滤更好，而是**源字形本身就是二值硬边位图，而且字格固定 16 px 比 Java SMALL/MEDIUM 更大**。Java 的模糊在核心 240×320 光栅化阶段已经形成，2.25× 最近邻只是把已有软边放大成 2~3 物理像素灰边。
5. **INFERENCE（对方案 A）**：方案 A 在保持逻辑 240×320、TTF 字形/度量/布局/存档不变的前提下，把 TTF 栅格化提高到 2× 物理分辨率再输出 640×640（前端 1.125×），可把 MEDIUM `core 0.042→0.319`、`ramp 8.63→3.11`、`grad 0.257→0.410`，方向正确。但 TTF 2× 仍是 8bpp AA，`core 0.319 / ramp 3.11` 不会达到 MRP 1bpp 的 `1.0 / 1.0`；这是保留 TTF 字体语义（比例字距、大小字号、布局兼容）的取舍。若强行改成 MRP 式 1bpp/位图字体，会改变 `charWidth/stringWidth`、字形尺寸和游戏排版，属于另一项字体资源/兼容性改造，不能替代方案 A 的目标。

---

## 6. 未验证项与剩余不确定性

- **UNKNOWN（需真机授权）**：以上 720×720 图像是离线模拟，不是 Q10 真机截图；Q10 实际 GPU 纹理尺寸/性能/显示效果未验证。最小验证动作（授权后）：在 Q10 上对同一 MRP 提示画面与 Java FontMatrix/真实游戏文本画面分别截 720×720 原图，用同一 ROI 指标复核；本阶段按规则不操作设备。
- **UNKNOWN**：个别 MRP 应用可能绕过系统 `_DrawText` 自行加载 `gb12.uc2` 或内置自己的位图字体；已测试的 `asm.mrp`/《神兽传说2》系统文本未发现此情况，本地三个 MRP 文件未检出 `gb12` 字符串，但不能覆盖全部应用。
- **FACT/边界**：实际 `cfunction.ext` 是预编译二进制；仓库 `mythroad/dsm.c` 参考源码与其日志字符串有版本差异（预加载优化），但本次已通过实际捕获像素与 `gb16.uc2` 逐位一致确认其字形/绘制行为；未从源码重建 `cfunction.ext`。
- **UNKNOWN**：MRP 标题画面中的美术字/Logo 可能由图片资源绘制；本文只对系统文本 API 路径下结论。

---

## 7. 复现与相关文件

```sh
# 重新生成 MRP 离线验证/对照指标（使用已保存的 host 捕获 PPM）
python3 ra136-adapt/experiments/mrp-font/mrp_font_sim.py

# host 捕获命令见：
ra136-adapt/experiments/mrp-font/README.md
```

新增/保存文件：

- `ra136-adapt/JAVA-VS-MRP-FONT-PIPELINE.md`（本文）
- `ra136-adapt/experiments/mrp-font/README.md`
- `ra136-adapt/experiments/mrp-font/mrp_font_sim.py`
- `ra136-adapt/experiments/mrp-font/outputs/asm_320.ppm`
- `ra136-adapt/experiments/mrp-font/outputs/gs2_title_320.ppm`
- `ra136-adapt/experiments/mrp-font/outputs/gs2_prompt_320.ppm`
- `ra136-adapt/experiments/mrp-font/outputs/mrp_runtime_verification.json`
- `ra136-adapt/experiments/mrp-font/outputs/mrp_metrics.json`
- `ra136-adapt/experiments/mrp-font/outputs/mrp_metrics.csv`
- `ra136-adapt/experiments/mrp-font/outputs/*.png`（含 `java_vs_mrp_med_dark_720.png`）

未修改正式源码、配置、冻结 core/ELF、BAR；未进行 git commit/push。

相关既有报告：

- `ra136-adapt/JAVA-FONT-ROOT-CAUSE.md`
- `ra136-adapt/JAVA-FONT-FIX-PLAN.md`
- `ra136-adapt/JAVA-FONT-HD-PREIMPLEMENTATION-AUDIT.md`
- `ra136-adapt/experiments/java-font/`
