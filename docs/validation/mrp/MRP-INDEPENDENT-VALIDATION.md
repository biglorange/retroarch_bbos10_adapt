# MRP 独立目标平台验证报告（阶段 B）

验证日期：2026-12-22（CST）  
源码基准：`$WORKTREES_ROOT/mrp-bb10-clean`（`bb10-clean` / `25dd5762ac8fc41c37d3da5d1531fcccd468f7fe`）  
验证范围：QNX/BB10 Native ARM 后端与 Libretro core 目标构建、MIDI 编译/链接、Dynarmic 依赖检查、`br_exit`/`mr_exit` 静态审查、ELF/ABI/符号检查；不包含 Q10 真机验收或 BAR 打包。  
最终状态：**`PASS_WITH_LIMITATIONS`**

## A. 总体结论

| 状态项 | 结果 |
|---|---|
| `QNX_TOOLCHAIN_READY` | **PASS** |
| `NATIVE_BUILD_PASS` | **PASS** |
| `LIBRETRO_BUILD_PASS` | **PASS** |
| `MIDI_LINK_PASS` | **PASS** |
| `DYNARMIC_LINK_PASS` | **BLOCKED / NOT TESTED** |
| `EXIT_PATH_REVIEW_PASS` | **PASS**（静态审阅范围） |
| `STATIC_REVIEW_PASS` | **PASS_WITH_FINDINGS** |
| `ARTIFACT_CHECK_PASS` | **PASS_WITH_FINDINGS** |
| Q10 动态验收 | **`NOT TESTED`** |
| **总状态** | **`PASS_WITH_LIMITATIONS`** |

关键结论：

- `mrp-bb10-clean` 的唯一当前 QNX/BB10 正式构建路径为 `Makefile.qnx.native`：使用 native ARM 后端编译并链接 `vmrp_libretro_qnx.so`（同时覆盖 Native ARM backend 与 Libretro shared object 目标）。
- QNX Native/libretro 目标实际构建成功（qcc GCC 4.6.3，ARMv7le，ELF32 EABI5），MIDI `midi_player.c` 已实际编译并链接；禁 MIDI 变体也可成功构建且不包含 MIDI 对象/符号。
- Dynarmic 源码子模块为空、`.gitmodules` 缺失；当前 QNX native Makefile 不使用 Dynarmic，使用 `backend_native_arm.c`/`.S`。因此不能宣称 Dynarmic 链接通过；该项标记 BLOCKED/NOT TESTED。
- `br_exit`/`mr_exit` 的 libretro 回调修复在 clean 分支有效：Libretro 初始化时注册退出回调，guest 调用 exit/mr_exit 只请求退出而不终止进程；动态行为仍待 Q10 验收。
- 已确认两个既有风险/发现：产物存在 `DT_TEXTREL`（历史生产 core 同样存在），以及 `backend_native_arm.c` 的寄存器指针类型警告；不阻塞本轮构建，但记录为后续修复/验证项。

## B. 实际源码基线及 Git 状态

| 对象 | 实际状态 |
|---|---|
| 根管理仓库 | branch `master`，HEAD `738cda076c730873ed54744e4413adf3d53ff90d` |
| MRP 原仓库 `projects/mrp` | branch `bb10`，HEAD `fd7d7949999ef942efcd668c05797536e1a4b8e4`，保留五项原有 D1 修改 |
| clean worktree `mrp-bb10-clean` | branch `bb10-clean`，HEAD `25dd5762ac8fc41c37d3da5d1531fcccd468f7fe`，dirty=0，staged=0 |
| upstream 基线 | `952ddb8a3a037a5fcef78e4c84b24fbb7022628c`；为 clean HEAD 的祖先 |
| MIDI 模块 | `$PROJECT_ROOT/modules/midi-synth`，无独立 `.git`，未修改 |
| Dynarmic | `third_party/dynarmic` 为 gitlink `e77b1ba0b7da7cbe93021b01a663acfe7c4dd516`；目录为空；`.gitmodules` 不存在 |
| Java clean worktree / RetroArch | Java `bb10-clean` / `16221d75…` dirty=0；RetroArch `bb10-lfs64` / `93adc9c2…` dirty=0（均未修改） |

