# Java 独立目标平台验证报告（阶段 A）

验证日期：2026-12-22（CST）  
项目根目录：`$PROJECT_ROOT`  
验证阶段：Java 独立目标平台验证（阶段 A）；不包含 MRP/RetroArch 独立验证、Q10 真机验收或 BAR 打包。  
最终状态：**`PASS_WITH_LIMITATIONS`**

## 1. 源码基线与 Git 状态

| 对象 | 路径 | 实际状态 |
|---|---|---|
| Java 原仓库 | `projects/java` | branch `bb10`，HEAD `9925f37ddbbb558d2aaa61bdb68a979bc6b1cc8e`，dirty=0 |
| Java clean worktree | `$WORKTREES_ROOT/java-bb10-clean` | branch `bb10-clean`，HEAD `16221d753b63a95883bc1190f79a69f948594a97`，dirty=0，staged=0 |
| upstream 基线 | `fc787db9561b955bd0946bfe950a9aaf1f4e1b72` | 是 clean HEAD 的祖先 |
| 根管理仓库 | `$PROJECT_ROOT` | branch `master`，HEAD `738cda076c730873ed54744e4413adf3d53ff90d` |

本轮以 clean worktree 为唯一源码审查和构建基准；旧 `projects/java` 的 `bb10` 分支/tag `v0.5.65` 仅作历史参考，未切换或修改。

## 2. 工具链与环境

| 项目 | 实际结果 |
|---|---|
| 正式 QNX SDK | 工作区 BBNDK 10.3.1：`bb10-nanocoat/toolchain/bbndk` |
| QNX_HOST | `.../bbndk/host_10_3_1_12/linux/x86` |
| QNX_TARGET | `.../bbndk/target_10_3_1_995/qnx6` |
| 编译器 | `qcc`，CMake 识别 `QCC 4.6.3`；目标 `-Vgcc_ntoarmv7le`；`-D_QNX_SOURCE` |
| 工具链文件 | `$PROJECT_ROOT/bb10-nanocoat/toolchain/bb10-qnx.cmake` |
| 环境脚本 | `$PROJECT_ROOT/bb10-nanocoat/toolchain/bb10-env.sh` |
| 主机工具 | CMake 3.31.6、Ninja 1.13.2、GNU make、readelf/objdump/nm/file |
| sysroot 关键库 | `armle-v7/lib/libc.so`、`libm.so`、`libsocket.so`；`usr/lib/libfreetype.so` 及 `usr/include/freetype2` 存在 |
| FreeType 依赖 | Java clean 构建使用内建 TTF rasterizer；本轮 QNX 构建未链接外部 FreeType |
| qcc 探针 | 成功编译/链接 ARMv7le 简单程序；ELF32 ARM EABI5，NEEDED 为 `libsocket.so.3`、`libm.so.2`、`libc.so.3` |
| 工具链状态 | `QNX_TOOLCHAIN_READY`：存在、可启动、可编译简单目标，并能完成 Native 与 Libretro 完整目标构建 |

未使用已放弃的 Docker GCC9 方案；未修改全局工具链/SDK/系统环境。

## 3. Native 目标构建

| 项目 | 结果 |
|---|---|
| 构建目录 | `/tmp/bb10-java-validation/native-qnx` |
| 配置命令 | `cmake -S <clean> -B /tmp/.../native-qnx -G Ninja -DCMAKE_TOOLCHAIN_FILE=<bb10-qnx.cmake> -DCMAKE_BUILD_TYPE=Release -DNJ_BUILD_TESTS=OFF -DNJ_BUILD_CLI=ON -DNJ_BUILD_LIBRETRO=OFF -DNJ_BUILD_SDL2=OFF -DNJ_BUILD_EMBEDDED_PORTS=OFF -DNJ_BUILD_POSIX_NETWORK=OFF -DNJ_BUILD_WEB=OFF -DNJ_LIBRETRO_LETTERBOX=enabled` |
| 构建命令 | `cmake --build /tmp/.../native-qnx --target nj2me-cli --parallel 8` |
| configure/build rc | `NATIVE_CONFIGURE_RC=0`、`NATIVE_BUILD_RC=0`（原日志 86/86 链接成功） |
| 输出 | `/tmp/bb10-java-validation/native-qnx/nj2me`；归档副本 `artifacts/validation/java/qnx/native/nj2me` |
| 大小 / SHA256 | 2,950,777 B / `31f18717328724fc14010b6a24dad9b70738f31d267674ff3f09dad5422bdd40` |
| 编译警告 / 错误 | 36 warnings / 0 errors |
| 状态 | **`NATIVE_BUILD_PASS`** |

