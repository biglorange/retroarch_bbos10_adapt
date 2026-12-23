# BB10 三项目统一 Q10 冻结基线（2026-12-22）

本清单为统一 Q10 验收唯一候选基线；生成后不得擅自更换候选。机器可读清单与哈希：`artifacts/validation/unified-q10/baseline/baseline-manifest.json`、`artifact-sha256.txt`、`baseline-evidence.txt`。

## 1. 候选源码冻结

| 项目 | 候选 worktree | branch | HEAD | tree | 原始仓库（非候选） |
|---|---|---|---|---|---|
| Java | `$WORKTREES_ROOT/java-bb10-clean` | `bb10-clean` | `16221d753b63a95883bc1190f79a69f948594a97` | `1f429738664ff087ab7b6c9b61ce733ca7fe7b15` | `projects/java` `bb10` / `9925f37ddbbb558d2aaa61bdb68a979bc6b1cc8e`，dirty=0，保留原样 |
| MRP | `$WORKTREES_ROOT/mrp-bb10-clean` | `bb10-clean` | `25dd5762ac8fc41c37d3da5d1531fcccd468f7fe` | `f408a1e5b4df4daa365131d44db8e56b111afbeb` | `projects/mrp` `bb10` / `fd7d7949999ef942efcd668c05797536e1a4b8e4`，保留五项 D1 未提交修改，dirty=5，保留原样 |
| RetroArch | `$PROJECT_ROOT/projects/retroarch` | `bb10-lfs64` | `93adc9c27a333cbacbe120d8de4f9c6a2012e164` | `4c1d83dca1d92c4f39b9198f06579d4aab0b8ba3` | 同候选正式仓库；dirty=0/staged=0；无 submodule/gitlink |

- MRP MIDI 模块：`$PROJECT_ROOT/modules/midi-synth`（无独立 `.git`，未修改）。
- RetroArch 远端跟踪 ref：`origin/bb10-lfs64` = `9e8edbef3db95885574eed245fb696ecbaba5698`（tree 与本地相同，DAG 不同；不 fetch/push/强推）。
- Java/MRP clean worktree 均 dirty=0；旧 `bb10` 原始工作区不纳入统一候选。

## 2. 候选产物与 SHA256

| 项目 | 产物 | 大小 | SHA256 |
|---|---|---:|---|
| Java Native | `artifacts/validation/java/qnx/native/nj2me` | 2,950,777 B | `31f18717328724fc14010b6a24dad9b70738f31d267674ff3f09dad5422bdd40` |
| Java Libretro | `artifacts/validation/java/qnx/libretro/nano_j2me_libretro.so`（设备测试命名为 `nano_j2me_libretro_qnx.so`） | 2,961,811 B | `5462d0c9d8291ee6302691d28a72a86f79e8068b99e5a853c235cd9d1535dd85` |
| MRP QNX core（含 MIDI，正式候选） | `artifacts/validation/mrp/qnx-native/vmrp_libretro_qnx.so` | 306,695 B | `35993172f3c021a1f412792d6be5acb1491ba60f17282e150ea4f86701889d14` |
| MRP QNX core（禁用 MIDI，对照） | `artifacts/validation/mrp/qnx-native-nomidi/vmrp_libretro_qnx.so` | 274,572 B | `ba08e3e7718f46d471933e5d3aa5abe00aed152cf944a45387acafdc6c555193` |
| RetroArch QNX executable | `artifacts/validation/retroarch/qnx-release-lfs64/RetroArch` | 1,846,769 B | `239c49dfac160764a9278c884a68d176187b2d38d2dbb7f3e5680c2377342548` |

以上候选副本均与各独立验证报告及归档哈希一致；未替换旧原始工作区。Java Native 是否可作为独立应用运行将按 Q10 实际部署条件判定。

### 2.1 独立验证报告与构建证据