`projects/mrp` 原仓库保持以下五项未提交修改（与验证前一致）：

- `BB10-ADAPTATION.md`
- `Makefile.libretro`
- `Makefile.qnx`
- `Makefile.qnx.native`
- `frontends/libretro/libretro.c`

## C. QNX 工具链与环境

沿用 Java 阶段已验证的正式工具链：

| 项目 | 结果 |
|---|---|
| BBNDK | 工作区 `bb10-nanocoat/toolchain/bbndk`（BBNDK 10.3.1 / QNX 7.1） |
| `QNX_HOST` | `.../host_10_3_1_12/linux/x86` |
| `QNX_TARGET` | `.../target_10_3_1_995/qnx6` |
| 编译器 | `qcc`（QCC 4.6.3），`-Vgcc_ntoarmv7le -D_QNX_SOURCE`；qcc 支持 `gcc_ntoarmv7le_cpp/gpp` 目标，但 PATH 中无独立 `q++` 命令 |
| sysroot 库 | `armle-v7/lib/{libc.so,libm.so,libsocket.so}` 存在 |
| sysroot SDL2 | 未发现 QNX SDL2 头文件/库；因此 clean 分支没有可用的 QNX SDL2 native frontend 目标 |
| 构建工具 | GNU Make、Linux 主机 `cc`（仅用于 Linux Libretro 规则检查，不用于 QNX 目标） |
| 目标能力 | qcc 可编译/链接 ARMv7le 目标；本轮完成 `Makefile.qnx.native` 的完整编译与链接 |

**工具链状态：`QNX_TOOLCHAIN_READY`**（存在、可启动、可编译目标、可完成当前 MRP QNX 目标构建）。

## D. Makefile 规则及构建命令审查

| Makefile | 实际用途/规则 | 检查结果 |
|---|---|---|
| `Makefile.qnx.native` | **当前 BB10/QNX 正式路径**：QNX native ARM 后端 libretro core；源包含 `backend_native_arm.c`、`backend_native_arm.S`、`compat_qnx.c`、`frontends/libretro/libretro.c`、MIDI 源；`-shared` 链接 `-lsocket -lm`；输出 `vmrp_libretro_qnx.so` | PASS；dry-run 与 build log 均含 `CC=qcc`、`-Vgcc_ntoarmv7le -D_QNX_SOURCE`、显式 `-I/home/.../modules/midi-synth/include` 与 `.../modules/midi-synth/src/midi_player.c`；无旧 `projects/mrp/ra136-adapt` 路径或 `ra136-adapt/work` 路径 |
| `Makefile.qnx` | legacy QNX/BB10 **Unicorn** libretro core；依赖 `../third_party/unicorn-src/include` 与 `../build/qnx-unicorn-static/{libunicorn,libarm-softmmu.a,libarmeb-softmmu.a}` | 该依赖在当前 clean worktree 父目录不存在；实际尝试编译所有对象（含 MIDI）后链接失败：`cannot find -lunicorn`、`../build/qnx-unicorn-static/libarm-softmmu.a`、`libarmeb-softmmu.a`；不是当前正式 QNX 路径，未修改依赖或 submodule |
| `Makefile.libretro` | Linux host **Unicorn** libretro core（`CC ?= cc`，非 QNX 目标，无 `-Vgcc_ntoarmv7le`）；依赖 `../third_party/unicorn/include` 与 `../third_party/unicorn/lib` | 目标与 QNX/BB10 无关；其 Unix 依赖在 clean worktree 父目录不存在；仅作规则审查，不用于 QNX 状态判定 |

补充：`Makefile`/`Makefile.arm32` 的 SDL2/桌面/ARM Linux 前端不是 QNX/BB10 目标；当前 clean 分支没有独立的 QNX SDL2 可执行文件目标，因此本轮 Native 目标验证对象为 `Makefile.qnx.native` 的 native ARM 后端及其 libretro 共享库。

实际构建命令：

```sh
. $PROJECT_ROOT/bb10-nanocoat/toolchain/bb10-env.sh
make -C $WORKTREES_ROOT/mrp-bb10-clean \
  -f Makefile.qnx.native \
  CC=qcc \
  BUILD_DIR=/tmp/bb10-mrp-validation/qnx-native \
  MIDI_DIR=$PROJECT_ROOT/modules/midi-synth \
  -j8 all
```

