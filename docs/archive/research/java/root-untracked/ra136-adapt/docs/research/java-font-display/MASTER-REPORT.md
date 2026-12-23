# Java 字体清晰度研究总报告

日期：2026-12-21  
范围：BB10 RetroArch 1.3.6.3-ES2 + `nano_j2me`（J2ME）字体清晰度、固定 2× 显示链、A-1 / `may_alias` 优化、Q10 验证与 Stage C 显示架构研究。  
状态：**研究归档完成；D4 Java 字体清晰度项目 COMPLETED（Q10 指定样本 PASSED；源码已存在于 nano-j2me `bb10`，无需再次合入）；不修改正式源码/冻结基线；不再开展技术实验；Q10 当前未授权访问；BAR/Git 发布未授权。**

本报告是 `ra136-adapt/docs/research/java-font-display/` 的入口总结。阶段原始报告按原文归档在同目录，证据摘要和校验清单在 `evidence/`。项目唯一权威状态文件是仓库根目录的 [`PROJECT-STATE.md`](../../../../PROJECT-STATE.md)。

证据标签约定：

- `[Q10真机]`：在 Q10 设备上实际采集/观察得到的结果。
- `[Host实跑]`：Linux Host 上独立副本/夹具实际运行的数据；不换算为 Q10 结论。
- `[QEMU离线]`：目标架构 QNX 编译产物在 QEMU 上的相对基准；不是 Q10 硬件计时。
- `[静态源码]`：源码、二进制反汇编、配置或文件哈希检查。
- `[架构推断]`：由已确认事实推导的架构判断，尚无原型或真机验证。
- `[未验证]`：当前证据不足或未授权执行。

---

## 0. 核心结论

1. **`[Q10真机][Host实跑]` 原始 1× 版本性能更适合 Q10。** Q10 XCB 场景下原始核心占用约 **69%** 单核 CPU；固定 2× 核心约 **102%** 单核 CPU。Host 诊断对照中固定 2× 约为 1× 的 **2.9–3.9× CPU**。
2. **`[Q10真机][Host实跑]` 固定 2× 已证明能够改善字体清晰度，但全画面双份绘制造成显著性能代价。** Q10 肉眼观察 XCB 字体“比之前清晰很多”；Host 指标显示 MEDIUM 满覆盖核心比例由 `0.0422` 提升到 `0.3187`，边缘 ramp 由 `8.63px` 降至 `3.11px`。但每个绘制操作在逻辑 1× 与物理 2× 两份表面重复执行，才是成本主因，而非仅仅输出转换。
3. **当前不应继续追求固定 2× 的局部性能优化。** A-1 字形优化、`may_alias` 代码生成优化和 C1 输出链优化均已冻结，不再重新打开或围绕固定 2× 做局部打磨；固定 2× + A-1 仅保留为清晰度参考。
4. **下一步方向是有限范围的原生 1× 字体栅格化研究，以及补充真实游戏样本的有序分层合成可行性统计。** 任何清晰度改进若要求整个游戏持续增加大量绘制工作，不得直接进入默认方案；有序文字 Overlay 必须先解决绘制顺序、裁剪、alpha、遮挡、M3G 和 `getRGB`/存档语义，不能采用“最终把全部文字叠到最上层”的简单方案。
5. **`[静态源码][Q10真机历史记录]` D4 Java 字体清晰度项目已完成并关闭。** D4 采用 opt-in 125% 线性覆盖率增益（`cov = (cov * 5u + 2u) / 4u`，仅对 `0 < cov < 255` 生效并截断到 255，不改变 glyph box/advance/metrics），仅由 MIDP TTF fontset 启用，原始 `nj_ttf` API 默认关闭。D4 已通过 Q10 指定样本验收；源码效果已存在于 nano-j2me 正式 `bb10` 分支，对应源码引入提交为 `915cc86e2d5854f35c0fd10d5191f8d76959bc86`，三个源码文件与 D4 版本逐字节一致，无需再次 cherry-pick/merge。根仓库提交 `f57df27c84790ae5549d3261978eb840b185118a` 是包含嵌套源码与文档/证据的混合提交，不是 nano-j2me 提交，不得整体移植。该结论来自既有验收记录和静态 Git/源码核验，不代表本轮重新构建或重新执行 Q10 验收；未执行 `fetch`，不声称服务器远程分支已核实同步。

---

## 1. 项目目标及硬件背景

目标：在 Q10 的性能预算内改善 Java（J2ME）游戏字体可读性，同时保持：

- 240×320 逻辑画布、MIDP 字体度量/布局/坐标、存档格式与 Java 语义不变；
- 完整画面正确性（2D、图片、透明、LCDUI、Canvas/GameCanvas、M3G、视频 overlay、裁剪、旋转/letterbox）；
- 不触碰冻结的 RC/基线、正式配置和生产核心，除非获得单独授权。

硬件与显示背景 `[静态源码][既有项目记录]`：

| 项目 | 值 |
|---|---|
| 设备 | BlackBerry Q10 |
| 面板原生分辨率 | 720×720 |
| Java 逻辑画布 | 240×320（RGB565） |
| 原始核心输出 | 不缩放 1:1 拷入 320×320 letterbox（左右各 40px 黑边），游戏区 540×720 |
| RetroArch 前端 | 1.3.6.3-ES2；GLES2/EGL，单 pass stock GLSL，无 FBO/mipmap |
| 前端过滤 | `video_smooth=false` → `GL_NEAREST`；`aspect_ratio_index=4`（1:1 viewport） |
| 前端缩放 | 320×320 → 720×720，**2.25× 最近邻**（240 个 2px run + 80 个 3px run） |

`SCREEN_PROPERTY_DPI` 真机返回值仍为 `[未验证]`；项目源码 fallback 为 345，仅用于离线毫米换算，不影响像素级结论。

---

## 2. 原始显示链和字体模糊根因

详细报告见 [`JAVA-FONT-ROOT-CAUSE.md`](../../../JAVA-FONT-ROOT-CAUSE.md)、[`JAVA-FONT-FIX-PLAN.md`](../../../JAVA-FONT-FIX-PLAN.md) 和 [`JAVA-VS-MRP-FONT-PIPELINE.md`](../../../JAVA-VS-MRP-FONT-PIPELINE.md)。

### 2.1 实际路径 `[静态源码][Host实跑]`

```text
J2ME 240x320 软件画布（RGB565，软件逐像素混合字形）
  -> nano_j2me letterbox 1:1 拷贝到 320x320
  -> RetroArch GLES2 单 pass，GL_NEAREST 2.25x 放大
  -> Q10 720x720 面板
```

- 默认 TTF 资源：`system/nano_j2me/font.ttf`，设备文件 7,673,868 B / cksum `545619318`，与 `MHeiM.ttf` 字节相同。
- 自研 `nj_ttf.c`：16 条子扫描线面积覆盖率、8bpp 抗锯齿、**无 FreeType、无 TrueType hinting**。`em_for_box()` 拟合得到 SMALL / MEDIUM / LARGE 的 em 为 **10 / 12 / 16 px**。
- TTF 字形按 face 缓存（默认 512 槽）；缓存只影响命中/重建，不改变字形尺寸和清晰度。
- 核心没有字形纹理/图集/GPU 字形上传；整帧作为 512×512 GL 纹理上传后由前端放大。

### 2.2 根因

1. **主因：低分辨率源画布上的 AA 覆盖率不足。** `[Host实跑]` FontMatrix MEDIUM（深字浅底）在 Q10 720×720 最近邻模拟下：满覆盖核心 `core_frac_ink=0.0422`、平均覆盖率 `0.4671`、边缘 ramp `8.63px`、梯度 RMS `0.2572`；SMALL 更差（`core=0.003`，`ramp=9.29px`）。真实游戏《星辰变-四九天劫》第 600 帧（SMALL，em=10）`core=0.000`、`mean=0.3841`、`ramp=8.94px`，最亮只有 222/255。
2. **次因：2.25× 非整数最近邻放大已有软边。** 1px 半透明边被放大为 2~3px 物理灰边；竖笔画宽度随 x 相位在 2/3px 间交替。
3. **已排除：** 前端线性过滤（改 `GL_LINEAR` 后更差：MEDIUM `core 0.042→0.002`、`ramp 8.63→13.12px`）、二次缩放/multi-pass/FBO、UV 半像素偏移、mipmap、字体缓存容量、RGB565 量化作为主因（仅轻微次因）。
4. **O1 历史解释修正：** 旧结论“切 builtin 无可见变化”不可作为字体资源无差异的证据。RetroArch 1.3.6 读取 `data/core.dat`，核心 legacy `SET_VARIABLES` 字符串格式与前端解析器不匹配，修改 `retroarch-core-options.cfg` 可能未真正进入 `GET_VARIABLE`；离线直接传 `builtin` 时画面与 TTF 逐像素不同。新解释不改变既有 RC 无回归/无需重编的归档状态。

