# M8 — 统一 Q10 动态验收报告

日期：2026-12-23（HKT）
验收状态：**`Q10_FAILED`**
正式 BAR：**`NOT_RELEASED`**（M8 未创建、签名、安装或发布任何 BAR）

## 1. 结论摘要

| 项目 | 结果 | 说明 |
|---|---|---|
| Q10 设备/环境预检 | **PASS** | Q10 `BLACKBERRY-3959`，QNX 8.0.0，OS `10.3.3.3216`，armle；隔离测试目录已建立并在测试后删除 |
| RetroArch 候选 Q10 动态 | **PASS（已覆盖范围）** | EGL/GLES2/OpenAL 初始化、首次 assets 复制/二次跳过、core shutdown 正常退出与进程清理、单指/多指/满 16 指/重复释放、trackpad 四方向；RFL 见 `M8-RA-01..07` |
| RetroArch release-lfs64 检查 | **PASS（Host/static，非 Q10 PASS）** | `release-lfs64 --check` rc=0；候选 ELF 导入 `open64/lseek64/stat64/readdir64` 等，无 TEXTREL |
| Java 候选 Q10 动态 | **PASS（已覆盖范围）** | FF unsupported 缓存 `ff_calls=1`、supported 逐帧 `ff_calls=120`、verbose `#65585` 仅 1 次/12s、Xcb 内容启动、D4/HD/TTF/letterbox 几何、输入回调、state save/restore、unload/deinit、多次启动 |
| MRP 候选 Q10 动态 | **FAIL（阻断项）** | MIDI 与 no-MIDI 候选核在 Q10 上加载内容后均在 `vmrp_native_arm_call+0x50` SIGSEGV（两种独立前端复现）；MIDI/退出/多周期无法继续 |
| LFS64 运行时 | **PASS（安全范围）/ BLOCKED（>2GiB 文件）** | `off_t` 8B、`lseek` 到 `2147483649`、`stat64`/`readdir64` runtime PASS；>2GiB ftruncate 在 qnx6 上分配完整 2GiB，按存储约束中止并清理，记 `BLOCKED` |
| BAR 安装认证 | **BLOCKED** | 只读诊断：BarDeploy 认证失败记录 1/5（具体原因未确认）；脚本要求 `Q10_PASSWORD` 但当前未提供；未重试、未安装、未修改 BAR/应用 |
| 设备用户数据完整性 | **PASS** | 预/后 manifest cksum 全部一致；仅时间戳与 `/accounts/1000/shared` 根目录 mtime 因临时 M8 目录创建/移走变化；测试目录已删除；无 M8 进程残留 |
| 主机/基线完整性 | **PASS** | M7 三 feature worktree 仍干净且提交/tree 不变；finalized 候选 SHA256、历史 BAR、受保护路径均未变 |
| 独立 Reviewer | 见第 10 节 | 最终 `PASS_WITH_NOTES`（无 MUST_FIX；1 SHOULD_FIX 已处理；主 Agent 已核实） |

**总体判定理由**：M8 要求只有所有必需动态项均真实 PASS 且无 FAIL/BLOCKED 时才可为 `Q10_ACCEPTED`。本轮 MRP 必需动态测试存在真实 `FAIL`（候选核加载即 SIGSEGV），且 BAR 认证与部分 MRP/LFS64 项 `BLOCKED`；因此总体为 **`Q10_FAILED`**，正式 BAR 不释放。该结论不是“环境问题”：同一 Q10 环境下候选 RetroArch + probe core、候选 Java core 均能正常加载/运行/退出，且 MRP 崩溃在自定义 libretro 前端与候选 RetroArch 两个前端一致复现。

---

## 2. 候选输入（严格限定为 M7 finalized artifacts）