## E. Native 构建结果

| 项目 | 结果 |
|---|---|
| 输出 | `/tmp/bb10-mrp-validation/qnx-native/vmrp_libretro_qnx.so`（native ARM 后端 libretro core；无独立 QNX SDL2 可执行目标） |
| 构建返回码 | `QNX_NATIVE_BUILD_RC=0` |
| 对象 | 15 个 C/ASM/MIDI 对象全部编译，包括 `backend_native_arm.o`、`backend_native_arm_asm.o`、`compat_qnx.o`、`frontends/libretro/libretro.o`、`midi_player.o` |
| 产物大小 / SHA256 / cksum | 306,695 B / `35993172f3c021a1f412792d6be5acb1491ba60f17282e150ea4f86701889d14` / `2276587060 306695` |
| 错误/警告 | errors=0；warnings=116（含 linker `DT_TEXTREL` 警告，主要为 unused-parameter/missing-field 等既有代码警告；详见静态审查） |
| 状态 | **`NATIVE_BUILD_PASS`** |

Build log 与 dry-run 记录：`artifacts/validation/mrp/qnx-native/build.log`、`artifacts/validation/mrp/dryrun/qnx-native-dryrun.txt`。

## F. Libretro 构建结果

- 同一次 QNX 构建的最终链接产物为 **`vmrp_libretro_qnx.so`**；`Makefile.qnx.native` 编译 native ARM backend 并通过 libretro 前端生成共享对象。
- 编译参数含 `-std=gnu99 -fPIC -DNETWORK_SUPPORT -DVMRP -DVMRP_LIBRETRO -DVMRP_ENABLE_NATIVE_ARM`；链接 `-shared -lsocket -lm`。
- 产物：ELF32 LSB ARM EABI5，DYN (Shared object)，大小 306,695 B；SHA256 见上。
- 导出入口核验：**25 个 `retro_*` 符号完整**（`retro_set_environment`、`retro_set_video_refresh`、`retro_set_audio_sample`、`retro_set_audio_sample_batch`、`retro_set_input_poll`、`retro_set_input_state`、`retro_init`、`retro_deinit`、`retro_api_version`、`retro_get_system_info`、`retro_get_region`、`retro_get_system_av_info`、`retro_set_controller_port_device`、`retro_reset`、`retro_run`、`retro_load_game`、`retro_unload_game`、`retro_load_game_special`、`retro_serialize_size`、`retro_serialize`、`retro_unserialize`、`retro_cheat_reset`、`retro_cheat_set`、`retro_get_memory_data`、`retro_get_memory_size`）。
- 无 SONAME 字段（与既有生产 core 一致）；动态依赖仅 `libsocket.so.3`、`libm.so.2`、`libc.so.3`。
- 状态：**`LIBRETRO_BUILD_PASS`**。
- 未在当前路径使用 Dynarmic 符号（`dynarmic_export_count=0`），使用 native ARM backend。

## G. MIDI 编译与链接验证

- Dry-run 证据（`artifacts/validation/mrp/dryrun/qnx-native-dryrun.txt`）：`-I$PROJECT_ROOT/modules/midi-synth/include` 出现于编译命令，`/home/.../modules/midi-synth/src/midi_player.c` 明确出现在编译规则中。
- 实际构建日志（`qnx-native/build.log`）确认：
  - `qcc ... -I/home/.../modules/midi-synth/include ... -c /home/.../modules/midi-synth/src/midi_player.c -o /tmp/.../obj/midi_player.o`；
  - `obj/midi_player.o` 实际存在（35,584 B）；
  - 最终链接命令明确包含 `/tmp/.../obj/midi_player.o`；
  - `frontends/libretro/libretro.o` 中 `mj_*` 未定义引用全部被最终 `.so` 解析（最终 `.so` 的 undefined `mj_*` 为 none）；
  - 最终 `.so` 导出 14 个 MIDI API 符号：`mj_active`、`mj_create`、`mj_destroy`、`mj_error`、`mj_get_info`、`mj_load`、`mj_playing`、`mj_render`、`mj_resume`、`mj_score_ms`、`mj_score_samples`、`mj_start`、`mj_stop`、`mj_unload`。
