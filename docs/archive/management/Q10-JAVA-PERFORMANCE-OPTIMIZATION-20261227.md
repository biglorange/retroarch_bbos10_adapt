# Q10 Java 核心（nano_j2me）性能优化报告（2026-12-27）

> 独立维护任务报告；项目保持 `PROJECT-CLOSED / MAINTENANCE-ONLY`，不创建 M13，不修改 M11 正式基线/历史证据，不启用/合并 JIT，不 push。当前权威状态见 [`../../../PROJECT-STATE.md`](../../../PROJECT-STATE.md)；Q10 操作/权限唯一权威见 [`../../operations/Q10-DEVICE-OPERATIONS.md`](../../operations/Q10-DEVICE-OPERATIONS.md)。
>
> 本任务在上一轮 Java CPU Profile/JIT 评估（[`Q10-JAVA-CPU-PROFILE-JIT-20261227.md`](Q10-JAVA-CPU-PROFILE-JIT-20261227.md)）基础上，继续细分显示/呈现/VM CPU，并实施了经实测支持的 libretro port 性能优化。

## 1. 结论摘要

**`PASS WITH ISSUES` — 定位并优化了两个主要 CPU 热点，已完成主机构建/测试、QNX 交叉构建与 Q10 真机验证。** 在内容/负载相同的确定性 `FlashDemo` 真机基准上，生产核心游戏窗口进程 CPU 从 **`82.4%` 单核（`41.2%` 双核总能力）降至 `40.8%` 单核（`20.4%` 双核总能力）**，减少 **41.6 个百分点（约 50.5% 相对下降）**，`60 fps` 保持、0 error/2 条原有 GLSL WARN；另外以静态 `PatternDemo` 截图验证优化前后 **屏幕像素逐字节一致**（PNG SHA256 `cd46b61b...`）。JIT 现状保持归档/默认关闭，无 JIT 变更。

### 1.1 关键实测发现

1. **`lr_display_hd()` 的实际工作不是“2× 最近邻放大”**：2× 高清渲染已由 MIDP/Graphics 绘制阶段写入 480×640 ARGB8888 物理镜像（`render_quality.scale=2`，Canvas/screen 伴生表面）；`lr_display_hd()` 在每帧做的是 **480×640 ARGB8888 → RGB565 转换 + 640×640 letterbox 清零 + 逻辑 blit**。上一轮报告称其为“2× 软件缩放/镜像热点”不够精确，本次通过完整调用链/诊断计时纠正。
2. 在 `diag-base` 诊断构建、真实 Pac-Man 稳态（`t=50–95 s`）中，`lr_display_hd` 的 `HD_CONV` 中位数为 **754.4 ms/2 s（约 377 ms/s，约 6.3 ms/帧）**，占 HD 总计绝大部分；`HD_MEMSET` 仅约 18 ms/2 s（~9 ms/s，~0.15 ms/帧），`HD_BLIT` 约 17 ms/2 s，`HD_LOCK` 等待约 1 ms/2 s（可忽略）。
3. **VM 线程最大剩余热点是 `nj_midp_present()` 中 canvas→screen 镜像的再次展开**：`GFX_IMAGE`（`nj_gfx_draw_image` 把 Canvas 伴生/逻辑画面再展开/拷贝到 screen 镜像）在 Pac-Man 稳态约 **457 ms/2 s（~228 ms/s，~3.8 ms/帧）**；`PRESENT_ALL` 约 1261 ms/2 s（其中 HD_DISPLAY 约 795 ms/2 s）。
4. **paint()/MIDP/Graphics、调度与锁等待**（同一 Pac-Man 稳态）：`PAINT_ALL` 约 178 ms/2 s（~89 ms/s，约 9% 单核），其中 `PAINT_JAVA` 约 176 ms/2 s；`GFX_REGION`（Graphics drawImage/drawRegion 原生镜像绘制）约 111 ms/2 s（~55 ms/s，约 5.5% 单核）；`FRAME_SCHED` 约 182 ms/2 s，扣掉 paint 后 Java 调度本身仅约几 ms/2 s；port 锁等待 <0.1% 单核；稳定期 GC 0/s。`FlashDemo` 中 `PAINT_ALL` 约 136 ms/2 s（两次全屏 `fillRect`，60 paints/s），`GFX_FILLRECT` 约 116 ms/2 s（内存带宽/全屏写入主导）。paint 是剩余可优化项，但小于显示/呈现主热点，且位于共享栅格器路径，本次不冒险扩大改动。
5. **已实施并验证的优化**（`projects/java` 两个文件，源码细节见 §3）：
   - `lr_display_hd` RGB565 转码改为 32 位标量 pair + QNX ARM NEON 4 像素向量路径（Q10 启用 `-mfpu=neon`）；
   - 删除每帧对整幅 letterbox 输出的 `memset`（游戏区域每帧完整覆写，边条初始为 0 且回退/状态恢复会清零）；
   - 将 libretro `hd_present_any_surface` 设为 1，使已有 `NJ_PRESENT_CANVAS_DIRECT` 热路径对全屏不透明 Canvas 生效：直接呈递 Canvas 物理伴生表面，省去每帧向 screen 物理镜像的再次展开（仍保留逻辑 screen 更新用于存档/回退）。
