# Java 文字优化可行性评估报告（独立离线研究）

日期：2026-12-20  
范围：只读源码调查、独立离线副本/原型、Host 离线实验、历史 BAR 离线分析。  
状态：**OFFLINE FEASIBILITY COMPLETE / Q10 NOT TESTED / RELEASE NOT AUTHORIZED**

> 本轮没有修改正式工作树、没有覆盖冻结的固定 2× 实验基线、没有连接或写入 Q10、没有构建/安装 BAR、没有执行 Git commit/push。  
> 正式项目既有结论保持不变：`FONT FIX VERIFIED`；固定 2× 实现仍为冻结实验基线；Q10 字体视觉 PASS；Q10 NFS 3D 性能 NOT PASS；设备已恢复离线；发布未授权。

---

## 1. 结论摘要

### 1.1 对四个方向的判断

| 方向 | 结论 | 证据强度 | 下一步 |
|---|---|---|---|
| **A 独立文字高质量覆盖层/只为文字付高质量成本** | 直接“独立文字层”架构复杂、当前镜像架构不支持直接接入；但拆成两个可落地子项后收益明确：**(A-1) 优化 2× 高分辨率字形 blit 本身**、**(A-2) 跳过重复的 2× M3G 渲染，3D 只画 1× 后最近邻同步到物理面**。A-1 像素级不变、Host 文本场景 CPU 大幅下降；A-2 在可见全屏 3D 夹具上 Host CPU 下降约 37%，但 3D 边缘从 2× 几何栅格变成 1× 上采样，且透明 3D 覆盖高分辨率文字时需要额外脏区/合成处理。 | 源码 + 独立原型 + Host 性能/质量对照 | 建议进入 **A-1 下一阶段**；A-2 作为可选并行原型，需 Q10 视觉与性能验收 |
| **C 字体栅格化参数/hinting** | 实际字体实现是自研 `nj_ttf.c`，**没有 FreeType、没有 TrueType bytecode hinting**（用户前提中的“FreeType 参数”不成立）。TTF 字形有缓存：PerfStaticText 45,496 次字形查询中仅 234 次缓存未命中（0.51%），改栅格参数对运行性能几乎无影响。1.5× 覆盖率对比度可提高清晰度指标，但 1× 仍明显落后 2×，且会削薄笔画；二值阈值会丢失细笔画。 | 源码 + Host 指标 + 参数原型 | 不推荐作为性能主方案；仅作为后续视觉调参/评估项；FreeType 引入成本高，当前不进入 |
| **B 整体倍率矩阵** | 当前物理镜像、`nj_hd_surfaces`、`nj_gfx_mirror_context`、M3G `hd_scale` 等全部按**整数倍率 k** 设计，1.25/1.5/1.75 不能直接配置。本轮**未实现分数倍率原型**，因此按要求**不推算/不宣称分数倍率收益**；只报告已实测的 1× 与 2× 端点。 | 源码 + 实测 1×/2× | 暂缓；若下一阶段确实要用倍率换性能，必须先实现真实分数原型并完整测 1.0/1.25/1.5/1.75/2.0 矩阵和 Q10 |
| **D 1.0.2 历史显示路径** | 1.0.2 独立应用是另一个 Cascades 前端（LnStudio 1.0.2.10），其 GL/配置实际也是最近邻/同 aspect 路径；BAR 内不带 `font.ttf`，core 的 system 目录也没有 `font.ttf`，因此回退内置 2bpp 位图字模。内置字模字格更大更实，离线指标显示同一 240×320 画面在相同 720×720 最近邻模拟下内置字模比 TTF 墨迹更多、核心覆盖更高、边缘斜坡更短，解释了“整体 UI 更大更清楚”。不是更优的缩放路径。 | BAR/二进制/配置离线分析 + 现有 320×320 抓图指标 | 不作为优化方向；保留为历史差异解释 |

### 1.2 推荐排序与预计收益（Host 筛选，不代表 Q10 最终值）

