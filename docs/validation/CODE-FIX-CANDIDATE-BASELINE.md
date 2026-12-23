# BB10 代码修复候选基线（M6/M7 固化，2026-12-23）

状态：**`COMMITTED_CANDIDATE_READY`（M7 固化历史状态）/ M8 Q10 结果 `Q10_FAILED`（见第 7 节）**。本文件是统一 Q10 阻塞后代码修复的新候选基线（已提交 feature branches + clean worktrees），不修改也不替换既有冻结基线 [`UNIFIED-Q10-BASELINE.md`](UNIFIED-Q10-BASELINE.md)、旧报告 [`UNIFIED-Q10-ACCEPTANCE.md`](UNIFIED-Q10-ACCEPTANCE.md) 或历史 BAR。

## 1. 基线与边界

- 旧冻结基线保持不可变：
  - Java：`projects/java` / `bb10` / `9925f37ddbbb558d2aaa61bdb68a979bc6b1cc8e`；`java-bb10-clean` / `bb10-clean` / `16221d753b63a95883bc1190f79a69f948594a97`。
  - MRP：`projects/mrp` / `bb10` / `fd7d7949999ef942efcd668c05797536e1a4b8e4`（原 5 项 D1 未提交修改保持）；`mrp-bb10-clean` / `bb10-clean` / `25dd5762ac8fc41c37d3da5d1531fcccd468f7fe`。
  - RetroArch：`projects/retroarch` / `bb10-lfs64` / `93adc9c27a333cbacbe120d8de4f9c6a2012e164`（tree `4c1d83dca1d92c4f39b9198f06579d4aab0b8ba3`）。
  - MIDI 模块 `modules/midi-synth`、Dynarmic/submodule、保护目录均未修改。
- M6 修复已验证并由 M7 提交到各自 feature branch；M6 原未提交 diff SHA256 作为历史审查证据保留，不再代表当前候选状态（当前 feature worktree `dirty=false`、`untracked_files=[]`）。
- 本轮未访问 Q10、未生成/签名/安装 BAR、未 merge/push/tag；动态 Q10 项保持 `Q10_PENDING` / `NOT_TESTED`。

## 2. 已提交候选源码

| 候选组件 | Worktree | Branch | Base HEAD | Final Commit | Final Tree | 历史 M6 diff SHA256 | 状态 |
|---|---|---|---|---|---|---|---|
| RetroArch M6/M7 | `$WORKTREES_ROOT/retroarch-fixes` | `fix/bb10-retroarch-qnx-hardening` | `93adc9c27a333cbacbe120d8de4f9c6a2012e164` | `244c8a9ced5f22af911df64dbeb5809280172e4a` | `66e02ff2051337892780928b37f97e50666afdaf` | `9914c5a3ff2aa1cb880c47ddd4c80a763c19fd791079cb4ce1cb88f953b60ca6`（历史） | clean；24 文件（4 源 + 20 tests/qnx） |
| MRP M6/M7 | `$WORKTREES_ROOT/mrp-fixes` | `fix/bb10-mrp-qnx-pic` | `25dd5762ac8fc41c37d3da5d1531fcccd468f7fe` | `f9a96f1e8e7bfa2b7696d61e9687e519defd7924` | `a7623baf1b18eced04cca84a48a4aeaac30bb6ee` | `3d84c074fda0604a386a353d0ae15a670e307fd08c4bcb9800d5b3592cbab133`（历史） | clean；3 文件 |
| Java M6/M7 | `$WORKTREES_ROOT/java-fixes` | `fix/bb10-java-libretro-environment` | `16221d753b63a95883bc1190f79a69f948594a97` | `308dc496ddfda5f1d2504b807ab922289d5aa47a` | `8a17ee8dde6b7b72a2ad597102bfb7840d969fc9` | `6a40f0bce63a480ceacfc348b4dc59dcabda0a6049e5533fa321d8b1ffbc8a94`（历史） | clean；4 文件 |

