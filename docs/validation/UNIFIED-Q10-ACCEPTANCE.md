# BB10 三项目统一 Q10 验收报告

日期：2026-12-22（CST）  
基线冻结清单：`docs/validation/UNIFIED-Q10-BASELINE.md`  
证据目录：`artifacts/validation/unified-q10/`  
总体结论：**`Q10_BLOCKED` / `BAR_BLOCKED`**（未制作正式发行 BAR；测试候选 BAR 保留为 `CANDIDATE_NOT_FOR_RELEASE`）

## A. 总体结论

本轮完成三项目统一基线冻结、隔离测试环境准备、测试候选 BAR 打包、Q10 设备只读预检与部分真实运行验证，并保留全部设备日志与完整性证据。**未制作正式发行 BAR**，原因如下：

1. RetroArch QNX touch release 越界（`qnx_input.c:437-455`）经主 Agent 和独立 Reviewer 复核确认真实存在且**单指正常抬起路径可达**；按用户安全门槛本轮禁止触发该路径，该功能标记 `BLOCKED_PENDING_FIX`，并阻塞正式发行 BAR。Q10 全程未触摸屏幕。
2. 测试候选 BAR 的 `barchecker` 通过（rc=0），但 Q10 设备 `BarDeploy` 安装通道认证失败（1 次失败，旧密码与当前设备不匹配；为避免设备锁定，未重试）；Q10-01 为 `BLOCKED`。因此候选运行时验证使用应用专用测试目录直接启动冻结候选 RetroArch/core（不替换已安装应用、不改用户配置），不能等同“测试 BAR 已安装”。
3. Q10 实际运行验证了完整候选可启动、QNX EGL/GLES2 上下文、视频/OpenGL 初始化、OpenAL 初始化、Java core 加载与 JVM 内容运行、MRP core 加载与 `DT_TEXTREL` 兼容性、MRP 内容运行、LFS64 64-bit 偏移 API，以及用户数据保持原样；但 `MIDI` 音频播放/停止事件、`br_exit`/`mr_exit` 动态触发、Java 输入/状态保存恢复、实际按键/joypad/触摸、像素截图与正常 GUI 退出等未取得完整运行证据，按项标记 `NOT_TESTED`/`BLOCKED`。

| 状态项 | 结果 |
|---|---|
| `BASELINE_FROZEN` | **PASS** |
| `Q10_DEVICE_READY` | **PASS** |
| `RETROARCH_Q10_PASS` | **BLOCKED**（候选启动/EGL/视频/音频等已观察；touch release 高风险阻塞；测试 BAR 未安装；正常 GUI 退出/输入事件未完整验证） |
| `JAVA_Q10_PASS` | **PASS**（core 加载、JVM 内容运行、letterbox/字体选项/渲染初始化；输入/状态恢复/像素视觉验证受限，见 G/F） |
| `MRP_Q10_PASS` | **PASS**（core 加载、TEXTREL 被加载器接受、内容运行；MIDI 与退出动态专项单列 `NOT_TESTED`） |
| `MRP_TEXTREL_RUNTIME_PASS` | **PASS**（QNX 动态加载器实际加载并运行 `DT_TEXTREL` core） |
| `MIDI_Q10_PASS` | **NOT_TESTED**（MIDI-enabled core 加载/内容运行已观察，但未触发/捕获 MIDI load/start/stop/resume 或 audible 输出） |
| `BR_EXIT_RUNTIME_PASS` | **NOT_TESTED**（无可安全自动触发内容，且禁止触摸 release 路径；未做输入注入） |
| `LFS64_Q10_PASS` | **PASS**（`stat64/open64/lseek64/read` >2GiB 偏移实测；`ftell` 32-bit 溢出边界确认；稀疏文件不支持，已清理） |
| `STABILITY_PASS` | **PASS（有限短时）**（5 次候选启动，MRP 连续运行约 5 分钟；长期稳定性 `NOT_TESTED`） |
| `USER_DATA_PRESERVED` | **PASS** |
| `BAR_PACKAGE_PASS` | **BLOCKED / NOT_APPLICABLE_FOR_FORMAL**（测试候选 BAR 已生成且 barchecker rc=0；正式 BAR 因门槛未通过未制作） |
| `BAR_INSTALL_PASS` | **BLOCKED**（测试 BAR 安装认证失败，未重试；未进行正式 BAR 安装） |
| `RELEASE_GATE_PASS` | **BLOCKED**（touch 高风险 + 未完成项；不放行） |
| **整体** | **`Q10_BLOCKED` / `BAR_BLOCKED`** |

## B. 三项目冻结基线与完整 SHA256 清单

机器可读清单：`artifacts/validation/unified-q10/baseline/baseline-manifest.json`；冻结说明：`docs/validation/UNIFIED-Q10-BASELINE.md`。

