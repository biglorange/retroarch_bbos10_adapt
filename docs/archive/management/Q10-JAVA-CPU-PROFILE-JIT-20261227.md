# Q10 Java 核心（nano_j2me）CPU Profile 与 ARMv7 JIT 实验实现评估报告（2026-12-27）

> 独立维护任务报告；项目保持 `PROJECT-CLOSED / MAINTENANCE-ONLY`，不创建 M13，不修改 M11 正式基线/历史证据，不启用 JIT 为默认，不合并/推送 JIT 实验分支；本任务未修改 `projects/java`、`projects/retroarch`、`projects/mrp` 跟踪源码/分支，未执行远程 Git 操作。当前权威状态见 [`../../../PROJECT-STATE.md`](../../../PROJECT-STATE.md)；Q10 操作/权限唯一权威见 [`../../operations/Q10-DEVICE-OPERATIONS.md`](../../operations/Q10-DEVICE-OPERATIONS.md)。

## 1. 结论摘要

**`PASS WITH ISSUES` — 已完成当前正式 Java 核心的低干扰真机阶段 Profile、线程 CPU 采样、现有 ARMv7 JIT 实验实现的 QNX 交叉构建与 Q10 真机对照，以及优化建议；JIT 默认仍保持解释器，设备/用户数据已恢复。** 主要限制：Profile 仅覆盖单款 Java 内容（《Pac-Man》）单一路径，未重跑 JIT 分支历史固定 `bench.jar`（历史结论仅作已标注的旁证），未运行 JIT 分支完整 Host 测试套件，未做长时 soak/视频观察；一次线程采样会话因收尾 `q10ctl status` 挂起超时，另有一次 JIT 会话的 live poll SSH 超时（两次均保留原始证据、不伪造数据）。

### 1.1 已证实的核心结论

1. **正式核心稳定迷宫阶段并非 GC/音频/EGL 瓶颈**：`profile-current-v2`（当前 `bb10-clean` + 仅诊断计时扩展）在 `t=55.4–93.4 s`（20 条 2 s 区间）中位数为 `60.0 fps`、`vm 16.8 ms/frame`、`busy 78%`、`idle 22%`、`GC 0.0/s`、`heap 2,471 K/32,768 K`（加载峰值 `14,114 K`）、`audio 18.3 ms/s`、`present 0.57 ms/帧`、`blit 0.13 ms/帧`。
2. **直接测到的最大单一 CPU 热点是核心内软件 HD 缩放镜像 `lr_display_hd()`**：`hd 6.50 ms/帧`（中位；均值 `6.536 ms`）× 60 帧 ≈ **`390 ms/s`**，约 **39% 单核**，约占 VM busy 时间（`78% ≈ 780 ms/s`）的 **50%**。该路径每帧对 640×640 RGB565 输出缓冲清零并对 `240×320` ARGB8888 画面做 2× 最近邻转换（`LR_HD_SCALE=2`、letterbox `640×640`，游戏区 `480×640`）。`lr_565_row_from_argb` 与 `lr_display_hd` 在 JIT 分支与当前正式分支源码完全一致，因此该结论同样适用于 JIT 对照运行。
3. **线程 CPU 采样与阶段 Profile 相互印证**：按 `pidin` 采集时间戳窗口 41.83 s 计，进程总 CPU `+38.505 s`（`92.05%` 单核）；未命名工作线程 `tid3` `+31.939 s`（**`76.35%` 单核**，与 VM busy `78%` 吻合，按创建方式/运行状态/RUNNING 状态及 CPU 占比**推断为 VM 线程**）；前端主线程 `tid1` `+6.042 s`（**`14.44%` 单核**）；`tid5 egl-win-31` `0.55%`、`tid7` `0.68%`。前端 `video` 回调墙钟约 `914 ms/s` 主要包含 vsync/呈现等待（主线程仅 14.44% 单核 CPU）。
4. **VM 线程剩余约 37% 单核（约 `366 ms/s`）尚未细分**：扣除 HD 缩放（~390 ms/s）与逻辑 blit（~8 ms/s）后，属于 Java 执行、MIDP/paint/图形原生及调度/同步等混合工作；稳定阶段 GC 为 0、堆稳定，不是 GC 热点。当前已排除“GC 主导”和“仅前端线程主导”，但不能把该残差进一步归为某一具体 MIDP/Java 子函数（需要下一轮更细计时）。
5. **现有 ARMv7 JIT 在 Q10 上实际启用并执行，但未带来可测的端到端收益**：`jitbase-jit-profile-diag` 日志 `jit stats: owned=1 compiled=707 executed=563295 bytecodes=6354398 declined=12948 faults=0 commit_failures=0 memory_failures=0 code_bytes=17672 peak_code_bytes=20604 code_evictions=644 method_map_evictions=72314 recompiled=21663 unsupported=10475 short=2473`。与同分支解释器版相比：两者均 `60.0 fps`、`busy 78%`、`vm 16.8 ms/frame`、进程窗口 CPU `92.3%` vs `92.2%` 单核、0 error/相同 2 条 Stock GLSL WARN；无可测改进。JIT 统计证明 QNX 可执行内存提交/执行路径工作且本次 0 guard fault、0 commit/memory failure，但代码缓存/方法探针映射存在明显换出活动（见 §5）。
6. **JIT 继续维持实验/默认关闭决定**：历史分支文档记录固定 `bench.jar` 上 JIT 比解释器慢 16–21%（`12,504 ms` vs `14,520 ms`，71% native，faults 0；本任务**未**重跑该 bench，仅作历史证据引用）；其默认不支持调用/返回等大量字节码，且本次 Pac-Man 对照无收益。无理由合并/默认启用或继续扩展覆盖；如未来重新评估，需要代码生成质量重设计（寄存器分配、减少栈访问/guards）并以真正字节码受限的工作负载验证。
7. **最高优先级优化方向**：优先评估消除/下沉核心内 2× 软件 HD 缩放（在保留清晰度/旋转/letterbox 正确性的前提下让前端 GL 缩放，或优化 CPU 转换/去掉不必要全帧清零）；理论上限约节省 `390 ms/s`（~39% 单核，实际需扣除 GPU/前端代价后测量），其次为 `present` 拷贝约 `34 ms/s`（~3.4% 单核）与对 VM 残差 ~37% 单核做更细仪器化后再优化。**本次未实施任何正式源码优化**，未改 M11/正式基线。

## 2. 范围、授权与边界