- 每个 commit 的 parent 均为对应 base HEAD；源提交只包含 M6 目标修复与测试，不包含 MIDI/Dynarmic 或无关修改。
- 根发布工具（独立 commit）：`master` / base `738cda076c730873ed54744e4413adf3d53ff90d` / commit `8220879b253e79abc66f5c045d8dd7372cf5148e` / tree `6fe768e15bfdee5e41249679a63db6e92db97a0a`；文件 `ra136-adapt/scripts/build-retroarch-136.sh` + `ra136-adapt/tests/code-fixes/test-build-retroarch-136.sh`；历史 pre-commit diff SHA256 `cb43597885f6d2d992cb25730430ac2baafdd4849304a55c7c973dcdcfe6b644`。
- 根文档/证据固化 commit 在本轮提交后由最终交付报告记录（报告文件不能包含自身 commit ID；不重写历史）。

## 3. 最终候选产物（`artifacts/validation/code-fixes/finalized/`）

以下为 M7 使用已提交源码树内容在独立目录 `$PROJECT_ROOT-m7-finalize/` 重新构建的最终候选产物；旧 M6 候选产物仍在原路径保留为历史证据，未被覆盖。

| 产物 | 大小 | SHA256 | 校验 |
|---|---:|---|---|
| `finalized/retroarch/RetroArch` | 1,847,285 B | `22526f3e148f6678c1ff8be0bcfe34011f19772791ea7881df35d353b44b703f` | QNX ES2/LFS64/PIE 等价构建；0 warnings/0 errors；无 TEXTREL；13 NEEDED |
| `finalized/mrp/vmrp_libretro_qnx.so` | 306,740 B | `220a0749f2e1e6be9aa4663615dfdb9c01f1ac4d9ea7f5a2900fa38fc3fb9c58` | `Makefile.qnx.native`，显式 `MIDI_DIR=.../modules/midi-synth`；25 `retro_*` + 14 `mj_*`；`text_relocs=0`、无 `DT_TEXTREL`；68 warnings/0 errors |
| `finalized/mrp/vmrp_libretro_qnx_nomidi.so` | 274,612 B | `291162978116fd7e7e2347f9134bbac49667734286104935dc88404310f51e3e` | `VMRP_ENABLE_MIDI=0`；25 `retro_*`、0 `mj_*`；无 `DT_TEXTREL` |
| `finalized/java/nano_j2me_libretro.so` | 2,957,635 B | `d8056bd96303ba73f1cf8eeed61b743f1e463909bead3276dc6b6c448973c4fa` | QNX libretro；`NJ_LIBRETRO_LETTERBOX=enabled`、`NJ_LIBRETRO_NO_SHUTDOWN=OFF`；25 `retro_*`；无 TEXTREL；36 warnings/0 errors（与基线同类） |

- 历史 M6 候选产物（未删除、仍保留）：`retroarch/RetroArch`（`e51ac8c0…`）、`mrp/vmrp_libretro_qnx.so`（`7644141e…`）、`mrp/vmrp_libretro_qnx_nomidi.so`（`35340f31…`）、`java/nano_j2me_libretro.so`（`d8056bd9…`）。
- 归档校验：`artifacts/validation/code-fixes/SHA256SUMS.txt`、`finalized/SHA256SUMS.txt`；机器清单：`artifacts/validation/code-fixes/candidate-manifest.json`；补丁历史：`artifacts/validation/code-fixes/patches/`。

## 4. 本轮 M7 复验基线

- 独立构建根目录：`$PROJECT_ROOT-m7-finalize/`（XFS）。
- RetroArch Host ASan/UBSan 4/4 PASS；release 脚本矩阵 17/17 PASS；真实 `--check` PASS；QNX 构建 0 warnings/0 errors、无 TEXTREL。
- MRP lowpage 33/33 PASS；MIDI/no-MIDI QNX 构建均 0 errors；`text_relocs=0`、无 `DT_TEXTREL`；25 `retro_*` + 14 `mj_*` / no-MIDI 0 `mj_*`；backend pointer 类型 warning=0。
- Java QNX libretro 36 warnings/0 errors、25 `retro_*`、无 TEXTREL、SHA256 与最终候选一致；Host 全量 371/371 targets 编译链接 PASS；全量 CTest 173 项为 138 PASS / 31 FAIL / 4 SKIP（失败项来自缺失生成 fixtures/环境差异，非本次改动；不伪称全量 CTest PASS）；M6 相关 CTest 5/5 PASS；mock supported/unsupported PASS（calls=77/1）；option docs PASS。
- 独立 Reviewer：RetroArch `可提交`、MRP `无 MUST_FIX/SHOULD_FIX`、Java `无 MUST_FIX`（1 项非阻塞 SHOULD_FIX 记录：支持路径测试仅断言调用次数 >0）、根脚本 `可提交`；详见 `finalized/checks/M7-REVIEWER-RESULTS.md`。无 MUST_FIX。
- 历史 BAR SHA256 保持 `fd222763a8948579f7cbcf71f27987d00331fb4dc85df0b651fcd4df9c9440dd`、`73a063e79286b79d2c7b430ec2b296126a328afb5a377124a06098221f3730c3`；保护路径 `protected_changed=0`。

