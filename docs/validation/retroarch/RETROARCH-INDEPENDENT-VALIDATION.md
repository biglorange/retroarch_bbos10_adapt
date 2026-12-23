# RetroArch Independent Validation — Stage C

Date: 2026-12-22 (CST)  
Source baseline: `$PROJECT_ROOT/projects/retroarch` (`bb10-lfs64` / `93adc9c27a333cbacbe120d8de4f9c6a2012e164`)  
Scope: QNX/BB10 target build, QNX context/P03, video/input/audio drivers, LFS64 baseline, Java/MRP core ABI static compatibility, `release-lfs64` HEAD check review, remote branch DAG safety review, static code review, ELF/ABI/dependency/export checks, independent reviewer. Q10 device verification is not performed.  
Final status: **`PASS_WITH_LIMITATIONS`**

## A. 总体结论

| Status item | Result |
|---|---|
| `QNX_TOOLCHAIN_READY` | **PASS** |
| `RETROARCH_BUILD_PASS` | **PASS** |
| `QNX_CONTEXT_BUILD_PASS` | **PASS** |
| `VIDEO_DRIVER_BUILD_PASS` | **PASS** |
| `INPUT_DRIVER_BUILD_PASS` | **PASS** |
| `AUDIO_DRIVER_BUILD_PASS` | **PASS** |
| `LFS64_BASELINE_RETAINED` | **PASS** (`LFS64_INTEGRATED_AND_FROZEN_BASELINE_RETAINED`) |
| `JAVA_CORE_ABI_COMPATIBLE` | **PASS**（仅静态兼容） |
| `MRP_CORE_ABI_COMPATIBLE` | **PASS**（仅静态兼容；保留 MRP `DT_TEXTREL` 风险） |
| `RELEASE_HEAD_REVIEW_PASS` | **PASS**（审查完成；`release-lfs64` 脚本当前 HEAD 检查本身 **FAIL/需修复**） |
| `REMOTE_HISTORY_REVIEW_PASS` | **PASS**（审查完成；确认 non-fast-forward 风险） |
| `STATIC_REVIEW_PASS` | **PASS_WITH_FINDINGS** |
| `ARTIFACT_CHECK_PASS` | **PASS**（RetroArch 产物；MRP TEXTREL 为既有风险） |
| Q10 动态验收 | **`NOT_TESTED`** |
| **Total** | **`PASS_WITH_LIMITATIONS`** |

关键结论：

- RetroArch 正式 `bb10-lfs64` 分支构成 **QNX/BB10 目标构建成功**：`pkg/qnx` 的 Momentics ES2-Release 单 TU `griffin.c` 构建路径经由 `qcc` 实际完成，输出 `RetroArch` 1,846,769 B（SHA256 `239c49df…7342548`），0 errors / 0 warnings（build log 0 bytes）。
- P03（`qnx_ctx.c` 将 `video_info` 传入 `video_monitor_get_fps`）已提交在正式 HEAD 中并实际编入目标产物；预处理和反汇编均确认调用链进入最终 binary。
- LFS64 正式基线保持：`-D_FILE_OFFSET_BITS=64`、`off_t=8` / `long=4`、`fopen64/open64/lseek64/stat64/readdir64` 导入与历史 release-lfs64 binary 一致；未重新开展 LFS64 研究。
- Java `nano_j2me_libretro.so` 与 MRP `vmrp_libretro_qnx.so` 与本轮 RetroArch 在 ELF32/ARM/EABI5/soft-float、25 个 Libretro 导出符号和目标依赖上静态兼容；**这不代表 core 已成功加载或运行**。
- `release-lfs64` 脚本存在确认缺陷：硬编码 `79bfcb19` 作为 source HEAD，而正式分支 HEAD 是 `93adc9c27`（P03 已提交），当前脚本对正式分支必然在 `line 109-111` 失败；后续还错误地要求 P03 为未提交工作树 diff；并且清理逻辑会删除历史 release-lfs64 输出目录中的历史 BAR。本轮未运行该 release 命令。
- 远端 `origin/bb10-lfs64`（`9e8edbef3`）与本地 `bb10-lfs64`（`93adc9c27`）tree 相同（`4c1d83dd…`）但提交图不同，互不为祖先；直接 push 是 non-fast-forward，不应强推。
- 静态审查确认多项非阻塞构建但影响运行的高/中风险问题：QNX touch release 越界索引、QNX trackpad 数组指针比较、QSA 初始化失败返回 `(void*)-1`、QNX context 初始化失败路径错误释放 `gl_t*`、screen 资源未清理、`platform_qnx.c` 路径/命令拼接问题。Q10 动态行为全部 `NOT_TESTED`。
- 独立 Reviewer 复核结论为 **`PASS_WITH_LIMITATIONS`**（限定为构建与静态验证；若阶段标准要求运行可靠性/发布就绪则应视为 FAIL/BLOCKED）。

## B. 正式源码分支、HEAD、Git 状态

| 对象 | 现场结果 |
|---|---|
| 根管理仓库 | branch `master`，HEAD `738cda076c730873ed54744e4413adf3d53ff90d`；staged=0，unstaged=63，untracked_top=24（文档更新前） |
| 正式 RetroArch | path `$PROJECT_ROOT/projects/retroarch`；branch `bb10-lfs64`，HEAD `93adc9c27a333cbacbe120d8de4f9c6a2012e164`；tree `4c1d83dca1d92c4f39b9198f06579d4aab0b8ba3` |
| RetroArch 工作区 | staged=0，unstaged=0，untracked=0，dirty=0 |
| RetroArch index/config SHA256 | index `f1a8f4a99d64a181bd5acf79094f097f4722e16bd806165c140f7a53600f6678`；config `2c6a90ac9e4a6e0d364fb893893eb9942f19d3297a2bef716422d0e400f610ce` |
| remotes | `origin https://github.com/biglorange/RetroArchBBOS10.git`（fetch/push 同 URL） |
| 本地 refs | `refs/heads/bb10-lfs64 = 93adc9c27…`；`refs/heads/master = f6ebcebfe…` |
| 远端跟踪 refs | `refs/remotes/origin/bb10-lfs64 = 9e8edbef3…`；`refs/remotes/origin/master = f6ebcebfe…` |
| upstream 基线关系 | `79bfcb19cef9a937dea337bc56dbf23a25bde2a2` 是 HEAD 的父提交（`HEAD^`）且是祖先；`79bfcb19..HEAD` 共 1 个提交（P03） |
| P03 提交 | `93adc9c27 qnx: pass video_info to video_monitor_get_fps (P03)`；仅修改 `gfx/drivers_context/qnx_ctx.c`，+1/-1 |
| `.gitmodules` / submodule | 无 `.gitmodules`；`git ls-tree -r HEAD` 中 gitlink 数为 0 |
| Java 正式仓库 | `projects/java` branch `bb10` / `9925f37d…`，dirty=0；clean worktree `java-bb10-clean` / `bb10-clean` / `16221d75…` dirty=0 |
| MRP 正式仓库 | `projects/mrp` branch `bb10` / `fd7d794…`，保留五项既有 D1 未提交修改；clean worktree `mrp-bb10-clean` / `bb10-clean` / `25dd5762…` dirty=0 |
| MIDI 模块 | `modules/midi-synth` 无 `.git`，未修改 |
| 源码快照 | `git archive HEAD` 导出至 `/tmp/bb10-retroarch-validation/src`，无 `.git`；3193 tracked files 全部逐文件 blob hash 校验一致；snapshot manifest SHA256 `43b8703a…`（清单归档于 `artifacts/validation/retroarch/checks/snapshot-sha256.txt`） |

P03 精确 diff：

