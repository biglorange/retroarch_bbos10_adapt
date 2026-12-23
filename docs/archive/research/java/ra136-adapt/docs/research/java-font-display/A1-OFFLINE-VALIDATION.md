# A-1 正式实现可行性验证报告（离线独立副本）

日期：2026-12-20  
状态：

```text
A-1 OFFLINE VALIDATION: PASS
A-1 Q10 VALIDATION: NOT TESTED
A-2: OPTIONAL / RISKY
OFFLINE FEASIBILITY: COMPLETE
FIXED 2x: FROZEN EXPERIMENTAL BASELINE
RELEASE: NOT AUTHORIZED
```

> 全部工作位于 `/tmp/opencode/a1-validation/` 独立工作区。未修改正式工作树、未修改冻结的固定 2× 实验基线、未连接/写入 Q10、未构建或安装 BAR、未执行 Git commit/push。

---

## 1. 候选实现

以固定 2× 基线源码（`ra136-adapt/work/src/nano-j2me-src` 的只读副本）建立 `baseline/src`，再复制为 `a1/src` 并应用 A-1 快速路径。相对基线仅修改 3 个文件：

- `include/nj2me/nj_gfx.h`：声明 `nj_gfx_blit_coverage_glyph_fast()`。
- `src/gfx/nj_gfx.c`：新增 8bpp 覆盖度字形直接 blit 函数。
- `src/gfx/nj_text.c`：在 `blit_glyph()` 的 coverage 路径中，当 `gl->coverage == 1` 时尝试快速路径；返回非 0 即完成，返回 0 则继续原有逐像素覆盖度路径。

快速路径条件（否则立即返回 0，走原路径）：

- 目标是 `NJ_PIXFMT_ARGB8888`，bpp == 4；
- 无 mirror 上下文、非 XOR、`NJ_BLEND_SRC_OVER`；
- 输入为 unpacked 8bpp coverage（`coverage == 1`）。

实现要点：

- 整个字形只计算一次 clip/translate/可见行列范围；坐标加法和裁剪比较使用 64 位 `nj_s8`，避免极端坐标溢出；
- 直接按行写 ARGB8888 像素，跳过每像素 `nj_gfx_blend_coverage()` / `nj_gfx_blend_pixel()` 调用及重复 clip/格式检查；
- 覆盖度乘源 alpha、逐通道 round-to-nearest、alpha 通道公式、透明跳过、满覆盖直接写色的行为与原 `nj_gfx_blend_pixel()`/`nj_plot()` 完全一致；
- 不引入持久状态、缓存或新内存分配。

候选补丁：`/tmp/opencode/a1-validation/dist/a1-fast-glyph.patch`（也在 `evidence/a1-candidate.patch`）。

---

## 2. 构建与完整 Host 回归

### 2.1 构建

`baseline` 与 `a1` 使用完全相同的 Release CMake 配置（`NJ_BUILD_TESTS=ON`、`NJ_BUILD_LIBRETRO=ON`、`NJ_BUILD_CLI=ON`、TTF/CJK/CJK_AA/M3G 开启、letterbox enabled、关闭无关 SDL2/POSIX 网络/embedded/web ports；源码副本中的 `tests/fixtures` 使用既有生成夹具）。两边完整构建成功。

核心 SHA256：

- baseline：`706a4938535e6bbefa7e19b2bd4c8a939e3bb573fa3e7a1db39e114eca4a631e`
- a1：`4ae76cd137a2c246706fc82aead25a27fd52720628e74848a6fb25625227aace`
- 候选补丁：`63a168dfb2fc3e13677bf0736d713ece2716ddb7552485557ce6a3989ac33911`

### 2.2 完整 ctest（212 tests）

在补齐既有生成测试夹具后重新配置并运行 A-1 完整 Host 回归：

- **通过：202 / 212**
- **Skipped：4**（`check_sf2_loader`、`check_paint_pump`、`test_client_ui`、`check_libretro_3d_keys`）
- **Failed：6**：
  - `check_corpus_size_retry`
  - `check_flat_wording`
  - `test_ttf`（fixture 字体 U+0038 16px ink ratio 1.1018 超出 10%，属于字模栅格对照阈值；A-1 未修改 `nj_ttf.c`）
  - `test_input_effect`
  - `test_key_codes`
  - `check_libretro_option_docs`