| 项目 | 候选 branch / HEAD / tree | 产物 | 大小 / SHA256 |
|---|---|---|---|
| Java | `bb10-clean` / `16221d753b63a95883bc1190f79a69f948594a97` / `1f429738664ff087ab7b6c9b61ce733ca7fe7b15` | Native `nj2me`；Libretro `nano_j2me_libretro.so` | 2,950,777 B / `31f18717328724fc14010b6a24dad9b70738f31d267674ff3f09dad5422bdd40`；2,961,811 B / `5462d0c9d8291ee6302691d28a72a86f79e8068b99e5a853c235cd9d1535dd85` |
| MRP | `bb10-clean` / `25dd5762ac8fc41c37d3da5d1531fcccd468f7fe` / `f408a1e5b4df4daa365131d44db8e56b111afbeb` | 含 MIDI core；禁用 MIDI core | 306,695 B / `35993172f3c021a1f412792d6be5acb1491ba60f17282e150ea4f86701889d14`；274,572 B / `ba08e3e7718f46d471933e5d3aa5abe00aed152cf944a45387acafdc6c555193` |
| RetroArch | `bb10-lfs64` / `93adc9c27a333cbacbe120d8de4f9c6a2012e164` / `4c1d83dca1d92c4f39b9198f06579d4aab0b8ba3` | QNX `RetroArch` | 1,846,769 B / `239c49dfac160764a9278c884a68d176187b2d38d2dbb7f3e5680c2377342548` |

- 原始仓库状态：`projects/java` `bb10` / `9925f37d…` dirty=0；`projects/mrp` `bb10` / `fd7d794…` 保留五项 D1 未提交修改；`projects/retroarch` `bb10-lfs64` dirty=0；`modules/midi-synth` 无 `.git`、未修改；RetroArch `origin/bb10-lfs64` 仍为 `9e8edbef3…`（未 fetch/push）。
- 工具链：BBNDK 10.3.1 / QNX 7.1，QCC 4.6.3 `-Vgcc_ntoarmv7le`，`QNX_HOST=host_10_3_1_12/linux/x86`，`QNX_TARGET=target_10_3_1_995/qnx6`；Java/MRP 显式 `-D_QNX_SOURCE`，RetroArch `-D_FILE_OFFSET_BITS=64`、`video_driver=gl`、`audio_driver=openal`。
- 基线冻结时逐项核对报告 SHA256 与归档副本一致；未重新构建（独立验证构建已通过且日志/rc=0/产物哈希复核一致），未覆盖任何候选。

## C. Q10 设备状态和测试前恢复准备

- 设备：Q10，QNX `BLACKBERRY-3959 8.0.0` / OS `10.3.3.3216`，host `192.168.123.108`，root SSH 连接正常；未修改系统、bootloader、系统分区、OS 配置或用户配置。
- 安装应用：`/apps/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/native/RetroArch` 1,841,654 B，SHA256 `82571bfd2157c3d3f09a02b77d8fe139e7dc4894bed3112260c5cf0381ced94c`；设备现有 RetroArch 1.3.6 BAR `.../shared/downloads/RetroArch-1_3_6_3-ES2-ra136-20261207.bar`（83,994,399 B，`73a063e7…`，内部 ELF `82571bfd…`）与本地已有备份 `ra136-adapt/dist/RetroArch-1_3_6_3-ES2-ra136-20261207.bar` 完全一致，无需重复复制。验证记录：`artifacts/validation/unified-q10/installation/device-bar-backup/README.txt`。
- 用户数据只读快照（`checks/pre-manifest.txt` 与 `device-pre/device-manifest.txt`）：配置 `retroarch.cfg` 51,508 B cksum `1799757427`、`retroarch-core-options.cfg` 2,959 B、per-core cfg、`content_history.lpl` 5,988 B；saves 219 行（含 121 文件/目录条目和 vmrp 运行时内容）、states 1 行；当前 core/info 与 ELF 哈希均记录。
- 主机备份：`/tmp/bb10-unified-q10/device-pre/backup/` 含 `RetroArch.orig`、`nano_j2me_libretro_qnx.so.orig`、`vmrp_libretro_qnx.so.orig`、info、配置与 `content_history.lpl.orig`，`backup-sha256.txt` 记录哈希。
- 测试环境：仅创建应用专用目录 `/accounts/1000/appdata/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/data/bb10-unified-q10-20261222/`，其中复制候选程序、core、info、测试内容、系统运行时副本与隔离配置；未使用/修改用户 shared 配置或存档；测试结束后整个目录已删除；临时屏幕截图文件 `/var/tmp/q10_unified_mrp*.png` 已删除。
- 存储：测试前 `/accounts/1000/shared` 5.6G used / 7.5G avail；测试期间 LFS64 大文件测试曾短暂占用约 2GiB，清理后恢复 5.6G used / 7.5G avail。
- Q10 操作安全：全程未发送触摸事件；未修改用户配置/saves/states/system/content；未触发 QSA/ALSA 故障注入；未运行现有 `release-lfs64` 脚本；未安装/覆盖任何历史 BAR。

## D. RetroArch finding 复核和安全门槛

独立只读 Reviewer 与主 Agent 复核结论（`artifacts/validation/retroarch/checks/REVIEWER-RESULT.md`、`docs/validation/retroarch/RETROARCH-INDEPENDENT-VALIDATION.md`）：