6. **确定性 `FlashDemo` 诊断 A/B（基线→最终 diag-optN）**：负载完全相同（`paints 60/s`, `gfx 120/s`, `natives 379/s`, `60 fps`）；`HD_CONV` `742.8→296.6 ms/2 s`（-446.2 ms/2 s = -223.1 ms/s）；`GFX_IMAGE` `454.2→110.8 ms/2 s`（-343.4 ms/2 s ≈ -172 ms/s）；新增 `PRESENT_OPAQUE` 扫描约 25.2 ms/2 s（~12.6 ms/s）；`busy` `69%→31%`；进程游戏窗口 CPU **`85.7%→42.6%` 单核**。生产最终核心同负载真机 CPU **`82.4%→40.8%` 单核**。
7. **present 路径评估未与显示优化重复计数**：`retro_run()` 中 `hd_front→send` 的 `memcpy`（v2 profile `present` 字段）优化前后均约 **0.50–0.54 ms/帧（~30–32 ms/s，约 3% 单核）**，未随直接呈现自动消失；需要双/三缓冲所有权与并发安全改动，收益较小、风险较高，本次未改，明确保留为后续可选优化。直接呈现省掉的是 VM 线程 `nj_midp_present` 内的 `GFX_IMAGE`（~3.8 ms/帧）而不是这次前端复制，已单独计量。
8. **GL 下沉评估结论**：现有 `NJ_BUILD_LIBRETRO_HW`（可选 GLES2/GFX 加速）默认 OFF、依赖 `NJ_ENABLE_GFX_ACCEL=1` 与 `NJ_BUILD_GLES2_ACCEL=1`，并非与当前 RGB565 输出/全屏 letterbox 等价的显示缩放后端；要让 GL 代做 RGB565 转换/letterbox 需切换到 XRGB8888/不同输出几何或启用未验证的 HW 路径，带来输出格式/上传带宽（~819 KB→1.64 MB/帧）、前端兼容、存档/旋转语义与回归范围变化，当前没有证据证明净收益。因此本轮选择**保持 RGB565/640×640 输出几何不变的 CPU 端优化**（像素级等价、主机/真机验证可闭环），不启用 GL 下沉/不降低 `LR_HD_SCALE=2`（降 scale 会丢失 2× 高清字形/矢量渲染质量，不是等价优化）。

### 1.2 后续建议（本次未实施）

- 若继续优化：先评估 `nj_midp_present` 的 `present_canvas_opaque` 扫描缓存（同一 Canvas 未变更帧可复用不透明结果）或快速扫描；其次评估全屏 `fillRect`/`drawRegion` 镜像绘制（`GFX_FILLRECT`/`GFX_REGION`，当前剩余 paint 约 6–15% 单核）的向量化/写带宽优化。
- `retro_run` 的 `send` 缓冲拷贝（~30–32 ms/s）如未来要消除，建议设计明确的双缓冲所有权/背压协议（VM 不超过一个未消费帧）并做线程竞态/RetroArch 长期回归测试；不要用持锁调用前端回调的捷径。
- 继续保持 JIT 归档/默认关闭；本次无 JIT 变更。

## 2. 任务范围、基线与恢复核对

- 授权范围：本任务源码修改、诊断埋点、构建、测试、BAR/核心安装、Q10 真机测试、设备恢复、回归、文档与本地 commit；不 push；不合并/启用 JIT；不扩大到其他项目。
- 开始状态：根仓库 `main` HEAD `c928518`（上一轮 Java CPU Profile/JIT 报告），工作区干净；`projects/java` `bb10-clean` `53e4e95f` 工作区干净；`projects/retroarch` `c18ac95df`、`projects/mrp` `bf66fce` 干净。
- 本任务初建设备基线仍是上一轮恢复的 dev BAR（未重新安装 BAR；本任务只在授权测试范围内替换/恢复 appdata `data/cores/nano_j2me_libretro_qnx.so`，未改 `apps/.../native` 或正式 M11 BAR）：app `/apps/.../native/RetroArch` cksum `3888707383/1857176`；native assets cores `vmrp 430869504/311782`、`nano 1377884008/2961669`。
- 用户数据备份：`.work/q10-java-opt/backup/retroarch-userdata-pre-opt.tar`（20,244,480 B，SHA256 `7e6b433ae9e4f60867512af3a0de47391a362a7ea1765192479039bbd4c0a51d`）；`pre-cksums-rel.txt` 375 项（372 saves + 3 配置/历史）；`retroarch.cfg` `671725410/51449`、`retroarch-core-options.cfg` `2923845768/2959`、`content_history.lpl` `1424324192/8330`。
- 测试期间追加的临时测试内容（`flashdemo-opt.jar`、`patterndemo-opt.jar`、`loopdemo-opt.jar`）仅用于确定性/像素验证，结束时已删除；未覆盖原始内容文件。
- 设备中途异常已人工恢复：09:40 本地时段发现 192.168.123.108 ping 通但 TCP 22/端口全部 Connection refused，无法 SSH；按 Q10 规范暂停交由用户恢复（用户回复“已恢复 SSH，继续”），随后恢复测试；另有一次 `prod-base-pacman` 会话期间短暂 `device unreachable on all addresses`（已记录、未伪造，重跑成功）；一次早期 `diag-base-flash` 因遗留 LoopDemo RetroArch/探针超时失败（见 §6）。

## 3. 源码修改与实现理由

修改仅位于 `projects/java` 两个文件（独立仓库本地 commit，hash 见 §8；未改 core VM/栅格器/JIT）：

### 3.1 `src/port/libretro/nj_port_libretro.c`