1. **优先 A-1：8bpp coverage 字形直接 blit 快速路径**
   - 质量：与固定 2× 正式实现输出**逐字节一致**（FontMatrix、TextDemo、M3GStill、星辰变 600 帧均 `cmp` 相同）。
   - Host 60Hz 定帧筛选（120 帧，3 次中位数，taskset 单核，ms CPU/前端帧）：
     - PerfStaticText：2× 8.525 → 5.451 ms/frame（**-36.1%**）；
     - PerfScrollText：2× 8.212 → 4.116 ms/frame（**-49.9%**）。
   - 不新增持久内存；不改动逻辑画布语义；风险低-中，适合进入完整回归 + Q10 验证。
   - 预计 Q10：方向明确但幅度未知；需真机测 XCB/NFS/文本场景 CPU 与观感。Host 不能代替 Q10 结论。
2. **可选 A-2：M3G 只渲染 1×，视口同步到物理面**
   - 质量：全屏合成夹具中文字区域像素完全不变；仅 3D 三角边缘 928 像素改变（来自 1×→2× 最近邻）。
   - Host 60Hz 筛选：M3GFull 6.856 → 4.292 ms/frame（**-37.4%**）；纯文本场景无收益（在噪声内）。
   - 风险中-高：透明 3D/精灵覆盖高分辨率文字时的合成、纹理/背景/其他 M3G 子路径、GPU resident 后端边界都需要补全和回归；需 Q10 NFS 3D 实测与视觉确认。
3. **暂缓 C/B/完整独立文字层**
   - C 的参数原型仅带来指标变化，不解决性能，也不足以用 1× 替代 2×。
   - B 分数倍率未原型、未测量，按要求不做推算。
   - 完整独立文字层若要保持擦除/透明覆盖/裁剪/变换/XOR 语义，需额外高分辨率文字层与逐 op 脏区/合成机制，复杂度和风险显著高于 A-1/A-2。

---

## 2. 实验方法与边界

### 2.1 独立环境与源码身份

- 正式源码只读复制到 `/tmp/opencode/opt-study/src-formal`，关键文件 hash 见 `evidence/formal-source.sha256`；实验结束后重新计算正式工作树关键文件 hash，文件内容一致（仅路径前缀不同）。
- 固定 2× 既有基线目录 `/tmp/opencode/java-hd-impl` 未被覆盖；所有新构建位于 `/tmp/opencode/opt-study/build-*`。
- Host 编译器：GCC 16.2.1，Release `-O3`；pj 参数与固定 2× 基线一致（`NJ_ENABLE_TTF=1`、`NJ_ENABLE_FONT_CJK=1`、`NJ_ENABLE_FONT_CJK_AA=1`、`NJ_ENABLE_M3G=1`、`NJ_LIBRETRO_LETTERBOX=enabled`），实验构建关闭了无关的 SDL2/POSIX 网络/embedded ports（关键对照 `build-clean` 与 `build-host` 实测一致）。
- 正式工作树未修改；未执行任何设备/BAR/Git 写操作。

### 2.2 Host 性能筛选方法（重要说明）

开始时发现既有离线夹具（`PerfStaticText` 等）在确定性虚拟时钟下使用 `Thread.sleep(1)`，旧 harness 固定 `retro_run` 次数时实际 MIDlet `paint` 次数会随核心速度变化，不适合做逐帧成本对照。为此本轮额外建立独立测量工具（均在实验目录，不改正式夹具/正式报告）：

- `tools/harness_paced.c` / `tools/harness_paced`：60Hz 实时节拍（默认 16.667ms/帧），benchmark 模式跳过 harness 自身的逐帧复制/FNV hash 开销；
- `fixtures/PerfStaticTextpaced.jar`、`PerfScrollTextpaced.jar`、`PerfM3Gpaced.jar`、`M3GFullPaced.jar`：仅用于离线对照的 paced 夹具（以 `repaint(); serviceRepaints();` 固定每前端帧一次绘制；`M3GFullPaced.jar` 为本研究新增的可见全屏合成 3D 夹具）；
- 验证：paced 夹具在 profiler build 下 PerfStaticText 120 帧得到 `n_present_hd=120`、`n_text=1440`（每帧固定 12 次 drawString），绘制次数不再随核心速度漂移；
- 正式对比数字采用 `taskset -c 2` 固定单核、2–3 次重复中位数；Host 频率/调度仍有约 ±5–8% 噪声，因此只对明确大于噪声的差异下结论；
- 注意：PerfM3G 夹具原三角形朝向会被背面剔除（离线截图无绿色三角形），因此另建 `M3GFull` 使用 JSR-184 测试同款 CCW 绕序与默认相机，确认输出含约 285,860 个绿色像素后用于 3D 性能对照。

