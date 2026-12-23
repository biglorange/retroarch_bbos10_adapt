# QNX ARM Candidate Core 构建与静态检查报告（阶段 A）

日期：2026-12-20  
状态：

```text
A-1 QNX CANDIDATE BUILD: PASS
A-1 QNX STATIC CHECK: PASS
A-1 Q10 DEPLOYMENT: NOT AUTHORIZED / NOT PERFORMED
FIXED 2x BASELINE: UNCHANGED
RELEASE: NOT AUTHORIZED
```

> 阶段 A 授权范围：仅从独立验证副本构建 QNX ARM Candidate core 并输出静态检查证据。  
> 已遵守：未修改正式工作树、未修改冻结固定 2× 基线、未构建 BAR、未连接/写入 Q10。

---

## 1. 源码与补丁身份

- 工作区：`/tmp/opencode/a1-validation/`
- 源码基线副本：`baseline/src`（从正式树只读复制；关键文件 hash 见 `evidence/baseline-source.sha256`）
- Candidate 源码副本：`a1/src`（相对 baseline 仅 3 个文件不同）：
  - `include/nj2me/nj_gfx.h`
  - `src/gfx/nj_gfx.c`
  - `src/gfx/nj_text.c`
- 候选补丁：`dist/a1-fast-glyph.patch`
  - SHA256：`63a168dfb2fc3e13677bf0736d713ece2716ddb7552485557ce6a3989ac33911`
- 正式工作树核对：本轮构建后重新计算关键文件 hash，与阶段前 baseline 一致（`FORMAL_SOURCE_UNCHANGED`）。
- 构建命令中的源路径全部指向 `/tmp/opencode/a1-validation/a1/src`，没有引用正式树源码（`evidence/qnx-candidate-build-commands.txt` 中 `ra136-adapt` 命中 0）。

## 2. 工具链与环境

- 工具链环境脚本：`$PROJECT_ROOT/bb10-nanocoat/toolchain/bb10-env.sh`
  - SHA256：`0a9e04a2866f67682ad3750331dd0a302019ba4df4abc9c83a92761bdbc8c76e`
  - `QNX_HOST=$PROJECT_ROOT/bb10-nanocoat/toolchain/bbndk/host_10_3_1_12/linux/x86`
  - `QNX_TARGET=$PROJECT_ROOT/bb10-nanocoat/toolchain/bbndk/target_10_3_1_995/qnx6`
- CMake toolchain 文件：`$PROJECT_ROOT/bb10-nanocoat/toolchain/bb10-qnx.cmake`
  - SHA256：`00dd12ced77fa86e78ffb76b00de4610e5d5d762b98741c09c845e43a988bab3`
- 编译器：BBNDK `qcc`，target `4.6.3,gcc_ntoarmv7le`；底层 GCC `arm-unknown-nto-qnx8.0.0eabi/4.6.3/cc1`
  - 编译目标参数：`-march=armv7-a -mfpu=vfpv3-d16 -mfloat-abi=softfp -mthumb`，little-endian，`-fPIE`（QNX 默认）
- CMake：`3.31.6`；Ninja：`1.13.2`
- 构建类型：`Release`（`-O3 -DNDEBUG`），`-std=c99 -fPIC -Wall -Wextra -Werror=format`
- CMakeCache 核对：与冻结固定 2× baseline QNX 构建（`/tmp/opencode/java-hd-impl/build-qnx/CMakeCache.txt`）在相关 NJ/编译选项上差异为 **0**。

### 2.1 实际配置与构建命令

```sh
. $PROJECT_ROOT/bb10-nanocoat/toolchain/bb10-env.sh
cmake -S /tmp/opencode/a1-validation/a1/src -B /tmp/opencode/a1-validation/a1/build-qnx -G Ninja \
  -DCMAKE_TOOLCHAIN_FILE=$PROJECT_ROOT/bb10-nanocoat/toolchain/bb10-qnx.cmake \
  -DCMAKE_BUILD_TYPE=Release -DNJ_BUILD_TESTS=OFF -DNJ_BUILD_SDL2=OFF \
  -DNJ_BUILD_CLI=OFF -DNJ_BUILD_LIBRETRO=ON -DNJ_LIBRETRO_LETTERBOX=enabled \
  -DNJ_BUILD_POSIX_NETWORK=OFF -DNJ_BUILD_WEB=OFF -DNJ_BUILD_EMBEDDED_PORTS=OFF
cmake --build /tmp/opencode/a1-validation/a1/build-qnx --target nano_j2me_libretro --parallel 8
```