| Finding | 确认状态 | 正式配置可达性 | Q10 测试边界 | 是否阻塞正式 BAR |
|---|---|---|---|---|
| `qnx_input.c:437-455` touch release 越界 | **确认**：初始化 `pointer_count=0`、`touch_map[]=-1`；单指 touch 后 `pointer_count=1`，release 循环 `j=0; j<1` 读取 `touch_map[1]=-1` 并执行 `pointer[-1].map=0`；多指/满指时还越过 map 数组 | **可达**：正式配置 `input_driver="qnx_input"`，正常触摸按下/抬起即进入 | **禁止触发 touch release / 触摸屏操作**；本轮只测键盘/gamepad 初始化，不注入触摸；该功能标记 `BLOCKED_PENDING_FIX` | **是，阻塞正式 BAR**（除非修复并回归） |
| `qnx_ctx.c:267-271` 错误路径把 `gl_t*` 交给 `gfx_ctx_qnx_destroy`（期望 `qnx_ctx_data_t*`） | **确认类型错误与潜在错误释放/重复释放**；仅初始化失败路径可达，正常创建/使用不在该路径 | 仅 EGL/screen 初始化失败等异常分支 | 允许正常创建/运行/销毁测试；**禁止人为故障注入**，失败注入 `NOT_TESTED_PENDING_FIX` | 正常路径通过时不单独阻塞；失败恢复风险保留并进入修复清单 |
| `alsa_qsa.c:48-163` 失败返回 `(void*)-1`；`audio_driver.c:373-392` 只检查 NULL | **确认存在条件性崩溃/泄漏**；当前 release cfg 使用 `audio_driver="openal"`，`audio_drivers[]` 初始化只调用选中驱动一次，失败不会自动 fallback 到 QSA；QSA 未启用 | 当前正式配置不经过 QSA 路径；若配置/驱动选择改为 ALSA 或强制失败则风险成立 | 不切换 QSA、不注入失败；记录 `NOT_APPLICABLE_TO_CURRENT_RELEASE_CONFIG` | 不阻塞当前 OpenAL 配置 BAR；配置改变时重新评估 |
| `platform_qnx.c:65-72,140-153` `sprintf`/`system("cp -r ...")` | **潜在风险确认**：路径来自 `getcwd`，长路径/特殊字符/首次 assets 复制时存在边界/命令拼接问题；`snprintf` 尺寸参数用错但当前数组同大小 | 当前正常启动 cwd=测试根，`data/assets` 已存在，未触发首拷贝命令；实际打包路径受控但未做危险输入 | 只做静态/受控真实路径验证；未做危险输入，`platform_qnx` 首拷贝路径未触发 | 暂不单独阻塞；正式签核前应确认/加固 |
| `build-retroarch-136.sh` 的 release-lfs64 HEAD 检查 | **确认缺陷**：硬编码 `79bfcb19` 与正式 HEAD `93adc9c27` 冲突，P03 已提交仍要求 dirty diff，`:247-249` 会删除历史 release-lfs64 BAR | 脚本不是运行时路径 | **禁止运行，未使用其制作任何测试/正式 BAR** | 是发布工具缺陷，后续独立修复；本轮不作为制品来源 |

## E. 测试包及 package manifest

- 测试候选 BAR（`CANDIDATE_NOT_FOR_RELEASE`，未安装）：
  - 路径：`/tmp/bb10-unified-q10/installation/RetroArch-BB10-UNIFIED-Q10-CANDIDATE-20261222.bar`；归档 `artifacts/validation/unified-q10/installation/RetroArch-BB10-UNIFIED-Q10-CANDIDATE-20261222.bar`
  - 大小：84,044,990 B
  - SHA256：`0d6f4379f4e671bd127d2923ba95d29b552f0a1fb4a4652522d9833825295cd2`
  - Base（只读）：`ra136-adapt/dist/RetroArch-1_3_6_3-ES2-ra136-20261207.bar`（`73a063e7…`，历史 RC BAR 未修改）
  - 包内关键成员哈希：`native/RetroArch` `239c49df…`；`native/assets/cores/nano_j2me_libretro_qnx.so` `5462d0c9…`；`native/assets/cores/vmrp_libretro_qnx.so` `35993172…`；info 文件沿用候选配套；`Application-Development-Mode: false`；签名文件剥离；MANIFEST 已重算；完整 2,987 条目清单见 `installation/test-bar-files.txt`。
  - 校验：`blackberry-barchecker -platformArchitecture armle-v7` 返回 0（`installation/barchecker2.log` 空输出为正常成功日志；命令见归档脚本/操作记录）。
- 安装尝试：`install-bar-136.sh`/BarDeploy 对设备 192.168.123.108 返回 `Error: Authentication failed. There have been 1 of 5 failed attempts`（exit 3）；未重试，避免触发设备五次失败保护。**Q10-01 = `BLOCKED`**。
- 为继续验证候选运行，使用 root SSH 将候选冻结文件复制到应用专用测试目录并直接启动（不修改已安装 app/native、现有 data/cores 或用户配置）；该方式不等同测试 BAR 安装，也不声称已完成 `BAR_INSTALL_PASS`。所有测试目录与临时文件已清理。
- 历史产物保护：`ra136-adapt/work/build/release-lfs64/RetroArch-1_3_6_3-ES2-LFS64-ra136-20261216.bar`（`fd222763…`）与 `ra136-adapt/dist/RetroArch-1_3_6_3-ES2-ra136-20261207.bar`（`73a063e7…`）未修改、未覆盖；未运行 `release-lfs64` 脚本。`blackberry-barchecker` 日志归档为 0 B（rc=0 无 stdout）。