- 本任务授权范围：Java 核心性能诊断所需诊断源码修改（仅在 `.work/` 临时副本）、构建/验证/安装诊断 BAR 与核心、Q10 真机测试与数据采集、JIT 实验实现检查/构建/真机评估、报告/状态/索引文档与本地提交。
- 未做/禁止项（全部保持）：未把 JIT 启用为默认，未修改 `projects/java` 分支/提交/源码，未合并或推送实验分支，未 push/改远端/Tag，未修改 M11 正式 BAR/正式基线，未改设备持久锁屏/安全/认证配置，未重试密码/凭据解锁，未进行长时 soak 或大范围性能重写。
- 开始状态：根仓库 `main` HEAD `5cf75c1`（前序 Q10 基准任务），工作区干净；子仓库 `projects/retroarch` `c18ac95df`、`projects/java` `53e4e95f`（`bb10-clean`）、`projects/mrp` `bf66fce` 工作区干净；JIT 分支 `experiment/20261223/jit-armv7` @ `686bcaa901b15091d38835a9e659fba2efc97407`，merge-base `2f79cf3f75c70908856b3962d2b4b541fc50c589`，全程未改动。
- 诊断源码变更仅在 `.work/q10-java-diag/`（git-ignored）：`profile-hd-present.patch`（仅诊断 build 的 profile 计时扩展/修正）与 `jit-diag-stats-only.patch`（仅在 core 卸载时输出 `jit stats` 日志）。无正式跟踪源码变更。

## 3. 测试环境、基线、构建与诊断方法

### 3.1 环境与基线

| 项目 | 值 | 证据 |
|---|---|---|
| Host | Arch Linux x86_64，Python 3.14，PuTTY `plink`/QNX 交叉工具链（前序环境记录） | `.work/q10-java-diag/logs/`、前序 `.work/q10-benchmark/environment/host.txt` |
| 设备 | BLACKBERRY Q10 `192.168.123.108`，QNX 8.0.0 ARMv7（2× QCT Krait 1512 MHz，2 GiB RAM），屏幕 720×720 | `.work/q10-java-diag/logs/final-device-state.txt`、运行日志 |
| 已恢复基线应用/BAR | `out/releases/build-20261226-161156/RetroArch-BB10-1.3.6.3-ES2-dev-g4869d53-20261226-161156.bar`（84,053,763 B，SHA256 `0ed0b031bfe23063779a9dd7846f0eb559543858d5639ee9e00416c4e7e4f860`）；`/apps/.../native/RetroArch` cksum `3888707383/1857176` | `.work/q10-java-diag/logs/install-baseline-restore.log`、`final-device-state.txt` |
| 基线 cores | `vmrp_libretro_qnx.so` `430869504/311782`；`nano_j2me_libretro_qnx.so` `1377884008/2961669`（native assets 与 appdata `data/cores` 一致，uid 89/gid 10192/755） | `final-device-state.txt` |
| 用户数据备份 | `.work/q10-java-diag/backup/retroarch-userdata-pre-javadiag.tar`（SHA256 `73732dc0c015cb5758bc64325718351b90ce9dd77024881da5ae9d0333ff0ccc`）；375 个文件 + 86 个目录 | `.work/q10-java-diag/backup/` |
| 测试前基线校验 | `retroarch.cfg` `671725410/51449`、`retroarch-core-options.cfg` `2923845768/2959`、`content_history.lpl` `1424324192/8330`；`pre-cksums-rel.txt` 375 项 | `.work/q10-java-diag/backup/pre-cksums-rel.txt` |
| 内容/核心 | `/accounts/1000/shared/misc/retroarch/content/J2ME/ETC/Pac-Man.jar`（209 KiB，349 classes，heap 自动 32 MB，device generic）；核心 `nano_j2me_libretro_qnx.so` | 各 session 归档日志 |
| 核心运行选项 | `LR_HD_SCALE=2`；默认 `nano_j2me_screen=240x320`、`letterbox=enabled`、`rotation=0`、`fps=60`、`sleep=realtime`、`fastload=always`、`pixel format RGB565`、输出 `640×640`（`640×640×2 = 819,200 B/帧`，游戏区 `480×640`） | 源码 `nj_port_libretro.c` 与日志 `SET_PIXEL_FORMAT: RGB565`、`prof clock cap=60 fl=2` |

### 3.2 构建与诊断补丁

所有诊断 BAR 通过 `tools/build/repack-bar-136.py` 打包、`validate-bar.py` 校验 PASS，诊断安装脚本安装后同步 `/apps/.../native/assets/cores` 到 appdata `data/cores`（保留 owner/mode），设备 QNX 运行时从 `data/cores` 加载核心。

| 诊断构建 | 源码与配置 | 核心 cksum / SHA256 | BAR SHA256 |
|---|---|---|---|
| `profile-current`（v1，初始 profile） | 当前 `projects/java` `bb10-clean` `53e4e95f` + `NJ_LIBRETRO_PROFILE_TIMING=ON`；JIT/ENGINE off，SUPERINSTR on | `1772999033/2970626` / `ff76084624e756737173cd53289d18dc571a8700824ed869aeb28a48aba6e475` | `93bef806d553751f8a7bd4cb82a49f26e818f18b28635d4d5f4e2c3d7c708a9d` |
| `profile-current-v2`（正式 profile 数据） | `.work` 中 `projects/java` `bb10-clean` 归档副本 + `profile-hd-present.patch` + `NJ_LIBRETRO_PROFILE_TIMING=ON`；JIT/ENGINE off | `3676784089/2974604` / `6a32d77608677f3d2d6f1fc0634d28fb2532aab0f5d5aa90037c75596362cec2` | `d970e076e451e96ac059be13a4a9762e24f15d47f0a8b82379dd8c8da2f044f4` |
| `jitbase-interp-profile`（同分支解释器对照） | `.work` 中 JIT 分支 `686bcaa9` 归档副本 + `NJ_LIBRETRO_PROFILE_TIMING=ON`；`NJ_ENABLE_JIT=0`、`NJ_ENABLE_JIT_ARM=0`、`NJ_ENABLE_ENGINE=0`、SUPERINSTR on | `4022139917/2970424` / `85cbbf698a8bf145231e43d34c8ffaca0bdd662c7610baa5933a42b1f06f8b43` | `ae75c31983ecf31facc43c509ebe51b21e89ea1c8bf9a3933867621391a4a01a` |
| `jitbase-jit-profile-diag`（JIT 对照） | 同分支 `686bcaa9` 归档副本 + `jit-diag-stats-only.patch` + `NJ_LIBRETRO_PROFILE_TIMING=ON`；`NJ_ENABLE_JIT=1`、`NJ_ENABLE_JIT_ARM=1`、`NJ_ENABLE_ENGINE=1`、`NJ_JIT_ARM_CALL_EXITS=0`、`NJ_JIT_ARM_THUMB=0`、`NJ_JIT_ARM_VFP=0`、`NJ_JIT_ARM_IDIV=1`、`NJ_JIT_INCORE_PROBE=0` | `2465938140/3034686` / `9086715162a18c7792d5593385315bd162f46e150170f86418c03a4df37dd10a` | `92963be1210a9006f0a3410e7963b3cd4a98de6da61fa4a9ea8b766b7bfd7f2e` |