## 5. 状态分类

- 总体：**`CODE_FIXES_PASS_WITH_LIMITATIONS`**；Git 固化完成，M7 时点 Q10 动态验收保持 `Q10_PENDING`（M8 执行结果见第 7 节：`Q10_FAILED`）。
- RetroArch 5 项 `FIXED_AND_TESTED`；根 release 脚本 `FIXED_AND_TESTED`；Java #65585 `FIXED_AND_TESTED`；MRP 3 项 `FIXED_BUILD_PASS`；MRP MIDI/exit Q10 动态策略 `DEFERRED`。
- 正式 BAR 仍未放行；未访问 Q10 设备。

## 6. 下一次统一 Q10 前检查清单（未执行）

1. [ ] 以三个已提交 feature commit（`244c8a9c…`、`f9a96f1e…`、`308dc496…`）及 `finalized/` 产物作为 Q10 输入，不再使用旧 M6 dirty-worktree 候选。
2. [ ] 获 Q10 授权后，隔离测试目录执行，不覆盖安装应用/用户数据。
3. [ ] RetroArch：单指/多指/最大指针/重复 release、trackpad 四方向、QNX context 正常 init/destroy、OpenAL、QSA 记录、platform assets 首次复制、正常 GUI 退出、release script `--check`。
4. [ ] Java：GET_FASTFORWARDING supported/unsupported、`#65585` 日志频率、core 内容启动、D4、HD、输入、state save/restore、unload/deinit。
5. [ ] MRP：无 `DT_TEXTREL` core 加载、MIDI load/start/stop/resume/unload 与实际声音、`br_exit`/`mr_exit`、正常 unload/deinit、多次加载退出。
6. [ ] LFS64：>2GiB、off_t/long、open64/lseek64/stat64/readdir64、fseek/ftell 边界。
7. [ ] 安装与 BAR：测试 BAR 安装认证问题后续安排、历史 BAR 保护、新发布脚本只读校验、新测试包、最终正式发行门槛。
8. [ ] 用户数据/历史 BAR/保护目录完整性确认，清理测试目录；全部通过或例外获批后才可制作唯一命名正式 BAR。

## 7. M8 统一 Q10 执行结果（2026-12-23，另轮 Q10 授权验收）