```diff
diff --git a/gfx/drivers_context/qnx_ctx.c b/gfx/drivers_context/qnx_ctx.c
--- a/gfx/drivers_context/qnx_ctx.c
+++ b/gfx/drivers_context/qnx_ctx.c
@@ -320,17 +320,17 @@ static bool gfx_ctx_qnx_set_resize(void *data,
 static void gfx_ctx_qnx_update_window_title(void *data, video_frame_info_t video_info)
 {
    char buf[128];
    char buf_fps[128];
 
    buf[0] = buf_fps[0] = '\0';
 
-   video_monitor_get_fps(buf, sizeof(buf),
+   video_monitor_get_fps(video_info, buf, sizeof(buf),
          buf_fps, sizeof(buf_fps));
    if (video_info.fps_show)
       runloop_msg_queue_push(buf_fps, 1, 1, false);
 }
```

P03 补丁 sha256 为 `f1bb1cb5823ac2b04b45be2f9dee01e9991f7293827d946d3130c505c83f9254`；正式 HEAD tree 与“`79bfcb19` + P03”内容一致（历史 release-lfs64 构建使用同一内容来源）。

## C. QNX 工具链和环境

| 项目 | 结果 |
|---|---|
| Toolchain root | `$PROJECT_ROOT/bb10-nanocoat/toolchain/bbndk`（BBNDK 10.3.1 / QNX 7.1） |
| `QNX_HOST` | `.../host_10_3_1_12/linux/x86` |
| `QNX_TARGET` | `.../target_10_3_1_995/qnx6` |
| Compiler | `qcc`（QCC 4.6.3），目标 `-Vgcc_ntoarmv7le`；ARMv7le，soft-float ABI |
| sysroot headers | 已确认存在：`EGL/egl.h`、`GLES2/gl2.h`、`GLES3/gl3.h`、`freetype2/ft2build.h`、`screen/screen.h`、`bps/{screen,navigator,event}.h`、`AL/{al,alc}.h`、`alsa/asoundlib.h`、`sys/asoundlib.h`、`png.h`、`zlib.h`、`sys/socket.h`、`pthread.h`、`packageinfo.h` |
| sysroot libraries | 已确认存在：`libbps`、`libpackageinfo`、`libsocket`、`libasound`、`libOpenAL`、`libpng`、`libc`、`libz`、`libscreen`、`libEGL`、`libGLESv2`、`libfreetype`、`libm`（含最终 NEEDED 版本） |
| target override | `${QNX_TARGET}/../target-override/usr/include` 存在 |
| SDL2/QNX | sysroot 无 `SDL.h`/`SDL2/SDL.h` 与 `libSDL*`；clean 分支没有可用的 QNX SDL2 frontend 目标 |
| 未执行的系统改动 | 未全局安装/升级/替换/重新配置 SDK、编译器或系统库 |

工具链结论：**`QNX_TOOLCHAIN_READY`**（实际完成 RetroArch QNX 目标编译与链接）。

## D. 正式构建入口、命令与依赖

### D.1 构建入口判定

- 根目录 `configure` 仅调用 `qb/*.sh`（autotools-style wrapper），`Makefile`/`Makefile.common`/`qb` 中无 QNX/BB10 目标定义；直接使用这些通用入口不是当前正式 BB10 构建路径。
- 正式 QNX 平台工程为 `pkg/qnx/.project` + `pkg/qnx/.cproject`：Momentics `ES2-Release` 配置，链接单个 `src/griffin.c`（`griffin/griffin.c`）与 NEON 汇编对象，目标 CPU `armle-v7`，`-fPIE`、`-pie`、`-fstack-protector-strong`，定义与 `ra136-adapt/scripts/build-retroarch-136.sh` 历史发布构建 flags 以及历史 `release-lfs64/RetroArch` 的 `.GCC.command.line` 一致。
- `ra136-adapt/scripts/build-retroarch-136.sh` 的 `release-lfs64` 变体是历史/现有可复现构建脚本，但当前 HEAD 检查逻辑过期且输出会删除历史 release 目录；**本轮未直接运行该脚本**，而是使用只读源码快照在 `/tmp` 复现其等价的 `qcc` 单 TU 构建命令，未触碰正式源码或历史发行物。
- 实际构建命令（归档于 `artifacts/validation/retroarch/qnx-release-lfs64/build-release-lfs64.sh` 和 `dryrun/build-command.txt`）：

```sh
. $PROJECT_ROOT/bb10-nanocoat/toolchain/bb10-env.sh
# 等价于 release-lfs64 flags，输出仅在 /tmp/bb10-retroarch-validation/build-release-lfs64/
qcc -Vgcc_ntoarmv7le -Wall -Wno-switch -Wno-parentheses -Wno-unused \
  -I"$QNX_TARGET/usr/include/freetype2" \
  -I"$QNX_TARGET/../target-override/usr/include" \
  -I/tmp/bb10-retroarch-validation/src/libretro-common/include \
  $DEFINES -O2 -fstack-protector-strong -mfloat-abi=softfp \
  -mfpu=vfpv3-d16 -mthumb -mlittle-endian -fPIE -frecord-gcc-switches \
  -marm -mcpu=cortex-a9 -mfpu=neon -std=gnu99 -D_FILE_OFFSET_BITS=64 \
  -c /tmp/bb10-retroarch-validation/src/griffin/griffin.c \
  -o /tmp/bb10-retroarch-validation/build-release-lfs64/griffin.o
# 3 个 NEON 汇编对象（float_to_s16/s16_to_float/sinc_resampler）
# 链接：
qcc -Vgcc_ntoarmv7le -fPIE -pie -o /tmp/bb10-retroarch-validation/build-release-lfs64/RetroArch \
  griffin.o float_to_s16_neon.o s16_to_float_neon.o sinc_resampler_neon.o \
  -lbps -lpackageinfo -lsocket -lasound -lOpenAL -lpng -lc -lz -lscreen \
  -lEGL -lGLESv2 -lfreetype -lm
```

### D.2 编译定义与依赖对应

- 编译定义包含：`HAVE_RPNG`、`HAVE_LIBRETRODB`、`HAVE_CHEEVOS`、`HAVE_FREETYPE`、`HAVE_NEON`、`HAVE_NULLINPUT`、`WANT_MINIZ`、`HAVE_OPENGL`、`USING_GL20`、`HAVE_BB10`、`HAVE_EGL`、`HAVE_RJPEG`、`HAVE_RBMP`、`HAVE_RTGA`、`HAVE_DYLIB`、`HAVE_ALSA`、`RARCH_INTERNAL`、`HAVE_XMB`、`HAVE_SHADERPIPELINE`、`HAVE_MATERIALUI`、`HAVE_RGUI`、`HAVE_MENU`、`RARCH_MOBILE`、`SINC_LOWER_QUALITY`、`HAVE_FBO`、`HAVE_GRIFFIN`、`HAVE_LANGEXTRA`、`__LIBRETRO__`、`HAVE_DYNAMIC`、`HAVE_ZLIB`、`HAVE_OPENGLES`、`HAVE_OPENGLES2`、`HAVE_AL`、`HAVE_THREADS`、`HAVE_OVERLAY`、`HAVE_GLSL`、`HAVE_NETWORKING`、`_FORTIFY_SOURCE=2`，以及 release-lfs64 的 `-D_FILE_OFFSET_BITS=64`。
- 所有 `NEEDED` 库均在目标 sysroot 存在；最终 binary 无 RPATH/RUNPATH 和 Host 依赖。
- `griffin/griffin.c` 的 QNX 条件分支实际包含：`gfx/drivers_context/qnx_ctx.c`（166）、`input/drivers/qnx_input.c`（455）、`input/drivers_joypad/qnx_joypad.c`（456）、`audio/drivers/alsa_qsa.c`（635）、`audio/drivers/openal.c`（643）、`frontend/drivers/platform_qnx.c`（776）。
- 视频/输入/音频实际启用：QNX context + GLES2/EGL（`video_gl`）；`INPUT_QNX`/`JOYPAD_QNX` 默认；音频编译 QSA（`audio_alsa`）与 OpenAL（`audio_openal`），QNX 排除 `alsathread`；历史 release 配置选择 `audio_driver = "openal"`，`audio_out_rate = "48000"`。