- **`profile-hd-present.patch`（仅诊断构建）**：不改业务逻辑，只修正现有 `NJ_LIBRETRO_PROFILE_TIMING` 的显示阶段统计盲点：
  - 原正式 profile 输出 `blit 0.00ms x0 present 0.00ms x0`：libretro 路径实际使用 `hd_scale=2` 的 `lr_display_hd()`，`pf_blits` 只在未走的 `lr_display_present()` 递增；`pf_pcopy_us` 实际在 `retro_run()` 中累计但分母是 `pf_blits=0` 而被隐藏。
  - v2 仅在 `.work` 诊断副本中在 `lr_display_hd()` 外层计时 `pf_hd_us`/`pf_hd_calls`，用 `pf_blit_us/pf_blits` 记录 `lr_display_hd()` 内最后一次逻辑 `lr_blit()`，并把 `present` 改为按 `pf_calls`（`retro_run` 调用）统计 `pf_pcopy_us`（当前 `hd_scale>1` 路径为 `hd_front→send` 的 819,200 B `memcpy`）。所有输出字段名/语义在报告与原始 profile 中保持可追溯。
  - `profile-current` v1（未含 v2 补丁）的第一次会话数据保留在 `.work/q10-java-diag/logs/profile-current/`；后续结论使用 v2 修正计时数据。
- **`jit-diag-stats-only.patch`（仅诊断构建）**：只在 `retro_unload_game`/VM 销毁前、`NJ_ENABLE_JIT && NJ_LR_PROFILE_TIMING` 下通过 `lr_prof_line()` 输出一行 `jit stats:`（与 core 日志同一份 `nj_jit_get_stats` 数据）；不改变 JIT 行为/policy。`NJ_JIT_INCORE_PROBE=0` 表示不编译/不运行 marker-gated 的 in-core 自测 fork 代码，但仍保留 QNX `mmap`/`mprotect(RX)`/`msync(MS_INVALIDATE_ICACHE)` `code_alloc`/`code_commit` 实现；本次 `commit_failures=0` 且实际 `executed=563,295` 即验证可执行内存提交与执行成功。
- **未使用的中间构建说明**：另有一个在加入 `jit-diag-stats-only.patch` 前构建的 `jitbase-jit-profile` 中转核心/ BAR（`.work/q10-java-diag/cores/jitbase-jit-profile.so` cksum `2301777866/3030516`；`RetroArch-BB10-1.3.6.3-ES2-diag-jitbase-jit-profile-20261227.bar` SHA256 `90b8240aae9ea7ee844a255e771fd7886efa74fe5b3295c5f0b591ddfc186b97`），已被带 stats 的 `jitbase-jit-profile-diag` 取代，未安装到设备、未用于本报告任何数据；`.work/q10-java-diag/bars/SHA256SUMS` 因此记录 5 个 BAR。

### 3.3 真机会话与脚本

- 统一使用 `q10ctl session --label ... --duration 180 --poll-interval 10 --json -- .work/q10-java-diag/scripts/run-pacman.sh <scenario>`；脚本流程：`launch` Pac-Man（`q10ctl launch --content ... --core nano_j2me_libretro_qnx.so`）→ 7 s → `return` → `q` → `q` → `q` → `GAMEPLAY_START` → 5 次方向键（`d w z a d`，每次等待 4 s）→ `GAMEPLAY_END` → `escape` 退出 → `sleep 6` → `q10ctl status` → 结束。每个 session 自动启动/清理自身 keep-awake。
- 会话前用 1 次无凭据上滑解锁（`q10ctl swipe --from 360,620 --to 360,180 --duration-ms 350 --steps 12`，每个锁屏事件最多 2 次；记录在 `.work/q10-java-diag/logs/unlock*.json`）；未尝试密码锁屏自动输入。
- 每次切换诊断核心前安装对应诊断 BAR（`install-bar-136.sh`，`BarDeploy` 耗时 >180 s，使用 ≥600 s timeout），校验 app/core cksum，并同步 appdata `data/cores`；每个有效会话结束后 `q10ctl finalize --user-confirmed --compression host` 完整归档。
- 测试顺序：`profile-current` v1 → 线程采样失败尝试（见 §8.2）→ 修复/重建 v2 → `profile-current-v2` → `jitbase-interp-profile` → `jitbase-jit-profile-diag` → 恢复基线 BAR 并核对核心/数据。测试前后均有备份/校验，未同时运行后台 keep-awake 与后三个有效 session（失败尝试期间曾存在本任务早期启动且残留的后台 keep-awake supervisor，已单独清理并在 §8.2 记录）。

## 4. 真机 Profile 结果（当前正式 Java 核心）

### 4.1 有效 v2 会话与稳态区间

- 有效 run：`20261226T170854Z-diag-profile-current-v2-pacman-6164c8`（`out/logs/test-runs/.../`；session rc=0、`test_rc=0`、`cleanup_confirmed=true`；12/12 live poll 成功、0 error；finalize `status=complete`、`evidence_complete=true`；raw log 53,553 B / cksum `329484477` / SHA256 `0c4f063e745ff8db94ad2a42bc7ced8c515b2f5e3ee723b6740570abdcb8dc57`；gz 7,044 B / SHA256 `e898fc1153791dcbd38bcb3b263461036285530bc5f74e56739a5134ca152bcd`）。
- Profile 原始输出：`.work/q10-java-diag/logs/profile-current-v2/nano_j2me_profile.log`（159 行，51 个 `prof t=` 采样；SHA256 `276089209f98f30fa321b1165d69755612ebb752b2af54c67304012c61a89e7c`）。加载阶段有 1 个 `2862 ms` 长帧/加载快进峰（`t=3343ms`，至第一个画面呈现 `3343 ms`；`prof load` 显示 JAR 读取 13 ms、app 打开 462 ms、MIDlet 构造 470 ms、startApp 471 ms）。稳态分析取 `t=55,392–93,415 ms`（20 个 2 s 区间，位于 `GAMEPLAY_START` 后约 10–48 s 的迷宫运行阶段；`GAMEPLAY_START` 墙钟见 `.work/q10-java-diag/logs/profile-current-v2/timeline.log`）。
- 游戏窗口时间线：`GAMEPLAY_START→GAMEPLAY_END = 47.08 s`；总体 CPU 差分为 `92.6%` 单核（live poll 5 个窗口内样本，`dt=39.14 s`，CPU 增量 `36.24 s`；全运行 `91.8%`，`dt=93.77 s`，增量 `86.06 s`）。

### 4.2 稳态中位数（`t=55.4–93.4 s`，20 行）