- **总体状态**：**`Q10_FAILED`**；正式 BAR **`NOT_RELEASED`**。M7 候选提交、M7 产物与历史基线保留未改。
- **输入**：仅使用三个 M7 feature commit + `artifacts/validation/code-fixes/finalized/`（RetroArch `22526f3e…` 1,847,285 B；MRP MIDI `220a0749…` 306,765 B；MRP no-MIDI `29116297…` 274,637 B；Java `d8056bd9…` 2,957,635 B；MRP 实际文件大小与 M7 报告文字差异已记录，未改产物）。
- **RetroArch Q10 动态**：隔离测试目录/定向 screen event 下，EGL/GLES2/OpenAL 初始化、首次 assets 复制/二次跳过、core shutdown RC=0/无进程残留、单指/多指/满 16 指/17 指忽略/重复释放/slot 复用、trackpad 四方向均 PASS；`release-lfs64 --check` Host/static PASS；OpenAL 仅验证初始化/回调，未录音实际输出；多指显示沿用既有 slot 索引；隔离 config `load_dummy_on_core_shutdown=false` 仅用于确定性退出。
- **Java Q10 动态**：FF unsupported `ff_calls=1`、supported `ff_calls=120/120 帧` PASS；候选 RetroArch verbose + Xcb 12s 中 `Environ UNSUPPORTED (#65585)` 仅 1 次（旧基线约 3,215 次），存活 12s 后由测试终止；内容启动/font/TTF/D4/HD/letterbox 几何 `640x640`/`Video @1920x1920` PASS（无像素截图）；输入回调 `input_hits=61` PASS（仅回调送达）；state 44,347,456 B 两次 save/load roundtrip ok；unload/deinit 与 6 次独立前端启动均 RC=0/`FRONTEND_DONE` PASS。
- **MRP Q10 动态（阻断）**：MIDI 核（gxcb_n/wavtest_mixed2，自定义前端；RetroArch gxcb_n 8s 内 RA_RC=139）与 no-MIDI 核（gxcb_n）均在 `vmrp_native_arm_call+0x50` SIGSEGV（MIDI ip offset 0xdcd0，no-MIDI 0xd3e8，ref=0）。根因：M7 `f9a96f1e` `backend_native_arm.S` 的 TEXTREL 修复对 `active_backend` 槽少一次解引用；槽 `R_ARM_ABS32` 内容是变量地址而非 `NativeBackend*`，破坏 `.bss` 并导致返回路径 `pop` fault（寄存器/栈机制为高置信度推断，未见故障寄存器转储）。MIDI start/stop/resume/unload/多周期/实际声音、`br_exit`/`mr_exit`（无安全夹具）与多次 load/unload/deinit 均 `BLOCKED`/`NOT_TESTED`；未声称 audible PASS。
- **LFS64**：安全运行时 `off_t=8`、`lseek` 到 `2147483649`、`stat`/`readdir` PASS；>2GiB ftruncate 因 qnx6 实际分配 2,147,483,649 B 临时文件，按“不填满存储”中止并删除，存储恢复，记 `BLOCKED`。候选 ELF 导入 64-bit 文件符号且无 TEXTREL。
- **BAR 认证**：只读检查脚本需 `Q10_PASSWORD`；既往日志 `Authentication failed. There have been 1 of 5 failed attempts`；当前无密码，未重试/未安装/未改 BAR/应用；记 `BLOCKED`。历史 BAR 未变。
- **完整性**：设备预/后 manifest cksum 全部一致（diff 仅时间戳与 shared 根目录 mtime）；隔离测试目录删除、无 M8 进程、存储恢复；主机候选/历史 BAR/feature worktrees/保护路径保持。独立 Reviewer 结果见 M8 证据目录 `M8-REVIEWER-RESULT.md`。
- **证据**：`artifacts/validation/q10/m8-unified-acceptance/`（报告 `M8-UNIFIED-Q10-ACCEPTANCE-REPORT.md`、矩阵 `checks/m8-matrix.json`/`md`、日志、根因分析、完整性检查、`SHA256SUMS.txt`）。
- **后续**：另获授权修复 MRP `backend_native_arm.S` active_backend 解引用并重建候选；补测 MRP MIDI 实际音频/安全退出夹具/多周期、BAR 凭据安装、>2GiB 安全存储；正式 BAR 继续不放行。

## 8. M9 MRP Native ARM 修复与 Q10 复验（2026-12-23）