| 组件 | M7 feature 提交 | tree | 产物 | 大小 | SHA256 |
|---|---|---|---|---:|---|
| RetroArch | `244c8a9ced5f22af911df64dbeb5809280172e4a` | `66e02ff2051337892780928b37f97e50666afdaf` | `artifacts/validation/code-fixes/finalized/retroarch/RetroArch` | 1,847,285 B | `22526f3e148f6678c1ff8be0bcfe34011f19772791ea7881df35d353b44b703f` |
| MRP MIDI | `f9a96f1e8e7bfa2b7696d61e9687e519defd7924` | `a7623baf1b18eced04cca84a48a4aeaac30bb6ee` | `.../finalized/mrp/vmrp_libretro_qnx.so` | 306,765 B | `220a0749f2e1e6be9aa4663615dfdb9c01f1ac4d9ea7f5a2900fa38fc3fb9c58` |
| MRP no-MIDI | `f9a96f1e8e7bfa2b7696d61e9687e519defd7924` | `a7623baf1b18eced04cca84a48a4aeaac30bb6ee` | `.../finalized/mrp/vmrp_libretro_qnx_nomidi.so` | 274,637 B | `291162978116fd7e7e2347f9134bbac49667734286104935dc88404310f51e3e` |
| Java | `308dc496ddfda5f1d2504b807ab922289d5aa47a` | `8a17ee8dde6b7b72a2ad597102bfb7840d969fc9` | `.../finalized/java/nano_j2me_libretro.so` | 2,957,635 B | `d8056bd96303ba73f1cf8eeed61b743f1e463909bead3276dc6b6c448973c4fa` |

说明：
- M7 报告文字中 MRP 归档大小曾写 306,740/274,612 B；本次以 finalized 实际文件 stat/SHA256 为准（306,765/274,637 B），已记录差异，未修改 M7 产物/提交。
- 未使用旧 M6 candidate 目录作为输入；未修改 M7 feature 提交。
- 历史 BAR 未变：`fd222763a8948579f7cbcf71f27987d00331fb4dc85df0b651fcd4df9c9440dd`、`73a063e79286b79d2c7b430ec2b296126a328afb5a377124a06098221f3730c3`。

---

## 3. 设备与环境（执行边界）

- 设备：Q10 `BLACKBERRY-3959`，QNX 8.0.0，OS `10.3.3.3216`，`armle`；SSH root key 认证；测试前无 RetroArch/Java/MRP 进程。
- 安装应用保持不变：`/apps/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/native/RetroArch` 1,841,654 B，cksum `3321294276 1841654`；设备现有 BAR 83,994,399 B 未变。
- 隔离测试根：`/accounts/1000/appdata/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/data/m8-q10-acceptance-20261223-012739`（测试后删除）。
  - 首次在 shared 路径建立测试目录时，QNX 安全策略使 root shell 直接执行该路径下测试二进制报 `Operation not permitted`；因此移动测试目录至 appdata 并用 QNX `/base/bin/on -u "101921000:10192,1000,1001,10193,411"` 以应用沙箱凭据执行。未覆盖已安装应用/core。
- 输入注入：`screen_send_event(ctx, ev, RetroArchPID)` 定向投递到候选进程。直接启动的窗口不注册为 navigator 当前窗口；定向发送可被 RetroArch qnx_input 收到。
- 屏幕在测试初期为 `screenLocked`；按既有只读流程发送 `msg::requestDeviceUnlock` 解锁后测试；测试后回到正常锁屏（非持久修改）。
- 测试内容只读副本：`Xcb_49tj.jar` 778,973 B；`gxcb_n.mrp` 394,612 B（cksum `2798663399 394612`）；`wavtest_mixed2.mrp` 308,482 B。
- 隔离 config 仅将 `load_dummy_on_core_shutdown` 设为 `false`，使 probe core 的 `RETRO_ENVIRONMENT_SHUTDOWN` 能正常退出进程；生产默认 `true`（返回菜单/dummy core）为既有行为。
- 完整预/后快照与说明：`device-pre/M8-DEVICE-ENVIRONMENT.md`、`device-pre/pre-manifest.txt`、`device-post/post-manifest.txt`、`device-post/manifest-diff.txt`。

---

## 4. RetroArch 动态结果

所有项使用 finalized 候选 RetroArch（`22526f3e…`）+ 隔离测试根 + 自建 probe core/输入序列；详细日志在 `retroarch/logs/`，矩阵条目 `M8-RA-01..08`。