| 指标 | 中位数 | 均值（参考） | 说明/推算 |
|---|---:|---:|---|
| RetroArch VM `vm` | `16.8 ms/frame`，`60.0 fps` | `16.775 ms` | `nj_midp_frame()` 墙钟/帧 |
| `vm busy / idle` | `78% / 22%` | `78.75%` | `busy = 1 - idle_us/dt`；空闲来自 `port.sleep/idle`（realtime 2 ms 级短睡，clock 显示 `sleep ~60–115/s req 2.0ms wait 2.0–3.0ms`；`vclock 1.00x real`） |
| `run` | `16.15 ms/call`，`60/s` | — | `retro_run()` 平均墙钟/60 Hz |
| `frames` | `60.0 /s` | — | 呈现帧率 |
| **`hd`（`lr_display_hd` 全程）** | **`6.495 ms/帧`（×60）** | **`6.536 ms`** | ×60 ≈ **`390 ms/s`**（均值 ≈ `392 ms/s`），约 **39% 单核**、约 **50% VM busy** |
| `blit`（逻辑 front blit） | `0.13 ms/帧` | — | ×60 ≈ `7.8 ms/s`（约 0.8% 单核） |
| `present`（`retro_run` pcopy/memcpy） | `0.565 ms/60 calls` | `0.566 ms` | ×60 ≈ `33.9 ms/s`（约 3.4% 单核） |
| `video`（前端 video callback 墙钟） | `913.9 ms/s` | `911.77 ms/s` | 墙钟含 vsync/swap 等待；不代表等量 CPU |
| `audio`（drain+callback 墙钟） | `18.3 ms/s` | `18.94 ms/s` | 约 1.8–1.9% 单核上限 |
| `insns`（打印精度 0.1M/s） | `0.1 M/s` | `0.11 M/s` | 粗粒度；仅解释器 dispatch（JIT 分支会包含 native 完成字节码）；不跨 0.1 档位过度解读 |
| `natives` / `gfx` / `paints` | `1,315/s` / `450/s` / `30/s` | `1,505.6` / `556.2` / `29.1` | 稳态迷宫；加载/转场区间显著更高（如 `natives` 最高 >13k/s） |
| `gc` / `heap` / `live` | `0.0/s` / `2,471 K/32,768 K` / `970` | — | 加载峰值 `14,114 K`（加载期有短暂 GC ~11.5/s）；稳态堆稳定、GC 0 |

- 加载/菜单阶段（`t≈3.6–31.7 s`）与迷宫稳态不同：呈现约 45–60 paints/s、`insns` 约 0.1–0.5 M/s、`natives` 约 1.5k–21k/s、`gfx` 约 0.3k–8.5k/s、加载峰值 heap `14,114 K`、GC 峰值约 `11.5/s`；表明加载/JAR/类初始化阶段与稳态运行是两个不同阶段，本任务高 CPU 稳态结论针对迷宫运行阶段。
- `present`/`hd`/`blit` 数据来自 v2 诊断修正（§3.2）；v1 正式 profile 会话（`20261226T165526Z-diag-profile-current-pacman-4feb5c`）的 raw log 49,582 B/cksum `3698934457`/SHA256 `b03438ef...` 仅用于确认原仪器盲点，不再用其 `blit/present=0` 作为结论。

### 4.3 线程 CPU 采样（对应约 41.83 s `pidin` 采集窗口）

来源：失败会话 `20261226T165903Z-diag-profile-current-threads-0b53c2` 的 `threads-start.txt`/`threads-end.txt`（`pidin times`/`ttimes`；该失败原因不改变采样期间进程 CPU 数据有效性，但会话本身 `cleanup_confirmed=false`，见 §8.2）。CPU 增量时间戳间隔以 `pidin` 采样启动时间 `threads-start.time=1798304409.902` → `threads-end.time=1798304451.734` = **`41.831 s`** 为分母；timeline 的 `THREADS_SAMPLE_start/end` 标记窗为 `41.700 s`，与 `.time` 有约 1.4–1.6 s 的命令启动/收尾偏差，因此下列百分比为按 41.831 s 计算的近似值（约 ±0.3 pp 边界误差）。进程 `utime+stime` 从 `42.815+0.891=43.706 s` 到 `80.589+1.622=82.211 s`，增量 `38.505 s` = **`92.05%` 单核**（与三个有效 session 的 live CPU 92–93% 一致）。

| 线程（采样名/状态） | 采样开始→结束用户 CPU (s) | ΔCPU (s) | 占单核 / 判定 |
|---|---:|---:|---|
| `tid1`（`p/native/RetroArch`，CONDVAR） | 8.326 → 14.368 | `+6.042` | **14.44%**；前端主线程 |
| `tid3`（`p/native/RetroArch`，RUNNING；无线程名） | 34.790 → 66.729 | `+31.939` | **76.35%**；按核心原始 `pthread_create` 无命名、RUNNING 状态及与 VM busy `78%` 吻合，**推断为 VM 工作线程** |
| `tid5`（`egl-win-31`，REPLY） | 0.268 → 0.497 | `+0.229` | `0.55%` |
| `tid7`（无线程名，REPLY） | 0.368 → 0.653 | `+0.285` | `0.68%` |
| 其他 (`tid2/4/6/8`) | ~0 | ~0 | <0.01% |
| 进程合计 | 43.706 → 82.211 | **+38.505** | **92.05% 单核** |

### 4.4 阶段分解判断

以 `profile-current-v2` 稳态中位数为基准，用线程采样占比与阶段计时合成（注意：跨会话组合，非同一时刻精确守恒；用于量级判断）：

- VM 线程约 `76.35%` 单核 ≈ `763.5 ms/s`；其中直接计时的 `hd` `~390 ms/s`（约 39% 单核）+ `blit` `~8 ms/s`，剩余 `~366 ms/s`（约 **36.6% 单核**，约 37%）为 Java/解释器执行 + MIDP 原生/paint/图形 + 调度/同步等混合残差（尚未细分）。
- 前端主线程约 `14.44%` 单核 ≈ `144 ms/s`；其中 `present` pcopy/memcpy 约 `34 ms/s`、audio 约 `18–19 ms/s`；其余约 `~92 ms/s` 为前端/GL/呈现准备等（由总主线程 CPU 减去上述两项推导，非独立直接计时；`video` 回调墙钟 914 ms/s 大部分是等待而不是 CPU）。
- EGL 线程 `0.55%`、`tid7` `0.68%`（其他小计约 1.2%）；GC 稳定阶段 0。总计约 `92.05%` 单核，与 live poll 的 `92.6%` 及前序基准报告的 83.7%（不同脚本/窗口/核心测量）同一量级；不同报告窗口不能直接当作同一绝对值，但均指向前端/核心 CPU 高占用。

## 5. ARMv7 JIT 实验实现评估

### 5.1 分支状态与已有证据（历史文档，非本次重测）

- 分支 `projects/java` `experiment/20261223/jit-armv7` @ `686bcaa9`（`bb10-clean` `53e4e95f` 与分支 merge-base `2f79cf3f`；分支为 5 个线性提交，默认关闭；未合并/未推送/未改变分支）。实验文档在分支 `docs/jit-research/STATUS-FINAL.md`、`STATUS-stage1/2/3.md`、`REPORT.md`、`IMPLEMENTATION-NOTES.md`。
- 历史 Q10 `bench.jar`（112,117,067 逻辑 bytecode，checksum `-136042548 s=5`）：解释器 fusion on `12,504 ms`（62,513,694 dispatches）；`SUPERINSTR=0` `11,957 ms`（112,117,067 dispatches）；ARMv7 JIT（`CALL_EXITS=0`）`14,520 ms`（71% native，compiled 32，faults 0）→ **JIT 慢 16–21%**；历史 AC profile 记录 paint 822–892 ms/s、Graphics API 64–80 ms/s、present ~1 ms/s、GC/decode 0、paint_insns 2.74M/s of 2.8M/s，结论是瓶颈在 paint() 内 Java 执行而非 C drawing。**这些是分支归档历史证据，本任务未重跑 bench.jar，不作为本次新实测数据。**
- 覆盖范围/遗留（分支文档）：A32 baseline block JIT；Stage1 基本整数/分支/循环/`ireturn` terminator；Stage2 `int`/`ref` 实例/静态字段与 `int/byte/boolean/char/short/ref` 数组 guards/faults；仍不支持默认调用/返回（`invoke*`/非 `ireturn`）、allocation、`long`/double/float、窄/宽/float 字段、`aastore`、`idiv`/`irem`、switch、monitor、`athrow`、未解析 CP、Object/String/Class 常量；可选 `NJ_JIT_ARM_CALL_EXITS=1` 历史 Q10 A/B 慢约 27%，默认 0；`NJ_JIT_ARM_THUMB=0`、`NJ_JIT_ARM_VFP=0`。QNX 代码提交路径为 `mprotect(RX)` + page-aligned `msync(MS_SYNC|MS_INVALIDATE_ICACHE)`（async fallback），无 `__builtin___clear_cache`。