1. **RGB565 行转换优化**（`lr_argb_pair_to_565` + `lr_565_row_from_argb`）：
   - 原实现用 64 位 pair 移位/掩码；QCC 4.6 在 32-bit ARM 上产生大量 spill，`lr_display_hd` 反汇编中转换循环约 40 条指令/2 像素。
   - 新标量回退使用 32 位 mask/or 的 pair 表达式（与旧 `lr_argb_to_565` 数学等价）；ARM NEON 路径一次处理 4 像素（`vshr/vand/vorr/vmovn/vld1/vst1`，约 14 条指令/4 像素），末尾像素走标量。
   - 保留 `lr_argb_to_565` 原语义和所有 bpp=4/旋转分支不变；`#if defined(__ARM_NEON__) || defined(__ARM_NEON)` 控制，主机/x86 走标量路径。
2. **移除 `lr_display_hd()` 每帧全幅 `memset`**：已逐分支核对（源码 `nj_port_libretro.c` `lr_video_init` 与 `lr_display_hd`）：`W=fb_w*k, H=fb_h*k`、`game_w/game_h` 为旋转后的 `native_w/native_h`，`gx/gy=game_x/game_y*k`；rotation 0/180 写满 `gx..gx+W-1 × gy..gy+H-1`（`W=game_w*k`, `H=game_h*k`）；rotation 90/270 交换目标宽高，写满 `gy..gy+W-1 × gx..gx+H-1`（`W=game_h*k`, `H=game_w*k`）；因此四条分支均完整覆盖 `game_w×game_h` 游戏矩形。letterbox 边条仅由 `calloc`（首次）或 `lr_hd_from_logical_locked()`（display_present 回退/存档恢复时完整 `memset`）清零，`lr_display_hd` 不写边条；`lr_video_init` 在几何变更时分配新 0 缓冲；host rotation 0/90/180/270 图案帧与 Q10 静态截图已验证无残留。因此可省掉每帧约 819,200 B 的无效清零（实测只占 ~0.15 ms/帧）。
3. **`hd_present_any_surface = 1`**：`lr_display_hd` 同步消费传入的任意同尺寸 ARGB8888 表面，没有常驻 GPU 镜像所有权，符合 `nj_port.h` 契约；因此把 libretro port 从保守的 0 设为 1，启用已有 `present_canvas_direct()`（`surfaces.inc`）对全屏不透明 Canvas 直接呈递其物理伴生表面；不修改其他端口/Vulkan 的 `hd_present_any_surface` 策略，也不改 `present_canvas_opaque` 判定条件。

### 3.2 `cmake/NjRunners.cmake`

- 对 `CMAKE_SYSTEM_NAME=QNX` 且 `CMAKE_SYSTEM_PROCESSOR` 匹配 `^arm` 的 `nano_j2me_libretro` 目标加 `-mfpu=neon`（只影响 port 目标；`nj2me` 静态库和其他平台编译参数不变）；Q10 `/proc/cpuinfo` 已确认 `Features: ... neon vfpv3`。NEON 由编译期 `__ARM_NEON__`/`__ARM_NEON` 宏选择，**没有运行时 CPU 探测/回退**；`-mfpu=neon` 沿用 QCC 默认 softfp ABI，不改变浮点参数传递约定，故与未加 NEON 的 `nj2me` 静态库 ABI 兼容；其他/非 QNX 构建未定义该宏时走标量回退。构建日志确认 `FLAGS` 含 `-mfpu=neon`，生产 `.so` 反汇编确认 `vshr.u32` 等 NEON 指令存在。

### 3.3 未采用的方案/原因

- **GL 下沉 / HW renderer**：现有可选 `NJ_BUILD_LIBRETRO_HW` 默认 OFF，需 `NJ_ENABLE_GFX_ACCEL`/`NJ_BUILD_GLES2_ACCEL`，不覆盖当前 `lr_display_hd` 的 RGB565 转换契约；切换 XRGB8888 会改变前端像素格式/上传带宽（2×）与颜色深度/测试预期；无 Q10 证据前不启用。
- **降低 `LR_HD_SCALE`/关闭 HD**：会改变 2× 高清 MIDP/字体/矢量渲染，属于画质回退，不是等价性能优化。
- **NEON 之外进一步改写 `present_canvas_opaque` 缓存**：当前扫描实测约 12.6 ms/s（FlashDemo）至 36.8 ms/s（Pac-Man），为小收益/需保证 Canvas 像素变更标识完备（Java `Image`/Graphics/原生路径），本次不改；保留为下一步。
- **`retro_run` `send` 拷贝改为零拷贝**：涉及 VM/前端缓冲所有权、异常/快进/多帧背压，当前收益约 30–32 ms/s 而风险较高，本次仅量化并记录。
- **paint/Graphics 共享栅格器重写**：稳定 Pac-Man paint 约 89 ms/s（主热点已让位给显示/呈现，优化后 paint 占比上升但仍需更大的共享光栅器改动/多标题验证），不在此维护任务中强改。

## 4. 诊断计时与调用链结果

诊断构建（`diag-base` 基于当前 `bb10-clean` + 仅 `.work` 诊断计时；后续 optA/B/N 同源）使用新增 `NJ_DIAG_TIMING` 计时（仅 `.work`，未入生产）：
- 显示：`lr_display_hd` 内 lock/memset/convert/blit 分段、`GFX_IMAGE`、`PRESENT_OPAQUE`、`PRESENT_DIRECT` 命中数；
- VM：`nj_midp_frame` 的 input/sched/post/paint/present/pace/total，`nj_midp_paint` + Java paint/Nokia items，`nj_hd_surfaces` 的 target/resolve/display，`nj_gfx` API 的 region/image/fillRect/text；
- 同时保留现有 v2 profile 2 s 行（`hd/blit/present/video/audio/insns/natives/gfx/paints/gc/heap`）与 `q10ctl live` 进程 CPU。