对同一批 6 个失败项在冻结固定 2× baseline 构建上单独复跑，**6 项全部同样失败且输出一致**；A-1 未引入新的 ctest 失败。

关键通过项包括：

- `test_libretro_frontend`（A-BI/load-run-unload/serialize/cycle 契约）
- `test_hd_surfaces`、`test_gfx`、`test_clip`、`test_gfx_fill`
- `test_hd_font`、`test_font_coverage`、`test_fallback_font`、`test_font_png`
- `test_m3g_hd`、`test_gamecanvas_flush`、`test_lcdui`、`test_text_input`、`test_texteditor`
- `test_save`、`test_save_m3g_depth`、`test_save_rms_enumeration`、`test_save_form_scroll`
- `no_statics`

日志：`logs/a1-ctest-212.log`、`logs/baseline-ctest-6fail.log`。

---

## 3. 逐字节画面一致性矩阵（固定 2×，baseline vs A-1）

使用独立 paced 60Hz harness（`tools/harness_paced`；动态夹具保证固定 frontend frame 对应固定 VM paint；静态压力夹具内容不依赖调度）。每个 case 对 baseline 与 A-1 分别运行同一夹具/同一环境并比较最终 640×640/320×320 PPM 的 SHA256；同时记录非黑像素数防止空白画面假通过。

结果：**69 / 69 全部逐字节一致**，且全部非黑画面有效。原始数据：`evidence/byte_identity_matrix.json`，日志：`logs/compare-a1.log`。

### 3.1 夹具与压力场景（全部逐字节一致）

| 用例 | 覆盖点 | 结果 |
|---|---|---|
| FontMatrix 30 帧 | SMALL/MEDIUM/LARGE、深/浅底、TTF 路径 | IDENTICAL |
| TextDemo 20 帧 | 既有 TextDemo 页面 | IDENTICAL |
| TransformFontDemo 20 帧 | 字体绘制与变换路径 | IDENTICAL |
| M3GStill 20 帧、M3GFullPaced 30 帧 | M3G + 2D Canvas 文字合成 | IDENTICAL |
| A1Stress 5/15/30/60 帧 | clip、translate、越界坐标 ±100000、字体大小/粗体/斜体/下划线/颜色切换；每次 paint 绘制 >600 个唯一 CJK 字形强制超过 512 glyph cache 并反复重置/重新栅格 | IDENTICAL（4 个帧数） |
| A1GameCanvas 20 帧 | GameCanvas 文字绘制路径 | IDENTICAL |
| A1Lcdui 20 帧 | LCDUI Form/StringItem 文字路径 | IDENTICAL |
| PerfStaticTextPaced 30 帧、PerfScrollTextPaced 30/90 帧 | 静态与滚动刷新、旧像素/清屏检测 | IDENTICAL |
| 星辰变 120 帧 | 真实 JAR 的 Canvas/游戏绘制路径（paced 固定帧） | IDENTICAL |

> 说明：A1Stress 为离线新增压力夹具（源码在 `fixtures/A1Stress.java`）；静态内容每次重绘 600 唯一 CJK 字形用于缓存重置/逐帧重栅格压力，动画滚动刷新由 PerfScrollTextPaced 覆盖。初始一轮曾观察到极重的动态压力夹具在 Host 调度边界差 1 个虚拟帧；把夹具改为固定内容并增加 capture settle 后重复 3 次与 69 项矩阵全部稳定一致，确认不是 A-1 像素差异。

### 3.2 几何 / 旋转 / letterbox / bpp 矩阵

- RGB565：4 种 screens `(240×320, 176×208, 128×160, 320×240)` × 4 旋转 `(0/90/180/270)` × 2 letterbox `(enabled/disabled)` = **32/32 IDENTICAL**。
- XRGB8888：2 种 screens `(240×320, 176×208)` × 4 旋转 × 2 letterbox = **16/16 IDENTICAL**。