构建配置确认：CMake 源目录为 clean worktree；`CMAKE_C_FLAGS` 含 `-Vgcc_ntoarmv7le -D_QNX_SOURCE`；`CMAKE_BUILD_TYPE=Release`；`NJ_THREADED_DISPATCH=0`（交叉编译默认 portable switch）。无旧 `projects/java` 或 `ra136-adapt/work/build` 路径参与。

## 4. Libretro 目标构建

| 项目 | 结果 |
|---|---|
| 构建目录 | `/tmp/bb10-java-validation/libretro-qnx` |
| 配置命令 | `cmake -S <clean> -B /tmp/.../libretro-qnx -G Ninja -DCMAKE_TOOLCHAIN_FILE=<bb10-qnx.cmake> -DCMAKE_BUILD_TYPE=Release -DNJ_BUILD_TESTS=OFF -DNJ_BUILD_SDL2=OFF -DNJ_BUILD_CLI=OFF -DNJ_BUILD_LIBRETRO=ON -DNJ_LIBRETRO_NO_SHUTDOWN=OFF -DNJ_BUILD_POSIX_NETWORK=OFF -DNJ_BUILD_WEB=OFF -DNJ_BUILD_EMBEDDED_PORTS=OFF -DNJ_LIBRETRO_LETTERBOX=enabled` |
| 构建命令 | `cmake --build /tmp/.../libretro-qnx --target nano_j2me_libretro --parallel 8` |
| configure/build rc | `LIBRETRO_CONFIGURE_RC=0`、`LIBRETRO_BUILD_RC=0`（原日志 86/86 链接成功） |
| 输出 | `/tmp/bb10-java-validation/libretro-qnx/libretro/nano_j2me_libretro.so`；归档副本 `artifacts/validation/java/qnx/libretro/nano_j2me_libretro.so` |
| 大小 / SHA256 | 2,961,811 B / `5462d0c9d8291ee6302691d28a72a86f79e8068b99e5a853c235cd9d1535dd85` |
| 编译警告 / 错误 | 36 warnings / 0 errors |
| 状态 | **`LIBRETRO_BUILD_PASS`** |

重要编译选项确认：`-DNJ_BUILD_LIBRETRO=ON`、`-DNJ_LIBRETRO_NO_SHUTDOWN=OFF`、`-DNJ_LIBRETRO_LETTERBOX=enabled` → `NJ_LR_DEFAULT_LETTERBOX="enabled"` 已传入编译；`-fPIC -fvisibility=hidden -Wall -Wextra -Werror=format`；链接 `nj2me`、QNX `socket`、`Threads::Threads`，并启用 `-Wl,--as-needed -Wl,--no-undefined`。`build.ninja` 明确指向 clean worktree。

## 5. ELF / ABI / 依赖 / 导出符号检查

| 检查项 | Native `nj2me` | Libretro `nano_j2me_libretro.so` | 既有生产 core 对比 |
|---|---|---|---|
| 文件类型 | ELF32 LSB，ARM，EABI5，DYN，dynamically linked，interpreter `/usr/lib/ldqnx.so.2` | ELF32 LSB，ARM，EABI5，DYN，dynamically linked | ELF32 ARM EABI5 DYN dynamically linked |
| Flags / ABI | `0x5000202`，Version5 EABI，soft-float ABI，VFPv3-D16，v7-A | 同左 | 同左 |
| NEEDED | `libsocket.so.3`、`libm.so.2`、`libc.so.3` | `libsocket.so.3`、`libm.so.2`、`libc.so.3` | 同左（`ra136-adapt/cores/nano_j2me_libretro_qnx.so`） |
| SONAME / TEXTREL | 无 TEXTREL | `nano_j2me_libretro.so`；无 TEXTREL | 无 TEXTREL |
| 导出检查 | 链接无错误 | **25 个 `retro_*` 导出符号完整**（`retro_set_environment` … `retro_get_memory_size`） | 生产 core 同有 25 个 `retro_*` 导出 |
| Host 库/隐式依赖 | 未发现 Host 库依赖；仅 QNX 系统库 | 同左 | 相同依赖结构 |
| 大小 / SHA256 | 2,950,777 B / `31f18717…bdd40` | 2,961,811 B / `5462d0c9…5dd85` | 2,895,899 B / `98872a93e1ec13924e9d5b90bdba690f2a0c770a66b6a47b8628fc30930fe7dd` |