## E. RetroArch 主程序构建结果

| 项目 | 结果 |
|---|---|
| 输出 | `/tmp/bb10-retroarch-validation/build-release-lfs64/RetroArch`；归档 `artifacts/validation/retroarch/qnx-release-lfs64/RetroArch` |
| 返回码 | `0`（`checks/build-rc.txt`） |
| 编译日志 | `build.log` 0 bytes，0 errors / 0 warnings（与历史 release-lfs64 build.log 0 bytes 一致；无错误输出） |
| 中间对象 | `griffin.o` 2,328,140 B；3 个 NEON asm 对象均成功编译 |
| 产物大小 | 1,846,769 B |
| 产物 SHA256 | `239c49dfac160764a9278c884a68d176187b2d38d2dbb7f3e5680c2377342548` |
| 文件类型 | ELF32 LSB shared object，ARM，EABI5，DYN（PIE 可执行，带入口点与 interpreter） |
| ABI Flags | `0x5000202`，Version5 EABI，soft-float ABI |
| 入口/解释器 | Entry `0x9a08`；`/usr/lib/ldqnx.so.2` |
| 动态依赖 | 13 个 QNX 系统库：`libbps.so.3`、`libpackageinfo.so.1`、`libsocket.so.3`、`libasound.so.2`、`libOpenAL.so.1`、`libpng16.so.0`、`libc.so.3`、`libz.so.2`、`libscreen.so.1`、`libEGL.so.1`、`libGLESv2.so.1`、`libfreetype.so.1`、`libm.so.2` |
| 与历史 release 产物比较 | 历史 `ra136-adapt/work/build/release-lfs64/RetroArch` 1,846,925 B / `0aac9090…`；NEEDED 集合完全一致；`.GCC.command.line` 的 `-D_FILE_OFFSET_BITS=64`/ARM flags 一致；size 差异来自源码/快照路径长度与 BuildID，不构成 ABI 回归 |
| 状态 | **`RETROARCH_BUILD_PASS`** |

## F. QNX context 与 P03 验证

- P03 已提交于正式 `bb10-lfs64` HEAD：`qnx_ctx.c:328` 现为 `video_monitor_get_fps(video_info, buf, sizeof(buf), buf_fps, sizeof(buf_fps));`。
- `griffin/griffin.c:166` 在 `__QNX__` 下包含 `qnx_ctx.c`；`qcc -E` 预处理输出确认 `video_monitor_get_fps` 声明含 `video_frame_info_t video_info` 首参，调用点带入 `video_info`（`checks/p03-preprocess.txt`）。
- 最终 binary 存在 `gfx_ctx_qnx_update_window_title`（`0xafca8`），反汇编显示调用 `video_monitor_get_fps` 前将 `video_info` 结构复制/压栈并设置 `buf`/`size`/`buf_fps`/`size_fps` 参数（`checks/p03-window-title-disassembly.txt`），证明 P03 已进入实际构建产物，而非仅源码存在。
- QNX context 符号完整：`gfx_ctx_qnx` 驱动表以及 `gfx_ctx_qnx_init`、`destroy`、`bind_api`、`swap_buffers`、`check_window`、`get_video_size`、`update_window_title`、`bind_hw_render` 等均存在于最终 binary。
- 静态审查：P03 修复本身正确接入；context 初始化/销毁/错误路径存在下述高风险 finding（见 L），不影响本项构建通过判定；Q10 上的实际创建/销毁/显示仍 `NOT_TESTED`。
- 状态：**`QNX_CONTEXT_BUILD_PASS`**。

## G. 视频、输入、音频驱动检查

### G.1 视频驱动

- 编译定义 `HAVE_OPENGL`、`HAVE_OPENGLES`、`HAVE_OPENGLES2`、`HAVE_EGL`；最终 binary 含 `video_gl` 表及 `gfx_ctx_qnx` 驱动表，`gfx_ctx_qnx_bind_api` 接受 `GFX_CTX_OPENGL_ES_API`。
- `gl_get_context()` 在 `HAVE_OPENGLES` 下选择 OpenGL ES API，调用 `video_context_driver_init_first`；QNX 驱动列表包含 `gfx_ctx_qnx`；`gfx_ctx_qnx_init` 使用 libscreen + EGL 创建 context/surface；`gfx_ctx_qnx_swap_buffers` 调用 `egl_swap_buffers`；`gfx_ctx_qnx_check_window` 通过 EGL 查询尺寸并检查 `RUNLOOP_CTL_IS_SHUTDOWN`；`gfx_ctx_qnx_get_video_size` 查询 EGL surface；`gfx_ctx_qnx_set_resize` 返回 false（尺寸变化由 `check_window` 上报）。
- Release 配置 `video_driver = "gl"`、`video_threaded = "false"`；`gl.c` 的 `gl_alive` 通过 context `check_window` 设置 `quitting`/`should_resize` 并下发 frame size。
- 构建证据：`video_gl`、`gfx_ctx_qnx*` 符号存在，`HAVE_OPENGLES2`/`HAVE_EGL` 依赖链接成功。
- 静态发现：QNX context 错误路径错误释放 `gl_t*`、正常销毁不清理 screen window/context（详见 L）。这些是生命周期/错误处理风险，不阻塞编译；Q10 需验证 EGL/surface/窗口创建销毁、resize/letterbox/帧率同步及错误路径。
- 状态：**`VIDEO_DRIVER_BUILD_PASS`**（静态范围）。

### G.2 输入驱动

- `config.def.h` 在 `__QNX__` 下默认 `INPUT_QNX` 与 `JOYPAD_QNX`；`qnx_input.c` 与 `qnx_joypad.c` 通过 `griffin.c:455-456` 编译，binary 含 `input_qnx`/`qnx_joypad` 及 `qnx_input_*`/`qnx_joypad_*` 符号。
- 能力：keyboard、pointer（含 `RARCH_DEVICE_POINTER_SCREEN`）、joypad，BB10 下定义 `RETRO_DEVICE_ANALOG`；触摸 `MAX_TOUCH=16`；设备枚举来自 libscreen `SCREEN_PROPERTY_DEVS`，支持 gamepad/joystick/keyboard、热插拔事件、trackpad 位移、navigator 返回/菜单/窗口状态/退出事件；初始化使用 `rarch_key_map_qnx`。
- 静态发现（详见 L）：
  - `qnx_process_touch_event` release 分支循环多走一步导致 `touch_map[pointer_count]` / `pointer[-1]` 越界索引与写入（高风险）；
  - `qnx_process_joystick_event` 将 `trackpad_acc` 数组地址与 0 比较、`displacement != 0` 比较数组地址，左右/上下方向判断错误（明确的逻辑缺陷）；
  - `platform_qnx.c` 路径/复制命令拼接问题（低/中）。
- Q10 需验证触摸按下/移动/释放/多指、trackpad 方向、实体键盘、gamepad 热插拔与关闭/重连；当前均 `NOT_TESTED`。
- 状态：**`INPUT_DRIVER_BUILD_PASS`**（带静态 findings）。

### G.3 音频驱动

- QNX `griffin.c:633-644` 编译 `alsa_qsa.c`（生成 `audio_alsa`）与 `openal.c`（生成 `audio_openal`）；`alsathread.c` 在 `__QNX__` 排除。
- `audio_drivers[]` 顺序为 `audio_alsa` 在前、`audio_openal` 在后、`audio_null` 兜底；历史 release 配置显式 `audio_driver = "openal"`、`audio_out_rate = "48000"`；默认 `out_rate` 也为 48000。
- QSA 使用 `snd_pcm_open_preferred`，固定 48000 Hz/2ch/S16_LE、非阻塞模式、buffer/buffer_count 分配、pause/resume、status/underrun/overrun 恢复与关闭释放；OpenAL 使用 `alcOpenDevice`/context/source/queue buffers，支持 stop/start/free/write_avail/buffer_size。
- 静态发现（详见 L）：`alsa_qsa_init` 错误路径返回 `(void*)-1`（非 NULL）且泄漏资源，调用者只检查 NULL 并在 `audio_driver_active` 为 true 时调用 `use_float`，在 QSA 被选用且初始化失败时存在空/无效指针解引用崩溃风险；release 配置选择 OpenAL 时此失败路径不是默认路径。QSA 忽略 `device` 参数（固定 preferred device/48000 Hz）。
- 状态：**`AUDIO_DRIVER_BUILD_PASS`**（带静态 findings；Q10 音频输出 `NOT_TESTED`）。