### 5.2 本次 QNX 构建与 Q10 真机对照

- 两个对照核心均由同分支 `686bcaa9` 源码在 `.work` 构建、使用相同 `NJ_LIBRETRO_PROFILE_TIMING=ON`、相同 Pac-Man 脚本/参数/核心输出配置，差异仅在 JIT 开关与诊断 `jit stats` 日志；核心/BAR 身份见 §3.2。
- 有效会话：
  - `jitbase-interp-profile`：`20261226T171553Z-diag-jitbase-interp-pacman-11cc0a`（session rc=0，`cleanup_confirmed=true`，12/12 live poll 成功，finalize `complete`；raw 48,655 B/cksum `1814476982`/SHA256 `f8b7e3c17e4f4b027b432dd0bf3d2c32f1063a0445fa1d017adc9adb1cd6b60a`；gz 6,286 B；profile 155 行，SHA256 `f8c4af352747c77d09f6f065de0f88cf6ec6316cf856b842ca01b041baf504b7`）。
  - `jitbase-jit-profile-diag`：`20261226T172239Z-diag-jitbase-jit-pacman-d00390`（session rc=0，`cleanup_confirmed=true`，live 13 polls/12 ok/1 error：`2026-12-26T17:23:15Z ssh rc=124 timed out after 12s`，`had_errors=true`；finalize `complete`；raw 49,662 B/cksum `950155339`/SHA256 `8493d328d91a697d19fc1a76c555677fb3b7b7c48bf0dcc1d8bf57240cc94559`；gz 6,348 B；profile 160 行，SHA256 `6b775f5443a03e7292f7e87839717edbc0c85d3def81ba5264c1569cb9161a5b`）。

| 指标（稳态 `t=55–95 s` 中位数，20 行；进程 CPU 为 gameplay live 窗口） | 当前正式 `profile-current-v2`（参考，分支不同源） | `jitbase-interp`（同分支 JIT off） | `jitbase-jit`（同分支 JIT on） |
|---|---:|---:|---:|
| `busy` / `idle` | `78% / 22%` | `78% / 22%` | `78% / 22%` |
| `vm` / `fps` | `16.8 ms` / `60.0` | `16.8 ms` / `60.0` | `16.8 ms` / `60.0` |
| `frames/s` | `60.0` | `60.0` | `60.0` |
| 进程窗口 CPU（单核%，live） | `92.6%`（`dt 39.14 s`, Δ`36.24 s`） | `92.2%`（`dt 41.20 s`, Δ`37.97 s`） | `92.3%`（`dt 35.98 s`, Δ`33.21 s`） |
| `video` 墙钟 (ms/s) | `913.9` | `909.75` | `904.3` |
| `audio` 墙钟 (ms/s) | `18.3` | `20.6` | `24.45` |
| `insns`（0.1M/s 打印精度） | `0.1 M/s` | `0.1 M/s` | `0.2 M/s`（不足以证明加速；见备注） |
| `natives` / `gfx` / `paints` /s | `1315 / 450 / 30` | `1360.5 / 458.5 / 30` | `1406 / 475.5 / 30` |
| `gc` / heap / live | `0.0/s` / `2471 K` / `970` | `0.0/s` / `2470.5 K` / `970` | `0.0/s` / `2471 K` / `970` |
| monitor Hz（退出统计，2 条相同） | `59.988 Hz`（8.899% deviation） | `59.9988 Hz`（10.103%） | `59.9916 Hz`（9.894%） |
| 日志错误/警告 | 0 error / 2 WARN（Stock GLSL shader） | 0 / 2 WARN | 0 / 2 WARN |
| 加载/退出 | 正常加载/`escape` 退出 | 同 | 同；`jit stats` 输出见下 |

- **JIT 本机验证统计**（`jitbase-jit` 退出时日志/`nano_j2me_profile.log` 第 160 行）：`owned=1 compiled=707 executed=563295 bytecodes=6354398 declined=12948 faults=0 commit_failures=0 memory_failures=0 code_bytes=17672 peak_code_bytes=20604 code_evictions=644 method_map_evictions=72314 recompiled=21663 unsupported=10475 short=2473`。平均 `6,354,398 / 563,295 ≈ 11.3` bytecodes/block。
  - **已证实**：本次 JIT 确实被 VM 安装/拥有（`owned=1`）并实际执行 563,295 个 native block / 6,354,398 个 bytecode；`faults=0`、`commit_failures=0`、`memory_failures=0`；无 `[ERROR]/[FATAL]`，游戏完成相同输入/退出流程，说明 QNX 可执行内存提交与执行、guard/统计链路工作且本工作负载无运行时 guard 回退/提交失败。
  - **未观察到性能收益**：与同分支 JIT off 相比，稳态 `vm 16.8 ms/帧`、`busy 78%`、`60 fps`、进程 CPU `92.3% vs 92.2%` 均无变化；JIT 未降低 VM busy 或总 CPU。`insns` 打印仅 0.1M/s 精度且 JIT 分支 `vm->insns` 会把 native block 完成字节码计入（见分支 `nj_interp.c`），故 `0.1 vs 0.2 M/s` 不能解释为 JIT 加速或变慢；应以 busy/CPU/墙钟为准。
  - **代码缓存/方法映射活跃**：配置为 64 code entries/2-way、32 method entries/4096 B arena、hot threshold 8、min block 4、max block 64 bytecodes、`NJ_JIT_STATS=1`；`method_map_evictions=72,314`、`code_evictions=644`、`recompiled=21,663`（`recompiled_blocks` 按头文件定义为 probe-map 回收后复用已有 code entry，不是重新生成替换代码）。这反映 349 classes/多方法标题加载与运行期间 map/缓存频繁换入换出；即使 native 执行统计非零，仍不足以带来收益，且增加分析/探测开销是合理解释之一（但本次未单独 A/B 测 probe-only/cache 参数，标注为合理推断而非已证实根因）。
  - **历史与本次一致方向**：历史 `bench.jar` 纯字节码循环上 JIT 慢 16–21%（非本次重测）；本次 Pac-Man 实际游戏 JIT 无收益。结合 branch 文档已冻结的决定，维持 **解释器默认、JIT `ARCHIVED / EXPERIMENTAL / DEFAULT-OFF / NOT-FOR-RELEASE`**，不合并、不推送、不默认启用、不继续扩展覆盖。