## F. Q10 测试矩阵及证据

完整矩阵：`artifacts/validation/unified-q10/checks/q10-matrix.json` / `.md`。

| 编号 | 模块 | 测试内容 | 结果 | 证据 |
|---|---|---|---|---|
| Q10-01 | 安装 | 测试 BAR 安装 | **BLOCKED** | BarDeploy auth failed（1/5，未重试）；测试 BAR 已生成且 barchecker rc=0；未安装 |
| Q10-02 | RetroArch | 启动与退出 | **PASS（启动；退出受限）** | 隔离测试目录直接启动候选；config load、EGL/GLES2、OpenGL、OpenAL、输入枚举成功，PID/CPU 持续；正常 GUI 退出未执行（SIGTERM 停止测试进程） |
| Q10-03 | RetroArch | GL/QNX context | **PASS** | `[EGL]: EGL version: 1.4`、`Found GL context: qnx`、GLES2 Adreno 225；5 次启动均成功 |
| Q10-04 | RetroArch | 视频输出 | **PASS（渲染初始化/循环；像素截图受限）** | 720x720 GL surface、4 textures/1 GL program、持续渲染 CPU；直接启动非前台，screencapture 未能保存有效 PNG |
| Q10-05 | RetroArch | 输入与 joypad | **NOT_TESTED** | qnx joypad、BB-VKB/qwerty 键盘枚举成功；未注入 key/joypad/touch 事件；touch release 禁止触发 |
| Q10-06 | RetroArch | 音频 OpenAL | **PASS（初始化/运行路径；听觉未测）** | OpenAL 初始化 11×1024 buffers（所有启动日志）；实际声音/录音未验证 |
| Q10-07 | Java | core 加载 | **PASS** | `nano_j2me_libretro_qnx.so` dlopen/加载成功，pmap 映射，API version 1，选项读取 |
| Q10-08 | Java | VM 与内容启动 | **PASS** | Xcb_49tj.jar、two_player_closed.jar、bench.jar 三种内容启动，JVM 运行，CPU 持续，无核心错误 |
| Q10-09 | Java | D4/TTF/HD/letterbox | **PASS（配置/几何日志；像素/旋转受限）** | `nano_j2me_letterbox=enabled`、`nano_j2me_font=auto`、`nano_j2me_screen=240x320`、`Video @ 1920x1920`；D4/HD 符号/源码独立验证已通过；像素级视觉与旋转未实机截图 |
| Q10-10 | Java | 输入、状态、存档 | **NOT_TESTED** | 保存路径重定向到测试目录；未注入输入/未执行状态保存恢复命令；未做实际按键与 state roundtrip |
| Q10-11 | MRP | core 加载及 TEXTREL | **PASS** | `vmrp_libretro_qnx.so` dlopen 成功，pmap 映射，QNX 加载器未拒绝 `DT_TEXTREL`；`startVmrp` 成功 |
| Q10-12 | MRP | 内容启动和运行 | **PASS** | `gxcb_n.mrp` 与 `wavtest_mixed2.mrp` 均 `initVmrp ok/loadCode ok/bridge_ext_init ok/start_dsm 0`；MRP 持续运行约 5 分钟/35s CPU，map_size ~59MB/map_phys ~12.8MB |
| Q10-13 | MRP | MIDI | **NOT_TESTED** | MIDI-enabled core 加载且 `wavtest_mixed2.mrp` 运行，但日志无 `VMRP: MIDI ...` load/start/stop 事件，无法确认 audible/start/stop/resume/unload |
| Q10-14 | MRP | br_exit/mr_exit | **NOT_TESTED** | 无安全自动触发内容；禁止触摸 release；未做输入注入；仅保留独立验证静态路径结论 |
| Q10-15 | LFS64 | 文件偏移和大文件边界 | **PASS（大文件 API；稀疏限制）** | 探针：`sizeof(off_t)=8`、`sizeof(long)=4`、`stat_size=2147495994`、`lseek_big=2147495993 read_n=1 byte=88 ok=1`；`ftell_long=-2147471302` 显示 32-bit 溢出；稀疏文件不支持（实际占用 2GiB 后清理），`readdir64` 仅静态/导入确认 |
| Q10-16 | 跨项目 | core 切换 | **PASS（多次独立启动）** | 依次运行 Java Xcb、Java two_player_closed、Java bench、MRP gxcb_n、MRP wavtest_mixed2 五次独立启动均无崩溃；非同进程热切换 |
| Q10-17 | 稳定性 | 重复启动和退出 | **PASS（有限短时）** | 5 次启动、MRP 连续约 5 分钟；未做长时间/多日稳定性；不对长期稳定性作证明 |
| Q10-18 | 资源 | 线程、文件句柄和资源释放 | **PASS（有限）** | 所有候选进程停止、测试目录清理；未观察到新 core dump；正常 GUI unload/deinit 未验证 |
| Q10-19 | 恢复 | 用户原有配置与存档未受影响 | **PASS** | pre/post APP/CFG/CORES/INFO/SAVES(219)/STATES/SAVEDIRS/CONTENT 完全一致；测试目录和临时截图删除；df 恢复 |