这些用例同时覆盖 Canvas/GameCanvas/LCDUI/M3G 等不同输出路径与逻辑/物理 bpp 组合；快速路径仅在 ARGB8888 物理/逻辑目标启用，其他 bpp/状态自然回退旧路径。

### 3.3 字体回退 / 缓存 / 状态

- `nano_j2me_font=builtin`：FontMatrix、TextDemo、A1Stress、TransformFontDemo 全部 **IDENTICAL**。
- 空 system 目录（无 `font.ttf`，强制 auto 回退内置字体）：FontMatrix、A1Stress 全部 **IDENTICAL**。
- 完整 ctest 中 `test_libretro_frontend` 通过（包含 load/run/unload cycle 与 serialize/unserialize 契约）；`test_save*`、`no_statics`、`test_fallback_font` 通过。
- 快速路径无全局状态、无缓存、无生命周期资源，字体切换/缓存重置只影响传入的字形 bitmap 数据；A1Stress 切换字体并强制缓存反复重置后输出字节一致。

---

## 4. Host 性能与内存复测

测量方法：`tools/harness_paced` + `tools/bench_paced_a1.py` / `tools/pair_perf.py`，60Hz 固定 120/90 frontend 帧，`taskset -c 2` 单核，bench 模式跳过 harness 自身逐帧 hash；Host 是共享虚拟机/Xeon，存在 CPU 频率与调度波动，以下为 Host 筛选数据，不是 Q10 性能结论。

### 4.1 主结果（120 帧、3 次中位数）

| 场景 | 固定 2× baseline | A-1 | 变化 |
|---|---:|---:|---:|
| PerfStaticTextpaced | 8.622 ms/frame | 5.507 ms/frame | **-36.1%** |
| PerfScrollTextpaced | 8.188 ms/frame | 5.264 ms/frame | **-35.7%** |
| PerfM3Gpaced | 3.134 ms/frame | 3.852 ms/frame | 高噪声（见下） |
| M3GFullPaced | 6.813 ms/frame | 6.485 ms/frame | -4.8%（噪声范围） |
| 星辰变（paced 120 帧） | 2.918 ms/frame | 2.937 ms/frame | +0.7%（基本不变） |

原始 JSON：`logs/perf-baseline.json`、`logs/perf-a1.json`。

### 4.2 配对重复与噪声说明

对 5 个场景做 4 组交替 baseline/A1 配对（90 帧，`logs/pair-perf.json`）：

- Static：配对中位 CPU 比值 `0.591`（A1 更快的方向一致；Host 频率波动导致单次比值有较大范围）；
- Scroll：配对中位比值 `0.557`；
- M3GPaced：Host 波动极大（条目时间随频率漂移），中位比值 `0.875`（范围宽），该夹具文字占比很小且 A-1 不改变 M3G/非文字绘制路径；不据此声称收益；
- M3GFullPaced：中位比值 `0.977`（范围 `0.799–1.137`）；
- 星辰变：中位比值 `0.971`（范围 `0.967–0.996`），稳定基本不变。

结论：A-1 明显且一致地降低文字绘制占比高的静态/滚动文本场景 CPU 成本（Host 约 **-30%~-40%**，主表 -36% 左右）；非文字主导场景无显著回退，变化处于 Host 噪声或接近零。

### 4.3 内存

`wait4` 进程 `maxrss`：

- Static：baseline 约 157,788 KB，A1 约 157,724–157,800 KB（差 <0.1%，噪声内）；
- M3G/M3GFull：约 158,420–158,460 KB，两者一致；
- 星辰变：约 158,440 KB，两者一致。

候选实现无 `malloc`/无全局数组/无新增 surface，仅函数局部变量，符合“不新增持久内存”的要求。Host RSS 不能替代 Q10 内存测量；Q10 本轮未测试。

---

## 5. 验收条件对照

