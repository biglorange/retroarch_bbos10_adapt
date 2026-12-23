# JAVA-FONT-HD-IMPLEMENTATION-REPORT — 方案 A 正式源码实现与离线回归报告

日期：2026-12-20
状态：**正式源码实现完成；Host 离线回归/QNX 交叉编译/性能与内存评估完成；Q10 真机未验证（需另行授权）。**
本次授权范围：Java 字体方案 A 正式源码实现及离线回归；**未**连接 Q10、未写入设备、未构建/安装 BAR、未 git commit/push、未替换/发布 RC。

---

## 1. 交付摘要

### 1.1 修改清单（仅允许的两个正式文件）

| 文件 | 修改前 SHA256 | 修改后 SHA256 | 说明 |
|---|---|---|---|
| `ra136-adapt/work/src/nano-j2me-src/src/port/libretro/nj_port_libretro.c` | `a475e50f…a7357` | `2477410a…d786` | 方案 A HD 输出、双回调/降级、状态重建、pointer、行级像素转换 |
| `ra136-adapt/work/src/nano-j2me-src/tests/test_libretro_frontend.c` | `c2f5b651…f79ba` | `8beab5f5…d2bc` | HD 几何断言、旋转假阳性修正、`--pixel-format xrgb8888` bpp4 测试能力 |

- 正式补丁：`ra136-adapt/experiments/java-font/impl/formal-hd.patch`（695 行，SHA256 `c6e1c7543eaffb626eaadfae8658f5dca3488676efd1da8563b10eec697dea8d`）。
- 独立工作副本：`/tmp/opencode/java-hd-impl/src`（由修改前的正式工作树 `cp -a` 建立；正式补丁从该副本生成后仅应用到上述两个允许文件）。
- 正式工作树中除上述两个文件外未改任何源码/测试/配置；副本中生成的 `tests/fixtures/`、`tests/out/`、`build/` 均未回写正式工作树。
- 未新增核心选项、未保留 `NJ_HD_PROTO_LOGICAL_PPM` 等原型调试代码或环境变量。
- 未修改 `ra136-adapt/cores/`、`ra136-adapt/runtime/`、`bb10-mrp/`、RetroArch 前端、冻结 RC/BAR/ELF。

### 1.2 冻结契约实现核对

| 冻结项 | 实现状态 |
|---|---|
| `HD_SCALE=2` | 已实现（`LR_HD_SCALE 2`，`lr_read_config()` 在 `lr_video_init()` 前设置） |
| 逻辑 240×320 `back/front` 不变 | 已实现，逻辑帧 7 个夹具 `diff_px=0` |
| 固定输出几何 | 已实现：默认 640×640，游戏区 480×640（x=80），按公式支持 4 screen × 4 rotation × letterbox on/off，会话内不变 |
| `display_hd` / `display_present` 双回调 | 已实现；HD 分配失败降级时仍输出同一 640×640 几何，2× nearest 重建 |
| `hd_present_any_surface=0` | `lr_port_init()` 显式设置；未走 `present_canvas_direct()` |
| pointer 映射 | 按冻结公式 k=2；147,968 归一化样本对比旧 k=1 公式 **0 mismatch** |
| 状态恢复 | 逻辑存档格式/大小不变；`lr_apply_state()` 从 `back` 重建 `hd_front` 并拷入 `send`；`test_libretro_frontend --cycle` 83 checks PASS |
| bpp=2 与 bpp=4 | RGB565 行级双像素转换；XRGB8888 4bpp 支持；16/16 XRGB 几何/旋转矩阵 + 45 checks state 测试 PASS |
| 性能优化 | 移除逐像素 helper/`memcpy`，改为行/列直接 typed pointer 写入；host 5 场景 CPU 比原型降低 **3.2%～8.8%** |
| 无调试 dump/无新选项 | 已确认补丁无新增环境变量/核心选项/调试代码 |
| 仅修改允许文件 | 已确认（非生成文件差异仅上述 2 个） |

---

## 2. 实现要点

### 2.1 HD 输出与双缓冲