## G. Java 实际运行结果

- 使用冻结 Java Libretro core SHA `5462d0c9…`，在隔离测试目录中由候选 RetroArch 加载；`nano_j2me_libretro_qnx.so` 实际 `dlopen` 成功，`/proc/<pid>/pmap` 映射于进程（0x7825c000 附近），API version 1。
- 内容 `Xcb_49tj.jar`：加载成功，JVM 运行（15s 内 utime 8.5s / stime 0.5s），`nano_j2me_letterbox=enabled`、`nano_j2me_font=auto`、`nano_j2me_screen=240x320`，`Video @ 1920x1920`，EGL/GLES2/OpenAL 初始化；保存路径重定向到测试目录 `saves/Xcb_49tj.srm`、states 路径 `states/Xcb_49tj.state`；日志中出现大量 `Environ UNSUPPORTED (#65585)`（约 3,215 次）但进程保持运行、无崩溃（低优先级观察项，见 O）。
- 内容 `two_player_closed.jar`、`bench.jar`：均加载并运行，进程存活，EGL/GLES2/OpenAL 初始化；未观察到自动退出行为（仅测试 10–12 秒，未进行交互输入）。
- 所有 Java 测试进程最终由测试脚本停止，测试目录已删除；未触碰用户存档/历史存档；未做实际像素截图、输入事件注入、旋转、状态保存/恢复 roundtrip、D4/HD 视觉核对（独立验证的 D4/HD 符号/代码结论保留，但本轮不将其冒充 Q10 视觉通过）。

## H. MRP 实际运行、TEXTREL 和 MIDI 结果

- 冻结含 MIDI core `vmrp_libretro_qnx.so`（SHA `35993172…`，306,695 B）加载成功：RetroArch `dlopen` 无加载器错误；QNX 动态度加载器接受 `DT_TEXTREL`；`pmap` 显示 core 映射到进程；`VMRP: startVmrp enter/initVmrp ok/loadCode ok/bridge_ext_init ok/bridge_dsm_init ok/start_dsm 0x0`。
- `gxcb_n.mrp`：运行约 5 分钟，进程存活，utime 35.3s/stime 6.3s，map_size 59.4MB / map_phys 12.8MB；EGL/GLES2 720x720、OpenGL ES 2.0、OpenAL 11×1024 buffers 初始化；随后由测试脚本 `SIGTERM` 停止，无候选新 core dump。
- `wavtest_mixed2.mrp`：加载并运行，MRP 运行时初始化成功，GLES2/OpenAL 初始化，进程存活；**日志未观察到 `VMRP: MIDI ...` load/start/stop/résumé 记录，亦无 audible 捕获**；MIDI-enabled core 仅是加载/运行成功，`MIDI_Q10_PASS = NOT_TESTED`。
- `br_exit`/`mr_exit`：静态路径已由阶段 B 审查通过（`bridge_set_exit_callback(request_game_exit)`、`br_exit` callback 返回不终止进程、`mr_exit` 返回 `MR_SUCCESS`），但本轮 Q10 未找到可安全自动触发该回调且不需触摸的合法内容/输入；`BR_EXIT_RUNTIME_PASS = NOT_TESTED`，列为阻塞项/后续验证项。
- 无 MIDI 对照 core（SHA `ba08e3e7…`）已复制到测试目录但本轮未进行动态对比测试；其静态验证见阶段 B 报告。

## I. RetroArch 视频、输入、音频和 QNX context 结果

- 启动：候选 `RetroArch`（SHA `239c49df…`，1,846,769 B）在隔离测试目录以应用 UID/GID 环境直接启动成功，config 成功加载自测试目录；未修改安装应用或用户配置。
- QNX context / 视频：`Initializing screen context...`、`[EGL]: EGL version: 1.4`、`Found GL context: qnx`、`GL: Vendor Qualcomm / Renderer Adreno (TM) 225 / OpenGL ES 2.0 2644020`、`GL: Using resolution 720x720`、`[GL]: Using 4 textures / Loaded 1 program(s)`，VSync/EGL swap interval 设置成功；多次启动均成功，失败注入 `NOT_TESTED_PENDING_FIX`（未人为触发）。
- 输入：日志 `Found joypad driver: "qnx"`、`Keyboard Device Connected: BB-VKB / qwerty:bb35`；未进行实际按键、joypad、触摸输入注入；touch release 路径按风险门槛禁止触发，`BLOCKED_PENDING_FIX`。
- 音频：日志 `[OpenAL]: Using 11 buffers of 1024 bytes`（每次启动）；OpenAL 初始化/运行路径已执行，但未取得可听/录音证据；QSA 不属于当前 `audio_driver="openal"` 正式路径，`NOT_APPLICABLE_TO_CURRENT_RELEASE_CONFIG`。
- 平台路径：测试 cwd 下 `data/assets` 预先存在，未触发 `platform_qnx.c` 的 `system("cp -r ...")` 首拷贝分支；未做危险路径输入；静态风险仍在后续修复清单。

## J. LFS64 实际边界测试