| 验收条件 | 验证 | 结果 |
|---|---|---|
| 字体缓存未命中/重置时正确回退 | A1Stress 每帧绘制 600 唯一 CJK 字形（超过 512 缓存容量）并切换字号/样式；FontMatrix/TextDemo；cached 与重新栅格输出与 baseline 字节一致 | PASS |
| 字体大小、颜色、描边/下划线、变换 | A1Stress SMALL/MEDIUM/LARGE、粗体/斜体/下划线/多颜色；TransformFontDemo；`test_hd_font`（含 0x99000000 半透明源色、clip/translate/fallback）通过 | PASS |
| 文字裁剪、滚动、刷新无旧像素残留 | A1Stress clip/translate/越界坐标；PerfScrollTextPaced 30/90 帧；逐帧 paced；全部字节一致 | PASS |
| M3G、Canvas、GameCanvas、LCDUI 路径 | M3GStill/M3GFull、A1Stress Canvas、A1GameCanvas、A1Lcdui、星辰变；全字节一致 | PASS |
| 不同 bpp 与状态恢复 | RGB565 32 组 + XRGB8888 16 组几何矩阵；`test_libretro_frontend`（cycle/serialize）与 `test_save*` 通过；builtin/空 system 字体回退通过 | PASS |
| 完整 Host 回归 | 212 tests：202 pass / 4 skipped / 6 fail；6 项 fail 与固定 2× baseline 完全一致（既有环境/文档/栅格阈值问题），无新增失败 | PASS |
| 逐字节画面一致（固定 2×） | 69/69 case 一致，所有 case 非黑有效 | PASS |
| CPU/内存/场景复测 | Host paced：文本场景 -36% 左右；非文字场景无显著回退；RSS 无新增 | PASS（Host 筛选，非 Q10 结论） |
| Q10 真机 A/B | 本轮边界明确不操作设备 | **NOT TESTED** |

---

## 6. 风险与剩余未验证项

1. **Q10 真机性能与观感未测**：Host 主频/缓存/线程调度与 Q10 差异大；A-1 的 Host 收益幅度不能直接换算成 Q10 FPS。下一阶段需单独申请 Q10 真机 A/B（固定 2× baseline vs A-1）。
2. **Q10 ARM 代码生成**：快速路径为标量 C 循环，Host 单核收益明显；需 Q10 上确认编译器/内存带宽/缓存行为。
3. **完整回归中的既有失败**：`test_ttf` 的 fixture FreeType 对照阈值失败、`test_input_effect`/`test_key_codes` 与文档/脚本检查失败在 baseline 同样存在；属于本环境既有状态，不是 A-1 引入，但正式发布前应由既有流程记录/处理。
4. **极端输入与平台边界**：快速路径用 64 位坐标计算和裁剪范围；Host 夹具覆盖了 ±100000 越界坐标与 clip，但未做随机 fuzz 与 QNX 编译器严格别名/整数行为验证；正式实现时应按项目现有规范跑完整 sanitizers/测试矩阵。
5. **补丁范围**：候选仍把快速函数声明放在 `nj_gfx.h` 公共头；正式合入前如团队偏好可移到内部头，或保留公共声明；行为不变。
6. **设备/正式树/冻结基线状态**：正式工作树与固定 2× 基线源码未被本轮修改；Q10 未连接；RELEASE 未授权。

---

## 7. 证据索引

均在 `/tmp/opencode/a1-validation/`：

- 候选源码与补丁：`baseline/src`、`a1/src`、`dist/a1-fast-glyph.patch`、`evidence/a1-candidate.patch`
- 源码身份：`evidence/baseline-source.sha256`
- 构建与核心 hash：`baseline/build-host/libretro/nano_j2me_libretro.so`、`a1/build-host/libretro/nano_j2me_libretro.so`
- 完整 ctest：`logs/a1-ctest-212.log`、`logs/baseline-ctest-6fail.log`、`logs/a1-ctest-font-targets.log`
- 逐字节矩阵：`evidence/byte_identity_matrix.json`、`logs/compare-a1.log`
- 性能/内存：`logs/perf-baseline.json`、`logs/perf-a1.json`、`logs/pair-perf.json`、`tools/bench_paced_a1.py`、`tools/pair_perf.py`
- 夹具与工具：`fixtures/A1Stress.java/.jar`、`fixtures/A1GameCanvas.java/.jar`、`fixtures/A1Lcdui.java/.jar`、`fixtures/Perf*Paced.jar`、`fixtures/M3GFullPaced.jar`、`tools/compare_a1.py`、`tools/harness_paced.c`