以上均为 **Host 离线筛选**，不是 Q10 真机性能结论。

### 2.3 组件 profiling

独立 profiler 构建在关键路径插入 `rdtsc` 计时（`src-prof`，只用于本次实验，不在正式树）：TTF 栅格、`nj_gfx_draw_text` 物理/逻辑路径、`hd_block/hd_blit/hd_polygon/hd_curve/hd_clear`、M3G `jr_hd_mesh`/logical walk、`lr_display_hd` 转换等。`tsc_hz.txt` 校准为约 2.494 GHz。计时统计用于同一 run 内各组件占比，不作为精确 CPU 时间；Host 频率变化下不同 run 间不直接比较绝对值。

---

## 3. 现状 2× 正式实现的成本拆分（FACT）

### 3.1 关键发现

1. **TTF 栅格化不是运行时热点**：
   - PerfStaticText 200 帧：`n_ttf=45496`，缓存未命中 `n_ttf_miss=234`（0.51%）；几何+栅格 `ttf_miss` 共约 23.2M ticks（约 9ms，集中在首次字形生成）。
   - PerfM3G：`n_ttf=3546`，未命中 18；星辰变：`n_ttf=1038`，未命中 47。
   - 因此方向 C 的栅格器参数/覆盖率曲线只影响首帧/新字符 miss，不会改变常态帧性能。
2. **文字场景的主要 2× 额外成本是物理高分辨率字形 blit，而非 TTF 栅格**：
   - PerfStaticText 200 帧 formal 2×：`text_total=316.9M ticks`，其中物理路径 `227.7M`、逻辑路径 `74.0M`；见 `evidence/prof_perf_statictext.txt`。
   - 逻辑画布也保留一份 1× 文字用于 Java 语义/getRGB，因此当前 text 成本同时含 2× 物理和 1× 逻辑两份绘制。
3. **输出帧转换是全局成本，方向 A 无法消除**：
   - `lr_display_hd` 把物理 ARGB8888 转为输出 RGB565 并写入 640×640 letterbox 帧：PerfStaticText `present_hd_conv=66.3M`、PerfM3G `137.8M`、星辰变 600 帧 `409.2M ticks`。
   - 任何保持 640×640 输出的方案仍要付这笔成本。
4. **3D 重复走一遍物理栅格是可见 3D 场景的大头**：
   - M3GFull 200 帧正式 2×：`m3g_jr_hd=175.5M ticks`，逻辑 walk `37.2M`，文字 `18.2M`，`present_conv=71.3M`，`hd_blit=30.6M`，`hd_block=13.4M`（见 `evidence/prof_m3gfull3.txt`）。
   - 物理 M3G 走查为逻辑的约 4.7×，与面积像素 4× 缩放一致，说明跳过重复 2× M3G 渲染有明确收益空间。
5. **全屏/精灵 2D 场景中，输出转换和 2× 图像 blit 占比显著**：
   - 星辰变 600 帧：`hd_blit=148.6M`、`present_conv=409.2M`、文字 `5.9M`、TTF miss `3.8M`；见 `evidence/prof_star600.txt`。

### 3.2 现有 Host 2× 与 1× 实测端点

60Hz paced、固定 120 前端帧、3 次中位数、单核（ms CPU/前端帧）：

| 场景 | 1× 基线 | 2× 正式 clean | 2×/1× 比值 |
|---|---:|---:|---:|
| PerfStaticTextpaced | 2.612 | 8.525 | 3.26× |
| PerfScrollTextpaced | 2.482 | 8.212 | 3.31× |
| M3GFullPaced | 1.773 | 6.856 | 3.87× |

原始 JSON：`logs/paced-final-1x.json`、`logs/paced-final-2x.json`。这与既有正式报告 Host 约 3.0–3.5× 的量级一致。注意 1× 字体质量明显不足（见 §5 指标），本表只用于成本量级参考，不代表建议降回 1×。

---

## 4. 方向 A：独立文字高质量覆盖层可行性

### 4.1 架构事实