## 6. 根因判断（区分已证实与待验证）

### 6.1 已证实

1. **HD 软件镜像缩放是当前可量化的最大单一热点**：`lr_display_hd()` 实测 `6.50 ms/帧`（≈ `390 ms/s`，约 39% 单核，约 50% VM busy），包含每帧全缓冲清零 + 2× ARGB8888→RGB565 转换 + 末尾逻辑 blit；`lr_blit()/present` 本身很小（`0.13+0.57 ms/帧`≈42 ms/s）。
2. **CPU 分布**：VM 线程约 76.35% 单核、前端主线程约 14.44% 单核、EGL/其余约 1.2%；总进程约 92.05% 单核。`video` 回调墙钟约 0.91 s/s 主要不是 CPU（主线程 CPU 仅 14.44% 单核），而是 wait/swap/vsync 等待。
3. **不是 GC 主导**：稳态 GC 0/s、live 970、heap 2.47 MB/32 MB 稳定；GC 仅加载阶段短暂出现（峰值 11.5/s、heap 峰值 14.1 MB）。
4. **JIT 不是当前瓶颈的解**：实际执行但无端到端改善；历史纯字节码 bench 反而慢 16–21%；默认覆盖率不含调用/返回、allocation、long/float 等。
5. **QNX JIT 运行机制已验证**：在本次 JIT 构建/设备上 `owned=1`、`executed=563,295`、`faults=0`、`commit_failures=0`、`memory_failures=0`，不再只是历史文档结论（但本次 `NJ_JIT_INCORE_PROBE=0` 未运行 marker-gated 自测；可执行路径本身由实际执行统计与正常游戏运行确认）。

### 6.2 待验证/限制

- **VM 剩余约 37% 单核（~366 ms/s）未细分**：可能包含 Java/解释器调度、MIDP `paint()`、MIDP/Graphics 原生绘制、锁/条件变量等待、内存拷贝/SIMD 等；现有 profile 只有总 VM busy 与运行时 `insns/natives/gfx/paints` 计数，没有按子系统计时；不能把残差直接断定成“Java 解释器”或“paint”单一原因。需要下一轮在 `.work` 诊断构建中给 `nj_midp_paint`/Graphics API/调度/锁等待加计时（不先改生产代码）。
- **单标题/单核心输出路径**：Profile 仅《Pac-Man》一个 J2ME 内容，只有 1 个 60 fps/240×320/2× HD 配置；其他标题、分辨率、旋转、`nano_j2me_screen`/letterbox 配置、无 HD 路径下的分布未测，不能外推所有 Java 游戏。
- **历史 bench.jar 未重跑**：历史 16–21% JIT 慢结论来自分支归档，不是本任务新数据；本次仅提供 Pac-Man 真机 A/B 与 JIT 统计。
- **未运行 JIT 分支完整 Host 测试套件**：本次验证为 QNX 交叉构建 + Q10 真机运行/日志；分支文档的 Host 测试计数未在本任务重跑，标记 `NOT TESTED`（本次）。
- **失败/异常会话**：线程采样会话因收尾 `q10ctl status` 探针挂起导致 180 s session timeout，`cleanup_confirmed=false`，之后设备独立核验 `KEEP_AWAKES=0`/helper gone；本任务早期启动且并存的背景 keep-awake supervisor 也出现 helper 消失/清理验证失败并已终止（详见 §8.2）。根因未在本任务定位，操作上建议不要在同一窗口并发使用 `keep-awake --background` 与 `session`，并给脚本中的 `q10ctl status` 加超时/显式 host（下一任务可补验证）。
- **测量噪声/仪器**：live CPU 为 10 s 低频 SSH 采样（JIT 会话 1 次 timeout，`n=5` 窗口样本）；`prof` 2 s 输出为墙钟/阻塞计时，`busy` 不等于纯 CPU 时间（与线程 CPU 交叉验证一致）；`insns` 只有 0.1M/s 显示精度；`video` 墙钟不等于 CPU 内部时间；前端 `~92 ms/s` 与 VM 残差 `~366 ms/s` 为差值推导，不是独立精确计时；线程采样 `pidin` 采集时间与 timeline marker 有约 1.4–1.6 s 偏差，单核百分比为近似值（±0.3 pp）。

## 7. 下一步优化方案与预期收益（基于本次实测）

| 优先级 | 方向 | 证据/预期收益依据 | 风险与验证要求 |
|---:|---|---|---|
| P0 | **消除/下沉 `lr_display_hd` 2× 软件缩放**（或优化 CPU 实现） | 直接计时 `6.50 ms/帧 ×60 ≈ 390 ms/s`（~39% 单核，~50% VM busy）；另 `present` memcpy `0.57 ms/帧 ≈ 34 ms/s` 在改用前端直接显示/GPU 纹理路径时可能一并减少。方案 A：若前端 GL 可接受原生 `240×320` 逻辑帧（或保持 `hd_scale=1`），由前端 shader/texture 完成 2×/letterbox 缩放/旋转，核心只做现有逻辑 blit；方案 B：保留核心输出尺寸但优化 2× RGB565 行转换（当前已做 2 像素 64-bit 打包；可评估 ARMv7 NEON/SIMD 或去掉全帧 `memset`/只在 letterbox 边缘清零/合并转换与清楚）。**上限收益**约 0.39 核（方案 A/B 需扣前端/GPU 代价后实测；不能预先承诺净收益） | 必须真机对比（同 Pac-Man 脚本 + 多分辨率/旋转/letterbox/图像像素校验/截图），确认颜色/清晰度/画面位置/存档状态兼容；不得削弱显示质量；若方案 A 清晰度不可接受则只推进 CPU 优化 |
| P1 | **对 VM 残差 ~37% 单核做更细诊断** | 当前 `busy 78%` 扣除 `hd`/`blit` 后 ~366 ms/s 未归因；稳定期 GC=0、heap 稳定、`natives ~1315/s`、`gfx ~450/s`、`paints ~30/s`。在 `.work` 诊断副本对 `nj_midp_paint`、`nj_gfx`/Graphics 原生调用、调度 `scheduler_frame`、锁/条件等待、`port.sleep` 之外的时间加累计计时，再决定是否优化 MIDP/图形路径 | 先诊断后改；避免无证据重写 VM/图形；验证多标题 + 既有回归测试 + 真机帧率/CPU/截图 |
| P2 | **前端呈现路径优化** | `present` memcpy `0.57 ms/帧 ≈ 34 ms/s`（~3.4% 单核）可直接测量；`video` 墙钟 914 ms/s 中主线程 CPU 仅约 145 ms/s，说明大部分是等待；前端 GL 余量约 90 ms/s（推导）。可在 P0 直接显示方案中一并消除/减少 `hd_front→send` 拷贝 | 若采用直接显示/零拷贝需验证帧稳定性/GL 生命周期/线程安全；收益上限 ~34 ms/s（present）+ 前端余量，低于 P0；不要为省 34 ms 引入同步冒险 |
| — | **JIT 实验分支** | 本次 Q10 Pac-Man A/B 无收益；历史 bench 慢 16–21%；默认覆盖缺口大；`method_map_evictions=72,314`/`code_evictions=644` 表明映射/缓存开销明显（但未做单独参数 A/B）。维持默认解释器、归档/不合并/不推送；不在当前继续扩展覆盖或开启 `NJ_JIT_ARM_CALL_EXITS`。若未来重启，先重设计代码质量（寄存器分配、减少栈访问/guards、调用边界、缓存策略）并在真正字节码受限负载上重新测量 | 任何 JIT 变更必须默认关闭、独立分支/证据、不得改变当前正式核心；PD 后续验证需独立完整测试/多标题/可回退 |