### 4.1 基线分阶段实测（Pac-Man，`diag-base` run `20261227T015218Z-diag-base-pacman-fc34e2`）

稳态 `t=50–95 s`（约 23 个 2 s 区间），diag 中位数（每 2 s 累计，括号换算为每秒）：
- `HD_CONV 754.4 ms/2s`（377 ms/s，~6.3 ms/帧）；`HD_MEMSET 18.1`；`HD_BLIT 17.1`；`HD_LOCK 1.0`；profile `hd` 中位约 `6.5 ms/帧`。
- `PRESENT_ALL 1261.0 ms/2s`（630 ms/s）：其中 `PRESENT_HD_ALL 794.7`（HD 显示 ~397 ms/s）、`GFX_IMAGE 457.3`（~228 ms/s，~3.8 ms/帧）、`PRESENT_OPAQUE` 0（direct 关闭）。
- `PAINT_ALL 178.3 ms/2s`（89 ms/s；`PAINT_JAVA 176.3`，`PAINT_NOKIA ~0`）；`GFX_REGION 110.8 ms/2s`（55 ms/s）、`GFX_FILLRECT/GFX_TEXT` 稳态为 0；`FRAME_SCHED 182.3 ms/2s`（其中几乎全部是 paint 调用）；`FRAME_PACE 538.9 ms/2s`（空闲/等待）；`FRAME_TOTAL ~1989 ms/2s`。
- 进程游戏窗口 live CPU `90.4%` 单核（`dt=37.78 s`, Δ`34.17 s`, n=5）；`60 fps`、`vm 16.8 ms/frame`、GC 0/s、heap 稳定。

> 说明：Pac-Man 脚本按键/菜单与场景状态会随命令耗时有差异（例如同一 diag-base run 早期 `t=48–50 s` 的 `GFX_REGION` 有 7080/7602 次/2 s、`PAINT_ALL` 362–392 ms/2 s；稳态段只有 3420 次/2 s、178 ms/2 s）。因此 Pac-Man 的显示专用指标（按 60 帧的 `HD_CONV`/`GFX_IMAGE`/`PRESENT`）可做增量 A/B，**总 CPU/Hz 的最终对比使用确定性 `FlashDemo`**。

### 4.2 各优化步骤的增量（Pac-Man diag 稳态；相同 60 fps 输出）

| 构建/run | `HD_CONV` ms/2s | `PRESENT_ALL` ms/2s | `PRESENT_HD_ALL` ms/2s | `GFX_IMAGE` ms/2s | `PRESENT_OPAQUE` ms/2s | `PRESENT_DIRECT`/2s | 说明 |
|---|---:|---:|---:|---:|---:|---:|---|
| `diag-base` `...015218Z...` | 754.4 | 1261.0 | 794.7 | 457.3 | 0 | 0 | 基线 |
| `diag-optA` `...015650Z...`（标量转换+去 memset） | 363.6 | 842.5 | 386.8 | 451.2 | 0 | 0 | 转换 -390.8 ms/2s（-52%）；场景 paint 不同，不比较总 CPU |
| `diag-optB` `...020003Z...`（+direct Canvas） | 362.6 | 559.0 | 382.7 | 97.7 | 73.5 | 120 | `GFX_IMAGE` -359.6 ms/2s；抵消扫描后 present 净省 ~159 ms/s（~16% 核） |
| `diag-optN` `...020449Z...`（+NEON） | 302.1 | 499.6 | 326.3 | 106.8 | 64.5 | 120 | NEON 再省 `HD_CONV` 60.5 ms/2s（~30 ms/s） |

### 4.3 确定性 FlashDemo 诊断对照（同一 fixture、同一脚本、完全可比的绘制负载）

`tests/fixtures/flashdemo.jar`（临时 `flashdemo-opt.jar`）：无按键导航，worker 每 100 ms 请求 repaint；实测核心稳定 `paints 60/s`、`gfx 120/s`（每 paint 2 次全屏 `fillRect`）、`natives 379/s`、`frames 60/s`。

| 指标（稳态 `t=20–60 s` 中位数） | `diag-base` `20261227T021312Z-diag-base-flash2-703155` | `diag-optN` `20261227T021625Z-diag-optn-flash-862a69` | 变化 |
|---|---:|---:|---:|
| 进程游戏窗口 CPU（live，单核%） | `85.7%`（Δ35.13/41.01 s，n=4） | `42.6%`（Δ17.59/41.24 s，n=5） | **-43.1 pp（-50.3%）** |
| `busy` / `fps` / `vm` | `69%` / `60` / `16.8 ms` | `31%` / `60` / `16.8 ms` | 帧率保持，VM busy -38 pp |
| `hd`（profile ms/帧） | `6.505` | `2.625` | -3.88 ms/帧（~-233 ms/s） |
| `HD_CONV` ms/2s | `742.8` | `296.6` | -446.2 ms/2s（-223 ms/s） |
| `HD_BLIT` ms/2s | `17.1` | `17.1` | 不变 |
| `HD_LOCK` ms/2s | `0.0` | `0.0` | 可忽略 |
| `GFX_IMAGE` ms/2s | `454.2` | `110.8` | -343.4 ms/2s（-172 ms/s） |
| `PRESENT_OPAQUE` ms/2s | `0`（direct 0） | `25.2`（direct 120 次/2s） | 新增 ~12.6 ms/s 扫描开销 |
| `PRESENT_ALL` ms/2s | `1241.9` | `454.2` | -787.7 ms/2s |
| `PAINT_ALL` / `GFX_FILLRECT` ms/2s | `136.0` / `115.8` | `132.9` / `112.3` | 工作量一致（无优化变化） |
| `present`（profile，ms/帧） | `0.505` | `0.535` | 前端 send 拷贝不变（~30–32 ms/s） |
| `video` / `audio` 墙钟（ms/s） | `941.35` / `16.6` | `927.0` / `22.9` | 前端 vsync/GL 与音频波动 |
| 日志 error / WARN | 0 / 2 | 0 / 2 | 无新错误 |