- 禁用 MIDI 变体（`VMRP_ENABLE_MIDI=0`）：
  - 构建返回码 `0`；
  - 产物 `/tmp/bb10-mrp-validation/qnx-native-nomidi/vmrp_libretro_qnx.so`，274,572 B，SHA256 `ba08e3e7718f46d471933e5d3aa5abe00aed152cf944a45387acafdc6c555193`；
  - `obj/midi_player.o` 不存在；`.so` 中 `mj_*` 符号数为 0；证明禁用 MIDI 时没有意外硬依赖。
- 静态 lifecycle 审查：
  - `frontends/libretro/libretro.c:512-522` 延迟 `mj_create`；`560-605` 通过 `mj_load`/`mj_start` 处理 MIDI；`622-638` `mj_stop`；`683-703` `mj_render` 混音及 clamp；`1126-1128` reload 前 `mj_unload`；`1165-1168` unload 时 `mj_unload`；`866-869` deinit 时 `mj_destroy`。
  - `midi_player.h` API 与 `midi_player.c` 实现匹配；未发现重复释放/悬空指针/路径冲突的确认问题；Q10 实际音频播放与停止仍待动态验收。

**状态：`MIDI_LINK_PASS`**（编译、对象、最终链接与禁用变体均通过；不含 Q10 音频效果验收）。

## H. Dynarmic 依赖及链接验证

- clean worktree HEAD 中 `third_party/dynarmic` 是 **gitlink** `160000 commit e77b1ba0b7da7cbe93021b01a663acfe7c4dd516`；
- 实际目录 `third_party/dynarmic/` 为空；
- clean worktree **不存在 `.gitmodules`**；`git submodule status` 报错 `no submodule mapping found in .gitmodules for path 'third_party/dynarmic'`；
- 未执行任何 fetch/init/修改 submodule（遵守限制）；
- `Makefile.qnx.native` 不含 Dynarmic 源/库选项，定义 `VMRP_ENABLE_NATIVE_ARM`；`vmrp.c` 在 `VMRP_ENABLE_NATIVE_ARM` 下选择 `arm_runtime_create_native()`；`backend_dynarmic.cpp` 仅在 `VMRP_ENABLE_DYNARMIC` 条件路径使用，未被本轮 QNX 构建编译；
- 最终 `.so` 中 dynarmic 导出/引用符号数为 0；
- `Makefile`/`Makefile.aarch64` 中的 Dynarmic 目标仍依赖 `third_party/dynarmic` 源码与外部依赖，当前缺失，不能进行编译/链接验证；
- **结论：`DYNARMIC_LINK_PASS = BLOCKED / NOT TESTED`**。当前 BB10/QNX 正式构建不依赖 Dynarmic，因此不阻塞 QNX Native/Libretro 目标构建；后续如要验证 Dynarmic ARMv7 路径，必须先获得完整未修改的 Dynarmic 源码与兼容工具链，另行授权处理。

## I. `br_exit` / `mr_exit` 静态审查

| 位置 | 审查结果 |
|---|---|
| `bridge.c:425-439` | 全局 `exit_callback` 与 `bridge_set_exit_callback()`；`br_exit()` 若 callback 存在则调用 callback 并 `return`，不调用进程 `exit()` |
| `bridge.c:444-447` | `br_mr_exit()` 调用 `br_exit()` 后 `SET_RET_V(MR_SUCCESS)`，保持 int32 API 返回值语义 |
| `bridge.c:1214,1311` | `mr_exit`（0xD8）映射到 `br_mr_exit`；`exit`（0x8）映射到 `br_exit` |
| `frontends/libretro/libretro.c:855` | `retro_init()` 调用 `bridge_set_exit_callback(request_game_exit)`，libretro 路径始终安装 host callback |
| `frontends/libretro/libretro.c:104-106` | `request_game_exit()` 仅设置 `game_exit_requested=true` 并记录日志，不释放/终止进程 |
| `frontends/libretro/libretro.c:903-955` | `retro_run()` 在退出请求后停止 guest 输入/定时/事件驱动，输出黑屏静音帧，并通过 `RETRO_ENVIRONMENT_SET_MESSAGE` 提示用户关闭内容；不重复触发退出流程 |
| `frontends/libretro/libretro.c:996-1005,1158-1172` | load 重置退出标志；unload 调用 `freeVmrp()`、`wav_stop()`、MIDI unload 并恢复 cwd；deinit 释放 MIDI player |
| `bridge.c:431-439` fallback | 未安装 callback 的 standalone/native 前端仍保留 `exit(0)` 旧 fallback；libretro QNX 构建通过 `retro_init` 安装 callback，因此不使用该 fallback |