### 2.3 MRP / RetroArch 1.0.2 对照

- **MRP/VMRP** `[静态源码][Host实跑]`：guest 240×320；系统文本使用 `gb16.uc2` **16×16 1bpp** 位图，逐位 `_DrawPoint` 写入，无抗锯齿、无缩放；QNX core 仅做 1:1 letterbox 到 320×320；前端仍是同一条 320×320→720×720 `GL_NEAREST` 路径。MRP 指标 `core=1.0 / mid=0 / ramp=1.0`。证明清晰差异来自**源字形**而不是前端缩放；但改成 1bpp/固定字格会改变 Java `charWidth/stringWidth`、字形尺寸和布局，不能直接替代 TTF 方案。
- **RetroArch 1.0.2** `[静态源码][Host实跑]`：1.0.2_10 BAR 不带 TTF，SD system 目录无 `font.ttf`，核心回退内置 **2bpp 位图**；同显示链路下内置 MEDIUM `core=0.145`、`mean=0.573`、`ramp=6.48px`，墨迹面积约 +11.7%、满覆盖核心约 3.4×。1.0.2 的“更大更清楚”不是更优缩放路径。
- 内置 1bpp mono 参考 `core=1.0 / ramp=1.0`，但会损失抗锯齿和细笔画；2bpp AA 仍软，且内置字体在 scale=3 HD 路径存在 `glyph_filter_weight` 混合缺陷，不是当前 TTF 默认路径的直接修复。

---

## 3. 固定 2× 设计、实现与真机清晰度验证

详见 [`JAVA-FONT-HD-DESIGN-FREEZE.md`](../../../JAVA-FONT-HD-DESIGN-FREEZE.md)、[`JAVA-FONT-HD-PREIMPLEMENTATION-AUDIT.md`](../../../JAVA-FONT-HD-PREIMPLEMENTATION-AUDIT.md)、[`JAVA-FONT-HD-IMPLEMENTATION-REPORT.md`](../../../JAVA-FONT-HD-IMPLEMENTATION-REPORT.md)、[`JAVA-FONT-HD-STATIC-REVIEW.md`](../../../JAVA-FONT-HD-STATIC-REVIEW.md)。

### 3.1 设计冻结与实现范围 `[静态源码]`

- 仅修改 `nano-j2me` 核心的 `src/port/libretro/nj_port_libretro.c`（测试同步更新 `tests/test_libretro_frontend.c`），不改 GFX/文字/M3G 核心。
- 固定 `HD_SCALE=2`，`render_scale=2`；不新增用户选项。
- 逻辑 `back/front` 仍为 240×320；新增物理 2× ARGB8888 镜像面（屏幕/可变图像）和输出中转 `hd_front`；输出固定 640×640（letterbox 游戏区 480×640 居中，左右 80px 黑边），会话内几何不变。
- `display_hd` 接收物理镜像，按 rotation 1:1 写 `hd_front`，同时 `lr_blit` 更新逻辑 `front` 以保持存档语义；`display_present` 保留为降级兜底，从逻辑 `back` 做 2× 最近邻重建，输出几何不变。
- `retro_run()` 在锁内拷贝 `hd_front` 到前端快照 `send`；`lr_apply_state()` 从恢复后的逻辑 `back` 重建 HD 帧；`lr_pointer_map()` 按 k=2 映射并保持 letterbox 偏移；释放路径清理 `hd_front`。
- 正式实现性能优化：移除 HD 路径逐像素 `memcpy`/helper，改成行/列直接 typed pointer，RGB565 双像素 64-bit 打包，rotation 0/90/180/270 分支直接写。

### 3.2 Host 离线回归 `[Host实跑]`

- 逻辑 240×320 帧与基线逐字节一致：FontMatrix、TextDemo、TransformFontDemo、M3GStill、PerfStaticText、PerfM3G、《星辰变》（7/7，`diff_px=0`）。
- 几何矩阵：4 screen × 4 rotation × 2 letterbox = **32/32**（使用 `LoopDemo` 严格 bbox）；XRGB8888 4bpp 矩阵 **16/16**。
- Pointer：147,968 个归一化样本 **0 mismatch**；降级故障注入 RGB565/XRGB × 4 rotation **8/8** 输出 640×640 且与 baseline 2× nearest 一致。
- `test_libretro_frontend` 默认 45 checks PASS；`--cycle` 83 checks PASS；`--pixel-format xrgb8888` 45 checks PASS；`check_libretro_frontend.sh` 20/20 PASS；`check_libretro_fonts.sh` PASS。
- 全量 Host CTest：165 tests，**158 passed / 4 skipped / 3 failed**；3 个失败为既有环境/文档问题（`test_input_effect`、`test_key_codes`、`check_libretro_option_docs`），与补丁无关。
- 静态审查结论：两轮后 **APPROVE WITH COMMENTS**（无 Blocker/Major）。

### 3.3 字体清晰度指标 `[Host实跑]`

正式核心 640×640 输出经 Q10 720×720 几何（1.125× 最近邻）模拟：

| 指标 | 当前 1× TTF | 固定 2× 正式实现 | 冻结阈值 | 结论 |
|---|---:|---:|---:|---|
| FontMatrix MEDIUM `core_frac_ink` | 0.0422 | **0.3187** | ≥0.25 | PASS |
| MEDIUM `mean_cover_ink` | 0.4671 | **0.6211** | ≥0.58 | PASS |
| MEDIUM `edge_ramp_px_mean` | 8.63 | **3.11** | ≤4.0 | PASS |
| MEDIUM `grad_rms` | 0.2572 | **0.4099** | ≥0.35 | PASS |
| FontMatrix SMALL `core_frac_ink` | 0.003 | **0.1747** | ≥0.12 | PASS |
| SMALL `mean_cover_ink` | 0.422 | **0.5639** | ≥0.52 | PASS |
| SMALL `edge_ramp_px_mean` | 9.29 | **3.88** | ≤5.0 | PASS |
| SMALL `grad_rms` | 0.220 | **0.3667** | ≥0.30 | PASS |
| 《星辰变》600f `core_frac_ink` | 0.000 | **0.2239** | ≥0.15 | PASS |
| 《星辰变》`mean_cover_ink` | 0.3841 | **0.5555** | ≥0.50 | PASS |
| 《星辰变》`edge_ramp_px_mean` | 8.94 | **3.27** | ≤4.5 | PASS |

### 3.4 Q10 真机清晰度验证 `[Q10真机]`

- 固定 2× 核心（SHA256 `3446b6b0…`，cksum `1488067707 / 2,895,995 B`）在 Q10 临时部署验证；XCB 菜单 720×720 截图游戏区正确位于 540×720 居中区域，EGL 重建后正常渲染，无 GL 错误记录。
- 用户观察：XCB 菜单“**肉眼观感字体比之前清晰很多**”。记录见 [`evidence/q10-hd-observations-and-summary.txt`](evidence/q10-hd-observations-and-summary.txt)。
- 结论：**固定 2× 真机字体视觉 PASS**。
- 同轮记录明确未覆盖：触摸 pointer 等价性、四方向 rotation、RetroArch 存档回环、字体 fallback、非 Java 核心回归 smoke（Host 已覆盖后者部分矩阵）；这些属于 `[未验证]`。
- 内存：HD 进程 `map_size=136.324 MB` vs 基线干净采样 `119.035 MB`（**+17.289 MB**）、`map_phys/shared +6.000 MB`、`map_private +11.289 MB`；4 个 RGB565 纹理 `512×512→1024×1024` 与 +6 MB 吻合是间接推断，`GL_MAX_TEXTURE_SIZE` 真机值 `[未验证]`。