1. **QNX context / EGL / GLES2 / OpenAL**：日志 `[EGL]: EGL version 1.4`、`Found GL context: qnx`、`Qualcomm / Adreno (TM) 225 / OpenGL ES 2.0`、`[OpenAL]: Using 11 buffers of 1024 bytes`；probe core 音频/视频回调运行，`RA_RC=0`。→ **PASS**（限制：实际扬声器可听输出未独立录音/捕获，不声称 audible PASS）。
2. **首次 assets 复制**：清空隔离 `data/` 后首启动日志 `Copying application assets to data directory...` / `Asset copy successful.`，复制 `data/assets/probe.txt`、`data/hello world.txt`、`data/assets/sub dir/nested.txt` 且内容一致；第二次启动无 copy 日志。→ **PASS**。
3. **正常退出/进程清理**：`Environ SHUTDOWN` 后 `RC=0`；core 日志 `TARGET frame=180`/`UNLOAD_GAME`/`DEINIT`；`pidin` 无 RetroArch；多次启动均干净。→ **PASS**（说明：隔离 config 的 `load_dummy_on_core_shutdown=false` 仅为确定性退出；`context-run1/2` 观察到默认 true 会进入 dummy core 而非退出，这是既有行为，记录不作隐藏）。
4. **单指触摸 + 重复/未知释放（`M8-RA-04`）**：指针从中心 `(0,0)` down、move 到 `(5461,1820)`、release；第二指 down/release；重复 release 与未知 tid 释放无额外事件；`RA_RC=0`。→ **PASS**。
5. **多指触摸 + 释放顺序（`M8-RA-05`）**：3 指 down/move，释放非末尾手指 11，再释放 13/12，重复释放 12，新触摸 21 down/up；无崩溃，最终全部释放，`RA_RC=0`。→ **PASS**（观察：`RETRO_DEVICE_POINTER` 显示沿用内部 slot 索引而非紧凑触摸顺序，M7 修复目标为 map/OOB 安全；未发现崩溃/OOB/最终残留，不声称紧凑索引）。
6. **满 16 指 + 第 17 指 + 重复释放 + slot 复用（`M8-RA-06`）**：16 指全部 pressed；第 17 指无状态变化；释放末指/重复释放/首指/中间指/复用 freed slot/释放全部均无崩溃，最终 16 个索引全部 unpressed，`RA_RC=0`。→ **PASS**（同上的 slot 索引显示说明）。
7. **Trackpad 四方向（`M8-RA-07`）**：joystick displacement `-x/+x/-y/+y` 分别产生 `KEY code=276/275/273/274`（LEFT/RIGHT/UP/DOWN）down/up；`RA_RC=0`。→ **PASS**（每事件同时出现既有 `RETROK_RETURN` code13 的 down/up，记录为既有驱动行为，非本轮目标项）。
8. **release-lfs64 检查（Host/static）**：`sh ra136-adapt/scripts/build-retroarch-136.sh release-lfs64 --check` → rc=0，clean tree `4c1d83dd…`；候选 ELF 导入 `stat64/open64/lstat64/lseek64/readdir64/fopen64`；无 `DT_TEXTREL`。→ **PASS（Host/static only，不冒充 Q10 dynamic）**。

---

## 5. MRP 动态结果 — **FAIL（阻断项）**

### 5.1 动态事实

- 候选 MIDI 核（`220a0749…`）：
  - 自定义 libretro 前端 + `gxcb_n.mrp`：`VMRP: MIDI synth enabled` → `initVmrp ok` → `loadCode ok` → `bridge_ext_init: runCode start` → **SIGSEGV `vmrp_native_arm_call+0x50` (ip offset `0xdcd0`), ref=0, RC=139**。
  - 自定义前端 + `wavtest_mixed2.mrp`：同一位置 **SIGSEGV `vmrp_native_arm_call+0x50`**, RC=139。
  - finalized RetroArch 前端 + `gxcb_n.mrp`：8s 内进程退出，`RA_RC=139`，同一位置 **SIGSEGV `vmrp_native_arm_call+0x50` (`mapaddr 0xdcd0`, ref=0)**。
- 候选 no-MIDI 核（`29116297…`）+ `gxcb_n.mrp`：同一位置 **SIGSEGV `vmrp_native_arm_call+0x50` (`0xd3e8`), ref=0**, RC=139。
- 两种前端（候选 RetroArch 1.3.6 与独立 libretro probe）均复现，排除前端/测试目录/单一路径因素；同环境候选 RetroArch 自身与 Java 核均能运行。

### 5.2 根因分析（高置信度，基于 FACT + 反汇编）