静态判断：

- 在 libretro 路径中，`br_exit`/`mr_exit` 不再终止进程；不存在重复进程退出调用；
- 退出路径无持锁/释放竞争：callback 只设置标志；实际 `arm_runtime_destroy`/`freeVmrp` 在 `retro_unload_game`/deinit 执行，退出请求后到 unload 前 runtime 仍然有效；
- 未发现可确认的 UAF/死锁；guest 调用 exit 后继续执行/新事件行为及 Q10 前端反应需动态验证；
- **`EXIT_PATH_REVIEW_PASS` = PASS（静态审阅范围）**；Q10 退出行为 `NOT TESTED`。

## J. 其他静态代码审查

### 已确认静态/构建发现

1. **产物 `DT_TEXTREL`（中/低风险，既有问题）**
   - 现象：新产物 `vmrp_libretro_qnx.so` 的 `readelf -d` 存在 `0x00000016 (TEXTREL) 0x0`；链接器发出 `creating a DT_TEXTREL in a shared object.` 警告；
   - 位置与证据：`.text` 中 2 个重定位：`0xdcb8 R_ARM_RELATIVE`（`backend_native_arm.S` 的 `ldr lr, =1f` literal pool 地址）和 `0xdcbc R_ARM_ABS32 active_backend`；
   - 根因：`backend_native_arm.S` 使用绝对地址 literal（`=1f`、`=active_backend`）在 PIC 共享对象正文产生运行时重定位；`Makefile.qnx.native` 虽传 `-fPIC`，汇编 literal pool 仍产生 TEXTREL；
   - 影响：共享对象加载时需对文本段重定位，存在安全加固/加载兼容性风险；历史生产 core `ra136-adapt/cores/vmrp_libretro_qnx.so` 也有相同 2 个 `.text` 重定位和 TEXTREL，因此不是本轮新引入回归；
   - 不阻塞构建；建议后续代码阶段考虑将汇编改为 PC 相对 `adr`/GOT 访问并增加无 TEXTREL 检查；本轮按授权未修改源码。

2. **`backend_native_arm.c` 寄存器指针类型警告（低/中风险）**
   - 位置：`backend_native_arm.c:128-131,168-175`，`unsigned long *regs[] = {&uc->MC_R0, ...}`；
   - 现象：QNX GCC 4.6.3 报 `initialization from incompatible pointer type`（共 16 条警告）；QNX `ucontext` 寄存器类型为固定宽度类型，代码使用 `unsigned long *` 指针数组；
   - 影响：在 ARM32 上宽度同为 32-bit，但类型不匹配可能触发严格执行/aliasing 风险；当前构建无错误，静态不能确认运行时故障；建议后续改为与 ucontext 匹配的类型（如 `uint32_t *`/`unsigned *`）；非本轮阻塞项。

3. **`libretro.c:907-908` 重复 `++audio_frame;`（低风险）**
   - 现象：`retro_run()` 连续两次递增 `audio_frame`；
   - 影响：`audio_frame` 仅用于 `VMRP_AUDIO_DEBUG=1` 时的 `audio_trace` 日志计数，默认 `VMRP_AUDIO_DEBUG=0` 无运行时逻辑影响；建议后续清理，非 QNX 阻塞缺陷。

### 其他检查