---

## 4. 原始 1× 与固定 2× 的 Q10 性能对照

### 4.1 Q10 真机 `[Q10真机]`

| 场景 | 原始 1× 核心 | 固定 2× 核心 | 结果 |
|---|---:|---:|---|
| XCB 菜单 30s 单核 CPU 采样 | 约 **69%**（30s 内进程 CPU 增量 20.760s） | 约 **102%**（32s 内 32.789s） | 固定 2× 明显增加 CPU，接近/达到单核饱和 |
| NFS 3D | 用户观察“也卡顿”；进程约 90–93% 单核 | 用户观察“已进入但明显卡顿”；进程约 99.7% 单核 | 固定 2× 3D 性能 **NOT PASS**；原核心亦有卡顿 |
| XCB 视觉 | 基线 | 用户确认明显更清晰 | 固定 2× 视觉改善成立 |

证据：[`q10-hd-xcb-baseline-cpu.txt`](evidence/q10-hd-xcb-baseline-cpu.txt)、[`q10-hd-xcb-hd-cpu.txt`](evidence/q10-hd-xcb-hd-cpu.txt)、[`q10-hd-nfs-baseline-cpu.txt`](evidence/q10-hd-nfs-baseline-cpu.txt)、[`q10-hd-nfs-hd-cpu-20s.txt`](evidence/q10-hd-nfs-hd-cpu-20s.txt)、[`q10-hd-observations-and-summary.txt`](evidence/q10-hd-observations-and-summary.txt)。

### 4.2 Host 对照与成本量级 `[Host实跑]`

- 正式实现相对原始 1× 基线：5 类场景 Host CPU 约 **3.01–3.49×**（`JAVA-FONT-HD-IMPLEMENTATION-REPORT.md`）。
- `OPT-STUDY` 端点：Static `2.612→8.525 ms/frame`（3.26×）、Scroll `2.482→8.212`（3.31×）、M3GFull `1.773→6.856`（3.87×）。
- Stage C 诊断 1×（仅把 `LR_HD_SCALE` 改为 1 的测量变体，不是生产替代方案）：Static `1.70 vs 5.00`（~2.9×）、Scroll `1.56 vs 5.38`（~3.4×）、M3GFull `1.63 vs 6.40`（~3.9×）、星辰变 `1.05 vs 3.09`（~2.9×）。
- 关键结论：固定 2× 的成本主要不是最后一次 RGB565 转换或 `send` 拷贝，而是**逻辑 1× 与物理 2× 的重复绘制**；因此仅优化输出链不能恢复大部分成本。

---

## 5. A-1 优化及 Stage B 真机验证

详见 [`A1-OFFLINE-VALIDATION.md`](A1-OFFLINE-VALIDATION.md)、[`A1-HOTSPOT-ATTRIBUTION-REPORT.md`](A1-HOTSPOT-ATTRIBUTION-REPORT.md)、[`QNX-CANDIDATE-BUILD-REPORT.md`](QNX-CANDIDATE-BUILD-REPORT.md)、[`STAGE-B-Q10-VALIDATION.md`](STAGE-B-Q10-VALIDATION.md)。

### 5.1 实现 `[静态源码]`

A-1 相对固定 2× 基线只修改 3 个文件：

- `include/nj2me/nj_gfx.h`：声明 `nj_gfx_blit_coverage_glyph_fast()`；
- `src/gfx/nj_gfx.c`：新增 8bpp coverage 字形直接 blit 快速路径；
- `src/gfx/nj_text.c`：`blit_glyph()` 在 `coverage==1` 时尝试快速路径，返回 0 回退原逐像素路径。

快速路径仅适用于 ARGB8888、bpp=4、无 mirror、非 XOR、`NJ_BLEND_SRC_OVER`；一次计算 clip/translate，按行直接写像素，不引入持久状态或新分配。候选补丁 SHA256 `63a168df…c33911`。

### 5.2 Host 验证与收益 `[Host实跑]`

- **69/69 逐字节一致**（FontMatrix、TextDemo、TransformFontDemo、M3GStill、M3GFullPaced、A1Stress 5/15/30/60、A1GameCanvas、A1Lcdui、PerfStaticText/Scroll、星辰变、RGB565 32 组几何、XRGB8888 16 组、builtin/缺失字体回退）。
- 完整 CTest：212 tests，202 pass / 4 skip / 6 fail；6 项失败在固定 2× baseline 上同样失败且输出一致，无新增失败。
- Host 性能：文本场景 CPU 约 **-36%**（Static 8.622→5.507、Scroll 8.188→5.264 ms/frame）；配对比值 0.591/0.557；非文字场景无显著回退，RSS 无新增。
- Hotspot 归因：coverage-glyph blit 时间下降约 **59%–62%**（Static 5.35→2.05 ms/frame，-61.7%；Scroll 5.25→2.14 ms/frame，-59.3%）；TTF 缓存命中约 100%，稳态栅格化时间接近 0；剩余固定 2× 成本主要是 HD present（~1.2 ms/frame）与其他 VM 工作。

### 5.3 Stage B Q10 真机 `[Q10真机]`

| 项目 | 结果 |
|---|---|
| PerfStaticText 图像 | **EXACT MATCH**（逐像素一致） |
| XCB 菜单 | **SMALL DIFFERENCE / UNRESOLVED**，约 **0.8314% 像素差异**，不宣称是动画/光标导致 |
| Q10 CPU | **无可测量整体改善，也无明确回退**；测试场景均约 97–103% 单核 |
| 内存 | 未观察到显著增加；星辰变单轮 +1.44 MB 不能确立为稳定增加 |
| NFS 3D | **NOT TESTED**（用户取消，不是 A-1 失败） |
| 设备恢复/清理 | **PASS**；原核心、4 个配置、`content_history.lpl` 校验恢复 |
| 正式合入/发布 | **未授权** |

边界：Host 36%–50% 的收益不能推广到 Q10；Q10 单核饱和可能掩盖 A-1 的字形收益，也可能被 QNX 代码生成和前端成本抵消，详见第 6/7 节。A-1 状态：**字体效果已验证；Q10 整体性能收益未证明；冻结**。

---

## 6. QNX `may_alias` 代码生成实验

详见 [`A1-QNX-CODEGEN-EXPERIMENT-REPORT.md`](A1-QNX-CODEGEN-EXPERIMENT-REPORT.md)、[`OFFLINE-RESULT-FREEZE.md`](OFFLINE-RESULT-FREEZE.md)、[`evidence/exp-mayalias.patch`](evidence/exp-mayalias.patch)、[`evidence/artifacts.sha256`](evidence/artifacts.sha256)。

### 6.1 位置与改动 `[静态源码]`

- A-1 快速函数实际位于 **`src/gfx/nj_gfx.c`**（`nj_gfx_blit_coverage_glyph_fast`），由 **`src/gfx/nj_text.c::blit_glyph()`** 调用；不在 `nj_port_libretro.c`。
- `exp-mayalias.patch`（SHA256 `d65ff11a…c16ef`）仅修改同一 `src/gfx/nj_gfx.c` 快速函数：增加 `typedef nj_u4 nj_gfx_alias_u4 __attribute__((__may_alias__))`，并新增运行时 `pixels`/`stride` 4 字节对齐检查；不满足即返回 0 回退通用 coverage 路径。
- QNX GCC 4.6.3 Thumb-2 原实现：快速函数大小 `0x408`，部分覆盖像素路径每像素 **2 次 `blx memcpy@plt`**，不透明写路径 **1 次**。
- 实验实现：函数大小 `0x3fc`，**0 次 `bl`/`blx`**；不透明路径单条 `str.w`，半透明路径 `ldr.w` + 乘除/混合 + `str.w`。动态符号集合不变，无新外部依赖。

### 6.2 一致性与回归 `[Host实跑]`