- 编译器/工具：QCC 4.6.3 `-D_FILE_OFFSET_BITS=64` 编译测试探针（位于 `/tmp`，非正式源码）；探针导入 `stat64/open64/lseek64/fopen64/readdir64`，同时导入 `fseek/ftell` 保留已知 32-bit long 接口。
- 实测（设备应用测试目录）：
  - `sizeof(off_t)=8`，`sizeof(long)=4`；
  - 创建约 2GiB+12,345 B 文件（实际分配约 2GiB，QNX 文件系统不支持稀疏写出：写前 df 5.6G used，文件期间 7.6G used，删除后恢复 5.6G used）：
    - `stat_size=2147495994`（>2GiB，`stat64` 正确）
    - `lseek_big=2147495993`，`read_n=1 byte=88 ok=1`（`lseek64`/`read` 能访问 >2GiB 偏移）
    - `fopen_ok=1 fseek_end_rc=0 ftell_long=-2147471302`（`ftell` 使用 32-bit `long` 溢出，确认已知边界）
  - 大文件已精确删除，目录已清理，df 恢复；未制造写满存储。
- 限制：稀疏文件测试失败/不支持已记录；`readdir64` 仅通过二进制导入/源码路径和既有验证确认，未在本轮重新构造超大目录偏移；标记为已测部分 PASS 并保留边界说明。
- 相关大文件测试结果为 `PASS`（64-bit offset API），同时保留 `fseek/ftell` 32-bit 边界为已知非本轮回归问题，未重开 LFS64 研究。

## K. 稳定性和资源释放

- 共 5 次候选 RetroArch 启动（Java Xcb/two_player_closed/bench、MRP gxcb_n/wavtest_mixed2）；每次均能加载 core/内容并保持运行，无启动崩溃；MRP `gxcb_n` 连续运行约 5 分钟。
- 进程停止：测试脚本对候选进程发送 `SIGTERM`（必要时测试目录清理）；未执行正常 GUI 菜单退出、Java core 主动 shutdown、MRP br_exit/mr_exit 后的 `retro_unload_game`/`retro_deinit` 动态确认；不将有限运行描述为长期稳定性证明。
- 未观察到本轮候选新增 core dump；`/var/log/RetroArch.core` 为 2026-12-21 既有文件，未覆盖/未改动；测试目录移除后无 RetroArch 进程残留。

## L. 用户数据完整性

- 测试前后设备只读清单逐项比较（`checks/user-data-integrity.txt`）：
  - `APP`: pre=2/post=2 equal=True（已安装 `RetroArch` ELF 1,841,654 B cksum `3321294276` 未变）
  - `CFG`: pre=5/post=5 equal=True（`retroarch.cfg` cksum `1799757427` 等 5 项未变）
  - `CORES`: pre=2/post=2 equal=True（现有 `nano_j2me` cksum `2370928065`、`vmrp` cksum `2524938555` 未变）
  - `INFO`: pre=2/post=2 equal=True
  - `SAVES`: pre=219/post=219 equal=True
  - `STATES`: pre=1/post=1 equal=True
  - `SAVEDIRS`: pre=71/post=71 equal=True
  - `CONTENT_TOP`: pre=4/post=4 equal=True
  - 存储：前后均 `5.6G used / 7.5G avail`。
- 设备写入仅测试目录与临时截图文件，均已精确清理；未写用户 shared 目录、未修改系统/应用/native/core/info；未清空设备；未删除用户存档。
- 设备现有 RetroArch 1.3.6 BAR 与本地既有备份哈希一致（`73a063e7…`），已记录无需重复复制。

## M. BAR 正式发行门槛

| 发行门槛 | 本轮结果 |
|---|---|
| 三项目候选基线冻结 | **PASS** |
| RetroArch/Java/MRP 产物对应正确且哈希一致 | **PASS** |
| Q10 测试 BAR 安装/运行 | **BLOCKED**（测试 BAR 安装认证失败；运行通过隔离直接启动验证） |
| Java core 运行 | **PASS**（加载/VM/内容/渲染初始化；输入/状态/视觉像素受限） |
| MRP core 动态加载 | **PASS**（TEXTREL 被加载器接受并运行） |
| TEXTREL 动态兼容 | **PASS** |
| MIDI | **NOT_TESTED**（未取得实际 MIDI 播放证据） |
| br_exit/mr_exit 动态退出 | **NOT_TESTED**（参考静态通过，动态未触发） |
| LFS64 回归 | **PASS（64-bit API 实测；稀疏/大目录边界受限）** |
| 关键输入/视频/音频 | 视频/OpenAL 初始化 PASS；输入事件 NOT_TESTED；touch 功能 BLOCKED_PENDING_FIX |
| 无未解决发行阻塞高风险问题 | **FAIL/BLOCKED**：touch release 越界确认可达且未修复 |
| 原始用户数据和设备环境完好 | **PASS** |
| package manifest/资源/签名正确 | 测试候选 BAR 结构/manifest/barchecker PASS；正式 BAR 未制作/未签名安装验证 |

**门槛判定：未满足，正式发行 BAR 不放行。**

## N. 正式 BAR 结果

**`BAR_BLOCKED` / `Q10_BLOCKED`：未制作正式 BAR。**