结论：

- 两个目标产物均为 ARMv7le ELF32 EABI5 soft-float，与既有生产 core ABI 一致；
- 依赖仅 `libsocket.so.3`、`libm.so.2`、`libc.so.3`，无 Host 库、无未解析链接错误、无 TEXTREL；
- Libretro 导出入口完整，SONAME 正确；
- `check_libretro_option_docs` 当前源码执行结果：`ok   all 30 core options are documented in the current manual`；
- 动态符号检查：新增 Libretro `.so` 共有 744 个已定义动态符号（production core 739 个，多出符号来自 0.6.1 版本代码变化；`retro_*` 入口数量保持 25/25），未发现宿主依赖或重复符号问题。

**状态：`ARTIFACT_CHECK_PASS`。**

## 6. 静态代码审查

### 6.1 BB10/QNX 适配

- `src/port/libretro/nj_port_libretro.c:49-76`：QNX `math.h` 宏冲突处理（`#undef log/log10/sin/cos/sinh/cosh/log2`），并包含 `sys/neutrino.h`/`sys/syspage.h`；clean 分支已保留 `d97b5bee` 修复。
- 同文件 `1260-1273`：`ClockCycles()` 性能统计位于 `NJ_LR_PROFILE_TIMING` 条件编译内；本轮构建关闭 profiling，不会进入正式路径。
- 同文件 `1302-1333`：QNX/RetroArch 1.3.6 原始字节路径与保存目录 UTF-8 处理保留；未发现新的越界或路径处理缺陷。
- `nj_port_libretro.c` 保存状态、present、unload 路径保留完整锁边界和释放逻辑（详见 HD 检查）；未发现本轮 QNX 构建引入的接口问题。

### 6.2 D4 TTF coverage boost 核实

- `src/gfx/nj_font_ttf.c:178`：`nj_fontset_use_ttf()` 创建 MIDP face 后调用 `nj_ttf_enable_coverage_boost(faces[slot])`。
- `src/gfx/nj_ttf.c:161,1564-1569,2112-2117`、`src/gfx/nj_ttf.h:100-104`：opt-in 125% coverage gain `(cov * 5u + 2u) / 4u` 仅对 `cov > 0 && cov < 255` 生效并 clamp 到 255；`nj_ttf_open()` 通过 `memset(t, 0, sizeof(*t))` 默认关闭；raw `nj_ttf`/HD face 不受影响。
- 构建产物中已确认 `libnj2me.a` 含 `nj_ttf_enable_coverage_boost` 与 `nj_fontset_use_ttf` 符号；D4 行为未被本轮构建配置改变，未重新设计。

### 6.3 正式 HD 实现保留核实

- `src/port/libretro/nj_port_libretro.c` 保留：
  - `LR_HD_SCALE 2`（306）、`hd_front`/`hd_scale` 字段（488/493）；
  - `s->hd_scale = LR_HD_SCALE`（2098）；
  - `lr_argb_to_565` / `lr_565_row_from_argb` / `lr_hd_from_logical_locked`（2321-2447）与 `lr_display_hd`（3615-3720），均按 bpp=2/4 处理并检查 pixels/stride/对齐；
  - port `display_hd`/`render_scale` 注册（3815-3818）、状态恢复重建（4053）、`free(hd_front)`（4464）、present 复制（5088）。
- 构建产物 `nano_j2me_libretro.so` 中保留 `lr_display_hd`、`lr_hd_from_logical_locked` 等符号；QNX 构建启用 `NJ_LR_DEFAULT_LETTERBOX="enabled"`，正式 HD 实现未因构建配置丢失。
- 与已完成的 prototype bpp=4 修复核对：clean 实现保留 bpp=2/4 双路径，没有回退到 prototype 固定 2-byte 写入缺陷。