- 逻辑 1× 画布（`back/front`）是 Java 语义真相；`nj_midp_hd_target` 为屏幕和可变图像分配物理 ARGB8888 伴生面，`nj_gfx.c`/`nj_gfx_hd.inc` 对 fill/line/rect/region/文字等全部绘制路径进行物理镜像。
- `nj_text.c` 同时执行逻辑 1× 文字与物理 2× 文字：TTF scaled face（重新打开 `px_size*scale` 的 face）/过滤位图，再保留逻辑 1× 绘制。
- Canvas 展示路径通常每帧把 Canvas 逻辑缓冲 `nj_gfx_draw_image` 到屏幕物理伴生面（这是 PerfStaticText 每帧一次 `hd_blit` 的可能来源），随后 `display_hd` 转换；libretro 端口 `hd_present_any_surface=0` 使 `present_canvas_direct` 不会走直呈路径。
- M3G 在 2× 下同时走 `jr_hd_mesh` 物理 walk 和逻辑 walk，再合并计数。

### 4.2 原型 A-1：8bpp coverage 字形直接 blit（成功）

实现思路（位于 `src-blit`，仅实验副本）：在 `nj_gfx.c` 增加 ARGB8888 + `SRC_OVER` + 非 XOR + 无 mirror 条件下的一次性整字形混色快速路径：

- 每字形只算一次 clip 与 translate，按行直接读写目标 ARGB 像素；
- 覆盖度缓存、前半透明/不透明路径与旧 `nj_gfx_blend_coverage`/`nj_gfx_blend_pixel` 公式一致（包含覆盖度乘源 alpha、逐通道 round、alpha 通道）；
- 不满足快速条件的所有情况仍走旧路径，保证非 ARGB/镜像/XOR/其他混合模式语义不变。

结果：

- **质量**：与固定 2× 正式实现输出逐字节一致：
  - FontMatrix 30 帧：IDENTICAL
  - TextDemo 20 帧：IDENTICAL
  - M3GStill 20 帧：IDENTICAL
  - 星辰变 600 帧：IDENTICAL
- **性能（Host 60Hz 定帧）**：
  - `logs/paced-final-2x_blit.json`：PerfStaticText 8.525→5.451 ms/frame（-36.1%）；Scroll 8.212→4.116 ms/frame（-49.9%）。
  - 组件 profiling（paced 120 帧，n_present 均为 120、n_text 均为 1440）：`text_total` 1,599.8M→698.7M ticks（约 2.29× 加速），`text_phys` 1,147.8M→489.9M，`text_logical` 399.4M→158.8M（见 `evidence/pacedprof_prof.txt` / `pacedprof_profblit.txt`）。
- **内存**：无新增分配；仅函数内局部计算。
- **风险/未测**：只在 Host 夹具/星辰变验证了字节一致；正式应用前需跑完整单元测试/回归矩阵（含不同 alpha 颜色、clip、旋转、XRGB8888、内置字体回退、fallback 模式等），并在 Q10 上确认 ARM 端收益（Host 单核标量代码加速明显，但 Q10 缓存/分支行为需真机验证）。

### 4.3 原型 A-2：跳过 2× M3G 重复渲染 + 视口 1×→2× 同步（成功但有质量取舍）

实现思路（位于 `src-a1`，`-DNJ_OPT_A_M3G_1X=1`，仅实验副本）：

- 在 `nj_midp_hd_surfaces.c` 增加 `nj_midp_hd_sync_rect`：把逻辑 surface 的指定矩形以最近邻放大写入其物理 ARGB8888 伴生面；实现 ARGB8888/RGB565/RGB888 路径，对 k=2 做 8 字节成对写优化；
- `nj_lib_m3g.c` 的 `jr_draw`/`jr_sprite` 跳过 2× M3G walk，只做逻辑 walk，然后同步视口矩形到物理面；文字/2D 绘制仍保持现有高分辨率路径。
- 注意：原型保留 `m3g_clear` 的物理 clear 路径以维持简单正确性，未优化所有 M3G 子路径（背景图、其他 resident/GPU 后端、透明覆盖细节等）。

结果：

- **性能（Host 60Hz 定帧，单核中位数）**：`logs/paced-final-2x_am3g.json`
  - M3GFull：6.856→4.292 ms/frame（**-37.4%**）；
  - PerfStaticText：8.525→8.122（-4.7%，噪声内）；Scroll：8.212→8.671（+5.6%，噪声内）；与纯文本场景不应受 M3G 路径影响一致。
  - 原始长帧非 paced 交叉实验也一致（1000 帧：M3GFull 2.0508→1.9318s CPU，约 -5.8%；PerfM3G 1.8862→1.7253s，约 -8.5%），但绝对幅度以 paced 单核为准。