- Host 原 A-1 重建 vs exp：**69/69 逐字节一致**。
- 对齐/别名/回退专项测试：对齐 ARGB8888 走快速路径；未对齐 base（+1/+2/+3）、stride 不满足、RGB565 均返回 0 且不改表面；ASan+UBSan 通过。
- 相关 CTest 5/5 通过（`test_clip`、`test_gfx`、`test_hd_surfaces`、`test_font_coverage`、`test_hd_font`）。

### 6.3 QEMU 目标架构离线基准 `[QEMU离线]`

使用 QNX GCC 4.6.3 + 真实 QNX libc `memcpy.o`，ARMv7 Thumb-2 最小可执行程序，`qemu-arm-static -cpu cortex-a9`（及 A15 一致性）：

| 模式 | orig A-1（QNX memcpy） | exp 显式 32-bit | 加速比 |
|---|---:|---:|---:|
| mixed, sa=255 | 1.2428 s | 0.3349 s | **3.71×** |
| all partial, sa=255 | 1.1872 s | 0.3272 s | **3.63×** |
| opaque, sa=255 | 1.4425 s | 0.2833 s | **5.09×** |
| sparse, sa=255 | 0.5151 s | 0.2245 s | **2.29×** |
| mixed, sa=128 | 1.7958 s | 0.5951 s | **3.02×** |

Cortex-A15 3 组一致性运行同排序（3.68×/3.64×/5.16×/2.29×/3.03×）。所有模式输出 FNV 校验和一致。

**边界：** 这是目标编译器/ISA 的离线代码生成证据，不代表 Q10 真机同样加速；QEMU 不模拟 Q10 缓存/内存带宽、GLES/EGL 前端或实际帧率。

### 6.4 冻结产物身份

- 固定 2× 基线核心：SHA256 `3446b6b0aa97b62a2736b6272935e423acaa45297349f249997630d6092170f0`
- 冻结 A-1 候选：SHA256 `a38223ff09f9597a527fdc9c80930d8768ea5645f41ce32fdb1371b4e4183ac7`
- 原 A-1 重建：SHA256 `ea1d2450fe2181ce182c025fa1a8baa747f671fc2a8164bb7d370232df21388b`
- exp `may_alias`：SHA256 `6e65fdc9cba92fe66e3a193548fa448ac765c85f01967a5e3cb5b1284ad6bcf7`
- 状态：**QNX 离线代码生成改善已验证；Q10 改善未证明；冻结**。

---

## 7. Q10 最小化 profiling 结果及证据边界

详见 [`Q10-PROFILING-REPORT.md`](Q10-PROFILING-REPORT.md)、[`FINAL-RESULTS-FREEZE.md`](FINAL-RESULTS-FREEZE.md)、[`evidence/q10-profile-analysis.json`](evidence/q10-profile-analysis.json)、[`evidence/q10-device-backup-sha256.txt`](evidence/q10-device-backup-sha256.txt)。

### 7.1 运行与数据 `[Q10真机]`

- Baseline：冻结 A-1 代码 + `NJ_LIBRETRO_PROFILE_TIMING=ON` 独立 QNX 诊断构建，`cksum 2060030441 / 2,913,047 B`，SHA256 `1957ce4b…6008`。
- Candidate：仅应用 `exp-mayalias.patch`，`cksum 3999708772 / 2,913,063 B`，SHA256 `fe9e3362…9de`。
- 同一 Q10 / 配置 / 内容（PerfStaticTextpaced）/ 启动路径；各 1 次新鲜运行，5s 预热 + 约 30s 稳态窗口；profile 日志有效，核心 cksum 与 `/proc/PID/pmap` 加载路径在边界核对。
- 两版都处于 VM 线程持续约 95% busy、进程 CPU 接近单核饱和；`present/blit` 在固定 2× HD 路径未计数，显示 `0.00ms x0`；`video` 是 libretro callback 墙钟时间，不是字形函数耗时；没有 coverage-glyph 独立计时。

### 7.2 结果

| 指标 | Baseline | Candidate | 变化 |
|---|---:|---:|---:|
| 规定窗口 vm ms/frame | 40.200 | 37.400 | -7.0% |
| 规定窗口 vm ms/s | 1007.5 | 1003.6 | -0.4% |
| 规定窗口 video ms/s | 884.2 | 887.2 | +0.3% |
| 规定窗口 run ms/call | 15.9 | 16.0 | +0.6% |
| 时间对齐窗口 vm ms/frame | 38.150 | 37.400 | -2.0% |
| 时间对齐窗口 vm ms/s | 1008.825 | 1003.0 | -0.6% |
| 时间对齐窗口 video ms/s | 884.45 | 887.5 | +0.3% |
| 时间对齐窗口 run ms/call | 16.0 | 16.0 | 0.0% |
| 进程 CPU（ΔCPU/wall） | 104.0% | 100.4% | 单核饱和，无可靠改善 |
| present / blit | 0.00ms ×0 | 0.00ms ×0 | 未有效测量 |

### 7.3 结论与证据边界 `[Q10真机]`

- **不能证明 Q10 性能改善，也不能证明优化无效。** 差异位于单轮噪声与 elapsed-time drift 范围内；`vm ms/frame` 表面 -7.0% 在时间对齐后缩至 -2.0%，`vm ms/s` 仅 -0.4% 至 -0.6%，`video ms/s` +0.3%，`run` 不变。
- 字形快速路径影响为 **INDIRECT**，核心 video 与进程 CPU 影响为 **INCONCLUSIVE**；未观察到明确回退或内存异常。
- 设备核心、4 个配置、`content_history.lpl` 均恢复并校验通过；诊断临时文件清理；无 RetroArch 进程残留，SSH/RPC 断开。仅剩导航器 stale last-window/未锁屏的显示状态，按 Home/锁屏即可，不影响核心/配置恢复。
- 若未来另行授权，最有价值的下一步是诊断-only build 直接计时 `nj_gfx_blit_coverage_glyph_fast()` 并关联 `nj_text.c` 调用数，而不是继续从整个 `video` callback 推断。**当前不再申请/执行、冻结。**

---

## 8. Stage C 固定 2× 成本拆分

详见 [`STAGE-C-DISPLAY-CHAIN-REPORT.md`](STAGE-C-DISPLAY-CHAIN-REPORT.md)、[`evidence/stage-c-stage-breakdown.json`](evidence/stage-c-stage-breakdown.json)、[`evidence/stage-c-host-stage-matrix.json`](evidence/stage-c-host-stage-matrix.json)、[`evidence/stage-c-host1x-summary.json`](evidence/stage-c-host1x-summary.json)。

### 8.1 固定 2× 显示链 `[静态源码]`

```text
VM thread:
  nj_midp_hd_present -> lr_display_hd()
    1. memset(hd_front, 0, 640*640*2 = 819,200 B)
    2. 转换 480*640 ARGB8888 物理镜像 -> 640*640 RGB565
    3. lr_blit() 把逻辑 back -> front（240*320*4 = 307,200 B，存档兼容）
    4. posted++

Frontend thread (retro_run):
  5. memcpy(send, hd_front, 819,200 B)
  6. video_cb(send, 640, 640, 1280) -> RetroArch GLES2/EGL -> 720*720
```

同时绘制层对每个操作执行逻辑 1× 和物理 2× 两份；文字调用 2× TTF + 1× 逻辑 glyph；M3G 逻辑/物理两条 walk；图片/图元也通过 mirror。`present_canvas_direct` 被 `hd_present_any_surface=0` 关闭。

### 8.2 Host 阶段占比 `[Host实跑]`

固定 2× + 冻结 A-1，300 帧，两次运行，百分比相对同一报告 VM-thread CPU：

| 场景 | fast glyph % VM | blit_glyph % VM | HD present % VM | clear % HD | convert % HD | lr_blit % HD | send % VM | 原始中位数 fast/HD/send (ms/frame) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| PerfStaticText | 42.1% | 43.6% | 24.2% | 9.6% | **86.2%** | 4.0% | 6.1% | 1.79 / 1.03 / 0.26 |
| PerfScrollText | 41.8% | 43.4% | 24.6% | 9.6% | **86.5%** | 4.0% | 6.2% | 2.02 / 1.19 / 0.30 |
| PerfM3Gpaced | 2.3% | 2.4% | 36.1% | 9.7% | **86.1%** | 4.2% | 9.1% | 0.06 / 0.94 / 0.23 |
| M3GFullPaced | 1.6% | 1.6% | 19.6% | 9.9% | **86.1%** | 3.9% | 5.0% | 0.10 / 1.25 / 0.32 |
| 星辰变 sample | 0% | 0% | 39.2% | 9.6% | **86.5%** | 3.8% | 9.7% | 0 / 1.23 / 0.30 |