### G.4 平台接口

- `frontend_ctx_qnx` 进入 binary；`frontend_qnx_init` 调用 `bps_initialize`，`frontend_qnx_shutdown` 调用 `bps_shutdown`；`get_environment_settings` 设置 `data/cores`、`data/assets`、`shared/misc/retroarch` 等默认目录，并设置默认菜单 `glui`（对应本源码中 `materialui` 的 ident `"glui"`，`HAVE_MATERIALUI` 已定义）。
- 历史 release 配置的 `libretro_directory = "/accounts/1000/appdata/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/data/cores"` 与 `platform_qnx.c` 基于工作目录的 `data/cores`、`assets` 布局对应；RetroArch 源码中未发现 `ra136-adapt`、`bb10-mrp`、`projects/mrp`、`work/src`、`q10-root` 等已删除旧路径引用。
- 静态发现 `platform_qnx.c:140-153` 使用 `sprintf` 拼 `copy_command` 并 `system("cp -r %s/. %s")`，对长路径/空格/特殊字符存在风险；`snprintf` 尺寸参数使用 `data_path`/`user_path`（与目标数组同为 `PATH_MAX`，当前不构成越界证据）等，列为低/中风险（详见 L）。

## H. LFS64 正式基线核验

**结论：`LFS64_INTEGRATED_AND_FROZEN_BASELINE_RETAINED`。**

| 检查项 | 结果 |
|---|---|
| 正式源码基线 | `projects/retroarch` 仍为 `bb10-lfs64` / `93adc9c27…`，tree `4c1d83dd…`，dirty=0；未切换或回退 |
| 构建 flag | 正式构建命令与 `.GCC.command.line` 含 `-D_FILE_OFFSET_BITS=64`，与历史 `release-lfs64/RetroArch` 一致 |
| QNX 平台映射 | `sys/platform.h` 将 `_FILE_OFFSET_BITS=64` 映射为 `__OFF_BITS__=64`；预处理器确认 `stat/lstat/fstat/fopen/fseeko/ftello/lseek/open/readdir/pread/pwrite/ftruncate/truncate/tell` 等声明重定向为 `*64` 符号 |
| 类型宽度 | 目标编译探针对象 `.data`：`sizeof(off_t)=8`，`sizeof(long)=4`（ARM32） |
| 最终 binary 导入 | `fopen64`、`lseek64`、`open64`、`readdir64`、`stat64`，与历史 release-lfs64 binary 完全一致 |
| NEEDED 对比 | 本轮 binary 与历史 release-lfs64 binary 的 NEEDED 集合完全一致（`NEEDED_IDENTICAL=YES`） |
| 相关 API 使用 | 标准文件接口通过 `*64` 映射使用 64-bit offset；`qnx` 目标不存在意外回退到 32-bit `*64` 缺失的情况 |
| 已知边界（非本轮新回归） | QNX `fseek`/`ftell` 仍使用 32-bit `long`；以下既有代码路径仍调用它们：`libretro-common/streams/file_stream.c:325,396`（`HAVE_BUFFERED_IO=1`）、`libretro-common/file/nbio/nbio_stdio.c:45-46`、`movie.c:246,269-284`、`cheevos.c:2662-2664`。这是正式基线既有边界，不构成本轮回退，也不重新开启 LFS64 研究；Q10 大文件测试应覆盖这些路径 |
| Q10 运行验证 | `NOT_TESTED`（按本轮要求不执行设备/大文件实测） |

## I. Java/MRP core ABI 兼容检查

| 对象 | 文件/大小/SHA256 | ELF/ABI | 解释器 | NEEDED | Libretro 导出 | 其他 |
|---|---|---|---|---|---|---|
| RetroArch | 1,846,769 B / `239c49df…7342548` | ELF32 ARM EABI5 soft-float DYN PIE | `/usr/lib/ldqnx.so.2` | 13 个 QNX 系统库（见 E） | 0 个 `retro_*`（前端不是 core） | 含 `dylib_load`/`dlopen` |
| Java core | 2,961,811 B / `5462d0c9…1535dd85` | ELF32 ARM EABI5 soft-float DYN | 无 | `libsocket.so.3`、`libm.so.2`、`libc.so.3` | 25 个完整 | SONAME `nano_j2me_libretro.so` |
| MRP core | 306,695 B / `35993172…01889d14` | ELF32 ARM EABI5 soft-float DYN | 无 | `libsocket.so.3`、`libm.so.2`、`libc.so.3` | 25 个完整 | 14 个 `mj_*`；既有 `DT_TEXTREL` |

- 两个 core 的 25 个 `retro_*` 导出集合完全相同，覆盖 `dynamic.c` 加载的 25 个符号：`retro_init/deinit/api_version/get_system_info/get_system_av_info/set_environment/set_video_refresh/set_audio_sample/set_audio_sample_batch/set_input_poll/set_input_state/set_controller_port_device/reset/run/serialize_size/serialize/unserialize/cheat_reset/cheat_set/load_game/load_game_special/unload_game/get_region/get_memory_data/get_memory_size`。
- `RETRO_API_VERSION` 为 1（`libretro-common/include/libretro.h:84`）；`core_impl.c:464-474` 会在加载时校验 core `retro_api_version()` 与预期一致。
- `dynamic.c` 使用 `dylib_load`/`dlopen` 与 `dlsym` 获取 core 符号；`libretro-common/include/dynamic/dylib.h:34-35` 在 `HAVE_DYNAMIC` 下启用 `NEED_DYNAMIC`，`dylib_load`/`dlopen` 已进入最终 binary。
- 两个 core 的 NEEDED 均为 RetroArch 依赖集合的子集且在目标 sysroot 存在；无 Host RPATH/RUNPATH 依赖；core 与前端均为 ARM EABI5 soft-float；RetroArch 作为 PIE 使用 `/usr/lib/ldqnx.so.2`，core 为无 interpreter 的共享对象，由 dlopen 加载，无加载器路径冲突。
- 静态兼容结论：**`JAVA_CORE_ABI_COMPATIBLE = PASS`、`MRP_CORE_ABI_COMPATIBLE = PASS`（静态）**；未加载任何设备 core，不能声称运行通过；MRP 的既有 `DT_TEXTREL`（历史生产 core 同样存在）保留为 Q10 加载兼容性验证项。

## J. `release-lfs64` HEAD 检查逻辑审查及最小修复建议

### J.1 当前 bug 的准确位置

审查对象：`$PROJECT_ROOT/ra136-adapt/scripts/build-retroarch-136.sh`（323 行，sha256 `d7c4f710…002242`）。