- **质量**：
  - `evidence/m3gfull-clean-vs-am3g.json`：M3GFull 输出共 928 个像素不同，全部位于 3D 三角形边缘/背景区；文字包围盒 `[122,46,298,64]` 内差异像素 **0**；说明高分辨率文字保持，代价是 3D 边缘由 2× 几何栅格变为 1× 最近邻放大。
  - 原有 `PerfM3G` 夹具中三角形被背面剔除，因此不可用于评估 3D 像素质量；本研究新增的 M3GFull 控件是必要的。
- **内存**：不新增缓冲区；仍复用现有物理伴生面。原型未测量跳过部分 M3G 深度缓冲分配后的内存变化，不宣称内存收益。
- **风险/限制**：
  - 整视口同步会把同步区内高分辨率文字替换为 1× 逻辑结果；如果后续 3D 内容是半透明/透明像素覆盖在文字上方，需要逐像素脏区/alpha 合成，不能直接整矩形同步；
  - 目前只覆盖 libretro CPU 路径的原型行为；Vulkan resident/GPU sync、M3G skinned/背景/clear 完整语义、旋转/letterbox 需专项回归；
  - 3D 边缘观感是否可接受必须 Q10 真机确认；如果要求 3D 也保持 2× 几何质量，则 A-2 不适用，只能保留文字路径优化。

### 4.4 为什么“完整独立文字覆盖层”不直接作为当前首选

- 若不做物理伴生面，而在最终 640×640 合成阶段叠加独立高分辨率文字层，必须处理：
  - 文字绘制后的后续 fill/image/M3G 覆盖擦除；
  - 半透明覆盖时的前后合成顺序；
  - clip/translate/rotate/transform/XOR/混合模式；
  - 文字层自身内存（全屏高分辨率 ARGB 层会再增加大量内存）与合成成本。
- 当前 `nj_text.c` 已把物理文字直接绘入物理 target，且逻辑 1× 画布是 Java 真相；采用“仅对需要高分辨率的内容付费”的思路，更现实的路径是 **A-1（降低高分辨率文字本身成本） + A-2（避免对 3D 重复付 2× 栅格成本）**，而不是新增一层复杂合成层。
- 另外实测 A-both（在 2D fill/image 上也改为逻辑 1× + 整矩形同步）在 PerfStaticText 上 **无收益**：`logs/paced-final-2x_aboth.json` 单核 90 帧 8.944 ms/frame，高于 2× baseline 的 ~8.5ms 量级；原因是整屏/矩形同步需要额外读取逻辑并展开 4× 像素，抵消了跳过直接 2× 绘制的效果，且透明覆盖语义更难。该负结果支持“只对真正的重成本项（文字、3D）优化，并对非文字 2D 保持直接 2× 绘制”。

---

## 5. 方向 C：自研栅格器参数 / hinting

### 5.1 事实与限制

- 字体实现为自研 `src/gfx/nj_ttf.c`：16 sub-scanline 精确面积覆盖率、8bpp AA、非零环绕填充、支持合成粗体/斜体；**无 FreeType、无 TrueType bytecode hinting**。
- TTF 字形按 face 缓存（默认缓存容量 512 glyph slots），同一 scene 重复文字不再走栅格化；上述 0.51% miss 说明本题场景下改栅格参数对性能基本无关。
- 本轮原型参数（`src-c`，`-DNJ_OPT_TTF_GAIN`/`-DNJ_OPT_TTF_THRESHOLD`）：
  - `GAIN=384`（约 1.5× 对比度曲线：`128 + (cov-128)*1.5`，截幅 0..255）；
  - `THRESHOLD=128`（二值化：`cov>=128 ? 255 : 0`）。
- 尝试直接改 `NJ_TTF_SUBSCAN=32` 发现当前固定点垂直采样步长与 16 绑定（`(2*s+1)` 与 `1/32px` 坐标），简单改宏会改变采样几何、结果无效；因此未把该无效结果纳入结论。若未来要评估更高子扫描线，需重做垂直采样公式；从指标方向看增加子扫描线只会平滑边缘，不是提高“实心核心/短 ramp”的手段。