> 注：`diag-base-flash` 该次 live 11 poll 中 1 次 SSH timeout（`had_errors=true`），其余 10 次成功；`diag-optN-flash` 11/11 成功。两次 session 均 rc=0、cleanup confirmed、finalize complete。

### 4.4 生产最终核心真机验证（无诊断计时/无 profile）

- **FlashDemo 生产 A/B**（同一 fixture/脚本，50 s 游戏窗口）：
  - 基線 `prod-base-flash` run `20261227T022431Z-prod-base-flash-efaf11`：live CPU **`32.02 s / 38.84 s = 82.4%` 单核（41.2% 双核）**，n=5；10 poll 中 1 次 SSH timeout；0 error/2 WARN；`Average monitor Hz: 59.962823 (9.730% deviation)`；finalize complete；raw log 16,238 B/cksum `723838332`/SHA `86d6a3db...`。
  - 优化 `prod-opt-flash` run `20261227T022716Z-prod-opt-flash-666f7d`：live CPU **`16.62 s / 40.73 s = 40.8%` 单核（20.4% 双核）**，n=5；10/10 poll 无错误；0 error/2 WARN；`Average monitor Hz: 59.995200 (12.838% deviation)`；finalize complete；raw log 16,240 B/cksum `2487071167`/SHA `6be18f74...`。
  - **结论：相同确定性负载 CPU 约减半（-41.6 pp / -50.5% 相对），仍保持约 60 fps，无错误/无像素回退证据。**
- **生产优化核心 Pac-Man 功能回归**：run `20261227T023000Z-prod-opt-pacman-bf5561`（13/13 live poll 成功，cleanup confirmed，finalize complete；raw log 19,943 B/cksum `2980269743`/SHA `1df2b695...`）：成功加载 `running Pacman`、执行方向键脚本、`escape` 正常退出，0 error/2 原有 Stock GLSL WARN；游戏窗口 live CPU 61.4% 单核（n=5，场景/按键时序与基线不同，不能直接作为 A/B 降幅）；`Average monitor Hz: 58.668231 (19.776% deviation)`。同日基线生产 Pac-Man `prod-base-pacman2` run `20261227T024237Z-prod-base-pacman2-8e9c3e`：12/13 poll 成功、0 error、CPU 84.0% 单核（n=4，场景不同）、`Average monitor Hz: 59.998800 (6.836%)`。诊断 profile 显示音频回调偶发阻塞（`audio` 墙钟 500–880 ms/s 时帧率短时降到 40–55 fps，基线与优化都会出现），是独立环境/音频同步抖动，不是本次显示/呈现改动引入；因此不能仅凭单次 Pac-Man monitor Hz 偏差判回归，主结论使用负载完全相同的 FlashDemo + 逐字节截图验证。
- **像素/旋转/letterbox/格式正确性**：
  - 新增临时 `PatternDemo`（固定 ARGB 渐变图案 + 两个色块、不主动 repaint、全屏像素可校验）在 Q10 上分别运行基线与优化核心并 `q10ctl screenshot`：
    - baseline screenshot run `20261227T023811Z-pattern-base-46a3f5`，optimized run `20261227T023625Z-pattern-opt-9c70fe`；
    - 两者 PNG 均 52,243 B、SHA256 完全一致 `cd46b61bb571fe3c0ec44bcb144e6de02528b7c9a693c812a34ccc3f6c450714`；设备 raw BGRA 2,119,680 B SHA256 `b4292145...` 一致；RGB 像素逐字节相同（720×720，中心 `(132,125,173)`，unique colors 5,828）。验证了 NEON 转换在 Q10 真机上的逐位等价、直接 Canvas 呈递像素等价、去 memset 不引入边条残留。
  - Host 帧导出对照（baseline vs optimized，`--pace-us 16667`）：`flashdemo`、`repaintdemo`、`cvdemo`、`imagesdemo`、`savedgfx` 的非黑已绘制帧逐字节一致；静态 PatternDemo 在 RGB565/XRGB8888、rotation 0/90/180/270、letterbox on/off、screen 320x240 下，所有非黑图案帧的 SHA256 集合完全一致（部分采样序号为初始空白帧，仅反映 fixture 首次绘制时机，不是像素差异）。
  - 转换公式 100,000 组随机 ARGB pair + 14×14 边界组合（全 0/全 1/alpha/单色通道等）主机验证与旧 64 位公式输出逐位一致；主机 `-mfpu=neon` 未启用时走标量分支，Q10 真实 NEON 分支由上述截图与运行验证。

## 5. 进一步细分与未优化项