- **状态**：MRP **`M9_MRP_FIXED_Q10_PARTIAL`**；BAR **`TEST_BAR_INSTALL_BLOCKED`**；M6/M7 历史候选基线、M8 报告/证据、历史 BAR 与 RetroArch/Java 提交保持不变；正式 BAR 未放行。未执行 push/fetch/merge/rebase/cherry-pick/tag。
- **MRP 新修复 commit**：`fix/bb10-mrp-qnx-pic`，parent `f9a96f1e8e7bfa2b7696d61e9687e519defd7924` → 生产修复 `3bbc842f92bcf2d98d31d701e295b884296b3804`（tree `3dacd57a2becba2e6bb35c4f8c2542785579995d`）→ 测试 runner 加固 `5b0918963a262da80d63433f3cbdbd585e79d5c9`（tree `27dca3d2705375800b44229aec31549ee03c25ad`，仅 `tests/run_arm_trampoline_test.sh` 安全边界）；仅 `backend_native_arm.S` 增加 `active_backend` 第二次解引用 + ARM 汇编级回归测试，clean。M7 RetroArch `244c8a9c…`、Java `308dc496…` 未改。
- **M9 候选**：MIDI `vmrp_libretro_qnx.so` 306,731 B / SHA256 `d2f97b76dfeb9579dfff5af9f2e888b07c4c5b99c19c2125b77f8bf788b61987`（68 warnings/0 errors）；no-MIDI `vmrp_libretro_qnx_nomidi.so` 274,603 B / `53f72c76a931635637408922f9d3fcd19d4be10c5cf7488a00dd298482e4d555`（68 warnings/0 errors）；均 `text_relocs=0`、无 `DT_TEXTREL`、25 `retro_*`（14/0 `mj_*`）、两条 `ldr lr,[lr]`；位于 `artifacts/validation/q10/m9-mrp-fix/candidates/`（M7 finalized 保留未改）。
- **Host/QNX/Q10**：旧 asm trampoline 测试 rc=139/新 asm rc=0；lowpage 33/33+ASan/UBSan PASS；QNX 重建字节一致；Q10 候选设备 SHA 一致，MIDI/no-MIDI `gxcb_n` 300 帧 `M9_RC=0`、内容 `wavtest_love/mixed1/mixed2` 360/600 帧 PASS、MIDI PCM 非零/WAV 764,444 B、`wavtest_love` 输入触发 `exit()`→`br_exit` 回调抑制前端 shutdown、3 次独立进程生命周期 PASS；同进程多周期 cycle 2 因既有 `bridgeHashTable` 未清空 FAIL、`wavtest_mahjong` 内容特定 native ARM fault、`br_mr_exit` 直接动态触发 `NOT_TESTED`，故 MRP 为 PARTIAL。
- **测试 BAR**：唯一开发包 `com.RetroArch.m9test` / `testDev_Arch_m9teste9b1b405` / `1.3.6.9`，84,093,936 B / SHA256 `fe07cdde2708ea365ecc479c08d7bf392a988e12ef113a1b7685516e67a75a03`，unsigned devMode，`barchecker` rc=0，not RDK/AUTHOR signed，不纳入 Git/不标正式。密码仅单次 `Q10_PASSWORD` env 注入 `SafeDeploy.java`（memory cookie store，未写 `.deployData`）；单次尝试认证成功并发送 INSTALL，设备返回 `Device is not in the Development Mode.`；未安装/未重试/未改设备配置，`m9test` appdata/app 保持 ABSENT；BAR 状态 `TEST_BAR_INSTALL_BLOCKED`。
- **完整性/证据**：测试根已删除；预/后 manifest 484 行、378/378 cksum 行一致；已安装 ELF/设备 BAR/M8 证据/M7 候选/历史 BAR/保护路径未变；>2GiB 测试 `DEFERRED_BY_USER`。报告 `artifacts/validation/q10/m9-mrp-fix/M9-REPORT.md`，矩阵/根因/环境/pre-post/BAR/结果清单/Reviewer/`SHA256SUMS.txt` 同目录；根文档更新 `PROJECT-STATE.md` 第 23 节、`TASK_STATE.md` M9 摘要、`docs/INDEX.md`。
- **独立 Reviewer**：最终 **`PASS_WITH_NOTES`**（无剩余 MUST_FIX；1 项 runner `rm -rf` MUST_FIX 已由 MRP `5b091896…` 解决；主 Agent 已核实 manifest/凭据/JSON 项，记录 `artifacts/validation/q10/m9-mrp-fix/M9-REVIEWER-RESULT.md`）。
- **后续**：同进程多周期需另授权修复 `bridge.c` 全局桥接表/清理；测试 BAR 需用户明确授权开启 Development Mode 后重试或提供合法已签名测试包/调试令牌；正式 BAR 继续不放行。

## 9. M10 Q10 Developer Mode 确认与测试 BAR/MRP 后续验证（2026-12-23）