| 位置 | 逻辑 | 问题 |
|---|---|---|
| `:82-88` | `RA_LFS64_COMMIT=79bfcb19…`；`P03_PATCH_SHA=f1bb1cb5…`；`LFS64_PATCH_DIR=...` | 把历史 upstream 基线 `79bfcb19` 固定为 release 源 HEAD；正式分支 HEAD 是 `93adc9c27`（`79bfcb19` 的下一提交，P03 已提交） |
| `:31-32, :74-80` | 默认 `SRC="$WS/projects/retroarch"`（正式仓库） | 默认 source 就是正式 `bb10-lfs64`，与上述固定 commit 要求直接冲突 |
| `:97-107` | 无 `griffin.c` 时 `git init/fetch/checkout/update-ref/symbolic-ref` | 不存在的源会发起网络/写 Git refs；不是只读校验 |
| `:108-112` | `_src_head` 必须等于 `RA_LFS64_COMMIT` | **当前正式分支运行必然在 `:110` 退出 1**：`release-lfs64 source HEAD is 93adc9c27… expected 79bfcb19…` |
| `:113-121` | dirty tree 时要求 `git diff` SHA 等于 P03 且 `status --porcelain` 行数=1 | 只允许“`79bfcb19` + 未提交 P03”模型；使用 `git diff`（不含 staged）而非 `git diff HEAD`，存在 staged/unstaged 组合绕过；不检查 branch/detached/tree |
| `:122-127` | 校验补丁文件 SHA | 仅校验补丁文件，不校验源树身份 |
| `:143-155` | 对补丁执行 reverse dry-run；已应用则跳过，否则 `patch -p1` 修改 `$SRC` | 正式 HEAD 已有 P03 时会被判 already applied；若接受正式树，此循环/后续逻辑仍假定 P03 是未提交工作树 diff；非已应用时会写源树 |
| `:157-169` | 要求 `git diff` SHA == P03 且 status 行数=1 | P03 已提交时 `git diff` 为空，必失败；不检查 `HEAD^{tree}` |
| `:238-251` | `find "$_out" -mindepth 1 -delete` 后重建 `ra136-adapt/work/build/release-lfs64` | **会删除历史 BAR** `RetroArch-1_3_6_3-ES2-LFS64-ra136-20261216.bar`（83,996,200 B，`fd222763…`）和旧 RetroArch/BUILD-INFO；本轮未运行该命令 |
| `:282-312` | 运行后生成 `BUILD-INFO.txt` | 写入构建输出目录，不写正式源码/Git refs；但不保护历史发行物 |

### J.2 触发条件与错误行为

- **当前正式分支直接触发**：运行 `build-retroarch-136.sh release-lfs64`（默认 `SRC=projects/retroarch`）时，`:108` 得到 `93adc9c27…`，与 `79bfcb19…` 不等，`:110-111` 报错并 `exit 1`；即使绕过该检查，`:146` 会将已提交 P03 判为 already applied，随后 `:158` 的 `git diff` 为空，`:159-162` 再失败。
- **同 tree 不同 commit 被错误阻止**：本地 `93adc9c27` tree `4c1d83dd` 与 `origin/bb10-lfs64` `9e8edbef3` tree `4c1d83dd` 完全相同、内容等价，但脚本只比较固定 commit，无法接受等价内容的不同提交图；同时它也不检查 formal branch 是否真的在 `bb10-lfs64`。
- **dirty/staged 判定不充分**：`:115`/`:158` 使用 `git diff` 而非 `git diff HEAD`；若只有一个文件条目但包含 staged 内容与满足 P03 SHA 的 unstaged diff，`status --porcelain` 行数仍可为 1 而 `git diff` 只显示 unstaged 部分，最终 trees 可能不是基线+P03；未跟踪文件仅靠行数会被拒绝，但 staged-only 与混合状态没有精确语义。
- **发布副作用**：`:248` 会清理历史 `release-lfs64` 目录，覆盖历史 BAR/产物；`:101-106` 在源缺失时执行 Git 写操作；`:149` 可能修改源树；脚本**没有** push/tag/branch 重写操作，但存在数据丢失与源码污染风险。

### J.3 正确判定模型

建议将两种输入模式明确分开，并以**预期内容/tree**而非唯一历史 commit 判定：

1. **正式发布模式（默认）**：要求源为正式 `bb10-lfs64` 分支（非 detached、非其他分支）且 `HEAD` 属于冻结候选提交/白名单；验证 `git rev-parse HEAD^{tree}` 等于冻结 tree `4c1d83dca1d92c4f39b9198f06579d4aab0b8ba3`（或经批准的新冻结 tree）；要求工作区完全干净（含 staged/untracked，且 P03 已在 HEAD 中）；核对预期依赖/补丁基线。
2. **受控 legacy 模式（仅在确需 `79bfcb19 + P03` 重放时）**：从明确 commit `79bfcb19` 导出到独立临时目录，应用 P03 后校验最终 tree 必须等于 `4c1d83dd…`，不修改正式仓库，不把工作树 dirty 当成常态。
3. 任何 git 命令失败、无有效 HEAD、无预期 branch/tree、detached HEAD、unknown dirty/untracked/staged 变化均应失败关闭（fail closed），不能把错误当 PASS；不要把 remote ref 当成本地正式基线，也不要用固定 commit 标签代替 tree 校验。
4. 构建输出与源树隔离；不得清理包含历史 BAR 的目录，历史发行物只读保留；如需清理构建缓存，只清理专用新目录或显式确认的临时目录。

### J.4 最小修复建议（本轮不修改）

- 优先恢复正式模式：接受当前 `bb10-lfs64` 的 `93adc9c27` / tree `4c1d83dd…`，显式校验 `git symbolic-ref -q HEAD == refs/heads/bb10-lfs64`、`HEAD^{tree} ==` 冻结 tree、`git status --porcelain` 为空；不再要求 `HEAD==79bfcb19` 或 P03 未提交。
- 用 `git diff HEAD --binary`/完整 status 分类替代单独的 `git diff`；P03 已提交时不再走 patch reverse-apply 的 dirty diff 校验。
- 保留 legacy `79bfcb19 + P03` 回放时，强制先导出到 `/tmp`/临时工作树并校验最终 tree `4c1d83dd…`，完成即丢弃临时树，不写正式源码。
- 修改输出清理策略：不要把 `ra136-adapt/work/build/release-lfs64`（历史 BAR 所在）作为可清空目录；新构建写入新时间戳目录或独立临时输出目录。
- 若需 remote 检查，应与本地正式 branch 校验分离，并明确只读检查既有 remote-tracking ref；无 remote 信息不应自动 PASS，也不自动 fetch。

### J.5 需要覆盖的正反测试用例

| 用例 | 期望 |
|---|---|
| 正式 `bb10-lfs64` 干净 HEAD `93adc9c27`（tree `4c1d83dd`） | PASS，使用正式模式；不修改源树 |
| 同 tree、不同 commit（例如本地 `93adc9c27` vs flatten `9e8edbef3`） | 按配置策略接受等价 tree；不得仅因 commit ID 不同错误拒绝（若策略要求固定提交，应明确原因并记录） |
| 干净 `79bfcb19` + 精确未提交 P03（legacy 模式） | PASS 仅当应用后 tree == `4c1d83dd`；正式模式拒绝 dirty |
| 已提交 P03 的正式树重跑 | PASS，不尝试反向 patch/dirty diff 校验 |
| staged-only P03 / staged+unstaged 混合 / 仅一个路径但内容不同 | 按统一模型明确判定；不能因 `status` 行数=1 且 `git diff` SHA 匹配而误通过 |
| 错误 branch 或 detached HEAD 指向相同/不同 commit | 明确失败（正式模式要求 `bb10-lfs64`） |
| 无关修改、追加文件、未跟踪文件、P03+额外改动 | 失败并给出具体路径/原因 |
| Git 命令失败/源目录非 Git/remote ref 缺失 | 失败关闭，不能当 PASS |
| 构建输出目录已有历史 BAR | 不删除、不覆盖；明确新输出路径 |
| 脚本运行前后正式源码 Git index/refs/worktree | 保持不变（除非在临时导出树内操作） |
| 无 push/tag/branch 写操作 | 确认不会自动执行 Git 写操作或推送 |

### J.6 修复安排阶段

本轮只审查、不修改发布脚本，也不运行该脚本（避免覆盖历史 release 产物）。建议在**后续独立发布工具整改阶段（正式 BAR 打包前）**完成脚本修复与测试；在统一 Q10 验证前若要执行任何 release 构建，应先修复并获明确授权。静态高风险缺陷的修复应与本轮验证分离，后续按授权流程处理。

## K. 本地与远端分支 DAG / Tree 对比及安全建议