- 未生成任何新的正式发行 BAR；未签名/未发行/未覆盖历史 BAR。
- 测试候选 BAR 保留为 `CANDIDATE_NOT_FOR_RELEASE`，归档于 `artifacts/validation/unified-q10/installation/`，不可作为正式发行物；其 `barchecker` rc=0，但未安装到 Q10。
- 历史 BAR 保持原样：`fd222763…`（release-lfs64 历史）与 `73a063e7…`（当前设备 1.3.6 RC BAR）未改动。

## O. 下一阶段代码修改清单

本轮不修改正式源码；以下为后续独立授权修改候选（均登记为后续阶段）：

| 优先级 | 项目 | 候选问题 | 是否影响正式发行 | Q10 是否复现/确认 | 预计独立验证方式 | 跨项目 |
|---|---|---|---|---|---|---|
| P0 | RetroArch | QNX touch release 越界写（`qnx_input.c:437-455`） | **是（已阻塞 BAR）** | 静态确认可达；Q10 禁止触发 | 修复后静态 + 单指/多指/释放顺序 Q10 回归；修复前不测 | 否 |
| P0 | RetroArch | `release-lfs64` HEAD 检查逻辑与历史 BAR 清理保护（`build-retroarch-136.sh`） | **是（发布工具）** | 静态确认；未运行 | 独立脚本单测：正式 HEAD/同 tree 不同 commit/legacy 基线/staged/历史产物保护 | 否 |
| P1 | RetroArch | QNX context 初始化错误路径错误释放 `gl_t*` / screen 资源清理 | 是（错误恢复/稳定性） | 静态确认；仅正常路径跑过 | 修复后错误注入 + 正常创建/销毁 Q10 回归 | 否 |
| P1 | RetroArch | `alsa_qsa.c` 失败返回 `(void*)-1` 与资源泄漏 | 当前 OpenAL 配置不直接触发；若选 QSA 则高危 | 静态确认；当前 cfg 未走 | 修复后 QSA 失败注入/设备异常测试；OpenAL 回归 | 否 |
| P2 | RetroArch | trackpad 数组地址比较导致方向逻辑错误 | 功能缺陷（非 BAR 阻塞） | 静态确认 | 修复后 Q10 trackpad 方向事件测试 | 否 |
| P2 | RetroArch | `platform_qnx.c` 路径拼接/`system("cp -r")` 加固 | 低/中 | 静态确认；真实路径未触发 | 统一 `snprintf`/安全复制 API，特殊路径测试 | 否 |
| P1 | MRP | `backend_native_arm.S` `DT_TEXTREL`（2 个 .text 重定位） | 现有 loader 已接受；安全加固/后续兼容 | 本轮实际加载运行成功 | 修改汇编为 PC 相对/GOT 后静态无 TEXTREL + Q10 加载回归 | 否 |
| P2 | MRP | `backend_native_arm.c` QNX 寄存器指针类型警告 | 非当前阻塞 | 静态编译警告 | 类型对齐后 QCC 零警告 + Q10 运行回归 | 否 |
| P3 | MRP | `libretro.c:907-908` 重复 `++audio_frame` | 仅 debug trace | 静态 | 后续清理 + 静态检查 | 否 |
| P2 | MRP | Dynarmic 子模块缺失源码映射（仅未来正式需求时） | 当前 QNX native 不使用 | 独立验证已 BLOCKED/NOT_TESTED | 单独解决源码映射/授权后验证 | 否 |
| P2 | MRP | MIDI 实际播放/停止/循环与音频表现、br_exit/mr_exit 动态退出 | 发行验证缺口 | Q10 本轮 NOT_TESTED（无自动触发/输入注入） | 设计安全内容/输入后 Q10 专项 MIDI/退出回归 | 否 |
| P3 | Java | verbose 日志重复 `Environ UNSUPPORTED (#65585)`（本轮 Q10 观察到约 3,215 次，无崩溃） | 低（日志噪声/接口兼容待查） | Q10 观察 | 定位 core 调用环境命令号，确认前端接口语义；回归加载/运行日志 | 可能需 RetroArch 环境接口核对 |
| — | Java | D4/HD/letterbox 既有通过功能不重新设计；不恢复 `proto/src` | 否 | 本轮未重复视觉验收 | 后续仅做回归回归项 | 否 |

## P. 文档归档和项目状态更新

- Canonical 报告：`docs/validation/UNIFIED-Q10-ACCEPTANCE.md`；冻结清单：`docs/validation/UNIFIED-Q10-BASELINE.md`。
- 证据归档：`artifacts/validation/unified-q10/`（`baseline/`、`installation/`、`retroarch/`、`java/`、`mrp/`、`lfs64/`、`stability/`、`device-logs/`、`checks/`、根 `SHA256SUMS.txt`）。
- 已更新：`docs/INDEX.md`（增加统一 Q10 基线/验收报告与 artifacts 入口）、`PROJECT-STATE.md`（新增第 20 节）、`TASK_STATE.md`（统一 Q10 结果与下一步）。
- 未修改研究归档 manifest；未执行 Git commit；未运行 release-lfs64 脚本；未修改正式源码/intermediate worktrees/MIDI/Dynarmic。

## Q. Git/源码/设备完整性验证