**预期收益表述边界**：P0 的 `~390 ms/s` 是本次直接测得的 `lr_display_hd` CPU/墙钟上界，不代表改后整机一定节省 39% 单核（前端 GPU/GL 或像素格式变更可能增加其他成本）；P1 是定位下一步真实收益的必要工作，当前不给未经测量的收益数字；P2 的 `~34 ms/s` 是 `present` 计时上界。所有收益均需在实现后以同一 Q10、同一内容/脚本、相同 `NJ_LIBRETRO_PROFILE_TIMING` 与线程/进程 CPU 采样复测。

## 8. 原始证据、失败尝试与设备恢复

### 8.1 有效会话与归档

| 场景 | session run_id | 结果 | 原始日志归档（`out/logs/test-runs/<run_id>/logs/log`） | 其他证据 |
|---|---|---|---|---|
| 正式 v1 profile | `20261226T165526Z-diag-profile-current-pacman-4feb5c` | ok/exit0/test_rc0；cleanup confirmed；12/12 poll；finalize complete | 49,582 B；cksum `3698934457`；SHA256 `b03438ef2f6f255dc545dc9ca8085b8eaba978ac52394a2f8208cec5831dfa3b`；gz 6,280 B | profile `.work/q10-java-diag/logs/profile-current/nano_j2me_profile.log`（152 行，SHA256 `0b0ce6c2...`） |
| 正式 v2 profile | `20261226T170854Z-diag-profile-current-v2-pacman-6164c8` | ok/exit0/test_rc0；cleanup confirmed；12/12 poll；finalize complete | 53,553 B；cksum `329484477`；SHA256 `0c4f063e745ff8db94ad2a42bc7ced8c515b2f5e3ee723b6740570abdcb8dc57`；gz 7,044 B | `.../logs/profile-current-v2/nano_j2me_profile.log`（159 行，SHA256 `276089209...`）；session JSON/finalize JSON |
| 同分支解释器 | `20261226T171553Z-diag-jitbase-interp-pacman-11cc0a` | ok/exit0/test_rc0；cleanup confirmed；12/12 poll；finalize complete | 48,655 B；cksum `1814476982`；SHA256 `f8b7e3c17e4f4b027b432dd0bf3d2c32f1063a0445fa1d017adc9adb1cd6b60a`；gz 6,286 B | `.../logs/jitbase-interp-profile/nano_j2me_profile.log`（155 行，SHA256 `f8c4af35...`） |
| 同分支 JIT | `20261226T172239Z-diag-jitbase-jit-pacman-d00390` | ok/exit0/test_rc0；cleanup confirmed；12/13 live poll（1 timeout，`had_errors=true`）；finalize complete | 49,662 B；cksum `950155339`；SHA256 `8493d328d91a697d19fc1a76c555677fb3b7b7c48bf0dcc1d8bf57240cc94559`；gz 6,348 B | `.../logs/jitbase-jit-profile/nano_j2me_profile.log`（160 行，SHA256 `6b775f54...`，末行 `jit stats`） |
| 线程采样失败尝试（保留） | `20261226T165903Z-diag-profile-current-threads-0b53c2` | timeout `exit_code=124`/`test_rc=-15`；`cleanup_confirmed=false`；device query 后 `keep_awakes=0`/helper gone | 失败原因与日志在 run 目录及 `.work/q10-java-diag/logs/profile-current-threads/` | `threads-start.txt`/`threads-end.txt` 有效采样；`post-status.err`、timeline、`post-status.json`（空） |
| 本任务早期后台 keep-awake hold（收尾异常） | `20261226T165520Z-java-diag-hold-c6bf86` | state `failed`：`cleanup_confirmed=false`、`helper_process_gone=true`、`independent_query.keep_awakes=0`、`done_ok=false`；主机 supervisor 已退出 | `out/logs/test-runs/20261226T165520Z-java-diag-hold-c6bf86/state.json` | `q10ctl keep-awake --stop` 输出 `.work/q10-java-diag/logs/java-diag-hold-stop.json` |

### 8.2 失败/异常记录（未隐藏、未重复无证据重试）

1. **线程采样会话超时**：`run-pacman` 流程在 `GAMEPLAY_END` 后执行 `q10ctl key escape`、`sleep 6`、`q10ctl status --json`，其中 `q10ctl status` 卡在探测（`post-status.err`：`probing 192.168.123.108 ... probing 169.254.0.1 ... probing 100.74.248.99 ...`），导致 session 180 s 超时终止；`post-status.json` 为空、timeline 无 `SESSION_COMMAND_END`。会话清理验证 `cleanup_confirmed=false`（`done_ok=false`、`context_destroyed=false` 等），但独立只读 root libscreen 查询 `keep_awakes=0`、helper pid 不存在；设备未被重启/未改锁屏。该失败会话的 `threads-start/end.txt` 采样数据有效，用于 §4.3（会话失败不等于采样数据无效）。后续有效 sessions 改用同一脚本但未再出现该超时（`status` 均正常）。
2. **背景 keep-awake supervisor 清理异常**：失败会话期间存在本任务早期启动的后台 keep-awake `20261226T165520Z-java-diag-hold-c6bf86`（supervisor pid 418183，helper pid 已消失）；会话清理后独立查询 `keep_awakes=0`，但 supervisor 状态仍为 active；执行 `--stop` 返回 `cleanup_confirmed=false`（supervisor 被 SIGTERM 本地终止、window/context 未确认销毁、`done=null`），`state.json` 最终 `state=failed`。Host 已无残留 `q10ctl`/`plink` 进程；随后再次独立查询 `keep_awakes=0`、`context_destroyed=true`、`ok=true`。**未证明**该并发是 `q10ctl status` 挂起/helper 消失的直接根因；后续三个有效 session 均在无后台 hold 的状态下运行并全部 cleanup confirmed。操作建议：同一时段避免背景 keep-awake 与 `session` 并行；脚本收尾的 `q10ctl status` 加超时/显式指定 host。
3. **JIT 会话 live poll timeout**：`jitbase-jit` 13 次 poll 中 1 次 `ssh rc=124 timed out after 12s`（`2026-12-26T17:23:15Z`），与前面基准任务 Pac-Man 会话出现 1 次 timeout 一致；session 后续 poll 成功、finalize complete、数据未伪造；CPU 差分使用 5 个有效窗口样本，报告已披露。
4. **仪器盲点修正**：v1 正式 profile `blit/present` 打印 0 是既有 `pf_blits` 计数路径与 `lr_display_hd` 不匹配导致（§3.2），不是实际耗时为 0；v2 诊断构建修正后得到 `hd/blit/present` 数据。正式跟踪源码未改，建议未来若把 profile 计时纳入正式工具，应把 v2 统计修正纳入独立变更/测试。