- HD present 约 **20–39% VM CPU**，其内部 **ARGB→RGB565 转换 ~86%**、全屏清屏 ~10%、`lr_blit` ~4%。
- `send` 额外约 **0.23–0.32 ms/frame**（约 5–10% VM 工作）。
- 固定 2× 诊断 1× 对照（仅 `LR_HD_SCALE=1`，非生产替代）：静态/滚动 glyph 调用率约 14.5k/s vs 固定 2× 约 29k/s，验证了每字符同时绘制 2× 与 1× 两份。

### 8.3 结论

输出链全清、转换、逻辑拷贝和 `send` 只是固定 2× 成本的一部分；**逻辑 1× 与物理 2× 的重复绘制才是总量 2.9–3.9× 的主因**。因此停止固定 2× 局部输出优化，不把 C1 作为默认方案。

---

## 9. 零拷贝 framebuffer 核查

详见 [`STAGE-C-FOLLOWUP-RA-FRAMEBUFFER-COMPOSITION.md`](STAGE-C-FOLLOWUP-RA-FRAMEBUFFER-COMPOSITION.md)、[`evidence/ra-software-framebuffer-check.txt`](evidence/ra-software-framebuffer-check.txt)。

### 9.1 Q10 RetroArch 1.3.6.3 不支持软件 framebuffer `[静态源码][Q10真机二进制核查]`

- 设备二进制与 `baseline-20261207/RetroArch-1.3.6.3-ES2` 完全一致：SHA256 `82571bfd2157c3d3f09a02b77d8fe139e7dc4894bed3112260c5cf0381ced94c`，cksum `3321294276 / 1,841,654 B`。
- `libretro.h` 定义了 `RETRO_ENVIRONMENT_GET_CURRENT_SOFTWARE_FRAMEBUFFER (40|EXPERIMENTAL) = 0x10028`，但 `dynamic.c:1624` 只调用 `video_driver_get_current_software_framebuffer()`；该函数检查 `video_driver_poke->get_current_software_framebuffer`，无实现即返回 false。
- 所有 video driver 源码（GL/SDL/Vulkan/QNX 等）均无该 hook 实现；GL poke 表 `0x18599c` 大小 `0x4c`，offset `+0x44`/`+0x48` 均为 `0x00000000`；二进制 `video_driver_get_current_software_framebuffer`（`0x29718`）加载 `[poke+0x44]`，为 0 返回 0。
- 因此 Q10 上该调用**恒返回 false**，当前软件 framebuffer 零拷贝路线 **BLOCKED**；核心必须保留自己的 `send` 缓冲。

### 9.2 其他边界 `[静态源码][架构推断]`

- QNX 核心 `NJ_BUILD_LIBRETRO_HW=OFF`，未启用 libretro HW render/FBO 路径；GLES2/FBO 硬件合成尚属架构选项，未实现。
- 即使未来前端支持 framebuffer，也主要只能消除 `hd_front→send` 的 0.26–0.32 ms/frame 拷贝及可能的中转分配，**不会消除 2× 物理镜像绘制**或 ARGB→RGB565 转换（除非格式/stride 允许直接 ARGB 且前端支持）。
- 前端 buffer 仅在 `retro_run()` 期间有效，而 VM 在独立线程/锁下产生帧；直接写前端 buffer 需重构同步与快照，不能简单取一次指针交给 VM。

---

## 10. C1 输出链原型及有限收益

详见 [`STAGE-C-C1-C2-REPORT.md`](STAGE-C-C1-C2-REPORT.md)、[`evidence/c1.patch`](evidence/c1.patch)、[`evidence/c1-perf.json`](evidence/c1-perf.json)、[`evidence/c1-byte-identity-vs-frozen-a1.json`](evidence/c1-byte-identity-vs-frozen-a1.json)。

独立副本 `/tmp/opencode/stage-c-c1/` 中原型改动：

1. `retro_run()` 用 `send`/`hd_front` 双缓冲指针交换，替代每帧 640×640（819,200 B）`memcpy`。
2. `lr_display_hd()` 移除每帧全屏 `memset`；两个输出缓冲由 `calloc` 零初始化，中心 480×640 游戏区每帧完整覆盖，左右黑边保持零；恢复/fallback 路径保留全清。
3. `lr_display_hd()` 移除每帧逻辑 `back→front` 的 `lr_blit()`；`lr_pack_state()` 序列化前按需刷新逻辑 `front`（非 HD 的 `lr_display_present()` 仍正常调用）。
4. 仅修改 port 输出链，不改绘制/字体/M3G 路径。

验证 `[Host实跑]`：

- 与冻结 A-1 Host 核心：**69/69 逐字节一致**（夹具、stress、RGB565/XRGB8888 几何矩阵）。
- `test_libretro_frontend`：**46 checks PASS，0 failed，1 skipped**，包含 save-state serialize/unserialize 回环与帧几何。
- 直接阶段计时：HD clear `0.11–0.12→0 ms/frame`、`lr_blit` `0.047–0.048→0 ms/frame`、`hd_front→send` `0.29–0.32→0 ms/frame`（指针交换）；转换保持不变。合计节省约 **0.45–0.49 ms/frame**，约为固定 2× Host 静态预算的 **8–9%**。
- 总稳态 CPU 受 Host 频率漂移影响（3–7 ms/frame 噪声），不能作为精确总量百分比；不换算为 Q10 数据。

状态：**有限收益的离线原型，已完成并冻结，不合并、不作为默认方案；不再继续固定 2× 局部输出优化。**

---

## 11. C2 绘制顺序、覆盖和 M3G 统计

详见 [`STAGE-C-C1-C2-REPORT.md`](STAGE-C-C1-C2-REPORT.md)、[`evidence/c2-stats.json`](evidence/c2-stats.json)。

C2 为独立诊断副本的初版统计工具，跟踪逻辑 1× 表面上的实际文字像素、同帧/跨帧非文字覆盖、M3G 渲染交错、`getRGB`/`getPixels`/Sprite collision/save-state 调用与帧间像素变化。120 帧（A1Stress 60 帧），Host 夹具结果：

| 场景 | 文字 ops / glyph px | 同帧后续非文字覆盖 | 上一帧文字被覆盖 | M3G 帧 / 同时有 M3G+文字 | 每帧改变像素 | 未变帧 | getRGB/getPixels/collision/save |
|---|---:|---:|---:|---:|---:|---:|---|
| PerfStaticText | 1440 / 1.480M | 12.3k (0.83%) | 98.3% | 0 / 0 | 0% | 119/119 | 0/0/0/0 |
| PerfScrollText | 1440 / 1.453M | 12.3k (0.85%) | 98.3% | 0 / 0 | 17.64% | 0/119 | 0/0/0/0 |
| PerfM3Gpaced | 120 / 0.049M | 408 (0.83%) | 98.3% | 120 / 118 | 0% | 119/119 | 0/0/0/0 |
| M3GFullPaced | 120 / 0.071M | 589 (0.83%) | 98.3% | 120 / 118 | 0% | 119/119 | 0/0/0/0 |
| 星辰变 sample | 0 / 0 | 0 | 0 | 0 / 0 | 0% | 119/119 | 0/0/0/0 |
| A1GameCanvas | 240 / 0.147M | 1.2k (0.83%) | 97.8% | 0 / 0 | 0.84% | 118/119 | 0/0/0/0 |
| A1Lcdui | 720 / 0.342M | 0 | 0 | 0 / 0 | 0% | 119/119 | 0/0/0/0 |
| FontMatrix | 1080 / 0.506M | 4.2k (0.83%) | 98.3% | 0 / 0 | 0% | 119/119 | 0/0/0/0 |
| TextDemo | 3600 / 0.354M | 2.9k (0.83%) | 98.2% | 0 / 0 | 0% | 119/119 | 0/0/0/0 |
| TransformFontDemo | 720 / 0.179M | 1.3k (0.70%) | 82.9% | 0 / 0 | 0% | 119/119 | 0/0/0/0 |
| A1Stress (60f) | 405 / 0.370M | 24.1k (6.52%) | 84.7% | 0 / 0 | 0% | 14/14 | 0/0/0/0 |