### 5.2 质量指标（Q10 720×720 最近邻离线模拟，MEDIUM 深字浅底 `med_dark`）

数据：`evidence/font-c/metrics.json`；模拟方式与既有 formal 报告一致（1× 320×320 / 2× 640×640 letterbox 输出 → 720×720 GL_NEAREST 映射到同一 540×720 游戏区；ROI 按逻辑坐标换算）。

| 变体 | ink_px | core_frac_ink | mid_frac_ink | mean_cover_ink | grad_rms | edge_ramp_px_mean |
|---|---:|---:|---:|---:|---:|---:|
| 1× base | 1992 | 0.042 | 0.818 | 0.467 | 0.257 | 8.63 |
| 1× gain150 | 1610 | 0.170 | 0.784 | 0.575 | 0.315 | 5.24 |
| 1× thresh128 | 929 | 1.000 | 0.000 | 1.000 | 0.493 | 1.00 |
| 2× base | 1528 | 0.319 | 0.580 | 0.621 | 0.410 | 3.11 |
| 2× gain150 | 1308 | 0.493 | 0.472 | 0.733 | 0.441 | 2.20 |
| 2× thresh128 | 985 | 1.000 | 0.000 | 1.000 | 0.478 | 1.00 |

解释：

- `gain150` 提升核心覆盖率并缩短边缘 ramp，但 ink_px 明显下降（边缘覆盖被削薄），对 SMALL 小字号和细笔画有丢笔/变细风险；1× gain 仍明显低于 2× base（core 0.170 vs 0.319；ramp 5.24 vs 3.11），不能替代 2× 质量。
- `thresh128` 指标极端“硬”，实际是丢失抗锯齿灰阶与细笔画（ink 几乎腰斩），不推荐。
- 运行性能快速对照（paced PerfStaticText）：2× base 约 7.30 ms/frame vs 2× gain150 约 7.55 ms/frame（+3.4%，处于 Host 噪声范围）；符合“只影响缓存未命中”的预期。
- FreeType/hinting：需新增外部依赖、QNX 交叉编译、大小/许可证与字体 hinting table 兼容性验证；且 hinting 主要在 1× 小字号改善笔画对齐，不解决 2.25× 前端放大和 2× 性能失败。当前证据不支持为性能目标引入 FreeType。若未来目标是“降低倍率后用 hinting 保质量”，需要单独做 FreeType/Q10 可行性立项，且必须重新测量视觉与性能。

---

## 6. 方向 B：整体倍率矩阵（整数架构评估）

### 6.1 源码事实

- `nj_port` 的 `render_scale`/`render_ssaa`/`render_subdivide`/`render_fsr2`；`nj_hd_surfaces.c` 的 `hd_bytes(s,k)`、`hd_surface`、`hd_seed`、`hd_present_frame` 等按整数 `k` 分配/展开/解析；`nj_gfx_mirror_context` 返回整数 scale 并把坐标 `*k`；M3G `jr_hd_target` 设置 `hd->hd_scale = m->scale`；`scale=1` 时端口不启用 `display_hd`。
- 目前 `render_quality.scale >= 2` 且整数；1.25/1.5/1.75 不是改一个配置即可得到，需要跨 surface 尺寸/坐标映射/所有 hd_* 图元/M3G/展示路径的系统改造。

### 6.2 本轮实测与未做事项

- 已实测端点（Host paced 60Hz 单核中位数，ms CPU/前端帧）：
  - 1×：Static 2.612、Scroll 2.482、M3GFull 1.773；
  - 2×：Static 8.525、Scroll 8.212、M3GFull 6.856。
- **未实现** 1.25/1.5/1.75 原型；因此没有它们的质量、CPU、M3G、内存或 720×720 输出实测数据，本报告不做倍率插值推算。
- 内存方面：正式固定 2× 已有 Q10 实测 `map_size 119.035→136.324 MB（+17.289）`、`map_phys/shared +6.000 MB`、`map_private +11.289 MB`；4 个 RGB565 纹理 `512×512→1024×1024` 增量与 +6MB 吻合仅为间接证据（`INFERRED`），`GL_MAX_TEXTURE_SIZE` 仍为 `UNKNOWN`。分数倍率的对应内存未实测，不推算。
- 结论：在 A-1/A-2 尚未真机验证前，不建议投入分数倍率大改；若后续 Q10 上 2× 仍无法满足性能且降低倍率成为必要妥协，才建立独立分数倍率原型，并按用户要求完整实测 1.0/1.25/1.5/1.75/2.0 的视觉、CPU、M3G、内存与最终 720×720 输出。