- Java：`docs/validation/java/JAVA-INDEPENDENT-VALIDATION.md`；构建日志 `artifacts/validation/java/qnx/{native,libretro}/build.log`，configure/build rc 均为 0，36 warnings/0 errors/目标；工具为 CMake 3.31.6 + Ninja 1.13.2 + `bb10-qnx.cmake`，QCC 4.6.3 `-Vgcc_ntoarmv7le -D_QNX_SOURCE`，`NJ_LIBRETRO_LETTERBOX=enabled`，`NJ_LIBRETRO_NO_SHUTDOWN=OFF`。
- MRP：`docs/validation/mrp/MRP-INDEPENDENT-VALIDATION.md`；`make -f Makefile.qnx.native CC=qcc BUILD_DIR=... MIDI_DIR=$PROJECT_ROOT/modules/midi-synth` rc=0，116 warnings/0 errors/含 MIDI，`DT_TEXTREL` 既有警告；禁用 MIDI 变体 rc=0。
- RetroArch：`docs/validation/retroarch/RETROARCH-INDEPENDENT-VALIDATION.md`；`pkg/qnx` Momentics ES2-Release 单 TU `griffin.c` 等价的 QCC 构建，0 warnings/0 errors，P03 已提交并进入 binary；`-D_FILE_OFFSET_BITS=64`；`video_driver=gl`、`audio_driver=openal`。

## 3. 工具链与运行配置冻结

| 项 | 值 |
|---|---|
| BBNDK / QNX | BBNDK 10.3.1 / QNX 7.1 |
| QNX_HOST | `bb10-nanocoat/toolchain/bbndk/host_10_3_1_12/linux/x86` |
| QNX_TARGET | `bb10-nanocoat/toolchain/bbndk/target_10_3_1_995/qnx6` |
| 编译器 | `qcc` QCC 4.6.3，`-Vgcc_ntoarmv7le`；Java/MRP 显式 `-D_QNX_SOURCE`；RetroArch 按正式 flags |
| 主机工具 | CMake 3.31.6、Ninja 1.13.2、GNU Make、readelf/objdump/nm/file |
| 目标系统依赖 | `libsocket.so.3`、`libm.so.2`、`libc.so.3`（core）；RetroArch 另有 10 项 QNX 平台库，均见各独立报告 |
| Java 配置 | Native: `NJ_BUILD_CLI=ON/NJ_BUILD_LIBRETRO=OFF`；Libretro: `NJ_BUILD_LIBRETRO=ON`、`NJ_LIBRETRO_LETTERBOX=enabled`、`NJ_LIBRETRO_NO_SHUTDOWN=OFF`；D4/HD 2x 保留 |
| MRP 配置 | Native ARM libretro（`VMRP_ENABLE_NATIVE_ARM`），`VMRP_ENABLE_MIDI=1`（候选）；禁用 MIDI 对照 `VMRP_ENABLE_MIDI=0`；不使用 Dynarmic |
| RetroArch 配置 | `video_driver="gl"`、QNX context/EGL/GLES2、`audio_driver="openal"`、`input_driver="qnx_input"`、`input_joypad_driver="qnx"`、`video_threaded="false"`、`LFS64` `-D_FILE_OFFSET_BITS=64`；QNX context P03 已提交 |
| 设备测试隔离 | Q10 测试使用 app 专用目录 `.../data/bb10-unified-q10-20261222/`，测试配置与系统运行时副本隔离；不修改用户 `shared/misc/retroarch` 配置、saves、states、system |

## 4. 统一 Q10 候选测试包