- **状态**：Developer Mode **`CONFIRMED_ENABLED`**；测试 BAR 安装 **`TEST_BAR_INSTALL_PASS`**；测试 BAR 启动 **`PASS`**；测试 BAR 卸载 **`PASS`**；MRP 同进程多周期 **`FAIL` / `KNOWN_FAILURE`**；`br_mr_exit` 直接动态 **`PASS`**；MIDI 可听输出 **`NOT_TESTED`**；用户数据 **`USER_DATA_PRESERVED`**；M9 候选/证据 **`PASS` / `UNCHANGED`**；正式 BAR **`NOT_RELEASED`**。
- **输入基线**：根 `master`/`16c6d08a…`/tree `948f3c17…`；M9 候选 MIDI `d2f97b76…`（306,731 B）、no-MIDI `53f72c76…`（274,603 B）；固定 M9 测试 BAR 84,093,936 B / `fe07cdde…75a03`（未重新打包/签名/修改，不纳入 Git）；M9 `SHA256SUMS` 120/120 OK、M8 83/83 OK；MRP worktree clean `5b091896…`；M7 RetroArch/Java 提交未变。
- **Developer Mode / 测试 BAR**：官方只读诊断 `dev_mode_enabled:b:true`、`dev_mode_expiration::10d`、`debug_token_installed:b:false`；安装请求返回 `Development mode: on`，单次受控安装 `actual_dname::com.RetroArch.m9test.testDev_Arch_m9teste9b1b405`、`actual_id::testDev_Arch_m9teste9b1b405`、`actual_version::1.3.6.9`、`result::success`（无重试）。自动 launch 触发首次权限对话框（`perms-1`/`perms-2`），按用户要求停止重复自动 UI launch；用户手动允许并点击图标后 GUI 正常显示，应用日志 EGL 1.4/Adreno 225/OpenGL ES 2.0/OpenAL/freetype，navigator 记录 3 次正常启动/退出 PID `223400180`→`224239860`→`224592116`；卸载 `result::success`，应用/appdata 均 ABSENT；正式应用/数据未变。密码仅单次 `Q10_PASSWORD` env 注入 `M10Deploy.java`（memory cookie store/反射，未写 `.deployData`），未持久化/未进入日志/argv/Git/manifest。
- **MRP**：隔离测试根 1 `.../data/m10-followup-20261223-1031` 复验同进程多周期：cycle 1 active_backend `0→109d9a28→0`/`cleared=1`、120 帧；cycle 2 `bridge_insert() failed 0x280004 exists.`、`M9_RC=1`（既有 `bridgeHashTable` 未清空，未改 `bridge.c`），记 `FAIL`/`KNOWN_FAILURE`。`br_mr_exit` 直接动态使用测试夹具 `fixtures/m10_mr_exit_probe_cfunction.ext`（由未修改共享 `ra136-adapt/runtime/cfunction.ext` `8f85e3cf…` 复制，在入口 `0x80008` 直接调用 `mr_table[0xD8]`，R0!=0 故意 UDF；`tools/build_mr_exit_probe.py` 重建逐字节一致）：debug 核心 `d1a3ebeb…` + `wavtest_love.mrp` 记录 `ext call mr_exit()`/`mythroad exit.`/`VMRP: game exit requested`/`game ended; frontend shutdown suppressed`/`FRONTEND_DONE`/`M10_RC=0`；M9 MIDI 生产候选 `d2f97b76…` + `gxcb_n.mrp` 同样 `game exit requested`/`FRONTEND_DONE`/`M10_RC=0`（stub 断言 R0=MR_SUCCESS）。未改生产源码/`bridge.c`/内容/BAR。
- **完整性**：两个 M10 测试根与 `/dev/shmem/m10-slog-1025.txt` 已删除，`m9test` 应用/appdata ABSENT，无测试进程；post manifest 484 行，378/378 cksum 行与 M9 post 基线一致（diff 仅 DATE 与 shared/misc 目录 mtime）；正式应用 cksum `3321294276 1841654` 与设备 BAR cksum `3095863513 83994399` 未变；`.deployData` 30 B/`ce673593…` 未变；保护路径 newer=0；未 push/fetch/merge/rebase/cherry-pick/tag；根 M10 仅新增证据目录并更新 M10 文档，不混入既有 61 modified/1105 untracked 用户内容。
- **证据/文档**：`artifacts/validation/q10/m10-devmode-bar-mrp-followup/`：`M10-REPORT.md`、`M10-TEST-MATRIX.md`、`checks/m10-matrix.json`、`M10-DEVICE-ENVIRONMENT.md`、`M10-PRE-TEST-SNAPSHOT.md`、`M10-POST-TEST-INTEGRITY.md`、`M10-BAR-INSTALL-RESULT.md`、`M10-MRP-MULTICYCLE-RESULT.md`、`M10-BR-MR-EXIT-RESULT.md`、`M10-REVIEWER-RESULT.md`、`M10-RESULT-MANIFEST.json`、`SHA256SUMS.txt` 及 `pre/`/`post/`/`logs/`/`fixtures/`/`tools/`/`checks/`；根文档更新 `PROJECT-STATE.md` 第 24 节、`TASK_STATE.md` M10 摘要、`docs/INDEX.md`。
- **限制/后续**：MIDI 可听扬声器输出 `NOT_TESTED`；同进程多周期需另获授权修复 `bridge.c` 全局桥接表/清理；测试 BAR 启动依赖首次权限手动交互且未加载内容/无截图；正式 BAR 继续不放行，不修改 M7/M8/M9/历史 BAR。