- 新增 `nj_lr.hd_scale`、`nj_lr.hd_front`；`lr_video_init()` 按 `k=2` 计算 `out_w/out_h`，分配 `back/front/send/hd_front`，任一失败回退 load 失败并释放。
- `lr_port_init()` 在 `hd_scale>1` 时注册 `port.display_hd = lr_display_hd` 和 `port.render_scale=2`，`port.render_ssaa` 保持 1，`port.hd_present_any_surface=0`。
- `lr_display_hd()` 在锁内接收 480×640（默认）ARGB8888 物理屏幕镜像，按 rotation 与 letterbox 1:1 写入 `hd_front`，并按当前 `bpp` 输出（RGB565 或 XRGB8888）；同时调用 `lr_blit()` 更新逻辑 `front`；`posted++` 一次并广播。
- `lr_display_present()` 保留为兜底：HD 降级时用 `lr_hd_from_logical_locked()` 从完整逻辑 `back` 按 2× nearest 重建 `hd_front`，输出几何不变；`posted++` 一次。
- `retro_run()` 在锁内将 `hd_front` 拷入前端快照 `send`，`consumed=posted`；`video_cb` 仍使用 `out_w/out_h`。

### 2.2 行级像素转换与旋转

- `lr_565_row_from_argb()` 在 little-endian 下使用双像素 64-bit 位运算（与现有 `nj_gfx.c:nj_565_row_from_argb()` 同算术），直接写 `nj_u2`；其他端序回退标量公式。
- rotation 0：逐行转换；rotation 180：目标行反向直接写；rotation 90/270：按源列遍历、目标行连续写入直接 typed pointer；无逐像素 `memcpy`/helper 调用。
- 增加 `frame->pixels` 4 字节对齐、`frame->stride` 4 字节对齐及最小行宽校验。
- `lr_hd_from_logical_locked()` 对逻辑 `back`（RGB565/XRGB8888）做同几何 2× 最近邻展开；rotation 0 按行直接写并复制 k 行，其他方向写 k×k 块。

### 2.3 状态/释放/pointer

- `lr_apply_state()`：逻辑 `pixels=fb_w*fb_h*bpp` 校验/存档布局不变；成功恢复后从 `back` 重建 `hd_front` 并按输出大小拷入 `send`，`posted++`；坏状态路径在触碰 live 缓冲前返回。
- `lr_release_buffers()` 释放并置空 `hd_front`。
- `lr_pointer_map()` 对输出坐标减 `game_x/y*k`、除以 k 后走原 rotation 分支，边界行为与 k=1 等价。

---

## 3. 构建与测试证据

### 3.1 Host 构建

独立工作副本配置（与 Q10 相同的 letterbox=enable、TTF/CJK AA 默认宏）：

```sh
cmake -S /tmp/opencode/java-hd-impl/src -B /tmp/opencode/java-hd-impl/build-host -G Ninja \
  -DCMAKE_BUILD_TYPE=Release -DNJ_BUILD_TESTS=ON -DNJ_BUILD_SDL2=OFF \
  -DNJ_BUILD_CLI=ON -DNJ_BUILD_LIBRETRO=ON -DNJ_LIBRETRO_LETTERBOX=enabled \
  -DNJ_LIBRETRO_NO_SHUTDOWN=OFF -DNJ_BUILD_POSIX_NETWORK=OFF -DNJ_BUILD_WEB=OFF \
  -DNJ_BUILD_EMBEDDED_PORTS=OFF
cmake --build /tmp/opencode/java-hd-impl/build-host --parallel 8
```

结果：**PASS**。改动文件 `nj_port_libretro.c`、`test_libretro_frontend.c` 无编译 warning；构建日志中仅存在未修改文件（`nj_lib_rms.c`、`nj_lib_m3g.c`）的既有 warning。

### 3.2 QNX/BB10 交叉编译检查

使用 BBNDK qcc 4.6.3 + `bb10-qnx.cmake` 在独立 `build-qnx/` 构建 `nano_j2me_libretro`（未复制到 `cores/`、未部署）：

- 配置：**PASS**（`evidence/qnx_configure.log`）
- 编译/链接：**PASS**（`evidence/qnx_build.log`）
- 产物：`build-qnx/libretro/nano_j2me_libretro.so`，ELF 32-bit ARM EABI5，2,900,155 B（未 stripped）
- 我们的 `nj_port_libretro.c` 无新增 warning/error。