---

## 7. 方向 D：1.0.2 历史显示/字体差异离线分析

### 7.1 离线事实

从 `bb10-mrp/dist/RetroArch-Cascades-1_0_2_10-mrp-java-unsigned.bar`、`...-nano-j2me-unsigned.bar`、`q10-root/downloads/RetroArch-Cascades-1_0_2_97.bar` 解包分析：

- 两个 2026 重打包 1.0.2_10 BAR 的 descriptor 均为 `versionNumber 1.0.2`，内置 Cascades 前端可执行文件 `RetroArch-Cascades`（2,314,331 B），`native/lib` 中带 nano_j2me core；原始 2015 1.0.2_97 BAR 为 `RetroArch-Cascades.so`（522,784 B）旧前端，不含 nano_j2me core。
- 三个 BAR 均未打包任何 `.ttf/.otf` 或 `assets/fonts` 字体文件；1.0.2_10 BAR 的 `system_directory` 指向 `/accounts/1000/removable/sdcard/ROMS/system`（1.0.2_97 为 `/accounts/1000/shared/documents/roms/system`）。现有 O1 设备只读调查记录该 SD system 目录下 `nano_j2me/` 只有存档子目录、没有 `font.ttf`，且 1.0.2 设备配置中 `video_smooth=false`、`video_scale_integer=false`、`video_aspect_ratio=0.75`（在 `aspect_ratio_index=4` 下不参与），与 1.3.6 的最近邻/1:1 路径同属 GL_NEAREST/同 aspect 行为；`custom_viewport_*` 在 index=4 不生效。
- 1.0.2_10 BAR 中 nano core 为 0.5.65（2,904,424 / 2,891,629 B），当前 RC 核心为 0.5.65（2,895,899 B）；O1 已有源码核查确认字体渲染代码相同，差异为构建/字体搜索路径字符串集合（1.0.2 设备旧 core 2,895,867 B，RC 多 `FZPingXYSJW.TTF`、`fonts/font.ttf` 等路径字符串）。因此核心在 1.0.2 的 SD system 目录找不到 `nano_j2me/font.ttf` 时走内置位图字模。
- 同一 1× 320×320 输出离线 720×720 最近邻模拟（`evidence/d102_builtin_vs_ttf_metrics.json`，MEDIUM 深字浅底 `med_dark`）：

| 字体来源 | ink_px | core_frac_ink | mid_frac_ink | mean_cover_ink | grad_rms | edge_ramp_px_mean |
|---|---:|---:|---:|---:|---:|---:|
| TTF (`font.ttf`) | 1992 | 0.042 | 0.818 | 0.467 | 0.257 | 8.63 |
| 内置 2bpp 位图 | 2226 | 0.145 | 0.855 | 0.573 | 0.272 | 6.48 |

内置字模墨迹面积约 +11.7%、满覆盖核心比例约 3.4×、边缘 ramp 更短，且 SMALL/MEDIUM cell 尺寸更大；这与用户观察到的“1.0.2 整体 UI 更大更清楚”一致。

### 7.2 结论

- 1.0.2 的“更清楚/更大”不是更优的 GL 缩放或 viewport 路径，而是**不同前端 + 独立 system 目录无 `font.ttf` 触发内置位图字模**及前端窗口呈现差异的组合；不能把 1.0.2 的显示路径直接移植为 1.3.6 的优化方案。
- 该差异只解释了历史对照，不改变当前 Q10 固定 2× 的字体视觉 PASS 与性能 NOT PASS 结论。

---

## 8. 风险、未验证项与阶段决策

### 8.1 已确认事实 / 推断 / 未知边界

- **FACT**：
  - 正式 2× 实现热点拆分、TTF 缓存命中率、Host 性能变体对照、字节级质量一致性、C 参数指标、1.0.2 BAR/字体资源差异均已实际执行或检查。
  - Host 60Hz paced 固定绘制次数：A-1 在文本夹具显著降低 CPU，A-2 在可见全屏 3D 夹具显著降低 CPU；A-1 质量字节一致；A-2 文字区域不变、3D 边缘像素改变。