## 10. M11 MRP 生命周期修复与正式 BAR 发布（2026-12-23）

- **状态**：M11 **`FROZEN / COMPLETED`**；MRP **`PASS`**；正式 BAR **`RELEASED`**（unsigned release-mode sideload，非官方签名分发）；MIDI 可听 `NOT_TESTED`（不要求）；`>2GiB` `DEFERRED_BY_USER`；独立 Reviewer PASS；未 push。
- **MRP 修复**：`fix/bb10-mrp-qnx-pic` 新提交 `72124d92d3be2abb53f1d9ff253959f347c0da34`（tree `2c870dd3146973571e55ec7cf308de42a934abc3`，parent `5b091896…`），仅 `bridge.c` + Host 生命周期测试；`bridge_init()` 开头统一复位 `bridgeHashTable` 与旧 guest arena 静态指针（含 `mr_c_function_P`）、`pending_sms_result`、`uptime_ms`、`readdirSharedMem`，处理 spinlock destroy/reinit，保留 `exit_callback`。
- **验证**：Host 旧代码 cycle 2 失败/修复后 3 轮普通+ASan/UBSan PASS；QNX MIDI `b790764e…` 307,122 B / no-MIDI `87f0581e…` 274,994 B，无 TEXTREL，已提交树重建一致；Q10 修复前复现、修复后 MIDI/no-MIDI 同进程 3 轮 PASS、`br_mr_exit` 探针 PASS。
- **正式 BAR**：`RetroArch-1_3_6_3-ES2-ra136-20261223.bar` 84,046,266 B / SHA256 `9b1063953f5a5c5e0026a8558dc0684bc7b01ee084ad9dcf022da544e2443ddf`，`com.RetroArch` / `gYABgCVlRf6IPt9rEjoC-3ISxas` / `1.3.6.3`，unsigned release-mode；payload M7 RetroArch `22526f3e…` + M11 MRP MIDI `b790764e…` + M7 Java `d8056bd9…`；`barchecker` rc=0；归档 `ra136-adapt/release/RetroArch-BB10-1.3.6.3-ES2-M11-20261223/final/RetroArch.bar` 与 `ra136-adapt/dist/RetroArch-1_3_6_3-ES2-ra136-20261223.bar`；新核心已提升到 `ra136-adapt/cores/`。
- **Q10**：正式安装 `result::success`；launch/用户正常退出 PASS；已安装 appdata MRP 核心 `--cycles 3` PASS；`deploy-136.sh --apply` 成功并保留备份，最终 `--check result=ok warnings=0`；用户数据 `USER_DATA_PRESERVED`；无残留进程；历史 BAR/M7 候选/M8-M10 证据未变。
- **证据**：`artifacts/validation/q10/m11-bridge-lifecycle/`（`M11-REPORT.md`、`M11-TEST-MATRIX.md`、`checks/m11-matrix.json`、Host/QNX/Q10/BAR/部署/完整性日志、`M11-RESULT-MANIFEST.json`、`M11-REVIEWER-RESULT.md`、`SHA256SUMS.txt`）；根文档更新 `PROJECT-STATE.md` 第 25 节、`TASK_STATE.md`、`docs/INDEX.md`。