### 8.3 设备与数据恢复（最终核验）

- 测试前备份 `.work/q10-java-diag/backup/retroarch-userdata-pre-javadiag.tar`（SHA256 `73732dc0...`，375 文件/86 目录）在测试期间完整保留；测试后删除新增 `saves/nano_j2me/pac-man/`（4 个文件及空目录 `files/`）和残留 `saves/nano_j2me_profile.log`，恢复 `content_history.lpl` 为 `1424324192/8330`。
- 恢复后 `post-restore-cksums-rel.txt` 375 项（372 saves + 3 配置/历史）与 `pre-cksums-rel.txt` **100% 一致（mismatch 0）**；`find saves -type f = 372`、目录 86 项与备份 tar 目录一致（无额外 `pac-man/`、无 profile）；`content_history.lpl` SHA256 `3d73984c...` 来自备份 tar。
- 恢复基线 dev BAR 后：`/apps/.../native/RetroArch` `3888707383/1857176`；`vmrp` `430869504/311782`；`nano` `1377884008/2961669`；native assets 与 appdata `data/cores` 一致，appdata core uid `89`/gid `10192`/mode `755`；无 RetroArch/helper/q10ctl 进程、无 `q10-launch-request`、`isDeviceLocked=screenLocked`、`idleMode=idle`、独立 keep-awake 查询 `keep_awakes=0`；Host 无 `q10ctl/plink` 残留进程。最终状态记录：`.work/q10-java-diag/logs/final-device-state.txt`、`final-saves-dirs.txt`。
- 本任务未修改设备持久锁屏/安全/认证配置，未解锁密码锁、未绕过认证；测试新增文件已全部清理并核对。

### 8.4 诊断/证据清单（本地工作目录，均 git-ignored）

- `.work/q10-java-diag/backup/`：`retroarch-userdata-pre-javadiag.tar`、`SHA256SUMS`、`pre-cksums-rel.txt`、`current-cksums-rel.txt`、`post-restore-cksums-rel.txt`、`content_history.lpl.restore`。
- `.work/q10-java-diag/cores/` 与 `bars/`：诊断核心 `.so` 与 BAR（身份见 §3.2）；`bars/SHA256SUMS` 保存 BAR 哈希。
- `.work/q10-java-diag/patches/`：`profile-hd-present.patch`、`jit-diag-stats-only.patch`、`nj_port_libretro.branch.orig.c`。
- `.work/q10-java-diag/logs/`：各 session JSON/finalize JSON、profile 原始文件、线程采样、安装日志、解锁记录、失败 hold 停止记录与最终设备状态。
- `.work/q10-java-diag/scripts/`：`run-pacman.sh`、`sample-pacman.sh`；`.work/q10-java-diag/analyze_runs.py` 与 `analysis-runs.json`（稳态/CPU 汇总计算，机器可读；报告数值可由这些原始 profile/session 数据复核）。
- `out/logs/test-runs/<run_id>/`：`q10ctl` 完整会话归档（`session/`、`live/`、`logs/log`、`logs/log.gz`、`final.json`、`SHA256SUMS`）；失败/异常 run 目录按原样保留。
- 根仓库仅新增本报告并更新 `PROJECT-STATE.md`/`docs/INDEX.md`；`out/`、`.work/` 均不入 Git，未改子仓库。

## 9. 未测项与限制（显式标注）

- `NOT TESTED`：JIT 分支完整 Host 测试套件/编码测试（本任务仅 QNX 交叉构建 + Q10 真机 Pac-Man 对照）；固定 `bench.jar` 的本次重跑；其他 Java 标题/分辨率/旋转/无 HD/不同核心选项；长时（>10 分钟）稳定性/发热/功耗；实时视频/主观连续手感；MRP/FCEUmm 场景（本任务仅 Java 核心）。
- `NOT VERIFIED`：VM 残差 ~37% 单核内部各子系统精确占比（仅总量与运行计数器）；前端主线程 ~90 ms/s 余量的内部细分（推导值）；JIT probe-map/code-cache 换出对无收益的具体贡献（未做 probe-only/缓存参数 A/B）；失败 `q10ctl status` 挂起和背景 keep-awake 并发异常的根因（未在本任务收敛；按安全边界停止重复尝试并清理）；`video` 回调内部等待/CPU 精确拆分（墙钟 + 线程 CPU 差分可见大部分为等待）。
- 本次所有真机操作在当前已授权 Q10 维护范围内完成；未修改持久安全配置、未自动解锁密码锁屏、未发布正式 BAR、未 push。

## 10. 独立审查记录

- 独立只读 Reviewer（会话 `ses_d4c8e9942ffeWGE1SqAbFbSqix`）复核报告与 `PROJECT-STATE.md`/`docs/INDEX.md`：**`ACCEPTED WITH NOTES`**，**无 `MUST_FIX`**；指出 1 项 `SHOULD_FIX`（S1：线程采样百分比分母应使用 `pidin` 实际采集时间戳约 `41.83 s` 而非 timeline marker `41.700 s`，并披露约 1.4–1.6 s 偏差）与 1 项 `OPTIONAL`（O1：`.work/q10-java-diag/bars/SHA256SUMS` 另有一个未在报告列出的中转 JIT BAR `90b8240a...`）。
- 主 Agent 已按 S1 将 §1/§4.3/§4.4/§6/§7 的线程百分比改为约 `92.05% / 76.35% / 14.44%`（分母 `41.831 s`）并标注 ±0.3 pp；按 O1 在 §3.2 补充说明该 `jitbase-jit-profile` 中转构建/ BAR 已被 `-diag` 版取代、未安装/未用于数据。Reviewer 核实一致项包括 Profile/JIT 稳态数值、线程 CPU 原始增量、JIT stats、补丁内容、设备恢复 cksum/无进程/锁屏状态、失败会话日志；Reviewer 未独立重算哈希/完整逐行比对 post-restore cksum/读取部分 JSON 与分支源码/历史 bench 数据（均由主 Agent 在本地原始文件中核对并记录为上述证据/`NOT_VERIFIED` 限制），Reviewer 结论不替代主 Agent 最终验收。
- 定向复审（同一 Reviewer 会话）：确认 S1/O1 已关闭、无新不一致、无剩余 `MUST_FIX`/`SHOULD_FIX`/`OPTIONAL`，最终总体 **`ACCEPTED`**；仅保留 Reviewer 工具限制类 `NOT_VERIFIED`（哈希/逐行 cksum/部分 JSON/分支源码/历史 bench 数据；主 Agent 已用本地原始文件核对并记录）。
- 主 Agent 最终验收：`git diff --check` 通过、链接检查无断链、根工作区仅上述 3 个文档变更、子仓库工作区干净、设备最终状态/数据恢复已核验；本地提交结果在任务交付中记录。