| 项目 | 本地 `bb10-lfs64` | `origin/bb10-lfs64` |
|---|---|---|
| Commit | `93adc9c27a333cbacbe120d8de4f9c6a2012e164` | `9e8edbef3db95885574eed245fb696ecbaba5698` |
| Tree | `4c1d83dca1d92c4f39b9198f06579d4aab0b8ba3` | `4c1d83dca1d92c4f39b9198f06579d4aab0b8ba3` |
| 说明 | `79bfcb19`（PR #4389 merge）+ P03 提交；共 94 个本地独有提交（相对 merge-base） | “Sync QNX/BB10 baseline to upstream 79bfcb19 with P03 fix”单个 flatten 提交；父提交 `f6ebcebfe` |
| Merge-base | `f6ebcebfea83894a6f3aff6e98e6da6a7d00b23d`（`origin/master` / `master`） | 同左 |
| 祖先关系 | 本地不是远端祖先 | 远端不是本地祖先 |
| 独有提交数 | local only = 94 | remote only = 1 |
| 内容/tree | 相同（`trees_equal=YES`） | 相同 |
| 提交图/commit | 不同（`commits_equal=NO`） | 不同 |
| 直接 push 结果 | `git push` 到 existing `origin/bb10-lfs64` 会被 non-fast-forward 拒绝（不会静默覆盖） | — |

**安全建议（本轮未执行任何 fetch/push/rebase/merge/reset）：**

1. **保持当前远端 ref 不变**（推荐立即做法）：不要为“整理远端”破坏当前本地正式历史，也不要 force push。
2. 未来如需把正式历史推到远端，在明确授权下**创建新的远端分支**（例如新的 `bb10-lfs64-*` 分支）指向本地 `93adc9c27`，保留旧 `origin/bb10-lfs64` flatten commit 作为追溯；不要强推旧分支。
3. 如未来确需统一到单一远端分支，先由用户明确授权设计历史迁移方案：可考虑保留远端 commit 的 merge 方案（`merge --allow-unrelated-histories` 后使远端 commit 成为祖先再由远端接受 fast-forward），或明确批准的历史替换；执行前备份 refs 并记录 tree 相同证据，仍需禁止未授权 force push。
4. 本轮结论：`REMOTE_HISTORY_REVIEW_PASS`（审查完成），无任何远端/本地 ref 改动。

## L. 静态代码审查结果

审查范围限定为：QNX context、视频驱动、输入驱动、音频驱动、平台初始化/销毁、LFS64 正式实现、core 加载接口、release 脚本 HEAD 逻辑、QNX/BB10 构建配置。以下发现均给出源码证据、影响、严重度、是否阻塞目标构建以及是否需要 Q10 确认；未观察到运行结果，不将静态发现写成已证实运行时故障。

| # | 文件 / 函数 / 行号 | 问题原因 | 实际影响 | 严重度 | 阻塞构建 | Q10 需动态确认 | 建议后续修改 |
|---|---|---|---|---|---|---|---|
| 1 | `input/drivers/qnx_input.c` / `qnx_process_touch_event` / `:437-455` | touch release 的位移循环 `for(j = map; j < pointer_count; ++j)` 在最后一次迭代访问 `touch_map[pointer_count]`；初始化/维护通常为 `-1`，随后 `pointer[qnx->touch_map[j+1]].map = j` 使用 `pointer[-1]` 越界写。按结构布局 `pointer[-1].map` 落在 `pads_connected` 字段；`MAX_TOUCH` 满载时还会越出 `touch_map` 读到相邻 `devices` 字段 | 正常触摸释放即产生越界索引/写入，可能破坏手柄计数/设备句柄；多指满载时可能更严重内存破坏；属于 QNX 正式输入路径确认的代码缺陷（未做运行复现） | **高** | 否（编译/链接通过） | 是（触摸按下/移动/释放/多指） | 优先修复循环边界（`j + 1 < pointer_count`，仅访问有效项并增加 map 校验）；按真实触点事件回归验证 |
| 2 | `input/drivers/qnx_input.c` / `qnx_process_joystick_event` / `:182-222` | `if(displacement != 0)` 比较数组地址（恒真）；`if(qnx->trackpad_acc < 0)` / `> 0` 比较数组地址而非 `trackpad_acc[0]`/`[1]`；`trackpad_acc` 为数组 | trackpad LEFT/UP 分支永不成立、RIGHT/DOWN 判断失真；方向和位移阈值行为不正确（确认逻辑缺陷） | **中** | 否 | 是 | 改为 `displacement[0]/[1]` 与 `trackpad_acc[0]/[1]` 比较，结合真实事件/设备测试 |
| 3 | `audio/drivers/alsa_qsa.c` / `alsa_qsa_init` / `:48-163`（error `:161-162`）；`audio/audio_driver.c:373-392` | QSA 初始化失败 `return (void*)-1` 而非 NULL；调用者只在 `:383` 检查 `!audio_driver_context_audio_data`；`retroarch.c:885` 在初始化前置 `audio_driver_active=true`，`:390-391` 对非 NULL 的 `(void*)-1` 调用 `use_float` 并解引用；失败路径未释放已打开的 `pcm`、`alsa`、`buffer`/`buffer_chunk`；QSA 忽略 `device` 和传入 `rate`（固定 48000；release cfg 为 openal/48000） | 当配置选择 QSA 且设备打开/参数设置失败时，存在无效指针解引用崩溃与资源泄漏；release 配置选择 OpenAL 时不是默认路径 | **高（条件性）** | 否 | 是（QSA 失败/设备异常路径） | `alsa_qsa_init` 改为失败释放全部资源并统一返回 NULL；`new_rate` 明确回填；检查设备参数/速率；增加失败注入验证 |
| 4 | `gfx/drivers_context/qnx_ctx.c` / `gfx_ctx_qnx_init` / `:267-271`；`gfx/drivers/gl.c:1880-1885,2133-2135`；`gfx/video_context_driver.c:177-199` | `ctx->init(data)` 实参为 `gl_t *gl`；错误路径却调用 `gfx_ctx_qnx_destroy(video_driver)`，而 destroy 将参数当作 `qnx_ctx_data_t *` 并 `egl_destroy(&qnx->egl)` + `free(data)`；上层 `gl_init` 失败后再对原 `gl` 执行 `gl_destroy_resources` | QNX context 初始化失败时可能按错误类型访问/释放 `gl_t*`，造成无效内存访问、双重释放/use-after-free 风险；属于错误处理路径确认缺陷（正常路径未被动态观察） | **高** | 否 | 是（QNX context 创建失败/异常路径） | 错误路径改为销毁 `qnx`（`egl_destroy(&qnx->egl); free(qnx)`），不要 free `video_driver`；上层错误清理只释放自己拥有的对象；增加失败注入测试 |
| 5 | `gfx/drivers_context/qnx_ctx.c` / `gfx_ctx_qnx_destroy` `:63-72`；init `:108-130,148-155` | 正常 destroy 只调用 `egl_destroy(&qnx->egl)` 和 `free(qnx)`，不销毁全局 `screen_win`/`screen_ctx`、不调用 `screen_stop_events`；`screen_create_context` 返回值未检查；全局句柄在 init/destroy 后保持 | 退出或视频驱动重建时 screen window/context 资源未释放；失败重试可能复用不完整全局状态；为资源泄漏/生命周期风险（静态确认，运行影响待 Q10） | **中/低** | 否 | 是 | 在合适生命周期释放 window/context、停止 events；检查所有 `screen_*` 返回码；验证多次 init/destroy 与失败重试 |
| 6 | `frontend/drivers/platform_qnx.c` / `frontend_qnx_get_environment_settings` / `:65-72,140-153` | `sprintf` 拼 `data_assets_path`/`copy_command` 无长度保护；`system("cp -r %s/. %s")` 未引用路径；`snprintf` 目标尺寸使用了 `sizeof(data_path)`/`sizeof(user_path)`（当前均为 `PATH_MAX`，未证明实际越界）；`getcwd`/`system` 返回值仅部分检查 | 长工作路径/含空格或 shell 元字符路径可能导致缓冲风险或命令注入/复制失败；BB10 应用固定路径下通常不触发，低/中风险 | **中/低** | 否 | 是（异常路径/特殊路径） | 使用 `snprintf` 返回值和正确目标大小；改为 `mkdir`/文件 API 或严格引用/错误处理，避免 shell 字符串拼接；增加特殊路径测试 |
| 7 | `input/drivers/qnx_input.c` / `qnx_input_poll` `:690-713`；`qnx_discover_controllers` `:313-354` | `qnx_input_poll` 在 `bps_get_event` 返回非 `BPS_SUCCESS` 时循环不退出，可能忙等（需 QNX BPS 契约确认）；`qnx_discover_controllers` 未检查 `screen_get_context_property_iv`/`calloc`/property 返回，device 计数枚举依赖设备属性 | 若 BPS 返回失败/异常，可导致忙循环；若设备查询失败，可能出现空指针/未初始化设备列表风险；目前仅有源码风险证据，未确认 API 返回路径 | **低/待确认** | 否 | 是 | 按 QNX BPS API 语义增加错误退出/break 作为防御；检查属性/calloc 返回；Q10 验证异常设备状态 |
| 8 | `libretro-common/streams/file_stream.c:325,396`、`nbio_stdio.c:45-46`、`movie.c:246,269-284`、`cheevos.c:2662-2664` | QNX `_FILE_OFFSET_BITS=64` 不改变 `fseek`/`ftell` 的 `long` 32-bit ABI；这些既有路径仍使用 32-bit offset 接口 | LFS64 对基于 `fopen64/lseek64/stat64/readdir64` 的路径生效，但大文件读写/录像/cheevos 等使用 `fseek/ftell` 的路径仍受 32-bit `long` 限制；为既有基线边界，不是本轮新回归/不重新开启研究 | **信息/已知边界** | 否 | 是（大文件专项） | 记录基线边界；若未来要求全路径 >2GB，需在获授权后续代码阶段改为 `fseeko`/`ftello`/`off_t` 路径，本轮不改 |

