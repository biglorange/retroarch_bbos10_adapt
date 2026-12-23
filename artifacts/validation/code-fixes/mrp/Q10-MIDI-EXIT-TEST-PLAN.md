# MRP MIDI / `br_exit` / `mr_exit` 下一次统一 Q10 动态验收方案（计划，未执行）

状态：`PLANNED` / `NOT_TESTED`。本轮 M6 未访问 Q10、未安装/写入设备、未改变 Dynarmic 或 `modules/midi-synth`。

## 1. 候选输入

- 新候选 core：
  - MIDI 使能：`artifacts/validation/code-fixes/mrp/vmrp_libretro_qnx.so`（306,740 B，无 DT_TEXTREL，25 `retro_*` + 14 `mj_*`）。
  - 无 MIDI 对照：`artifacts/validation/code-fixes/mrp/vmrp_libretro_qnx_nomidi.so`（274,612 B，无 `mj_*`）。
- 条件：Q10 上仅允许在应用专用隔离测试目录运行，测试前后核对用户配置/saves/states/core/info 不变；测试后删除测试目录与进程；不覆盖已安装应用/SD 数据。
- 内容准备：
  - MIDI 内容：优先使用已归档到下一轮测试清单的 `gxcb_n.mrp`（已验证可运行）及/或 `wavtest_mixed2.mrp`；若 `wavtest_mixed2.mrp` 不在设备/主机可用内容集中，则仅用 `gxcb_n.mrp` 并记录该输入缺口，不伪造 MIDI 播放证据。
  - 退出内容：准备两个最小、无害的合成 MRP（在主机 `/tmp` 构建、按需复制到测试目录，不写入正式 `ever` 内容）：`vmrp_exit_probe.mrp` 在启动路径调用 `mr_exit`（`0xD8`），`vmrp_exit_probe2.mrp` 调用 `exit`（`0x8`）；构造来源/哈希记录在下一轮测试输入清单。若现有 MRP 构建工具无法在主机生成合法可加载测试包，则改用下一轮批准内容中已知在启动/短流程调用退出的合法标题，并先把输入 SHA256/来源冻结；仍找不到时明确保持 `NOT_TESTED`，不得用触摸或破坏性方式触发。

## 2. MIDI 动态测试

1. 在隔离测试目录放置 MIDI 使能 core、RetroArch 配置（OpenAL 与可选 QSA 配置分开），启用 verbose 日志与 `VMRP` 诊断日志（若可用，避免改变正式默认）。
2. 以无网络/无用户写入配置启动候选 RetroArch，加载 `wavtest_mixed2.mrp`（及 `gxcb_n.mrp` 对照），运行约 30–60 秒，采集：
   - 进程存活、`pmap` 映射、退出码/信号、core dump 检查；
   - 日志中的 `VMRP: MIDI ...` load/start/play/loop/stop/resume/unload/error 记录；
   - RetroArch `[OpenAL]`/`[ALSA QSA]` 初始化与音频线程状态；如设备侧可采集输出，记录可听/录音证据，否则明确标为 `log-only`；
   - 对比无 MIDI core：应可加载/运行相同内容但不出现 `mj_*` 调用，且无链接/未解析符号错误。
3. 通过标准：
   - `MIDI_Q10_PASS`：MIDI 使能 core 完整覆盖 load、start、stop/resume（若内容包含循环/停止）、无崩溃/泄漏/卡死；无 MIDI 对照不崩溃且无 MIDI 路径；有可听或日志/输出证据并按实际等级记录。仅日志无音频捕获时标 `PASS_WITH_LIMITATIONS` 或保持证据缺口明确说明。

## 3. `br_exit` / `mr_exit` 动态测试

1. 使用上述退出探针分别在隔离测试目录加载 MIDI 使能 core 运行，采集：
   - 运行前/后 PID、进程表、退出请求日志（`VMRP: ... exit requested` 等）；
   - core 不调用进程 `exit()`/不崩溃、不立即静默消失；前端收到退出请求后的黑屏/菜单/停止流程符合预期；
   - 卸载/重新加载后无残留线程/句柄/崩溃；检查 `pmap`/进程线程与日志；
   - 另测普通非退出内容确认无回归（`gxcb_n.mrp`）。
2. 通过标准：
   - `BR_EXIT_RUNTIME_PASS` / `MR_EXIT_RUNTIME_PASS`：guest 调用 `exit`/`mr_exit` 仅走回调并返回，进程不异常终止；前端可观察到退出请求并安全关闭/卸载；记录精确版本、core SHA256、内容 SHA256、步骤与日志。任何中止进程/崩溃/卡死均为 FAIL。

## 4. 失败处理与证据归档

- 任何一步失败，保留完整日志/哈希/设备前后清单，不清理失败现场直至记录完成；随后删除测试目录、停止进程并确认用户数据保持。
- 动态结果仍须写入下一轮统一 Q10 报告与矩阵；本轮不预填 `PASS`。