- `Makefile.qnx.native` 显式使用 `CC=qcc`（避免 GNU Make 默认 `CC=cc`），QNX flags 与 `-fPIC` 正确；无旧路径或 Host 库混入；
- `compat_qnx.c` 仅在 `__QNX__` 下提供 `vasprintf`，不依赖 Host；
- `backend_native_arm.c` QNX `ucontext` 映射、`sigaction`/`siglongjmp`、`Destroy` 恢复 signal handlers 路径静态完整；未发现新的确认缺陷；
- 编译警告共 116 条/0 errors，主要为 `bridge.c`/`fileLib.c`/`network.c`/`utils.c` 的 unused-parameter、`backend_native_arm.c` 指针类型警告及前向声明警告；不阻塞构建，动态 Q10 时建议关注。

## K. ELF、ABI、动态依赖及导出符号

| 检查项 | 本轮产物 `vmrp_libretro_qnx.so` | 历史生产 core 对比 |
|---|---|---|
| 文件类型 | ELF32 LSB shared object，ARM，EABI5，DYN，dynamically linked | 同左 |
| Flags / ABI | `0x5000202` Version5 EABI soft-float ABI | 同左 |
| NEEDED | `libsocket.so.3`、`libm.so.2`、`libc.so.3` | 同左 |
| SONAME | 无（同历史 core） | 无 |
| TEXTREL | **存在**（2 个 `.text` relocations） | **存在**（同样 2 个） |
| 导出 `retro_*` | 25 个完整 | 25 个完整 |
| MIDI `mj_*` | 14 个完整 | 含 MIDI 符号（历史产物） |
| Dynarmic 符号 | 0 | 0 |
| 未解析符号集合 | 与历史核心完全一致（`only_new=[]`, `only_hist=[]`） | 参考 |
| 已定义符号集合 | 272 个，与历史核心集合一致 | 272 个 |
| 产物身份 | 306,695 B；SHA256 `35993172…89d14`；cksum `2276587060 306695` | 306,639 B；SHA256 `93f7635a868e3140d3186c1bae3af724d558b8e58ec90970836faba22eab82b4`；cksum `2524938555 306639` |

**结论：`ARTIFACT_CHECK_PASS = PASS_WITH_FINDINGS`**（ELF/ABI/依赖/导出/MIDI 均通过；既有 TEXTREL 风险已记录，非本次新引入）。

## L. Host 历史验证适用性

- clean HEAD 仍为 `25dd5762ac8fc41c37d3da5d1531fcccd468f7fe`，与已知基线一致；clean worktree dirty=0，staged=0；upstream 基线 `952ddb8a…` 为祖先。
- 既有 Host 验证记录继续适用：lowpage regression test 33/33 PASS；三套 Makefile 的 MIDI 路径 dry-run 检查通过；`MIDI_DIR` 可覆盖；`br_exit`/`mr_exit` 修复保留。
- 本轮未重复 Host 全量测试（无 HEAD/配置变化）；QNX dry-run 与 build log 已实际确认 `MIDI_DIR` include/source 路径进入构建。

## M. 构建产物位置及 SHA256

| 产物/证据 | 路径 | 大小 / SHA256 |
|---|---|---|
| 完整 MIDI QNX core | `/tmp/bb10-mrp-validation/qnx-native/vmrp_libretro_qnx.so`；归档副本 `artifacts/validation/mrp/qnx-native/vmrp_libretro_qnx.so` | 306,695 B / `35993172f3c021a1f412792d6be5acb1491ba60f17282e150ea4f86701889d14` |
| 无 MIDI 变体 | `/tmp/bb10-mrp-validation/qnx-native-nomidi/vmrp_libretro_qnx.so`；归档副本 `artifacts/validation/mrp/qnx-native-nomidi/vmrp_libretro_qnx.so` | 274,572 B / `ba08e3e7718f46d471933e5d3aa5abe00aed152cf944a45387acafdc6c555193` |
| QNX 构建日志 | `artifacts/validation/mrp/qnx-native/build.log`、`qnx-native/rc.txt` | `QNX_NATIVE_BUILD_RC=0` |
| Dry-run 证据 | `artifacts/validation/mrp/dryrun/{qnx-native,qnx-unicorn,libretro-linux}-dryrun.txt` | 完整命令 |
| Legacy Unicorn 尝试日志 | `artifacts/validation/mrp/qnx-unicorn-build.log` | 编译通过对象阶段，链接因缺 Unicorn 静态库失败（rc=2，非正式路径） |
| 产物/静态检查 | `artifacts/validation/mrp/checks/{artifact-checks.txt,static-evidence.txt,worktree-state.txt,evidence-sha256.txt}` | 全部校验通过 |
| Reviewer 结果 | `artifacts/validation/mrp/checks/REVIEWER-RESULT.md` | 独立复核结论 |