### 6.4 编译警告审查

两个 QNX 构建均为 **36 warnings / 0 errors**，警告仅在既有 portable/upstream 代码中出现：

- `src/gfx/nj_gfx_asset_filter.inc:20/204`、`nj_gfx_fsr1_asset.inc:560/578`：GCC 4.6 对结构体部分初始化/内联路径的 `-Wuninitialized`/`-Wmissing-field-initializers` 提示；代码路径结构体成员均有分支赋值，非本轮 QNX 新引入缺陷；
- `src/midp/nj_lib_http.c:49`：GCC 4.6 的数组边界提示；现有调用按 NUL 结尾字符串处理，未发现确认越界证据；
- `src/midp/nj_lib_util.c:1880-1881`：RNG 输出参数警告；
- `src/midp/nj_mascot_scene.inc:738/741`：既有 `m3_model_polygons` 指针类型警告；
- `src/midp/m3g/triangle.inc`、`nj_mascot_commands.inc`、`nj_lib_game.c`、`lcdui/graphics.inc`、`nj_thread.c` 等：`{0}` 部分初始化字段警告；
- `src/core/nj_interp.c:2109`：GCC 4.6 不识别较新 GCC `#pragma GCC diagnostic` 选项的警告。

未将这些静态警告升级为确认缺陷；未为本轮修改正式源码。静态审查未发现 QNX/BB10 Native/Libretro 路径上的可确认内存越界、ABI 不匹配、依赖错误或资源生命周期问题。动态行为仍需统一 Q10 验收。

**状态：`STATIC_REVIEW_PASS`**（保留警告提示，非阻塞）。

## 7. 已有 Host 验证适用性

- 当前 clean HEAD 仍为 `16221d753b63a95883bc1190f79a69f948594a97`，与既有 Host 验证记录一致；clean worktree dirty=0，upstream 基线 `fc787db9…` 保持祖先关系；无关键构建配置变化。
- 既有记录保留：Host build 371/371 PASS；固定 Pillow 13.0.0 / FreeType 2.14.3 环境完整 CTest 216 PASS / 4 SKIP / 0 FAIL；`check_libretro_option_docs` PASS。
- 当前可复核证据：clean worktree 的 `build-stage7/Testing/Temporary/LastTest.log` 保留 220 个测试条目（2026-12-22 17:51–17:55），其中 `check_libretro_option_docs` 日志显示全部 30 个 core options 已文档化；本轮按任务要求未重复完整 Host 构建/CTest，直接执行当前源码 `tools/check_libretro_option_docs.py` 也得到 `all 30 core options are documented in the current manual`。
- Host 结果仅适用于 Host；不等同于 QNX 或 Q10 PASS。

## 8. 构建产物与证据位置

| 产物/证据 | 路径 | 大小 / SHA256 |
|---|---|---|
| Native QNX ELF | `artifacts/validation/java/qnx/native/nj2me`（副本）；`/tmp/bb10-java-validation/native-qnx/nj2me` | 2,950,777 B；`31f18717328724fc14010b6a24dad9b70738f31d267674ff3f09dad5422bdd40` |
| Libretro QNX SO | `artifacts/validation/java/qnx/libretro/nano_j2me_libretro.so`（副本）；`/tmp/bb10-java-validation/libretro-qnx/libretro/nano_j2me_libretro.so` | 2,961,811 B；`5462d0c9d8291ee6302691d28a72a86f79e8068b99e5a853c235cd9d1535dd85` |
| 配置/构建日志 | `artifacts/validation/java/qnx/native/{configure.log,build.log,CMakeCache.txt}`；`.../libretro/` 同 | 完整保留 |
| ELF/静态/退出码证据 | `artifacts/validation/java/checks/`（`readelf-summary.txt`、`elf-checks.txt`、`static-evidence.txt`、`*rc.txt`、`worktree-state.txt`、`evidence-sha256.txt`） | 已校验 |
| QNX 探针 | `artifacts/validation/java/checks/qnx_probe.c`、`qnx_probe_build.log`、`qnx_probe_readelf.txt` | 简单编译/链接 PASS |
| option docs 检查 | `artifacts/validation/java/checks/check_libretro_option_docs.log` | `all 30 core options documented` |