- **FACT**：M7 MRP 提交 `f9a96f1e` 为消除 TEXTREL 修改 `backend_native_arm.S`，把原 `ldr lr, =active_backend; ldr lr, [lr]` 改为：
  ```asm
  1:
      ldr lr, 2f
  3:
      add lr, pc, lr
      ldr lr, [lr]
      stmia lr, {r0-r12}
      ...
  2:
      .word .Lactive_backend_slot - (3b + 8)
  .data
  .Lactive_backend_slot:
      .word active_backend
  ```
- **FACT**：候选核反汇编（`mrp/root-cause-static.txt`）在 `vmrp_native_arm_call`：
  - `dcb0: ldr lr, [pc, #28]` 取 literal `0x69cc`；`dcb4: add lr, pc, lr` → `0x14688`（`.Lactive_backend_slot` 地址）；`dcb8: ldr lr, [lr]` 取该槽内容。
  - 动态重定位 `0x14688 R_ARM_ABS32 0004b470 active_backend` 表明槽内容在加载后被填为 **`active_backend` 变量的地址**（`base + 0x4b470`），而不是变量值（`NativeBackend *`）。
  - 代码随后把 `lr` 直接当作 `NativeBackend *` 使用：`stmia lr, {r0-r12}` 将写入 `.bss` 中 `active_backend` 附近区域（由错误基址可直接推出）；如果随后 `ldr sp, [lr, #68]` 从该错误基址读到未初始化/被覆盖的 0，则 `dcd0: pop {r4-r11, pc}` 将从地址 0 取数据并触发 SIGSEGV（`ref=0`）。后一步“错误基址使 `sp=0` 并在 pop 处 fault”与观测到的 `ip=0xdcd0, ref=0` 一致，但因未采集故障时寄存器/栈转储，仍为机制推断而非寄存器快照证明。
- **INFERENCE**：M7 TEXTREL 修复少了一次对 `active_backend` 变量值的解引用（或槽定义错误），导致 ARM native backend 在 guest 首次返回时破坏 `.bss` 并恢复零栈指针。该缺陷在 Q10 上所有已测试运行中均复现（MIDI gxcb_n、MIDI wavtest_mixed2、no-MIDI gxcb_n、自定义前端与候选 RetroArch 前端）；Host 静态检查/lowpage 测试没有执行该 ARM native 返回路径，故 M7 未发现。
- **结论**：候选 MRP MIDI 与 no-MIDI 核在 Q10 本次已测试内容/前端组合上均在加载阶段崩溃，不能通过 M8 Q10 验收；该崩溃与 M7 `backend_native_arm.S` 的 active_backend 解引用缺陷对应，属于 M7 提交引入/遗留的运行时回归。未在 M8 中修改 feature 提交/候选产物（禁止修改 M7 提交与历史归档）；需后续授权修复并重新构建/验收。

### 5.3 MRP 项状态

- 加载/启动（MIDI gxcb_n、MIDI wavtest_mixed2、RetroArch+MIDI gxcb_n、no-MIDI gxcb_n）：**FAIL**。
- MIDI load/start/stop/resume/unload/multi-cycle、实际音频证据：**BLOCKED**（在 load 阶段崩溃，无法进入 start/stop/resume/音频；不声称 audible PASS）。
- `br_exit`/`mr_exit` 动态探针：**BLOCKED**（未生成/验证安全合成退出夹具，且真实内容在 load 阶段已崩溃，退出路径不可达；未用破坏性方式触发）。
- 多次 load/unload/deinit：**BLOCKED**（首次 load 即 SIGSEGV）。
- 详细证据：`mrp/logs/`、`mrp/root-cause-static.txt`。

---

## 6. Java 动态结果

候选 Java 核 `d8056bd9…`，使用 finalized RetroArch（`22526f3e…`）与独立 libretro probe；测试内容 `Xcb_49tj.jar` 只读副本；详细日志在 `java/logs/`。

