| 编号 | 模块 | 测试内容 | 结果 | 证据 |
|---|---|---|---|---|
| Q10-01 | 安装 | 测试 BAR 安装 | BLOCKED | BarDeploy auth failed 1/5; no retry; test BAR barchecker rc=0; not installed |
| Q10-02 | RetroArch | 启动与退出 | PASS | Direct candidate startup via isolated testroot; config load, EGL/GLES2/OpenGL, OpenAL, input enumeration, process alive; normal GUI exit not exercised |
| Q10-03 | RetroArch | GL/QNX context | PASS | EGL 1.4, Found GL context qnx, OpenGL ES 2.0 Adreno 225; multiple launches |
| Q10-04 | RetroArch | 视频输出 | PASS | 720x720 GL surface, 4 textures/1 GL program, continuous render loop CPU; pixel screenshot capture unavailable for direct launch |
| Q10-05 | RetroArch | 输入与 joypad | NOT_TESTED | qnx joypad + BB-VKB/qwerty keyboard enumerated; actual key/joypad/touch events not injected; touch release forbidden (OOB) |
| Q10-06 | RetroArch | 音频 OpenAL | PASS | OpenAL initialized 11x1024 buffers in all launches; audible output not instrumented |
| Q10-07 | Java | core 加载 | PASS | nano_j2me_libretro_qnx.so dlopen/loaded; pmap mapped; API version 1; options letterbox/font read |
| Q10-08 | Java | VM 与内容启动 | PASS | Xcb_49tj.jar/two_player_closed.jar/bench.jar loaded, VM running, process alive CPU; no core error |
| Q10-09 | Java | D4/TTF/HD/letterbox | PASS | nano_j2me_letterbox=enabled, nano_j2me_font=auto, screen 240x320, Video @ 1920x1920; pixel-level visual/rotation not captured |
| Q10-10 | Java | 输入、状态、存档 | NOT_TESTED | Save path redirected to testroot; no input injection/state save-restore command; no input/save-state runtime test |
| Q10-11 | MRP | core 加载及 TEXTREL | PASS | vmrp_libretro_qnx.so dlopen accepted; pmap mapped; TEXTREL not rejected; VMRP runtime ran |
| Q10-12 | MRP | 内容启动和运行 | PASS | gxcb_n.mrp/wavtest_mixed2.mrp startVmrp/loadCode/start_dsm ok; process alive CPU |
| Q10-13 | MRP | MIDI | NOT_TESTED | MIDI-enabled core loaded and wavtest_mixed2 ran, but no VMRP MIDI load/start/stop event or audible capture; playback path not triggered/instrumented |
| Q10-14 | MRP | br_exit/mr_exit | NOT_TESTED | No safe trigger content/input; touch release path forbidden; no exit callback dynamic trigger performed |
| Q10-15 | LFS64 | 文件偏移和大文件边界 | PASS | stat64/lseek64/open64/read >2GiB offset verified (2,147,495,993); ftell 32-bit overflow confirmed; sparse unsupported and 2GiB file cleaned |
| Q10-16 | 跨项目 | core 切换 | PASS | 5 launches alternating Java/MRP/Java/MRP/Java with different content; no crash; separate process launches not in-process hot swap |
| Q10-17 | 稳定性 | 重复启动和退出 | PASS | MRP run ~5min wall/35s CPU and 5 launches; short smoke only; long-term stability NOT_TESTED |
| Q10-18 | 资源 | 线程、文件句柄和资源释放 | PASS | All candidate processes stopped; testroot cleaned; no new core dump observed; graceful deinit not verified |
| Q10-19 | 恢复 | 用户原有配置与存档未受影响 | PASS | pre/post APP/CFG/CORES/INFO/SAVES(219 lines)/STATES/SAVEDIRS/CONTENT identical; disk 5.6G/7.5G restored |