初步观察（**仅方向性夹具数据，不是真实游戏普遍规律**）：

- 大多数夹具同帧后续非文字覆盖仅 **0–0.9%** 新文字像素，A1Stress 约 **6.5%**；常见非文字操作是全屏背景填充，发生在文字之前，因此跨帧 ~82–98% 覆盖不能直接解释为同帧遮挡。
- M3G 采样中 118/119 帧同时出现 M3G 绘制和文字；测得 M3G→文字交错 120 次、文字→M3G 1 次。真实游戏的透明 3D/精灵遮挡仍未知。
- 采样窗口内 `getRGB`、`getPixels`、Sprite collision、save-state 均为 0 次；真实游戏可能更频繁（碰撞、截图、存档等），需重新采样。
- 缺少透明图片、旋转图片、alpha 混合、真实 M3G+文字混合等样本；非文字钩子位于 MIDP Graphics native wrapper，不覆盖所有内部 LCDUI/引擎直接绘制；bbox 交集是近似，clip 计数不精确；XCB jar 不在 Host 工作区；星辰变采样窗口无文字。
- 因此 C2 只支持继续做可行性研究，**不足以批准 Overlay 或有序合成原型**。

---

## 12. 其他模拟器/架构参考及可借鉴方向

> 说明：本轮归档没有新增外部模拟器实验；以下是项目内已完成对照和现有架构研究中的可借鉴方向，均按证据标签区分，不把未测方案当作既定结论。

| 参考/方向 | 性质 | 可借鉴点 | 不可直接照搬/限制 |
|---|---|---|---|
| MRP/VMRP 字体通路 | 项目内对照 `[静态源码][Host实跑]` | 相同 320×320→720×720 前端下，源字形是清晰度主因；固定 1bpp 硬边可消除灰边 | 会改变 Java 字宽/字高/布局/覆盖；`gb16.uc2` 16×16 1bpp 与 MIDP 比例 TTF 不等价，不能作为 Java 默认修复 |
| RetroArch 1.0.2 历史路径 | 项目内对照 `[静态源码][Host实跑]` | 解释“1.0.2 更大更清楚”来自内置 2bpp 位图 fallback；2bpp 比 TTF 1× 更实 | 不是更好的 GL 缩放；1.3.6 默认 TTF 布局/度量兼容性不能丢；内置 2bpp 仍软 |
| 有序分层/显示列表合成 | 架构研究 `[架构推断][未验证]` | 逻辑 1× 保留为 Java 真相，仅对需要高分辨率的内容（如文字）按顺序合成，避免全套 2× 重复绘制 | 必须保持 MIDP op 顺序、clip、alpha、遮挡、图片/M3G/视频交错与 `getRGB`/碰撞/存档语义；简单顶层文字 Overlay 不可接受 |
| 脏区域/瓦片缓存（MAME 类思路） | 架构参考 `[架构推断][未验证]` | 对静态菜单/背景缓存不变区域，仅重绘脏 tile，可降低重复合成工作 | MIDP 任意坐标绘制、文字/图片/M3G 混合、滚动和全屏动画会脏化大量区域；需要完整失效规则和内存评估 |
| 防御式前端 framebuffer 零拷贝（Beetle PSX 类使用模式） | 参考 libretro 接口语义 `[静态源码]` | 未来前端若实现 `GET_CURRENT_SOFTWARE_FRAMEBUFFER`，可在格式/pitch/内存/生命周期检查通过时直写前端 buffer，失败保留自有缓冲 | Q10 RA 1.3.6.3 当前返回 false，路线 **BLOCKED**；即使可用也只解决输出拷贝，不解决 2× 重复绘制，且需跨线程快照/同步改造 |
| A-2：M3G 只画 1× + 视口最近邻同步 | 已做 Host 原型（`OPT-STUDY`）但未采用 `[Host实跑][未验证]` | M3GFull Host CPU 约 -37.4%，文字区域差异 0 | 3D 边缘由 2× 栅格变为 1× 上采样；透明 3D/精灵覆盖高分辨率文字需要逐像素脏区/合成；仅覆盖 libretro CPU 路径原型，不满足当前“保持清晰度参考/不再沿固定 2× 局部优化”的方向；已冻结，不恢复 |
| GLES2/FBO 硬件合成 | 架构选项 `[未验证]` | 若未来启用 libretro HW render/FBO，可由 GPU 做图层合成与纹理上传，减少 CPU 合成 | 当前 QNX 核心 `NJ_BUILD_LIBRETRO_HW=OFF`；需要上下文/proc/纹理/同步与兼容性工作，Q10 Adreno 行为未知，风险高，不进入当前默认路线 |

---

## 13. 当前方案的风险、已排除路线和未解决问题

### 13.1 风险

- 固定 2× 的 2.9–3.9× Host CPU 成本及 Q10 单核饱和；全画面双份绘制无法通过输出链局部优化消除。
- Q10 内存 +17.289 MB `map_size`；+6 MB 共享/物理内存与 1024 纹理仅为间接吻合，`GL_MAX_TEXTURE_SIZE` 未知。
- QNX GCC 4.6.3 的 `memcpy@plt` 代码生成与 Host GCC 差异大；Host 收益不能当作 QNX 收益。
- 直接文字合成/Overlay 的语义正确性风险：绘制顺序、透明 alpha、clip、图片/精灵/M3G/视频交错、`getRGB`、Sprite collision、save-state、旋转与 letterbox。
- 真实游戏样本覆盖不足：当前 C2 以夹具为主，缺少透明图片、旋转、真实 M3G 混合、读回/碰撞密集样本。
- 原生 1× 字体栅格化可能提升清晰度但仍有小字号笔画覆盖/断裂/字重风险；若清晰度改进要求持续增加全画面绘制，不应进入默认方案。

### 13.2 已排除或冻结的路线

- 前端 `GL_LINEAR`：更模糊，排除。
- 仅提高前端输出分辨率：只放大已有软边，排除。
- 仅改整数缩放：消除 2/3px 交替但不能修复源字形，排除。
- TTF `gain150` 对比度提升：削薄边缘/丢细笔风险，且 1× 仍明显落后 2×，不作为主方案。
- 二值阈值：丢失 AA 灰阶和细笔画，不推荐。
- FreeType/hinting 引入作为性能方案：TTF 缓存 miss 仅约 0.51%，运行时热点是 blit 不是栅格化；依赖/体积/许可证/交叉编译成本高，当前不进入。未来若研究 1× 字体，可作为独立课题评审，但不能盲目调参。
- MRP 式 1bpp 位图：改变 Java 字宽/布局/覆盖，不能直接替代。
- 顶层文字 Overlay：违反 MIDP 绘制顺序与遮挡语义，明确禁止作为默认方案。
- 固定 2× 局部输出链继续优化：按项目决策停止；C1 冻结。
- A-1 / `may_alias`：不再重新打开；Q10 整体收益未证明，正式合入未授权。
- Q10 软件 framebuffer 零拷贝：当前 RA 1.3.6.3 恒返回 false，阻塞。
- A-2：未继续；存在 3D 边缘质量取舍和透明合成缺口，已冻结。
- 分数倍率 1.25/1.5/1.75：当前架构按整数 k 设计，未实现原型，不推算收益，暂缓。

### 13.3 未解决问题