- **paint / MIDP / Graphics**：Pac-Man 稳态 `PAINT_ALL 178 ms/2s≈89 ms/s`，其中 `PAINT_JAVA` 占绝大部分；`GFX_REGION` 约 111 ms/2s≈55 ms/s；无 `GFX_TEXT/FILLRECT` 稳态调用（菜单/加载阶段有）。FlashDemo `PAINT_ALL 136 ms/2s≈68 ms/s`，`GFX_FILLRECT 116 ms/2s≈58 ms/s`（全屏写内存带宽主导）。结论：paint 是剩余热点（约占游戏窗口 6–15% 单核，取决于场景），但优化的显示/呈现已从 ~90%→~43% 单核；paint 共享 `nj_gfx` 光栅器，跨内容风险较高，本次只做诊断、不改写。
- **调度/锁等待**：`FRAME_SCHED` 几乎全部由 paint 调用占据（同场景下 `PAINT_ALL≈FRAME_SCHED`），调度本身开销很小；`HD_LOCK` 约 0–1 ms/2s（锁等待可忽略）；`HD_TOTAL` 中转换占 90%+，`HD_MEMSET` 小项已去；`retro_run` send 拷贝 ~0.5 ms/帧仍保留。
- **present 路径**：直接 Canvas 模式仍需逻辑 screen 更新 `nj_gfx_draw_image`（240×320 RGB565，`GFX_IMAGE ~0.8 ms/帧` in optN）与 `present_canvas_opaque` 扫描（0.2–0.6 ms/帧）；`retro_run`→`video_cb` 的 send 拷贝 ~0.5 ms/帧。已经区分并量化，避免重复计算收益。
- **音频回调偶发阻塞**：profile 中 `video`/`audio` 墙钟偶发互换（audio 500–880 ms/s 时短时帧率 40–55 fps），基线与优化都会出现且与本次显示改动无因果；`Average monitor Hz` 统计因此存在 run-to-run 方差（见 §4.4）。该现象未在本任务展开调查（不属于本次优化范围），长时/HZ 稳定性需后续单独评估；FlashDemo 的 CPU 对比仍明确（负载相同且时间差显著）。

## 6. 失败/异常记录（保留证据，不隐藏）

1. **LoopDemo 临时 fixture 在 libretro 下不返回**：`diag-base-loop` run `20261227T020830Z-diag-base-loop-b82022`（session rc=0、cleanup confirmed、finalize complete，但 `LoopDemo.startApp()` 永不返回，`prof` 只有 top/sleeptop、无帧/无 prof t=；随后发现 RetroArch 进程仍在运行，`q10ctl key escape` 未能结束，最后用测试期应用终止（SIGTERM）清理；`loopdemo-opt.jar` 已删除）。记录为 fixture/libretro 生命周期限制，未据此修改产品代码；未用于任何性能结论；无用户数据残留（相关空 saves 目录已移除）。
2. **`diag-base-flash` 首次尝试失败**：run `20261227T021148Z-diag-base-flash-677a82`，session `ok=false, exit_code=1, error=pre-session device status failed: probe failed (exit 124): timed out after 30s`；当时设备上有遗留 LoopDemo RetroArch/网络状态；终止遗留进程后同一核心重跑成功（`20261227T021312Z-diag-base-flash2-703155`）。
3. **`prod-base-pacman` 首次尝试失败**：run `20261227T023400Z-prod-base-pacman-bec690`，`error=device unreachable on all addresses`（session pre 阶段，`duration_ms=58273`，未产生 live 数据）；随后设备恢复可达，重跑 `prod-base-pacman2` 成功并完整归档；未重试原 run、未丢弃失败记录。
4. **SSH/TCP 不可用（人工恢复）**：09:40 时段发现 TCP 22/端口全部 Connection refused，按规范暂停询问，用户恢复 SSH 后继续；具体原因未在本任务收敛，不修改设备安全/锁屏配置。
5. **Live poll SSH timeout**：`diag-base-flash`（11 次中 1 次 12 s timeout）、`prod-base-flash`（10 次中 1 次 timeout）、`prod-base-pacman2`（13 次中 1 次 timeout）均有记录；对应 CPU 差分只用成功样本并在表中标注样本数；其余有效 run 全成功。
6. **Pac-Man 场景时序差异**：`run-pacman.sh` 固定按键等待受 SSH/launch 耗时影响，Pac-Man 菜单/迷宫状态并非严格确定性，导致不同 run 的 `natives/gfx/paints` 工作量差异（如基线 diag 与 optA/B/N 的 paint/fx 计数不同）；因此本报告把 Pac-Man 用于功能与显示指标增量验证，把总 CPU 对比放在确定性 FlashDemo 与静态 PatternDemo 像素验证上，避免虚假收益。

## 7. 构建、测试与设备恢复

### 7.1 构建/测试

