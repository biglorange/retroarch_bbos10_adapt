# 内容加载挂死：trace2 证据（2026-12-09）

状态：**INVESTIGATION。H1 机制已证伪；挂点确认在 content_load 返回之后（H2）。**
设备：Q10（BB10），当前前端 trace2 1,841,977 B / cksum `631263602`
（与本机 `work/build/retroarch-136-off64/RetroArch` 一致）。
复现：15:42:54 启动，15:43:22 加载 fceumm 内容，15:43:23 后无进展；
用户 15:49 把应用划到后台（stop partition），进程 459575537 仍存活。

---

## 1. ra-trace.log（最后两次加载即最终进程）

最后一次完整内容加载（fceumm）的结尾：

```
K: before CORE_INIT(explicit)
core_load: before dylib_load
.../cores/fceumm_libretro_qnx.so
core_load: dylib_load ok
L: before DRIVER_INIT_ALL
.../cores/fceumm_libretro_qnx.so
M: after DRIVER_INIT_ALL
E2: main_init ok
S1: before shader mgr
S2: before HISTORY_INIT
S3: before RESUME
S4: before ASPECT
S5: before dir_check_defaults
S6: before process_args
S7: before content_loaded
S8: content_load done
```

日志到此为止，没有后续行。

结论（FACT）：

- `E2` 存在 → 不是挂在 `retroarch_main_init()` 内部。
- `S1..S8` 全部存在 → `content_load()` 已完整走完。
- **挂点在 `content_load()` 返回之后**：`task_load_content` 的历史列表写入之后、
  `task_push_content_load_default` 收尾、菜单回调返回、以及下一次
  `video_driver_frame` / `core_run` 之间。

旁证：`content_history.lpl` 的 mtime 与 ra-trace.log 同为 15:43，
说明 `task_load_content` 的历史列表 push + 写文件已完成。

## 2. H1 已证伪（源码核对）

- `CMD_EVENT_CONTROLLERS_INIT` → `command_event_init_controllers()`：
  只调用 `core_set_controller_port_device()`；默认 `RETRO_DEVICE_JOYPAD` 时
  `set_controller=false`，**不进入核心，也不调用 `qnx_input_init`**。
- `qnx_input_init` 只能经 `input_driver_init()` ← `init_video_input()` ←
  `init_video()` 到达，而这条链在 `RARCH_DRIVER_CTL_INIT_ALL`（`driver.c:325`）
  内部，即 `M: after DRIVER_INIT_ALL` 之前。
- 因此“CONTROLLERS_INIT → qnx_input_init → screen 互锁”不成立。

## 3. 线程状态（挂起后，设备只读采样）

```
tid1 CONDVAR (0x10ad93e0)   stack 100K(516K)   <- 初始线程 / main()
tid2 STOPPED
tid3 REPLY screen(3600432)  -> 后来冻结时变 STOPPED
tid4 STOPPED (prio 19r)     <- Adreno EGLSUB 日志里的 UT_tid:4
tid5 REPLY pps(3498030)
tid6 STOPPED
tid7 RECEIVE (7)
```

- 主线程 tid1 阻塞在 **pthread condvar**（hheap，0x10ad93e0）。
- tid3 曾阻塞在 **screen 服务** 的 REPLY 上（冻结后变 STOPPED）。
- tid5 阻塞在 **PPS** 的 REPLY 上（libbps 的 PPS helper / event retriever）。
- 0x10ad93e0 位于 `{heap}`；它不是符号，但说明是动态分配的 condvar。

## 4. slog2（应用 pid 459575537）关键时间线

