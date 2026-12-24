# 源码清单与修改边界

> **历史快照说明（2026-12-24 文档治理）**：本文件记录 2026-12-06/07 的源码清单与旧产物大小（如 VMRP 300,204 B、nano 2,895,867 B），仅作来源与边界参考，**不代表当前状态**。当前正式源码仓库、分支/HEAD、当前 cores 身份与维护状态以根 [`../../PROJECT-STATE.md`](../../PROJECT-STATE.md) 为准；构建/验证见 [`../BUILD-AND-VALIDATION.md`](../BUILD-AND-VALIDATION.md)；历史工作流见 [`../archive/management/BB10-DEVELOPMENT-WORKFLOW-HISTORICAL.md`](../archive/management/BB10-DEVELOPMENT-WORKFLOW-HISTORICAL.md)。

## 1. VMRP / MRP

> **VMRP 源码身份区分（2026-12-22 核验，历史快照）**：下表与下方说明为 2026-12-06/07 历史快照；其中 `bb10-mrp/vmrp-miyooflip/` 是历史/另一受保护源码副本，311,359 B 实验产物来自该副本的 `-O2` 构建，不是正式源码仓库的构建结果。截至 2026-12-22 的正式源码仓库为 `projects/mrp/`（当时基线 `bb10` / `fd7d7949999ef942efcd668c05797536e1a4b8e4`，D1 路径解耦修改当时未提交），含 `br_exit`/`mr_exit` 退出回调修复；306,639 B 历史生产核心（`93f7635a…` / cksum `2524938555`）含退出修复并有生产记录支持，二者分类 `DIFFERENT SOURCE`。当前维护基线见根 [`../../PROJECT-STATE.md`](../../PROJECT-STATE.md)。

| 项目 | 路径/值 |
|---|---|
| 主源码目录 | `bb10-mrp/vmrp-miyooflip/` |
| libretro 前端入口 | `bb10-mrp/vmrp-miyooflip/frontends/libretro/libretro.c` |
| 当前使用的后端 | native ARM：`Makefile.qnx.native` |
| 构建脚本 | `bb10-mrp/tools/build_qnx.sh` |
| 当前产物 | `bb10-mrp/dist/vmrp_qnx/vmrp_libretro_qnx.so` |
| 大小 | 300,204 B |
| 依赖 | `libsocket.so.3`, `libm.so.2`, `libc.so.3` |
| libretro API | `retro_api_version()` = 1 |
| info | `bb10-mrp/dist/vmrp_qnx/vmrp_libretro.info` |

说明：

- 历史快照（2026-12-06/07）：`bb10-mrp/vmrp-miyooflip` 是当时实际构建源；`bb10-mrp/vmrp` 是参考实现。正式源码仓库为 `projects/mrp`，当前维护基线见根 `PROJECT-STATE.md`（见上方说明）。
- 当前工作树里有未提交修改（包括 `libretro.c`、native ARM 后端等），**不要动原目录**。
- 如果 1.3.6 需要适配，复制 `vmrp-miyooflip` 到 `ra136-adapt/work/src/vmrp-miyooflip/` 再改。
- 当前二进制没有 Unicorn 依赖；native 后端只依赖 libc/libm/libsocket。

## 2. nano_j2me / Java ME

| 项目 | 路径/值 |
|---|---|
| 主源码目录 | `bb10-mrp/third_party/nano-j2me-src/` |
| libretro 入口 | `src/port/libretro/nj_port_libretro.c` |
| 构建脚本 | `bb10-mrp/tools/build_nano_j2me.sh` |
| 构建系统 | CMake/Ninja，`NJ_BUILD_LIBRETRO=ON` |
| 当前产物 | `bb10-mrp/dist/nano-j2me/nano_j2me_libretro_qnx.so` |
| 大小 | 2,895,867 B |
| 依赖 | `libsocket.so.3`, `libm.so.2`, `libc.so.3` |
| libretro API | `retro_api_version()` = 1 |
| info | `bb10-mrp/dist/nano-j2me/nano_j2me_libretro.info` |

说明：

- 源码是完整的本地源码，不是只有二进制。
- `core_options_version = "2.0"`，但 `nj_port_libretro.c` 在 `GET_CORE_OPTIONS_VERSION` 失败时会回退到 `SET_VARIABLES`，所以 1.3.6 不支持 v2 时仍可运行。
- 当前工作树里有未提交修改；**不要动原目录**。
- 如果 1.3.6 需要适配，复制 `nano-j2me-src` 到 `ra136-adapt/work/src/nano-j2me-src/` 再改。

## 3. 当前 1.0.2 Cascades 前端

- 没有源码。
- 只有设备二进制和 DWARF 调试信息：
  - `/tmp/RetroArch-Cascades.device`
  - 源码路径：`/home/lingnan/DB/indie/RetroArch/RetroArch/blackberry-qnx/...`
- 中文路径问题在 `RetroArch-Cascades.cpp::initRASettings()` 的 `QString::toAscii()`。
- 无 FreeType/TTF，只有 RGUI 位图字体。
- 不建议在这份二进制上做长期 backport。

## 4. 结论

- **VMRP 和 nano_j2me 本地都有源码**。
- **当前核心不需要改源码就能尝试 1.3.6 前端**：两者都是 libretro API v1，依赖只有 libc/libm/libsocket，1.3.6 支持 API v1 和 QNX 输入。
- 可能需要改的只是配置：`input_driver`、`input_device_p1`、core 目录/info、per-core 路径。
- 如果 1.3.6 加载失败，再在本目录内复制源码做最小适配；原 `bb10-mrp/` 目录保持不动。

## 5. 构建输出隔离建议

当前构建脚本默认写：

```text
bb10-mrp/build/
bb10-mrp/dist/
```

如果后续需要重编译，建议：

```sh
cd $PROJECT_ROOT/ra136-adapt
mkdir -p work/build work/src
# 复制源码到 work/src 后再构建
```

或者只设置 `BUILD_DIR` 到 `ra136-adapt/work/build/...`，并在构建后把产物复制到 `ra136-adapt/cores/`，不要覆盖 `bb10-mrp/dist/`。