- QNX 交叉构建（官方 `projects/java/bb10-adapt/scripts/build-nano-136.sh`，`OUT_ROOT=.work/q10-java-opt/out-prod`）：**PASS**，生产核心 `.work/q10-java-opt/out-prod/cores/nano_j2me_libretro_qnx.so`，cksum `1992997825/2961850`，SHA256 `a8dd0a134f421fb511e0a0b4384280ffe153097b7668c30010a9ab0f98d92c9d`；构建日志仅原有警告；`-mfpu=neon` 已进入 port 编译 flags，二进制含 NEON 指令。
- 主机构建/测试：`cmake` + Ninja host build（`-DNJ_BUILD_TESTS=ON -DNJ_BUILD_SDL2=OFF -DNJ_BUILD_CLI=ON -DNJ_BUILD_LIBRETRO=ON`）**PASS**；选定 ctest 15/15 通过（1 项 `check_libretro_3d_keys` 因前置条件 skipped）：`test_clip`, `test_display_serially`, `test_canvas_direct`, `test_gfx`, `test_hd_surfaces`, `test_fullscreen`, `test_libretro_log`, `test_libretro_frontend`, `check_libretro_devices`, `check_libretro_cheat`, `check_libretro_option_docs`, `check_savedgfx`, `no_statics`（首次 `test_gfx` Not Run 是因未构建目标，补构建后通过；`check_sf2_loader`/`check_paint_pump` 等未纳入本次选定 ctest，未执行全套 200+ 测试，标注 `NOT TESTED`）。
- 诊断核心（`.work` 构建）：`diag-base` cksum `2964183244/2979304` SHA `4055136f...`；`diag-optA` `3387703555/2979304`；`diag-optB` `3820567655/2979304`；`diag-optN` `1826128929/2979485` SHA `ee067b25...`。所有诊断工具/补丁/日志在 `.work/q10-java-opt/`（git-ignored）。
- Host 帧对照/像素公式：§4.4 记录的 100,000 组随机 ARGB pair + 边界组合转换对照、5 个 fixture 非黑帧逐字节一致、PatternDemo 各旋转/letterbox/格式 nonblack hash 集合一致；主机 `test_libretro_frontend` + `check_libretro_devices` 通过。

### 7.2 主要会话与归档（均 `out/logs/test-runs/<run_id>/`）

| 用途 | run_id | 结果/清理 | raw log（bytes/cksum/SHA256 前缀或完整） | 关键数值 |
|---|---|---|---|---|
| 诊断基线 Pac-Man | `20261227T015218Z-diag-base-pacman-fc34e2` | rc0、cleanup true、11/11 poll、final complete | 72,601 / `3754047513` / `a8d26136...` | §4.1；CPU 90.4% |
| 诊断标量转换 Pac-Man | `20261227T015650Z-diag-opta-pacman-4d5399` | rc0、cleanup true、12/12、final complete | 76,174 / `132707594` / `628f985f...` | `HD_CONV 363.6` |
| 诊断+direct Pac-Man | `20261227T020003Z-diag-optb-pacman-f4ec52` | rc0、cleanup true、11/11、final complete | 73,460 / `2205380980` / `f2fc35f5...` | `GFX_IMAGE 97.7`、opaque scan 73.5 |
| 诊断+NEON Pac-Man | `20261227T020449Z-diag-optn-pacman-3d051a` | rc0、cleanup true、11/11、final complete | 73,468 / `3307725646` / `bf6c337f...` | `HD_CONV 302.1` |
| 诊断基线 FlashDemo | `20261227T021312Z-diag-base-flash2-703155` | rc0、cleanup true、10/11（1 timeout）、final complete | 61,532 / `633388426` / `3310c190...` | CPU 85.7%，§4.3 |
| 诊断优化 FlashDemo | `20261227T021625Z-diag-optn-flash-862a69` | rc0、cleanup true、11/11、final complete | 64,074 / `3438909878` / `4aa968ad...` | CPU 42.6%，§4.3 |
| 生产基线 FlashDemo | `20261227T022431Z-prod-base-flash-efaf11` | rc0、cleanup true、9/10（1 timeout）、final complete | 16,238 / `723838332` / `86d6a3db...` | CPU 82.4% |
| 生产优化 FlashDemo | `20261227T022716Z-prod-opt-flash-666f7d` | rc0、cleanup true、10/10、final complete | 16,240 / `2487071167` / `6be18f74...` | CPU 40.8% |
| 生产优化 Pac-Man 功能 | `20261227T023000Z-prod-opt-pacman-bf5561` | rc0、cleanup true、13/13、final complete | 19,943 / `2980269743` / `1df2b695...` | 0 error、功能回归 |
| 生产基线 Pac-Man（同日补充） | `20261227T024237Z-prod-base-pacman2-8e9c3e` | rc0、cleanup true、12/13（1 timeout）、final complete | 17,542 / `690053112` / `74a5a400...` | 0 error、CPU 84.0%（场景不同） |
| PatternDemo 优化截图 | session `20261227T023531Z-pattern-opt-run-e560e7`；screenshot `20261227T023625Z-pattern-opt-9c70fe` | session rc0、cleanup true；screenshot ok | 截图 52,243 B SHA `cd46b61b...` | 与基线 PNG 逐字节一致 |
| PatternDemo 基线截图 | session `20261227T023716Z-pattern-base-run-105765`；screenshot `20261227T023811Z-pattern-base-46a3f5` | session rc0、cleanup true；screenshot ok | 截图 52,243 B SHA `cd46b61b...` | 逐字节一致 |
| 失败/异常记录 | `20261227T020830Z-diag-base-loop-b82022`、`20261227T021148Z-diag-base-flash-677a82`、`20261227T023400Z-prod-base-pacman-bec690` | 保留原状，已处理现场 | 见 §6 | 无未清理残留 |

### 7.3 设备恢复最终状态（`.work/q10-java-opt/logs/final-device-state.txt`）