- 候选测试 BAR（非正式发行包，未安装到设备）：`/tmp/bb10-unified-q10/installation/RetroArch-BB10-UNIFIED-Q10-CANDIDATE-20261222.bar`
  - 大小：84,044,990 B
  - SHA256：`0d6f4379f4e671bd127d2923ba95d29b552f0a1fb4a4652522d9833825295cd2`
  - 基于历史 RC BAR 只读解包 + 替换 frontend、Java/MRP core、info，重算 MANIFEST，剥离签名文件，保留 `Application-Development-Mode: false`；未修改/覆盖任何历史 BAR；`blackberry-barchecker -platformArchitecture armle-v7` rc=0（原日志归档 `installation/barchecker2.log`）。
  - 内部关键成员：`native/RetroArch` = candidate SHA `239c49df…`；`native/assets/cores/nano_j2me_libretro_qnx.so` = `5462d0c9…`；`native/assets/cores/vmrp_libretro_qnx.so` = `35993172…`。
- 测试 BAR 安装尝试：使用现有 `install-bar-136.sh`/BarDeploy 通道时认证失败（`Authentication failed. There have been 1 of 5 failed attempts`，设备旧密码已变化），**不重试、避免设备锁死**；Q10-01 记录为 `BLOCKED`（测试 BAR 未安装）。环境已授权 root SSH，后续运行时验证使用应用专用测试目录直接启动候选 RetroArch/core，不修改已安装应用与用户数据；未将测试包视为已安装正式包。
- Q10 上现有 RetroArch 1.3.6 BAR（使用中）已与本地已有备份验证一致：`ra136-adapt/dist/RetroArch-1_3_6_3-ES2-ra136-20261207.bar`，83,994,399 B，SHA256 `73a063e79286b79d2c7b430ec2b296126a328afb5a377124a06098221f3730c3`，内部 `native/RetroArch` SHA `82571bfd…` 与设备当前安装 ELF 相同；无需重复复制。验证记录：`artifacts/validation/unified-q10/installation/device-bar-backup/README.txt`。
- 历史 BAR 保护：`ra136-adapt/work/build/release-lfs64/RetroArch-1_3_6_3-ES2-LFS64-ra136-20261216.bar`（`fd222763…`）与 `ra136-adapt/dist/RetroArch-1_3_6_3-ES2-ra136-20261207.bar`（`73a063e7…`）均未覆盖。

## 5. Q10 测试前设备只读快照

- 设备：Q10，QNX `BLACKBERRY-3959 8.0.0` / `10.3.3.3216`，host `192.168.123.108`，root SSH key 认证，`Developer Mode` 按既有记录 enabled；未修改系统、bootloader、系统分区、OS 配置或用户配置。
- 当前安装 RetroArch：`/apps/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/native/RetroArch`，1,841,654 B，SHA256 `82571bfd2157c3d3f09a02b77d8fe139e7dc4894bed3112260c5cf0381ced94c`。
- 当前设备 core：`nano_j2me_libretro_qnx.so` 2,895,899 B（cksum `2370928065`）；`vmrp_libretro_qnx.so` 306,639 B（cksum `2524938555`）。
- 用户配置：`/accounts/1000/shared/misc/retroarch/retroarch.cfg` 51,508 B（SHA256 `96bfbda8…`）；`retroarch-core-options.cfg` 2,959 B；`content_history.lpl` 5,988 B；saves 121 文件/目录、states 2 条；完整只读清单/哈希见 `device-pre/device-manifest.txt` 与 `device-pre/backup-sha256.txt`。
- 存储：`/accounts/1000/shared` 可用约 7.5 GiB（测试前）；无系统清空；未修改用户数据；未设置 QSA/OpenAL 故障注入；未触发任何触摸事件。

## 6. 冻结状态

- `BASELINE_FROZEN`：**PASS**（本文件及机器可读清单生成时所有候选哈希核对一致；后续发现需修改源码时另建新候选，不覆盖本记录）。
- `Q10_DEVICE_READY`：**PASS**（设备连通、身份/版本/存储/用户数据快照完成；测试目录已隔离准备）。
- 冻结后变更策略：若 Q10 发现需修复的问题，保持本轮冻结记录，仅登记为后续修改候选；正式 BAR 只在全部发行门槛通过后制作。