1. Q10 A-1 整机性能收益未证明；XCB 菜单 `0.8314%` 像素差异仍 **UNRESOLVED**；NFS 3D A-1 **NOT TESTED**（用户取消）。
2. Q10 profiling 未直接计时 glyph 快速函数，`present/blit` 未有效统计；QNX 代码生成收益与 Q10 前端/GLES/EGL/内存带宽的相对占比未知。
3. C2 真实游戏样本不足，重点是图片、精灵、透明混合、旋转、M3G 与文字的先后顺序、遮挡和读回/碰撞调用频率；在这些数据完成前不批准有序合成原型。
4. 原生 1× 字体栅格化研究的量化目标尚未执行：需先明确小字号覆盖率、对比度/梯度、边缘 ramp、字重/笔画连续性、240×320 及放大 720×720 可读性、像素/布局回归和无额外全画面绘制成本的停止条件。
5. 固定 2× 相关 Q10 未全覆盖项（触摸 pointer、四方向 rotation、存档回环、字体 fallback、非 Java 核心 smoke）在归档记录中仍为未验证；不得用 Host 结果替代真机结论。
6. `GL_MAX_TEXTURE_SIZE` 真机值及 1024 纹理兼容性仍为未知；Q10 实际 DPI 未读取。

---

## 14. 当前战略决策和下一步计划

### 14.1 战略决策

1. **不再继续固定 2× 局部性能优化。** C1 仅保留为有限收益、已验证的离线原型，不默认启用。
2. **不重新打开 A-1 / `may_alias`。** 两者冻结；A-1 保留为字体效果参考，`may_alias` 保留为目标架构代码生成证据。
3. **原始 1× 继续作为 Q10 性能基准；固定 2× + A-1 继续作为清晰度参考**，但不作为默认方案。
4. **开展一轮有明确指标、有限范围的原生 1× 字体栅格化研究**（未来需独立授权/独立副本，不盲目调 TTF 参数）。
5. **补充 C2 真实游戏样本**，重点是图片/精灵/透明混合/旋转/M3G 与文字的绘制顺序、遮挡及 `getRGB`/碰撞/存档调用；根据测量再决定有序合成是否值得进入原型。
6. 保持停止条件：任何清晰度改进若要求整个游戏持续增加大量绘制工作，不进入默认方案；目标是 Q10 预算内的可读性，而不是追求最高字体质量。

### 14.2 下一步工作入口（按顺序）

1. **原生 1× 字体栅格化实验设计**（离线独立副本）：
   - 输入固定为现有 `MHeiM.ttf`/字体链路、240×320 逻辑画布及 Q10 720×720 模拟口径；
   - 预先定义可量化指标：`core_frac_ink`、`mean_cover_ink`、边缘 ramp、梯度 RMS、墨迹面积/字重、笔画连续性/断笔率、小字号中英文/数字/标点可读性；
   - 同时验证逻辑帧/布局/字宽/存档与性能：不得增加每帧全画面绘制工作，测量 Host CPU 与缓存 miss，明确停止阈值；
   - 不改正式源码、不写设备、不构建 BAR；结论仍需区分 Host 与未来 Q10 真机。
2. **C2 真实游戏补采**：补充透明/旋转图片、M3G+文字、碰撞/`getRGB`/存档调用样本，记录同帧遮挡比例和交错序列；输出可复核的 JSON/摘要。
3. **有序分层合成决策**：仅在 C2 数据证明遮挡/交错可控且语义可保真后，才评估最小原型；原型之前必须给出绘制顺序、裁剪、alpha、M3G/视频交互、逻辑读回和存档的契约。
4. 如未来要上 Q10 验证任何新方案，单独申请设备授权；不得沿用本轮归档授权。

### 14.3 D4 最终状态与源码整合核验（2026-12-22）

D4 Java 字体清晰度项目已正式完成并关闭，不再是待合入事项：

- **项目状态**：`COMPLETED — Q10 VALIDATED — SOURCE ALREADY PRESENT IN NANO-J2ME BB10`。
- **算法与范围**：125% 线性覆盖率增益；`struct nj_ttf` 增加默认 0 的 `coverage_boost` 字段，原始 `nj_ttf` API 默认不启用，`nj_fontset_use_ttf()` 仅为 MIDP TTF fontset 启用；`ttf_raster()` 中仅对 `cov > 0u && cov < 255u` 执行 `cov = (cov * 5u + 2u) / 4u;` 并截断到 255；不改变 glyph box、advance 和 metrics。
- **Q10 验收**：已通过 Q10 指定样本真机验收（引用既有验收结果，本次文档同步未重新执行设备验收）。
- **源码整合**：nano-j2me 正式分支 `bb10` 当前核验 HEAD 为 `354476e13875f42e61653a34dd2be374fb2529de`；对应源码引入提交为 nano-j2me 历史中的 `915cc86e2d5854f35c0fd10d5191f8d76959bc86`（主题 `Add BB10/Q10 adaptations and archive Java font clarity research`），是当前 HEAD 的祖先，引入 D4 对应的 21 行修改。
- **逐字节一致**：`src/gfx/nj_font_ttf.c`（`84da5c13e4c7f9867490f20aab6b1b4ffea06bfd`）、`src/gfx/nj_ttf.c`（`7fe1c8e034901c2fcba15d085caf755e2a3c0fcc`）、`src/gfx/nj_ttf.h`（`9b2fa24e7f671c242480828451fac4604227321a`）的 D4 版本与 nano-j2me HEAD blob 完全相同。
- **仓库归属**：根管理仓库 D4 提交 `f57df27c84790ae5549d3261978eb840b185118a`（`master`，混合提交：三个嵌套源码文件 + D4 文档/证据）不是 nano-j2me 仓库提交，不得整体移植；根仓库 docs-only 提交 `c06804c80286e3a17d570dde97a51f9100206b71` 也不应与源码提交混淆。
- **结论与边界**：无需再次 cherry-pick、merge 或修改源码；无三个文件之外的必需源码依赖。本次仅静态 Git/源码核验，未执行 `fetch`，不声称服务器远程 `origin/bb10` 已同步核实；未重新构建、打包或操作 Q10。后续构建/发布属于独立流程，不能混同于源码合入。

---

## 15. 重要源码位置、实验报告及证据索引

### 15.1 源码位置 `[静态源码]`

正式工作树（本轮未修改；仅供查阅）：

- `ra136-adapt/work/src/nano-j2me-src/src/port/libretro/nj_port_libretro.c`：libretro 端口、固定 2× 输出/几何/几何降级/pointer/状态；HD 输出与 `send`。
- `ra136-adapt/work/src/nano-j2me-src/src/gfx/nj_gfx.c`：绘制原语、coverage glyph 快速路径 `nj_gfx_blit_coverage_glyph_fast`（A-1/`may_alias` 实验目标）。
- `ra136-adapt/work/src/nano-j2me-src/src/gfx/nj_text.c`：`nj_gfx_draw_text`、`blit_glyph`、HD `blit_outline`/`blit_filtered_bitmap`。
- `ra136-adapt/work/src/nano-j2me-src/src/gfx/nj_ttf.c`、`nj_font_ttf.c`：自研 TTF 栅格化（16 子扫描线、8bpp、无 hinting）与字体 face/cache。
- `ra136-adapt/work/src/nano-j2me-src/src/midp/nj_hd_surfaces.c`、`nj_gfx_hd.inc`：物理 2× 镜像与绘制镜像路径。
- `ra136-adapt/work/src/nano-j2me-src/src/midp/nj_lib_m3g.c`：M3G 逻辑/物理 walk、HD 目标。
- RetroArch 前端源码：`ra136-adapt/work/src/retroarch-136-es2/`（Q10 二进制与基线一致，HAVE_OPENGLES2，GL poke 表无软件 framebuffer hook）。

冻结/实验产物身份（不在本轮修改）：

- 固定 2× 基线核心 SHA256 `3446b6b0aa97b62a2736b6272935e423acaa45297349f249997630d6092170f0`
- 冻结 A-1 候选核心 SHA256 `a38223ff09f9597a527fdc9c80930d8768ea5645f41ce32fdb1371b4e4183ac7`
- 原 A-1 重建 SHA256 `ea1d2450fe2181ce182c025fa1a8baa747f671fc2a8164bb7d370232df21388b`
- `may_alias` 实验核心 SHA256 `6e65fdc9cba92fe66e3a193548fa448ac765c85f01967a5e3cb5b1284ad6bcf7`
- Q10 出厂/原核心 cksum `2370928065 / 2,895,899`，SHA256 `98872a93e1ec13924e9d5b90bdba690f2a0c770a66b6a47b8628fc30930fe7dd`
- Q10 RetroArch 二进制 SHA256 `82571bfd2157c3d3f09a02b77d8fe139e7dc4894bed3112260c5cf0381ced94c`，cksum `3321294276 / 1,841,654`