```
15:42:54.750  BPS initializing / BPS initialized
15:42:54.927  screen event retriever started
15:42:56.115  navigator_thread started
15:42:56.207  navigator: window posted / window created (第一个窗口)
15:42:56.241  EGLSUB screen_post_window rc[0-1] 16  (启动首帧，随后成功)
15:43:22.463  EGLSUB updater_thread_cleanup: UT exit, freeing state:0x10acba80
15:43:22.463  screen_updater_destroy_surface_state: Destroyed surface state with UT_tid:4
15:43:22.630  Adreno EGL: eglInitialize（第二次 EGL 初始化 = 内容加载 re-init）
15:43:23.985  navigator: window posted / window created（第二个窗口）
15:43:23.990  navigator: opened new top level window, hiding win-26
（之后无应用侧 EGL 日志，直到用户操作）
15:46:15.844  EGLSUB screen_post_window rc[0-1] 16  (EBUSY) 重试 2/3/4
15:49:17.778  EGLSUB screen_post_window rc[0-1] 16
15:49:30.444  navigator: app moved to stop partition
```

要点：

- 启动时只做了一次视频初始化，菜单可正常操作（用户能浏览并选中内容）。
- 内容加载触发 `MAIN_DEINIT` + 第二次视频初始化：
  Adreno EGL 的 updater thread（UT_tid:4）被销毁，EGL 重新 initialize，
  并创建了第二个 screen window。
- 之后应用不再推进；后续 `screen_post_window` 返回 `-1`，errno 16（EBUSY）。

## 5. 当前假设

**H6（主导）**：第二次视频初始化（MAIN_DEINIT → INIT_ALL）后，EGL/screen
window/updater 线程的生命周期进入不一致状态；下一次 `eglSwapBuffers` 在
Adreno EGL 内部 condvar 上等待 UT，而 UT 卡在 screen 服务，形成死锁。
支持：主线程 tid1 在 heap condvar；tid3 曾在 screen REPLY；EGLSUB 日志显示
UT 销毁 + 第二次 eglInitialize + 第二窗口；启动首帧正常、第二次 init 后卡死。

**H7（竞争）**：挂点在第一次 `core_run()`（`retro_run`）内的音频路径
（audio_driver=openal，audio_sync=true）。真实核心才会产生音频，而启动时的
dummy core 不产生音频——这同样能解释“所有核心、所有内容都挂”。
反证/缺口：主线程若在 OpenAL 内部等待，通常应看到 audio 服务 REPLY；
当前更明显的是 screen/PPS。

两者都可以用同一次 trace3 埋点区分。

## 6. 下一步实验设计（trace3，一次构建 + 一次复现）

问题：`content_load` 返回后，主线程具体阻塞在哪一步？

埋点（只在 trace3，`ra_dbg`，前 N 次限流）：

| 标记 | 位置 |
|---|---|
| T1 | `content_load()` 返回前（S8 之后） |
| T2 | `task_load_content()` 历史列表 push 之后、return 之前 |
| T3 | `task_push_content_load_default()` 收尾、return 前 |
| V1/V2/V3 | `gfx_ctx_qnx_destroy`：进入 / egl_destroy 后 / 退出 |
| V4..V8 | `gfx_ctx_qnx_init`：进入 / create_window 后 / create_window_buffers 后 / egl_create_surface 后 / 退出 |
| F1/F2 | `core_run()` 前后（前 5 帧） |
| C1/C2 | `video_driver_frame` 前后（前 5 帧） |
| A1/A2 | 音频 batch/flush 前后（前 5 次） |
| W1/W2 | `gfx_ctx_qnx_swap_buffers` 的 `egl_swap_buffers` 前后（前 5 次） |

判读：

| 现象 | 结论 |
|---|---|
| V4..V8 完成，W1 有、W2 无 | 卡在 `eglSwapBuffers` 内部（H6） |
| W1/W2 完成，F1 有、F2 无 | 卡在 `retro_run`（H7 或核心） |
| F1/F2 完成，C1 有、C2 无 | 卡在 `video_driver_frame` |
| A1 有、A2 无 | 卡在音频路径 |
| T3 无 | 卡在菜单/任务收尾，不在视频/音频 |

不改核心，不改编译器参数，仍用 off64（`-D_FILE_OFFSET_BITS=64`）。

## 7. 状态

- 未改代码、未构建、未安装、未 commit。
- 设备当前安装 trace2；clean v3 在
  `/tmp/opencode/ra-verify/RetroArch-1_3_6_3-ES2-fix3-20261209.bar`
  （1,841,998 B / cksum `925758116`）。
- trace3 构建/安装需用户显式授权。