### 3.3 全量 Host CTest

`ctest --test-dir /tmp/opencode/java-hd-impl/build-host --output-on-failure -j 4`：
**165 tests：158 passed，4 skipped，3 failed（98%）**（`evidence/ctest_full.log`）。

3 个失败均为与本补丁无关的既有/环境问题：

| 测试 | 失败信息 | 归因 |
|---|---|---|
| `test_input_effect` (#145) | `no emulator at /tmp/opencode/java-hd-impl/src/build/nj2me` | 测试脚本硬编码源码树内 `build/nj2me`，独立构建目录为 `build-host`；与补丁无关 |
| `test_key_codes` (#147) | 同上 | 同上 |
| `check_libretro_option_docs` (#163) | 7 个既有选项未在 `docs/libretro/upstream/nano_j2me.md` 文档化：`nano_j2me_sleep`、`nano_j2me_fastload`、`nano_j2me_letterbox`、`nano_j2me_btn_l3/r3/l2/r2` | 全部为补丁前已存在选项；本补丁未新增选项，未改文档 |

跳过：`check_sf2_loader`、`check_paint_pump`、`test_client_ui`、`check_libretro_3d_keys`（环境/依赖跳过）。

通过的 Libretro 相关 CTest：`test_libretro_frontend`、`check_libretro_multitouch`、`check_libretro_determinism`、`check_libretro_cheat`、`check_libretro_submission_bundle`、`no_statics`。

### 3.4 Libretro 前端专项回归

| 项目 | 命令/范围 | 结果 | 证据 |
|---|---|---|---|
| `check_libretro_frontend.sh` | default / loop / audio / input / rotation=90 / screen 176×208、128×160、320×240 / feature / Nokia rumble 等 | **20 passed, 0 failed, 0 skipped** | `evidence/check_libretro_frontend.log` |
| `test_libretro_frontend` 默认 | FontMatrix 30 帧，含 serialize/restore/坏状态/reset | **45 checks PASS** | 运行日志 |
| `test_libretro_frontend --cycle` | 两次 load/unload + serialize/restore | **83 checks PASS** | `evidence/cycle_state_test.log` |
| `test_libretro_frontend --pixel-format xrgb8888` | 强制 XRGB8888 4bpp，含 state restore | **45 checks PASS** | `evidence/test_libretro_frontend_xrgb.log` |
| `check_libretro_fonts.sh` | external/builtin/missing/invalid/auto 字体 + 手动状态 | **PASS** | `evidence/check_libretro_fonts.log` |

### 3.5 逻辑帧不变量与 HD 输出完整性

**逻辑帧逐字节一致**（`evidence/logical_invariance.json`，validation-only 逻辑 dump 对比 baseline 核心）：

| 夹具 | 帧数 | 逻辑 240×320 diff_px | HD 输出 | 与 prototype HD 对比 |
|---|---:|---:|---|---|
| FontMatrix | 30 | **0** | 640×640, nonblack 251,611 | diff_px=0 |
| TextDemo | 20 | **0** | 640×640, nonblack 304,927 | diff_px=0 |
| TransformFontDemo | 20 | **0** | 640×640, nonblack 301,526 | — |
| M3GStillDemo | 20 | **0** | 640×640, nonblack 105,184 | — |
| PerfStaticText | 200 | **0** | 640×640, nonblack 298,380 | diff_px=0 |
| PerfM3G | 200 | **0** | 640×640, nonblack 105,184 | diff_px=0 |
| 《星辰变-四九天劫》 | 600 | **0** | 640×640, nonblack 871 | diff_px=0 |

- 额外 rotation 跟随验证：FontMatrix rotation 0/90/180/270 的 640 输出与 prototype `rot0/90/180/270.ppm` **全部 diff_px=0**。
- 选定完整画面路径（`evidence/output_paths.json`）：`moviedemo`（MMAPI 视频）、`imagesdemo`、`gamedemo`、`loopdemo`、`cvdemo`、`clipdemo`、`m3gstilldemo`、`transformfontdemo` 均输出 640×640、非黑、内容位于游戏区，**8/8 PASS**；其它 Nokia/CanvasItem/Mascot/M3G 动态路径由 CTest 与 `test_libretro_frontend` 覆盖。
- 几何矩阵（`evidence/geometry_matrix.json`，`LoopDemo` 全画布夹具，严格要求非黑 bbox == 期望游戏区）：
  4 screen × 4 rotation × 2 letterbox = **32/32 PASS**（0 个容差案例）。
- XRGB8888 bpp4 矩阵（`evidence/xrgb_bpp4_matrix.json`）：**16/16 PASS**。
- Pointer 公式（`evidence/pointer_formula_check.json`）：4 screen × 4 rotation × 2 letterbox × 65² 归一化采样 = **147,968 samples，0 mismatch**。
- 动态降级故障注入（validation-only copy，`HD_BYTE_LIMIT=1` 强制 scale 2→1；日志 `evidence/fallback_validation.log`、`evidence/fallback_matrix.json`）：
  - 日志确认 `HD 2x SSAA=1 -> 1x SSAA=1`；
  - RGB565/XRGB8888 × rotation 0/90/180/270 的降级输出均为 640×640，且与 baseline 320×320 的 2× nearest **逐像素 diff_px=0（8/8 PASS）**。

### 3.6 字体清晰度指标（正式实现输出，Q10 720×720 模拟）

由正式核心实际 640×640 输出按 Q10 几何（640→720 1.125× 最近邻）计算；结果与 prototype 一致（`evidence/font_metrics_formal.json`）：

| 指标 | 当前 1× TTF | 正式方案 A | 冻结验收阈值 | 结论 |
|---|---:|---:|---:|---|
| FontMatrix MEDIUM `core_frac_ink` | 0.0422 | **0.3187** | ≥0.25 | PASS |
| FontMatrix MEDIUM `mean_cover_ink` | 0.4671 | **0.6211** | ≥0.58 | PASS |
| FontMatrix MEDIUM `edge_ramp_px_mean` | 8.63 | **3.11** | ≤4.0 | PASS |
| FontMatrix MEDIUM `grad_rms` | 0.2572 | **0.4099** | ≥0.35 | PASS |
| FontMatrix SMALL `core_frac_ink` | 0.003 | **0.1747** | ≥0.12 | PASS |
| FontMatrix SMALL `mean_cover_ink` | 0.422 | **0.5639** | ≥0.52 | PASS |
| FontMatrix SMALL `edge_ramp_px_mean` | 9.29 | **3.88** | ≤5.0 | PASS |
| FontMatrix SMALL `grad_rms` | 0.220 | **0.3667** | ≥0.30 | PASS |
| 《星辰变》600 帧 `core_frac_ink` | 0.000 | **0.2239** | ≥0.15 | PASS |
| 《星辰变》600 帧 `mean_cover_ink` | 0.3841 | **0.5555** | ≥0.50 | PASS |
| 《星辰变》600 帧 `edge_ramp_px_mean` | 8.94 | **3.27** | ≤4.5 | PASS |

---

## 4. 性能对照与评审

### 4.1 Host 性能（同 host、同 harness、5 类场景、各 3 次取中位数）

环境：`nano_j2me_font=auto`、`nano_j2me_deterministic=enabled`、`nano_j2me_device=nokia6230`、`nano_j2me_sleep=frame`；指标为子进程 `ru_utime+ru_stime` 与 wall time；数据见 `evidence/perf_bench.json`。

| 场景 | 基线 CPU(s) | 原型 CPU(s) | 正式 CPU(s) | 原型/基线 | 正式/基线 | 正式相对原型 CPU 降幅 |
|---|---:|---:|---:|---:|---:|---:|
| PerfStaticText (200f) | 0.1408 | 0.4541 | **0.4368** | 3.224× | 3.101× | **-3.8%** |
| PerfScrollText (200f) | 0.1418 | 0.4510 | **0.4365** | 3.181× | 3.079× | **-3.2%** |
| PerfM3G (200f) | 0.1236 | 0.4422 | **0.4222** | 3.577× | 3.416× | **-4.5%** |
| 《星辰变》 (600f) | 0.3045 | 1.1629 | **1.0641** | 3.819× | 3.494× | **-8.5%** |
| 《职业拉力赛3D》 (200f) | 0.1215 | 0.4016 | **0.3662** | 3.305× | 3.013× | **-8.8%** |

- 正式版相对原型的 wall/CPU 均有可复现下降，且不低于原型；满足冻结 §5.2 “优化后相对原型有可复现下降，且不劣化于原型”。
- 结论与风险评审：host 上正式版仍为基线 **3.01–3.49× CPU**；validation-only 跳过 HD 转换/重建工作的下界探针（`evidence/perf_skip_hd_work.json`）显示转换/重建/拷贝部分只占增量的较小部分（约 5%–20%），主要开销来自 2× 物理镜像绘制与框架处理，属于方案 A 冻结机制本身。受“仅改 `nj_port_libretro.c`、不得改 GFX/设计”约束，port 内行级转换优化已接近该路径下界。
- **性能评审结论**：实现满足冻结性能优化要求，但 host 绝对倍数仍 >2.5× baseline；Q10 真机性能未知，不能以 host 推断真机。进入 Q10 默认启用前必须按冻结 §7.9 做真机 2D/3D 帧率验证；若真机不达标，需由用户决定是否增加关闭/降档选项或调整方案，不得在未授权下改变冻结契约。

### 4.2 内存评估

依据冻结/原型精确拆分与正式实现（同见 `JAVA-FONT-HD-DESIGN-FREEZE.md §5.1`）：

| 部分 | 增量 |
|---|---:|
| 前端 RetroArch 1.3.6 GLES2（4 纹理 + 2 个 1024² 转换缓冲，size 由前端 reinit 产生） | +12.00 MiB |
| 核心 `send` 扩大（320×320→640×640 RGB565） | +0.60 MiB |
| 核心新增 `hd_front` | +0.80 MiB |
| VM 物理屏幕 mirror（480×640×4 ARGB8888） | +1.17 MiB |
| 核心小计（不含 TTF scaled face） | +2.54 MiB |
| TTF scaled faces（每 157,696 B，最坏 6 个，见冻结表） | +0–0.90 MiB |
| **总增量** | **约 14.54–15.44 MiB** |

Host 实测（同性能基准进程 `ru_maxrss`，不含 RetroArch 前端纹理）：

| 场景 | 基线 maxrss | 正式 maxrss | 实测增量 |
|---|---:|---:|---:|
| PerfStaticText | 153,024 KB | 158,424 KB | +5,400 KB（5.27 MiB） |
| PerfScrollText | 152,996 KB | 158,424 KB | +5,428 KB |
| PerfM3G | 153,340 KB | 159,120 KB | +5,780 KB |
| 《星辰变》 | 155,280 KB | 161,224 KB | +5,944 KB |
| 《职业拉力赛3D》 | 153,924 KB | 158,640 KB | +4,716 KB |

- 实测 host 增量约 4.6–5.8 MiB，与核心侧新增大缓冲区/逻辑镜像量级一致；RetroArch 前端 +12 MiB 只能真机确认。
- `lr_release_buffers()` 释放 `hd_front`；`test_libretro_frontend --cycle`（两次 load/unload + state/restore）83 checks PASS、`test_libretro_frontend --pixel-format xrgb8888` 45 checks PASS（含 state restore），未发现崩溃/旧帧/悬空。
- 未运行 ASan/valgrind（环境无 valgrind；未额外构建 sanitizer 版）；Q10 实际 RSS/`GL_MAX_TEXTURE_SIZE`/1024 纹理兼容性为 **NOT TESTED / UNKNOWN**，必须真机授权后验证。

---

## 5. 静态审查报告摘要

详细见：`ra136-adapt/JAVA-FONT-HD-STATIC-REVIEW.md`

- 第一轮 Reviewer：**REQUEST CHANGES**
  - Major：HD 部分路径仍有逐像素 `memcpy`；旋转几何断言无条件接受未旋转尺寸；正式测试未覆盖 bpp=4 与故障降级。
  - Minor：几何矩阵缺少自动覆盖说明/记录。
- 已修复：
  - 所有 HD 路径改为行/列直接 typed pointer 读写，无逐像素 `memcpy`/helper；
  - `plain_allowed = !rot_swaps || g.env.rotation_set` 修正旋转断言；
  - `test_libretro_frontend.c` 增加 `--pixel-format xrgb8888` bpp4 测试能力并实跑 PASS；
  - validation-only 故障注入（HD_BYTE_LIMIT=1）8/8 精确验证降级；
  - 几何矩阵 32/32（LoopDemo 全画布严格 bbox==expected）。
- 第二轮 Reviewer：**APPROVE WITH COMMENTS**
  - 前次 Major 全部关闭；确认 typed pointer 对齐/端序（BB10 ARM little-endian/冻结目标）、锁与冻结范围符合；
  - 唯一 Minor（128×160 bbox 容差）已通过 LoopDemo 严格边界矩阵关闭（32/32，0 非精确）；
  - Reviewer 声明未执行构建/测试/设备操作；构建与回归由本报告记录的实际执行结果支撑。

---

## 6. 未验证项与剩余风险

| 项 | 状态 | 说明 |
|---|---|---|
| Q10 真机字体画面/视觉确认 | **NOT TESTED / BLOCKED** | 需单独授权连接设备；离线指标/模拟不等于真机验收 |
| Q10 真机性能（2D RPG、3D/M3G 帧率/卡顿） | **UNKNOWN / NOT TESTED** | host 3.01–3.49× baseline；真机必须实测，否则不默认启用/发布 |
| Q10 Adreno200 `GL_MAX_TEXTURE_SIZE` / 1024 纹理 | **UNKNOWN** | `SET_SYSTEM_AV_INFO` 640→前端 reinit 需真机验证 |
| Q10 实际 RSS/前端 +12 MiB | **UNKNOWN** | 只读实测/日志确认；不达标需重新评审 |
| QNX 二进制运行期 | **NOT TESTED** | 仅完成 ARM 交叉编译检查，未安装/运行 |
| 全量 CTest 中 3 项失败 | 既有/环境 | `test_input_effect`/`test_key_codes` 路径假设；`check_libretro_option_docs` 既有选项缺文档；均非本补丁引入（详见 §3.3） |
| ASan/Valgrind 泄漏检查 | **NOT TESTED** | 环境无 valgrind；以 cycle/state 行为测试与资源释放静态审查替代，未声称零泄漏 |
| Big-endian 平台 | 不支持/不目标 | 冻结目标为 BB10/QNX ARM little-endian；bpp4 依赖 little-endian 约定 |
| 动态 3D/MMAPI 等广泛画面逐帧 HD 一致性 | 部分覆盖 | 静态/可控夹具与完整路径夹具通过；动态异步画面未逐帧像素比对（按冻结设计以功能/视觉回归为准） |

**未进行事项（需另行授权）**：Q10 连接/设备写入、BAR 构建/安装、Git commit/push、RC 替换/发布。

---

## 7. 证据文件索引

- 本报告：`ra136-adapt/JAVA-FONT-HD-IMPLEMENTATION-REPORT.md`
- 静态审查：`ra136-adapt/JAVA-FONT-HD-STATIC-REVIEW.md`
- 设计冻结：`ra136-adapt/JAVA-FONT-HD-DESIGN-FREEZE.md`
- 正式补丁：`ra136-adapt/experiments/java-font/impl/formal-hd.patch`
- 实验说明/复现：`ra136-adapt/experiments/java-font/impl/README.md`
- 验证脚本：`ra136-adapt/experiments/java-font/impl/tools/run_validation.py`、`tools/harness_impl.c`
- 结果：
  - `evidence/ctest_full.log`
  - `evidence/check_libretro_frontend.log`
  - `evidence/check_libretro_fonts.log`
  - `evidence/test_libretro_frontend_xrgb.log`
  - `evidence/cycle_state_test.log`
  - `evidence/logical_invariance.json`
  - `evidence/geometry_matrix.json`
  - `evidence/xrgb_bpp4_matrix.json`
  - `evidence/pointer_formula_check.json`
  - `evidence/fallback_matrix.json`、`fallback_validation.log`
  - `evidence/output_paths.json`
  - `evidence/font_metrics_formal.json`
  - `evidence/perf_bench.json`、`perf_skip_hd_work.json`
  - `evidence/qnx_configure.log`、`qnx_build.log`