### 15.2 归档报告（原文复制）

| 文档 | 内容 | 证据等级 |
|---|---|---|
| [`JAVA-FONT-ROOT-CAUSE.md`](../../../JAVA-FONT-ROOT-CAUSE.md) | 根因调查、TTF/builtin/MRP 指标、排除项、O1 修正 | Host/源码/模拟 |
| [`JAVA-FONT-FIX-PLAN.md`](../../../JAVA-FONT-FIX-PLAN.md) | 方案 A 设计修订、验收指标、风险 | 设计/架构 |
| [`JAVA-FONT-HD-DESIGN-FREEZE.md`](../../../JAVA-FONT-HD-DESIGN-FREEZE.md) | 固定 2× 行为契约、几何/回退/所有权冻结 | 设计冻结 |
| [`JAVA-FONT-HD-PREIMPLEMENTATION-AUDIT.md`](../../../JAVA-FONT-HD-PREIMPLEMENTATION-AUDIT.md) | 源码审计、Host 原型、内存拆分 | Host/源码 |
| [`JAVA-FONT-HD-IMPLEMENTATION-REPORT.md`](../../../JAVA-FONT-HD-IMPLEMENTATION-REPORT.md) | 正式实现、回归、清晰度指标、Host 性能 | Host/源码 |
| [`JAVA-FONT-HD-STATIC-REVIEW.md`](../../../JAVA-FONT-HD-STATIC-REVIEW.md) | 独立静态审查（APPROVE WITH COMMENTS） | 静态审查 |
| [`JAVA-VS-MRP-FONT-PIPELINE.md`](../../../JAVA-VS-MRP-FONT-PIPELINE.md) | MRP/VMRP 与 Java 字体/显示链对照 | 源码/Host 模拟 |
| [`OPT-STUDY-REPORT.md`](OPT-STUDY-REPORT.md) | A-1/A-2、TTF 参数、倍率边界、1.0.2 对照离线研究 | Host/源码 |
| [`A1-OFFLINE-VALIDATION.md`](A1-OFFLINE-VALIDATION.md) | A-1 实现、Host 完整回归、69/69 一致、性能 | Host/源码 |
| [`QNX-CANDIDATE-BUILD-REPORT.md`](QNX-CANDIDATE-BUILD-REPORT.md) | A-1 QNX 交叉构建、ELF 静态检查 | 静态/构建 |
| [`A1-HOTSPOT-ATTRIBUTION-REPORT.md`](A1-HOTSPOT-ATTRIBUTION-REPORT.md) | Host 热点 59–62%、TTF cache、QNX 反汇编 | Host/静态 |
| [`A1-QNX-CODEGEN-EXPERIMENT-REPORT.md`](A1-QNX-CODEGEN-EXPERIMENT-REPORT.md) | `may_alias` 实验、QNX 反汇编、QEMU A9/A15 | 静态/QEMU/Host |
| [`OFFLINE-RESULT-FREEZE.md`](OFFLINE-RESULT-FREEZE.md) | 离线结果冻结及技术边界修正 | 冻结记录 |
| [`STAGE-B-Q10-VALIDATION.md`](STAGE-B-Q10-VALIDATION.md) | A-1 Q10 A/B、视觉/CPU/清理 | Q10 真机 |
| [`Q10-PROFILING-REPORT.md`](Q10-PROFILING-REPORT.md) | Q10 最小化 profiling、无效/间接指标边界 | Q10 真机 |
| [`FINAL-RESULTS-FREEZE.md`](FINAL-RESULTS-FREEZE.md) | A-1/`may_alias`/Q10 profiling 最终冻结 | 冻结记录 |
| [`STAGE-C-DISPLAY-CHAIN-REPORT.md`](STAGE-C-DISPLAY-CHAIN-REPORT.md) | 固定 2× 显示链阶段拆分、诊断 1× 对照 | Host/源码 |
| [`STAGE-C-FOLLOWUP-RA-FRAMEBUFFER-COMPOSITION.md`](STAGE-C-FOLLOWUP-RA-FRAMEBUFFER-COMPOSITION.md) | `GET_CURRENT_SOFTWARE_FRAMEBUFFER` 核查、有序合成架构研究 | 源码/二进制/架构 |
| [`STAGE-C-C1-C2-REPORT.md`](STAGE-C-C1-C2-REPORT.md) | C1 输出链原型、C2 绘制顺序/覆盖统计 | Host/诊断 |

### 15.3 归档证据与校验

- 全部归档文件的 SHA256 清单：[`evidence/SHA256SUMS`](evidence/SHA256SUMS)（在 `docs/research/java-font-display/` 下运行 `sha256sum -c evidence/SHA256SUMS` 验证）。
- 来源映射、原文复制校验、未归档的大体积原始文件说明：[`evidence/ARCHIVE-MANIFEST.md`](evidence/ARCHIVE-MANIFEST.md)。
- 归档的小体积关键证据（文本/JSON/patch）：
  - A-1/`may_alias`：[`evidence/exp-mayalias.patch`](evidence/exp-mayalias.patch)、[`evidence/artifacts.sha256`](evidence/artifacts.sha256)
  - Q10 profiling：[`evidence/q10-profile-analysis.json`](evidence/q10-profile-analysis.json)、[`evidence/q10-device-backup-sha256.txt`](evidence/q10-device-backup-sha256.txt)
  - Q10 固定 2× 观察/CPU/恢复：[`evidence/q10-hd-observations-and-summary.txt`](evidence/q10-hd-observations-and-summary.txt)、[`evidence/q10-hd-xcb-baseline-cpu.txt`](evidence/q10-hd-xcb-baseline-cpu.txt)、[`evidence/q10-hd-xcb-hd-cpu.txt`](evidence/q10-hd-xcb-hd-cpu.txt)、[`evidence/q10-hd-nfs-baseline-cpu.txt`](evidence/q10-hd-nfs-baseline-cpu.txt)、[`evidence/q10-hd-nfs-hd-cpu-20s.txt`](evidence/q10-hd-nfs-hd-cpu-20s.txt)、[`evidence/q10-hd-restore-cleanup.log`](evidence/q10-hd-restore-cleanup.log)
  - Stage C：[`evidence/stage-c-stage-breakdown.json`](evidence/stage-c-stage-breakdown.json)、[`evidence/stage-c-host-stage-matrix.json`](evidence/stage-c-host-stage-matrix.json)、[`evidence/stage-c-host1x-summary.json`](evidence/stage-c-host1x-summary.json)、[`evidence/ra-software-framebuffer-check.txt`](evidence/ra-software-framebuffer-check.txt)
  - C1/C2：[`evidence/c1.patch`](evidence/c1.patch)、[`evidence/c1-perf.json`](evidence/c1-perf.json)、[`evidence/c1-byte-identity-vs-frozen-a1.json`](evidence/c1-byte-identity-vs-frozen-a1.json)、[`evidence/c2-stats.json`](evidence/c2-stats.json)
- 未完整复制进 Git 的大体积原始日志、二进制、截图（例如 C1/C2 原始 `profiles/*/stderr.txt`、C2 工具源码、Q10 原始 `q10-evidence/`、Q10 截图 `shot-*.png`）仍只存在于原 `/tmp/opencode/` 工作区，**不保证永久保存**；阶段报告中保留其原始索引和关键摘要。需要复核时优先依据归档报告与上述证据；如 `/tmp` 已清理，应重新构建独立副本复现，不能用记忆补造。

### 15.4 权限与未授权事项

- 除 D4 已存在于 nano-j2me `bb10` 的源码效果外，正式源码合入：**未授权**。
- 修改固定 2×、A-1、`may_alias` 冻结源码/产物：**未授权**。
- Q10 设备操作/连接/写入：**当前未授权**。
- BAR 构建、安装、发布：**未授权**。
- Git commit / push / tag：**未授权**。
- 修改 `TASK_STATE.md` 或创建 `SESSION-BOOTSTRAP.md`：本归档任务未执行。
- 冻结 RC/基线/配置/生产核心：未改变。