| 条目 | 动作与预期 | 实际 | 状态 |
|---|---|---|---|
| `M8-JAVA-01` | 前端拒绝 `GET_FASTFORWARDING`；120 帧；预期缓存后 `ff_calls=1` | `ff_supported=0`，`RUN_END frames=120 ff_calls=1`；`FRONTEND_DONE`；RC=0 | **PASS** |
| `M8-JAVA-02` | 前端支持 `GET_FASTFORWARDING`；120 帧；预期逐帧查询 | `ff_supported=1`，`RUN_END frames=120 ff_calls=120`；RC=0 | **PASS** |
| `M8-JAVA-03` | 候选 RetroArch `-v` + Java core + Xcb 运行 12s；统计 `Environ UNSUPPORTED (#65585)`；预期 ≤1 | 12s 存活（后被测试终止）；日志 301 行中 `#65585` 计数 **1**（旧基线约 3,215 次/大量刷屏）；`GET_VARIABLE` 选项读取、`SET_SYSTEM_AV_INFO`、`Video @1920x1920`；无 Java 崩溃 | **PASS** |
| `M8-JAVA-04` | 自定义前端 120/180 帧内容启动 | `INIT name=nano_j2me version=0.6.1 av=240x320`；`heap automatic 32 MB`；`font loaded .../system/nano_j2me/font.ttf (crc 6bcea77f)`；`running X`；`VIDEO_FIRST 640x640 pitch 1280`；`FRONTEND_DONE`；RC=0 | **PASS** |
| `M8-JAVA-05` | 候选 RetroArch + Java core 内容启动存活 | 日志 `Loading dynamic libretro core ...nano_j2me_libretro_qnx.so`；`Content loading skipped. Implementation will load it on its own.`；选项/内存映射/`SET_SYSTEM_AV_INFO`/`Video @1920x1920`；`ALIVE_AFTER_12s=YES`；测试按计划停止 | **PASS** |
| `M8-JAVA-06` | D4/HD/TTF/letterbox 几何与字体 | `font: loaded /.../system/nano_j2me/font.ttf (crc 6bcea77f)`；`ENV_SYSTEM_AV_INFO base=640x640 max=640x640 fps=60`；`VIDEO_FIRST width=640 height=640 pitch=1280`，120 视频帧；RC=0（RetroArch 日志 `Video @1920x1920`） | **PASS**（限制：仅几何/字体/AV 日志；未做像素级截图比较；D4/HD 静态保留已在 M7 审查，不重复设计） |
| `M8-JAVA-07` | 输入回调：A 键（id 8）在 frame 30..90 按下；180 帧 | `input_hits=61`（30..90 含端点 61 帧），180 视频帧，`FRONTEND_DONE`，RC=0 | **PASS**（限制：验证输入回调送达核心；早期启动画面 frame_hash 未变化，未证明游戏画面响应） |
| `M8-JAVA-08` | state save/restore 两次 roundtrip | `STATE_SIZE 44347456`；`STATE_SAVE ok=1 size=44347456 ms=35.25`；写文件 44,347,456 B；`STATE_LOAD ok=1 size=44347456 ms=286.04`；第二次 `STATE_SAVE_2`/`STATE_LOAD_2 ok=1`；`STATE_SIZE_2 44347456`；`FRONTEND_DONE`；RC=0 | **PASS**（限制：启动画面 frame_hash 相同；验证 API/文件 roundtrip 与尺寸，不声称像素级等价） |
| `M8-JAVA-09` | unload/deinit 与多次启动 | 6 次独立自定义前端启动均 `FRONTEND_DONE`、RC=0；候选 RetroArch Java 启动存活 12s 后测试停止；无 Java 核崩溃 | **PASS** |

---

## 7. LFS64 运行时与主机静态检查

- **安全运行时（`M8-LFS64-01`，PASS）**：在 Q10 隔离测试目录运行 `m8_lfs64_check`（`-D_FILE_OFFSET_BITS=64`）：
  - `sizeof(off_t)=8`，`sizeof(long)=4`
  - 小文件 `open`/`write` 后 `lseek` 到 `0x80000001` 返回 `2147483649`、`errno=0`，回绕 `0`
  - `stat` 大小 5，`readdir` 找到文件，`LFS64_PROBE_DONE`，RC=0
  - 动态符号映射到 `open64/lseek64/stat64/fstat64/readdir64/ftruncate64`。
- **>2GiB 实际文件/稀疏测试（`M8-LFS64-02`，BLOCKED）**：尝试 `ftruncate(fd, 0x80000001)` 时 qnx6 未稀疏扩展，临时文件实际增长到 2,147,483,649 B 并占用约 2GiB eMMC；进程在文件系统操作完成前无法被 SIGKILL 中断。为遵守“不填满存储”，立即终止并删除该 M8 临时文件；`df` 恢复 5.8G used/7.3G avail。该测试记录为 `BLOCKED`，不声称 PASS（详见 `lfs64/SPARSE-ATTEMPT-NOTE.txt`）；未触及用户数据。
- **主机静态（`M8-RA-08`）**：`release-lfs64 --check` PASS、候选 ELF 64-bit 导入符号/no TEXTREL（见 `checks/`）。