## 9. 独立 Reviewer 复核

- 独立 Reviewer 首轮确认 QNX configure/build 日志和 ELF/符号证据，但要求补充显式退出码、TEXTREL、生产 core 对比、D4/HD 源码行及 worktree 状态的直接证据。
- 主 Agent 补充并保存了 `*rc.txt`、`elf-checks.txt`、`static-evidence.txt`、`worktree-state.txt` 等证据；Reviewer 最终结论为 **`PASS_WITH_LIMITATIONS`**：
  - 配置/构建 PASS：configure/build 退出码均为 0，原日志到达 86/86 链接；
  - ELF/artifact PASS：ELF32 ARM EABI5 soft-float，三库依赖，无 TEXTREL，25 个 `retro_*` 导出，与生产 core ABI/依赖一致；
  - 源码/符号总体 PASS：D4 coverage boost、QNX math guard、HD 函数/符号存在； Reviewer 指出的 bpp 分支摘录与生产 core 大小证据缺口已由主 Agent 补入 `static-evidence.txt`/`elf-checks.txt`；
  - 接受 36 warnings/0 errors 为既有 portable/upstream 代码提示，无确认新 QNX 缺陷；
  - 限制：动态 Q10 验证未做；本轮 rc 检查为已有构建目录的 no-work-to-do 复核，原编译构建日志为 86/86 成功记录。
- 主 Agent 已复核 Reviewer 引用的路径、行号、构建日志和产物哈希，无结论冲突。

## 10. 后续 Q10 验收待办（本轮全部 `NOT TESTED`）

- 安装和启动；
- Native runtime 实际运行；
- Libretro 实际加载/运行；
- 字体与真实画面（D4/HD/letterbox/旋转/pointer）；
- 输入、音频、文件访问、存档和状态恢复；
- 多线程行为与长时间稳定性；
- 真实设备资源释放与退出行为；
- 统一 Q10 验收前的三项目源码/HEAD/构建配置冻结；
- BAR 打包/签名/安装（不在本轮授权范围）。

## 11. 完整性与边界验证

- Java 原仓库 `projects/java`：branch `bb10`、HEAD `9925f37d…`、dirty=0，未修改；
- clean worktree `java-bb10-clean`：branch `bb10-clean`、HEAD `16221d75…`、dirty=0，源文件未修改；
- 根仓库 Git HEAD `738cda07…`、index SHA `9c83566…`、config SHA `bf9c…` 未变化；在 M5 文档改动基础上仅新增本轮验证报告/状态与 artifacts 证据；未 stage/commit/tag/push；
- 编译目录仅位于批准的 `/tmp/bb10-java-validation/`；可复核产物副本归档于 `artifacts/validation/java/`；未覆盖历史归档；
- 保护区（`bb10-mrp/`、`bb10-nanocoat/`、`q10-root/`、`Games/Java/`、`.upstream-git/`、`.opencode/`、所有 `evidence/`、`stage-d/`、外部 detached worktree）未修改；
- 未执行 Q10 设备操作、BAR 打包或 MRP/RetroArch 验证。

## 12. 最终状态

| 检查项 | 状态 |
|---|---|
| `QNX_TOOLCHAIN_READY` | **PASS** |
| `NATIVE_BUILD_PASS` | **PASS** |
| `LIBRETRO_BUILD_PASS` | **PASS** |
| `STATIC_REVIEW_PASS` | **PASS**（36 warnings/0 errors；无确认 QNX 新缺陷） |
| `ARTIFACT_CHECK_PASS` | **PASS** |
| 动态 Q10 验收 | `NOT TESTED` |
| **总状态** | **`PASS_WITH_LIMITATIONS`** |

Java 阶段 A 独立目标平台验证可关闭；下一阶段转入 MRP 独立验证，之后 RetroArch 独立验证，三项目完成后再统一冻结并执行 Q10 验收与 BAR 打包。未观察到失败项；动态 Q10 项目必须保持 `NOT TESTED`，不得提前标 PASS。