## N. 独立 Reviewer 结论

- 独立 Reviewer 复核了 Makefile 角色、构建命令/日志、dry-run、ELF/ABI/依赖/符号、MIDI 生命周期、Dynarmic 状态、`br_exit`/`mr_exit` 静态路径及 TEXTREL 发现；
- 结论：**`PASS_WITH_LIMITATIONS`**；
- 分项：QNX 工具链 PASS；Native/Libretro build PASS；MIDI PASS（静态范围）；Dynarmic BLOCKED/NOT TESTED；退出路径 PASS（静态范围）；静态/Artifact PASS_WITH_FINDINGS（TEXTREL 既有、指针类型警告、重复 audio_frame）；Q10 动态验收未做；
- 主 Agent 已复核 Reviewer 引用的文件、行号、构建日志、ELF 符号与哈希，无结论冲突；独立 Reviewer 的 PASS 不替代真实构建结果，本轮构建日志与产物均由主 Agent 实际执行并归档。

## O. Q10 动态验收待办（全部 `NOT TESTED`）

- QNX core 在 Q10/RetroArch 中加载与启动；
- Native ARM 后端实际执行 MRP 内容；
- `br_exit`/`mr_exit` 触发后的黑屏/提示/菜单关闭流程、线程退出与资源释放；
- MIDI 实际播放、停止、循环、与 WAV 混音行为；
- 文件路径/中文名/存档/RMS 访问；
- 显示/letterbox/输入/pointer；
- 长时间稳定性与多线程行为；
- TEXTREL 加载兼容性实测；
- 统一 Q10 验收与 BAR 打包（后续独立阶段）。

## P. 文档归档路径

- Canonical 报告：`docs/validation/mrp/MRP-INDEPENDENT-VALIDATION.md`
- 构建产物/日志/检查证据：`artifacts/validation/mrp/`
  - `qnx-native/`、`qnx-native-nomidi/`、`dryrun/`、`qnx-unicorn-build.log`、`checks/`
- 已更新：
  - `docs/INDEX.md`：增加 MRP validation 报告与 artifacts 入口；
  - `PROJECT-STATE.md`：阶段 B 结果与新增第 18 节 MRP 独立验证结果；
  - `TASK_STATE.md`：顶部 MRP 独立验证摘要，下一步转入 RetroArch 独立验证；
- 未执行 Git commit；未修改 research-archive manifest；未覆盖历史归档。

## Q. 完整性验证

- `projects/mrp` 原仓库：branch `bb10`、HEAD `fd7d794…` 未变；五项原有 D1 修改逐项仍在（`git diff --stat` 仍为 5 文件 / 14 insertions / 5 deletions）；未修改；
- `mrp-bb10-clean`：`bb10-clean / 25dd5762…`，dirty=0，staged=0；未修改源文件；
- `modules/midi-synth`：未修改；
- Dynarmic gitlink/submodule 状态未修改（仍为 `e77b1ba0…`、空目录、无 `.gitmodules`）；
- Java clean worktree `bb10-clean / 16221d75…` dirty=0；RetroArch `bb10-lfs64 / 93adc9c2…` dirty=0；均未修改；
- 根仓库：branch `master`、HEAD `738cda076c730873ed54744e4413adf3d53ff90d`、`.git/index`/config/HEAD SHA 未变化；本轮仅新增 `docs/validation/mrp/`、`artifacts/validation/mrp/` 并更新状态/索引文档；未 stage、commit、tag、push；
- 所有实际 QNX 构建输出位于 `/tmp/bb10-mrp-validation/`；验证副本归档于 `artifacts/validation/mrp/`；未覆盖历史归档；
- 保护区 `stat` 与 M5 基线一致，未修改。