结果：

- 配置：PASS（`logs/qnx-candidate-configure.log`）
- 编译/链接：PASS（85/85 targets，`logs/qnx-candidate-build.log`）
- 修改的 `nj_gfx.c` / `nj_text.c`：新快速路径无新增编译 warning/error；构建日志中的 warning 均来自未修改的既有文件/既有 include（共 32 条，属于既有基线代码）。
- 注意：`nj_gfx.c` 的 warning 位于既有 `nj_gfx_fsr1_asset.inc` / `nj_gfx_asset_filter.inc` include 中，不是 A-1 新快速函数。

## 3. QNX Candidate 产物与 ELF 静态检查

### 3.1 冻结候选产物

- 路径：`/tmp/opencode/a1-validation/dist/nano_j2me_libretro_a1_qnx.so`
  - 与构建产物 `a1/build-qnx/libretro/nano_j2me_libretro.so` SHA256 一致
  - 大小：**2,900,175 B**
  - SHA256：`a38223ff09f9597a527fdc9c80930d8768ea5645f41ce32fdb1371b4e4183ac7`
  - QNX/POSIX `cksum`：`79209366 2900175`（设备部署后需再用设备端 `cksum` 核对）
- 对应冻结固定 2× baseline QNX core：`/tmp/opencode/java-hd-impl/build-qnx/libretro/nano_j2me_libretro.so`
  - 大小：2,899,995 B
  - SHA256：`3446b6b0aa97b62a2736b6272935e423acaa45297349f249997630d6092170f0`
  - `cksum`：`1488067707 2895995`（与上一轮 Q10 部署记录一致）

### 3.2 ELF 信息

- 架构：ELF 32-bit LSB shared object，ARM，EABI5，version 1 (SYSV)，dynamically linked，not stripped
- BuildID：`6bf12878e2fe473231ce9211465f7af4`（baseline 为 `f6331c2fe548720d0b5f1a026390118f`）
- `SONAME`：`nano_j2me_libretro.so`
- `NEEDED` 与 baseline 相同：`libsocket.so.3`、`libm.so.2`、`libc.so.3`
- 无 `TEXTREL`；动态符号定义数：candidate **740** vs baseline **739**
- 动态符号 diff：仅新增 `T nj_gfx_blit_coverage_glyph_fast`，无删除/改名/类型变化；未定义符号 diff 为空（没有新外部依赖）。
- 静态检查输出：`evidence/qnx-candidate-static-check.txt`、`evidence/qnx-candidate-symbol-check.txt`、`evidence/qnx-candidate-build-commands.txt`。

### 3.3 静态检查结论

- 构建成功、工具链/选项与固定 2× baseline 一致、源路径确认来自独立副本、正式树与冻结基线未修改。
- Candidate ELF 结构与依赖保持 baseline 契约；唯一新增外部可见符号为 A-1 快速函数（正式合入时可作为内部接口/可见性整理项，不阻塞当前 Q10 候选验证）。
- 尚未进行：Q10 真机加载/运行/A-B 采集/恢复（阶段 B，需单独授权）。

## 4. 下一步授权门（阶段 B，尚未执行）

如需进入 Q10 A/B 验证，需另行获得设备操作授权，并按 `/tmp/opencode/a1-validation/q10-ab-prep/Q10-A1-AB-VALIDATION-PLAN.md` 执行：

1. 重新只读核对并备份设备当前状态（原 core/config/appdata）。
2. 先部署固定 2× Baseline（SHA256 `3446b6b0…`），核对设备文件 hash/cksum 与 RetroArch 实际加载路径。
3. 切换 Candidate A-1（SHA256 `a38223ff…`，cksum `79209366` / 2,900,175 B），同样核对设备文件 hash/cksum 与实际加载路径。
4. 同一 Q10/配置/内容/条件下采集 XCB、PerfStaticText、PerfScrollText、NFS 3D、星辰变、同内容内存与日志/截图。
5. 测试结束后恢复测试前原设备状态，核对 core/config cksum，清理 QA 临时文件并归档证据。

未获阶段 B 授权前不连接 Q10、不部署该 candidate core、不构建/安装 BAR。