- 编译结果：0 errors / 0 warnings（build.log 0 bytes），无新的构建配置错误；上述为静态审查 findings，**`STATIC_REVIEW_PASS = PASS_WITH_FINDINGS`**。
- 独立 Reviewer 复核了上述 1-6 的核心证据；其意见与主 Agent 一致，并强调“编译通过不等于运行路径已验证”。

## M. ELF、ABI、动态依赖与导出符号

- RetroArch：ELF32 ARM EABI5 soft-float DYN PIE，入口 `0x9a08`，interpreter `/usr/lib/ldqnx.so.2`；13 个 NEEDED 均在 QNX sysroot；无 `TEXTREL`、无 SONAME、无 RPATH/RUNPATH；`retro_*` 导出 0 个；`dylib_load`/`dlopen` 存在。
- Java core：ELF32 ARM EABI5 soft-float DYN，无 interpreter；NEEDED `libsocket.so.3/libm.so.2/libc.so.3`；25 个 `retro_*` 导出完整；SONAME `nano_j2me_libretro.so`；无 `TEXTREL`。
- MRP core：ELF32 ARM EABI5 soft-float DYN，无 interpreter；NEEDED 同上；25 个 `retro_*` + 14 个 `mj_*` 导出；存在既有 `DT_TEXTREL`（与历史生产 core 一致的两处 `.text` 重定位），需 Q10 验证加载兼容性；不因本报告改变 MRP 阶段既有结论。
- 动态接口静态兼容：`RETRO_API_VERSION=1`；`core_impl.c` 在加载时校验；两个 core 的导出名与 RetroArch `dynamic.c` 要求的 25 个符号一致；所有需求库在目标 sysroot 存在；无 Host 路径依赖；未在设备上运行加载，运行验证保持 `NOT_TESTED`。

## N. 构建产物路径与 SHA256

| 项目 | 路径 | 大小 / SHA256 |
|---|---|---|
| RetroArch QNX release-lfs64 构建产物 | `/tmp/bb10-retroarch-validation/build-release-lfs64/RetroArch`；归档 `artifacts/validation/retroarch/qnx-release-lfs64/RetroArch` | 1,846,769 B / `239c49dfac160764a9278c884a68d176187b2d38d2dbb7f3e5680c2377342548` |
| 构建脚本/命令证据 | `/tmp/bb10-retroarch-validation/build-release-lfs64.sh`；归档 `artifacts/validation/retroarch/qnx-release-lfs64/build-release-lfs64.sh`、`dryrun/build-command.txt` | 2,079 B（脚本归档）/ 1,586 B（命令记录） |
| 构建日志/返回码 | 归档 `artifacts/validation/retroarch/qnx-release-lfs64/build.log`（0 B）、`checks/build-rc.txt`（`0`）、`checks/build-driver.log` | 0 errors / 0 warnings |
| 工具链/依赖证据 | `artifacts/validation/retroarch/checks/toolchain-versions.txt`、`qnx-toolchain-deps.txt`、`build-entry-review.txt` | 已归档 |
| P03 证据 | `checks/p03-diff.txt`、`p03-preprocess.txt`、`p03-window-title-disassembly.txt` | 已归档 |
| Git/远端/release 审查 | `checks/git-baseline-remote-dag.txt`、`release-lfs64-review.txt` | 已归档 |
| ELF/LFS64/core ABI/静态证据 | `checks/core-abi-and-elf.txt`、`lfs64-evidence.txt`、`static-review-evidence.txt` | 已归档 |
| 源码快照清单 | `checks/snapshot-files.txt`、`checks/snapshot-sha256.txt`、`checks/source-head.txt`、`source-tree.txt` | 3193 files；manifest SHA256 `43b8703a…` |
| Reviewer 结果 | `artifacts/validation/retroarch/checks/REVIEWER-RESULT.md` | 已归档 |
| 证据清单 | `artifacts/validation/retroarch/SHA256SUMS.txt` | 归档文件 SHA256 清单（含 Reviewer 结果后更新） |

历史 release-lfs64 产物保持原样未覆盖：`ra136-adapt/work/build/release-lfs64/RetroArch`（1,846,925 B / `0aac9090…`）与 `RetroArch-1_3_6_3-ES2-LFS64-ra136-20261216.bar`（83,996,200 B / `fd222763…`）。

## O. Reviewer 结论

独立只读 Reviewer（不修改源码、不构建、不执行 Git 写操作）复核了构建入口/工具链记录、归档产物与检查记录、P03、驱动接口、LFS64、Java/MRP core ABI、release 脚本、远端 DAG 和静态 findings；主 Agent 已复核其引用的路径、commit/tree、行号、日志和产物哈希。

Reviewer 分项结论：

| 项目 | Reviewer 结论 |
|---|---|
| 构建入口与工具链 | **PASS（依据记录）**：`pkg/qnx` ES2-Release / griffin 单 TU，QCC 4.6.3，ARMv7le，`-D_FILE_OFFSET_BITS=64`；未重新执行构建/重查全部依赖 |
| RetroArch 产物 | **PASS（依据记录）**：ELF32 ARM EABI5 soft-float PIE、QNX interpreter、13 NEEDED、历史 NEEDED 一致；归档 SHA 清单存在（Reviewer 未重算全部 SHA） |
| P03 QNX context | **PASS（已编入；有静态风险）**：正式 HEAD 单行 diff、griffin include、预处理与反汇编证据支持进入实际构建；初始化错误路径另有高风险 finding |
| 视频/输入/音频/SDK | 构建 PASS；静态审查 `PASS_WITH_FINDINGS`；编译通过不等同运行正确 |
| LFS64 | **PASS（基线保留）**：flags/类型/导入符号/NEEDED 与历史一致；`fseek/ftell` 32-bit `long` 是已知边界，不是本轮回归 |
| Java/MRP core ABI | **PASS（仅静态兼容）**：架构/ABI/25 导出/依赖一致；MRP `DT_TEXTREL` 是已知风险；不能声称已加载/运行 |
| release-lfs64 脚本 | **审查完成；脚本检查逻辑 FAIL，不应按当前状态运行**：正式 HEAD 与固定 commit 不符、P03 已提交仍要求 dirty diff、staged/unstaged 不足、清理会删除历史 BAR、可能写源树 |
| 远端 DAG/安全 | **PASS（依据 DAG 记录）**：同 tree 不同历史，非 fast-forward，强推破坏历史；保持远端不变，未来明确授权后新分支或迁移 |
| 总状态 | **`PASS_WITH_LIMITATIONS`**：仅构建与静态验证通过；若阶段验收标准要求运行可靠性/发布就绪，应视为 FAIL/BLOCKED |