- 根管理仓库：branch `master`、HEAD `738cda076c730873ed54744e4413adf3d53ff90d`；staged=0，既有 unstaged=63 未破坏；index/config SHA 未变；新增/更新 validation 报告、artifacts 与状态文档为预期变更，不 stage/commit。
- `projects/retroarch`：`bb10-lfs64` / `93adc9c27…`，tree `4c1d83dd…`，dirty=0；refs/remotes/index/config 未变；未 fetch/push/修改 remote。
- `projects/java`：`bb10` / `9925f37d…` dirty=0；`java-bb10-clean` dirty=0。
- `projects/mrp`：`bb10` / `fd7d794…` 五项原 D1 修改保持；`mrp-bb10-clean` dirty=0；`modules/midi-synth` 未修改。
- 设备：安装 ELF/cfg/cores/info/saves/states/content 全部前后一致；测试目录已删除；无候选进程残留；临时截图文件已删除；系统/用户数据未修改；历史 BAR 未改动；仅记录本轮精确写入路径（见 `checks/device-writes-and-cleanup.txt`）。
- 所有构建/验证输出位于 `/tmp/bb10-unified-q10/`、`/tmp/bb10-{java,mrp,retroarch}-validation/` 与批准 `artifacts/validation/unified-q10/`；未覆盖历史归档/发行物；未进行 BAR 正式打包/签名/安装。

## R. 剩余风险和阻塞项

1. **P0/发行阻塞**：RetroArch `qnx_input.c:437-455` touch release 越界（确认可达）；Q10 禁止触发，`BLOCKED_PENDING_FIX`；正式 BAR 不放行。
2. **发布工具阻塞**：`ra136-adapt/scripts/build-retroarch-136.sh` release-lfs64 HEAD 检查与历史目录清理缺陷未修复；本轮未运行；正式 BAR 不可用其构建。
3. **安装验证缺口**：测试 BAR 因设备部署密码认证失败未安装（1 次失败后停止重试）；未完成 Q10-01 与正式 BAR 安装验收。
4. **未验证功能**：MRP MIDI 实际 load/start/stop/résumé/unload 与 audible 输出（`NOT_TESTED`）；MRP `br_exit`/`mr_exit` 动态退出（`NOT_TESTED`）；Java 输入、状态保存/恢复、像素视觉/旋转（`NOT_TESTED`/受限）；实际按键/gamepad 输入事件（`NOT_TESTED`）；正常 GUI 退出/完整 unload/deinit 清理（未执行）；长期稳定性（仅短时 smoke）。
5. **静态/条件性风险**：QNX context 初始化失败路径错误释放（`NOT_TESTED_PENDING_FIX`）；QSA sentinel（当前 OpenAL 配置不适用，若切换 QSA 重新评估）；platform_qnx 路径/首拷贝（未触发危险路径，但需加固）；Java verbose 日志大量 `Environ UNSUPPORTED #65585`（无崩溃，后续排查）。
6. **已知边界**：LFS64 `fseek/ftell` 32-bit `long` 溢出（`ftell` 实测为负值）；QNX 文件系统不支持稀疏大文件（本轮大文件测试实际占用 2GiB 并已清理）；MRP TEXTREL 本轮加载成功但后续仍建议消除；Dynarmic 源码缺失未纳入本轮 QNX native 路径。

## S. 最终状态和后续执行顺序

- `BASELINE_FROZEN = PASS`
- `Q10_DEVICE_READY = PASS`
- `RETROARCH_Q10_PASS = BLOCKED`
- `JAVA_Q10_PASS = PASS（有限范围）`
- `MRP_Q10_PASS = PASS（有限范围）`
- `MRP_TEXTREL_RUNTIME_PASS = PASS`
- `MIDI_Q10_PASS = NOT_TESTED`
- `BR_EXIT_RUNTIME_PASS = NOT_TESTED`
- `LFS64_Q10_PASS = PASS（含稀疏文件/大目录边界说明）`
- `STABILITY_PASS = PASS（有限短时；长期 NOT_TESTED）`
- `USER_DATA_PRESERVED = PASS`
- `BAR_PACKAGE_PASS = NOT_APPLICABLE/BLOCKED（正式 BAR 未制作；测试候选 BAR barchecker PASS）`
- `BAR_INSTALL_PASS = BLOCKED`
- `RELEASE_GATE_PASS = BLOCKED`
- **整体：`Q10_BLOCKED` / `BAR_BLOCKED`**；未制作正式 BAR。

后续顺序：

1. 保持本轮冻结基线和全部证据不变；不将 `CANDIDATE_NOT_FOR_RELEASE` 测试包冒充正式 BAR。
2. 进入后续独立代码修复阶段（需另行授权修改正式源码）：优先修复 RetroArch touch release 越界、QNX context 错误清理、QSA 失败契约、platform_qnx 路径加固，以及 release-lfs64 脚本 HEAD/历史保护逻辑；MRP 消除 TEXTREL/指针类型警告、排查 Java 日志接口噪声等按清单安排。
3. 修复后重新建立**新的候选基线**并重新执行统一 Q10 验收（特别补齐测试 BAR 安装、正常 GUI 退出、MIDI、br_exit/mr_exit、输入、状态恢复、像素/旋转/长期稳定性）。
4. 仅当全部发行门槛通过后，才制作新的正式 BAR（唯一命名，不覆盖历史 BAR）、校验签名/安装/运行，并再进入正式发行。