---

## 8. BAR 安装认证（只读诊断）

- 按 M8 边界：未创建/签名/安装 BAR，未重试 BarDeploy 认证，未修改已安装应用/核心/用户数据。
- 只读检查 `ra136-adapt/scripts/install-bar-136.sh`（SHA256 `9631d186…`）：要求环境变量 `Q10_PASSWORD` 非空，随后以 BBNDK `BarDeploy.jar -installApp -device ... -password ... -package ...` 安装。
- 既有失败记录（`artifacts/validation/unified-q10/installation/test-bar-install.log` 原样副本于 `bar-auth/prior-test-bar-install.log`）：`Error: Authentication failed. There have been 1 of 5 failed attempts`（exit 3 / 1 次失败）。
- 当前环境 `Q10_PASSWORD` 未提供（`Q10_PASSWORD_set=no`）；无授权修改设备密码；避免第 2 次失败/触发 5 次锁死，不重试。
- **原因状态（HYPOTHESIS/UNKNOWN）**：既往尝试使用的设备密码可能与当前设备不匹配是可能原因之一，但只读日志不能证明具体根因；也可能是认证协议/凭据错误或其他 BarDeploy 认证条件（未测试，不猜测）。已确认事实是 BarDeploy 返回认证失败且当前无可用密码/授权重试。
- 结论：**`BLOCKED`**；需要用户提供当前 Q10 设备密码或明确授权凭据更新方式后，才可在单独授权窗口测试 BAR 安装。历史 BAR 与设备现有 BAR/应用保持不变；正式 BAR 未发布。

---

## 9. 设备清理、完整性、主机状态

- **设备清理与完整性（`M8-INTEGRITY-01`，PASS）**：
  - 仅删除 M8 隔离测试根 `.../data/m8-q10-acceptance-20261223-012739`（`CLEANED_RC=0`，随后 `ls` 不存在）；无 RetroArch/M8/lfs64 进程残留。
  - `device-pre/pre-manifest.txt` 与 `device-post/post-manifest.txt` 的 cksum 对比：除时间戳与 `/accounts/1000/shared` 根目录 mtime 外无差异；所有用户配置、cores、info、saves、states、content_history 哈希一致。
  - 已安装应用 ELF cksum 保持 `3321294276 1841654`；设备 BAR 文件大小/mtime 未变；存储恢复 5.7G used / 7.4G avail。
  - 设备当前 `isDeviceLocked::screenLocked` 是测试解锁后的正常空闲回锁，未写入锁屏/系统配置。
- **主机/基线完整性（`M8-HOST-01`，PASS）**：
  - M7 三 feature worktree 干净：RetroArch `244c8a9c…` / tree `66e02ff2…`；MRP `f9a96f1e…` / tree `a7623baf…`；Java `308dc496…` / tree `8a17ee8d…`。
  - finalized 候选 SHA256/大小与预检一致；finalized `SHA256SUMS.txt` 30 项校验 OK；两历史 BAR SHA256 未变。
  - 测试阶段根仓库 `master` HEAD `aaf813d2862308810b5f496101ed2519b5abd8f8`、tree `ecf2e87af39ef36951a7d69a1d052617c1846d71`、staged=0、index/config SHA 未变；未暂存/提交任何用户改动。受保护路径（bb10-mrp/bb10-nanocoat/q10-root/Games/Java/.upstream-git/stage-d/jit-armv7）无 M8 期间新文件改动（`newermt_count=0`；`.opencode` 未由 M8 写入，根目录不存在 `evidence/`）。
  - 证据新增仅在 `artifacts/validation/q10/m8-unified-acceptance/`；M7 报告/候选基线/Q10 旧失败记录未改写；M8 文档/状态更新见第 11 节和根 Git 记录。

---

## 10. 独立 Reviewer 结果

**最终状态：`PASS_WITH_NOTES`**（独立只读 `reviewer` subagent；未修改文件/设备/Git；详见 `M8-REVIEWER-RESULT.md`）。