Reviewer 确认的静态问题与主 Agent 一致：触摸释放越界写（高）、trackpad 数组指针比较（明确缺陷）、QSA 失败返回 `(void*)-1`（条件性高）、QNX context 初始化失败错误释放 `gl_t*` 与正常清理缺口（高）、`platform_qnx.c` 路径/命令拼接（低-中）。Reviewer 建议后续先处理 release 脚本源树判定/产物保护，再对高风险静态问题做独立修复与验证，最后再进行获授权的 Q10 动态验证；本轮结论不将任何设备运行路径标为已验证。

## P. Q10 动态验收待办（全部 `NOT_TESTED`）

以下事项在下一阶段统一 Q10 验收计划中与 Java/MRP 待办合并：

- RetroArch 在 Q10 安装、启动、退出；进程入口/解释器 `/usr/lib/ldqnx.so.2` 的实际加载；
- QNX context 创建/销毁：screen context/window/EGL surface 生命周期、重复初始化/关闭、context 初始化失败路径；
- 显示输出、GLES2 实际渲染、video driver 帧处理、viewport/resize/letterbox、帧率与 vsync；
- 输入设备：触摸按下/移动/释放、多指、trackpad 方向、实体键盘、gamepad/joystick、设备枚举与热插拔关闭/重连；
- 音频输出：release 配置的 OpenAL 初始化/播放/停止/释放，以及 QSA（如选用）初始化失败/设备异常路径与音频格式/缓冲区/线程/错误处理；
- core 搜索目录（`data/cores` 与配置路径）、动态加载、Java core 加载运行、MRP core 加载运行、MRP `DT_TEXTREL` 加载兼容性；
- LFS64 长文件名/大文件访问（特别是 `fseek`/`ftell` 既有路径的边界确认）、存档/状态保存与恢复、中文路径；
- 系统资源异常处理、内存/线程稳定性、长时间运行、退出及资源释放；
- 静态高风险发现的 Q10 场景确认：触摸释放/多指、trackpad、QSA 失败、QNX context 失败注入、特殊工作路径/资源复制；
- 统一 Q10 验收后的 BAR 打包、签名、SHA256 与安装验证（本轮不执行）。

## Q. 文档归档路径及状态更新

- Canonical 报告：`docs/validation/retroarch/RETROARCH-INDEPENDENT-VALIDATION.md`
- 归档证据目录：`artifacts/validation/retroarch/`
  - `qnx-release-lfs64/`（产物、build log、构建脚本）
  - `dryrun/`（实际构建命令/flags）
  - `checks/`（工具链依赖、构建入口、ELF/ABI/core 兼容、LFS64、P03、静态审查、release 审查、远端 DAG、源码快照清单、Reviewer 结果）
  - `SHA256SUMS.txt`（所有归档文件校验和）
- 已更新：
  - `docs/INDEX.md`：增加 RetroArch validation canonical 报告与 `artifacts/validation/retroarch/` 入口；
  - `PROJECT-STATE.md`：增加阶段 C 摘要与新增第 19 节；
  - `TASK_STATE.md`：顶部阶段 C 摘要、下一步统一冻结/Q10 验收路线，并更新最后更新时间；
- 未执行 Git commit；未修改 `research-archive-manifest.json`（验证产物不属于该研究归档清单职责，保持原样）；未修改任何正式源码仓库、历史发行物或文件；未执行 Q10/设备/BAR/签名操作。

## R. 完整性验收

最终状态（文档更新后复核）：

- 根管理仓库：branch `master`，HEAD `738cda076c730873ed54744e4413adf3d53ff90d`；staged=0，既有 unstaged=63 未破坏；index/config/HEAD SHA 与验证前一致；本轮新增/更新路径为 `docs/validation/retroarch/RETROARCH-INDEPENDENT-VALIDATION.md`、`artifacts/validation/retroarch/`，以及既有未跟踪/修改的 `docs/INDEX.md`、`PROJECT-STATE.md`、`TASK_STATE.md`；不 stage/commit。最终完整性记录归档于 `artifacts/validation/retroarch/checks/final-integrity.txt`。
- `projects/retroarch`：branch `bb10-lfs64`，HEAD `93adc9c27…`，tree `4c1d83dd…`，staged=0/unstaged=0/untracked=0；index/config SHA 未变；本地/远端 refs、remotes 未变；未切换分支，未 fetch/push/rebase/merge/cherry-pick/reset；未创建/修改 tag。
- `projects/java`：branch `bb10` / `9925f37d…`，dirty=0；`java-bb10-clean` `bb10-clean` / `16221d75…` dirty=0；未修改。
- `projects/mrp`：branch `bb10` / `fd7d794…`，保留原五项 D1 修改（`BB10-ADAPTATION.md`、`Makefile.libretro`、`Makefile.qnx`、`Makefile.qnx.native`、`frontends/libretro/libretro.c`）；`mrp-bb10-clean` `bb10-clean` / `25dd5762…` dirty=0；未修改。
- `modules/midi-synth`：无 `.git`，未修改；Dynarmic 等既有状态未触碰。
- 历史 release-lfs64 产物：`RetroArch` 与历史 BAR 哈希、大小未变；`ra136-adapt/scripts/build-retroarch-136.sh` 未修改、未运行。
- 保护区（含 `bb10-mrp/`、`bb10-nanocoat/`、`q10-root/`、`Games/Java/`、`.upstream-git/`、`.opencode/`、`evidence/`、`stage-d/` 等 M5 基线记录项）：`stat` 对比 `protected_changed=0`。
- 构建输出仅在 `/tmp/bb10-retroarch-validation/` 与批准的 `artifacts/validation/retroarch/`；未覆盖历史归档/发行物；未安装/写入 Q10；未进行 BAR 打包或签名；无 commit/tag/push/fetch/pull/rebase/merge/强推。
- 说明：`/tmp/bb10-retroarch-validation/` 保留构建目录/快照（受 `/tmp` 配额限制，快照 manifest 与必要证据已归档，未复制完整 build cache/源码树至 artifacts）。

## S. 下一阶段执行路线

1. Java 独立验证（阶段 A）：已完成，`PASS_WITH_LIMITATIONS`。
2. MRP 独立验证（阶段 B）：已完成，`PASS_WITH_LIMITATIONS`。
3. RetroArch 独立验证（阶段 C）：本轮完成，`PASS_WITH_LIMITATIONS`（构建/静态验证通过；release 脚本检查本身有确认缺陷；Q10 全部 `NOT_TESTED`）。
4. 三项独立验证完成后：汇总三份报告，统一冻结 Java/MRP/RetroArch 候选 branch、HEAD、配置、工具链、依赖与构建产物 SHA256；生成统一 Q10 验收计划；执行 Q10 真机验收；按验收结果决定 BAR 打包；再进入 BAR 构建、签名、SHA256、设备安装验证与后续代码修改。
5. 本轮发现的 release-lfs64 脚本缺陷与高风险静态 findings 不在本轮修复；建议将其纳入后续独立发布工具整改/获授权代码修复阶段，在 Q10 验收计划中明确列为重点观察项，未获得明确授权前不修改正式源码或运行破坏性 release 命令。不得重新开启已关闭的 D4、LFS64、N1 或历史 MRP 调查。