- 恢复用户数据：删除临时测试 jars（`loopdemo-opt.jar`、`flashdemo-opt.jar`、`patterndemo-opt.jar`）及产生的测试 saves 目录（`pac-man/`、`flashdemo-opt/`、`loopdemo-opt/`、`patterndemo-opt/` 及空 `files/`），恢复 `content_history.lpl` 为 `1424324192/8330`（SHA `3d73984c...` 来自备份 tar），删除任何 `saves/nano_j2me_profile.log`。
- 校验：`post-restore-cksums-rel.txt` 375 项（372 saves + 3 配置/历史）与 `pre-cksums-rel.txt` **100% 一致（mismatch 0）**；`find saves -type f = 372`；saves 目录 86 项与备份 tar 完全一致（无额外测试目录）；`retroarch.cfg` `671725410/51449`、`retroarch-core-options.cfg` `2923845768/2959`、`content_history.lpl` `1424324192/8330`。
- 核心/应用：app `/apps/.../native/RetroArch` `3888707383/1857176`；native assets `vmrp 430869504/311782`、`nano 1377884008/2961669`；appdata `data/cores` 两者同 cksum，uid `89`/gid `10192`/mode `755`；无 `q10-launch-request`；无 RetroArch/helper/q10ctl 进程；`isDeviceLocked=screenLocked`、`idleMode=idle`；独立 libscreen `keep_awakes=0`；Host 无 `q10ctl/plink` 残留进程。
- 说明：本任务未安装新 BAR/未改 M11 正式 BAR/未改 native assets；仅在授权测试内替换 appdata `data/cores/nano_j2me_libretro_qnx.so` 并在结束时恢复（baseline 内容来自本任务初始下载的 `device-core-baseline.so`，与 native asset cksum 一致）。

## 8. 代码身份、文档与独立审查

- `projects/java` 修改文件：`cmake/NjRunners.cmake`、`src/port/libretro/nj_port_libretro.c`；本地 commit **`e27957c4`**（`perf(libretro): speed up HD RGB565 conversion and direct canvas present`，分支 `bb10-clean`，未 push）。
- 根仓库文档：本报告 + `PROJECT-STATE.md` + `docs/INDEX.md` 更新；本地 commit 见本次交付记录（不 push；根仓库不跟踪子仓库源码）。
- 独立只读 Reviewer（会话 `ses_d4a9a1560ffefiC37T1ZBO3vgM`）：第一次完整审查结论 **`ACCEPTED WITH NOTES`**（无 MUST_FIX；SHOULD_FIX S1：去 memset 不变式需实际源码核实；S2：状态/§8 审查占位；OPTIONAL O1 措辞、O2 取整、O3 §2 Java 基线时效、O4 NEON 说明）。主 Agent 已核实/修复：§3.1 补充 rotation 0/180/90/270 覆盖与 letterbox/fallback 清零不变式，统一 ARGB pair 措辞与 -172 ms/s，补充编译期 `__ARM_NEON__`/无运行时回退与 softfp ABI 说明；定向复审（同会话）直接核验了 NEON/标量位等价、尾像素/对齐、去 memset 四旋转覆盖、`hd_present_any_surface=1` 契约与 `present_canvas_direct` 护栏、证据数值/哈希/截图/状态/INDEX，结论 **`ACCEPTED WITH NOTES`，无剩余 MUST_FIX/SHOULD_FIX**；S2/O3 由主 Agent 在本地提交后回填（本 §8、PROJECT-STATE 最近任务与 §2 Java `e27957c4`）；N1 `prod-base-pacman2` 已补入 `evidence-summary.json`（raw 17,542 B/cksum 690053112/SHA `74a5a400...`）；N2 大端 NEON 理论边界仅知晓（Q10/QNX ARM 小端且 `-mfpu=neon` 仅作用 QNX ARM，不改代码）。主 Agent 最终确认：375 项 pre/post cksum 全量 mismatch 0、86 目录一致、两张 PatternDemo PNG 均 52,243 B/SHA `cd46b61b...`、`docs/INDEX.md` 已登记、`projects/java` 工作区干净。

## 9. 未测项/限制

- 真机性能 A/B 主要基于确定性 `FlashDemo`（全屏 `fillRect` ×2/paint，60 paints/s、极低 Java 字节码）+ 静态 `PatternDemo`；真实游戏 `Pac-Man`/其他标题/3D/视频/多分辨率/多旋转的真机长时性能未逐一测试；未做 >10 分钟 soak、未测发热/功耗/长期稳定性、未录制视频/主观流畅度。
- 主机测试为选定 15 项 ctest（1 skipped），未执行全部 ctest 200+ 项；未跑 QNX 交叉编译测试目标（仅构建生产 libretro 核心与诊断核心）；未重新运行 JIT 分支。
- `check_sf2_loader`/`check_paint_pump` 等未执行/跳过；`test_libretro_wine`/SDL/Android/Vulkan 路径未测。
- `-mfpu=neon` 仅对 QNX ARM 的 libretro port 目标启用，依赖 BB10/Q10 NEON 硬件；其他平台保留标量回退但未本机实测其他 ARM 平台。
- 直接 Canvas 呈递继续依赖现有 `present_canvas_opaque` 判定；从全屏不透明 Canvas 切换到半透明/部分 Canvas 时的屏幕镜像历史状态语义沿用上游 `NJ_PRESENT_CANVAS_DIRECT` 已有契约，未增加新跨标题回归（多标题语料 `NOT TESTED`）。
- `Average monitor Hz`/帧时间偏差在基线与优化均受 Q10 音频回调偶发阻塞影响（诊断 profile 中 audio 墙钟突增与短时帧率下降可见）；本报告保留原始数值，不将其全部归因于优化或宣称零帧时间抖动；确定性 FlashDemo 平均 Hz 仍约 60.0。
- VM residual/paint 仅细分到 `PAINT_ALL/PAINT_JAVA/GFX_REGION/GFX_FILLRECT` 与锁/调度级别，未按具体 Java 方法/每个图形调用细分；`present_canvas_opaque` 缓存、send 零拷贝、paint 全屏写入优化未实施。