- **MUST_FIX**：无。
- **SHOULD_FIX（已由主 Agent 处理）**：收窄两处 MRP 机制表述，使“`sp=0` 导致 pop fault”明确为机制推断（未采集故障时寄存器/栈转储），并把“任何匹配内容”限制为“本次已测试内容/前端组合”；同时补充 no-MIDI 候选核反汇编/重定位证据与 reviewer caveat。
- **NOTES**：独立 Reviewer 最终确认设备 manifest 完整性（484 行/仅 2 行差异/378 校验行一致）、6 次 Java 自定义启动 `JAVA_RC=0`/`FRONTEND_DONE`、未跟踪文件新增均位于 M8 证据目录（outside=0）、BAR 原因保持 `HYPOTHESIS/UNKNOWN`、MRP 两候选静态证据与限制说明一致；矩阵中 MRP load `FAIL`、不可达生命周期 `BLOCKED`、audible MIDI 不冒充 PASS。
- **主 Agent 核实**：已独立核对 Reviewer 引用的全部原始日志、manifest 比较、主机完整性文件；`M8-REVIEW-01` 更新为 `PASS`（记录 reviewer verdict），总体验收仍为 **`Q10_FAILED`**。

---

## 11. 文件与证据索引

- `device-pre/M8-DEVICE-ENVIRONMENT.md` — 设备/环境/测试根/输入/内容/清理说明
- `device-pre/pre-manifest.txt`、`device-pre/environment-extra.txt`、`device-pre/testroot-pre-cleanup.txt`
- `device-post/post-manifest.txt`、`device-post/environment-post.txt`、`device-post/manifest-diff.txt`
- `retroarch/logs/` — context/asset/input/touch/trackpad 核心与序列日志
- `mrp/logs/` — 候选 MIDI/no-MIDI 核与候选 RetroArch 崩溃控制台日志
- `mrp/root-cause-static.txt` — M7 diff、候选反汇编、重定位、源码摘录
- `java/logs/` — FF supported/unsupported、输入、state、几何、RetroArch verbose 日志；`return-codes.txt` 汇总 6 次自定义前端启动的 `JAVA_RC=0`/`FRONTEND_DONE`
- `lfs64/logs/lfs64-check.log`、`lfs64/SPARSE-ATTEMPT-NOTE.txt`
- `bar-auth/BAR-AUTH-DIAGNOSIS.txt`、`bar-auth/prior-test-bar-install.log`
- `checks/m8-matrix.json`、`checks/m8-matrix.md` — 全字段验收矩阵
- `checks/host-integrity.txt`、`checks/host-untracked-diff.txt`、`checks/manifest-verification.txt`、`checks/m8-pre-state-summary.txt`、`checks/release-lfs64-check.log`、`checks/retroarch-lfs64-static.log`
- `tools/` — M8 测试工具源码/配置
- `SHA256SUMS.txt` — 本目录归档校验

## 12. 未测试/限制与下一步

- **必须修复/阻断**：MRP 候选核 `vmrp_native_arm_call` ARM 返回路径缺少对 `active_backend` 变量值的解引用（高置信度根因），在本轮 Q10 所有已测试 MRP 内容/前端中均于加载阶段 SIGSEGV。需在新的授权代码修复阶段修正并重新构建 finalized 候选；不得在 M8 内改写 M7 提交/历史归档；未测试的其他内容/路径不预判结果。
- **MRP 后续需补测**：MIDI load/start/stop/resume/unload/multi-cycle 与实际音频证据（需真实音频采集，不能以日志冒充 audible PASS）；安全 `br_exit`/`mr_exit` 动态夹具；no-MIDI 正常加载/运行；多次 load/unload/deinit。
- **BAR 安装**：需用户提供/授权当前 Q10 设备密码后另窗执行；不得重试旧失败凭据。
- **LFS64 >2GiB 文件**：需要明确授权的高容量/稀疏方案或外部存储/测试镜像，当前在“不填满存储”边界下记 `BLOCKED`；安全偏移 API 运行时检查已 PASS。
- **限制说明**：RetroArch OpenAL 仅验证初始化/音频回调路径，未录音验证实际扬声器输出；Java D4/HD/letterbox 验证字体与几何/AV 日志，未做像素级截图；Java 输入验证回调送达，未证明具体游戏画面响应；RetroArch 多指/满指观察到的 slot 索引呈现为既有行为，M7 修复目标（map/OOB 安全）动态无崩溃/无残留。
- 正式 BAR 仍不释放；M8 未执行 git push/fetch/merge/rebase/cherry-pick/tag 或历史重写。