- **INFERENCE**：
  - 预计 Q10 上 A-1 会对文本占比高的 XCB 菜单/2D 标题带来 CPU 收益；A-2 会对 3D 占比高的 NFS 3D 带来收益，但幅度和视觉接受度未知。
- **UNKNOWN / NOT TESTED**：
  - Q10 真机 A-1/A-2 的性能、帧率、观感；A-1 在 QNX ARM 上的实际加速比；
  - 固定 2× 的 1024 纹理阶段实测（仍只有间接内存证据，`GL_MAX_TEXTURE_SIZE` 未知）；
  - 分数倍率 1.25/1.5/1.75 的所有实测数据；
  - 透明 3D/精灵覆盖高分辨率文字、旋转、builtin 字体、save-state、非 Java 路径在 A 变体下的行为；
  - A-1 的完整单元测试/回归矩阵（本轮只做 Host 夹具 + 星辰变的字节一致验证）；
  - FreeType 引入的依赖/交叉编译/Q10 效果（未立项、未实现）。

### 8.2 是否值得进入下一阶段

**YES — 建议进入下一阶段（有边界）**：

1. **下一阶段主任务（推荐）**：将 **A-1 快速字形 blit** 作为最小改动候选进入完整 Host 回归（全量 ctest/相关专项 + 多场景像素一致性 + XRGB/fallback/旋转），再申请 Q10 真机 A/B 验收（固定 2× 正式实现 vs A-1）。  
   - 预计收益（Host 筛选）：文本场景 CPU 约 -36%~-50%；  
   - 风险：低-中；不改逻辑语义、无新增内存；  
   - 成功标准（建议）：Host 性能收益保留、像素/回归无差异、Q10 视觉与操作正常且 CPU/帧率改善或不劣化。
2. **可选并行原型**：A-2 M3G 1× 渲染 + 视口同步，仅在团队接受“3D 内容 1× 最近邻放大、文字保持高分辨率”的视觉取舍时继续；需先补齐透明合成/脏区与其余 M3G 子路径，再 Host 回归和 Q10 NFS 3D 实测。预计 Host 合成 3D 场景 CPU 约 -37%，Q10 收益未验证，风险中-高。
3. **暂不进入**：完整独立文字层合成（复杂度过高）、C 的 FreeType/阈值方案（无性能收益/质量风险）、B 的分数倍率重架构（架构改造大且本轮未测量，先看 A-1/A-2 在 Q10 的结果）。

### 8.3 证据索引（均在 `/tmp/opencode/opt-study/`）

- 源码身份与不变性：`evidence/formal-source.sha256`、`evidence/formal-source-now.sha256`
- 基准/对照脚本与夹具：`tools/bench.py`、`tools/bench_paced.py`、`tools/harness_paced.c`、`fixtures/*paced.jar`、`fixtures/m3gfull.jar`、`fixtures/Perf*.java`
- 性能原始结果：`logs/paced-final-{1x,2x,2x_blit,2x_am3g}.json`、`logs/paced-final-2x_aboth.json`、`logs/paced-c-*.json`、`logs/bench-blit2-*.json`
- profiling 原始计数：`evidence/prof_perf_statictext.txt`、`evidence/prof_perf_m3g.txt`、`evidence/prof_star600.txt`、`evidence/prof_m3gfull3.txt`、`evidence/pacedprof_prof.txt`、`evidence/pacedprof_profblit.txt`
- 质量一致性与指标：`evidence/font-c/metrics.json`、`evidence/font-c/*.ppm`、`evidence/m3gfull-clean-vs-am3g.json`、`evidence/m3gfull-{clean,am3g}.ppm`、`evidence/d102_builtin_vs_ttf_metrics.json`
- 1.0.2 离线 BAR 解包：`d102/`；参考文档（只读）：`ra136-adapt/JAVA-FONT-ROOT-CAUSE.md`、`ra136-adapt/logs/P2-20261210/O1-JAVA-FONT-20261210.md`
- 正式基线证据（未改动）：`ra136-adapt/JAVA-FONT-HD-IMPLEMENTATION-REPORT.md`、`ra136-adapt/JAVA-FONT-HD-DESIGN-FREEZE.md`、`/tmp/opencode/q10-hd-verify/evidence/`
