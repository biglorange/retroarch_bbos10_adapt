# M9 — MRP Native ARM `active_backend` 修复报告

日期：2026-12-23（HKT）
MRP 状态：**`M9_MRP_FIXED_Q10_PARTIAL`**
BAR 状态：**`TEST_BAR_INSTALL_BLOCKED`**
正式 BAR：**`NOT_RELEASED`**（M9 未创建/签名/安装/发布正式 BAR；测试包保持 `NOT_FOR_RELEASE`）

## 1. 结论摘要

| 项目 | 结果 | 说明 |
|---|---|---|
| MRP 根因与最小修复 | **PASS** | `backend_native_arm.S` 补上 `ldr lr, [lr]` 第二次解引用；只改该行加必要回归测试；生产修复 commit `3bbc842f92bcf2d98d31d701e295b884296b3804`，测试 runner 加固 `5b0918963a262da80d63433f3cbdbd585e79d5c9` |
| Host 回归 | **PASS** | 旧 M7 asm qemu `SIGSEGV rc=139`；修复 asm `PASS rc=0`；runner 非空目录 guard rc=2；lowpage 33/33 与 ASan/UBSan PASS |
| QNX 构建/ELF | **PASS** | MIDI 306,731 B / `d2f97b76…`；no-MIDI 274,603 B / `53f72c76…`；68 warnings/0 errors（两者）；`text_relocs=0`、无 `DT_TEXTREL`；两 `ldr lr,[lr]` 确认；最终 HEAD clean rebuild 字节一致 |
| Q10 MIDI/no-MIDI 动态 | **PASS** | 两核 `gxcb_n` 300 帧加载/运行成功，`M9_RC=0`，无 SIGSEGV；候选设备 SHA 与 host 一致 |
| Q10 MIDI 实际 PCM | **PASS（PCM 级）** | direct/集成 `mj_*` 路径非零 PCM、STOP 后全零、WAV 764,444 B；日志文本受既有 varargs bug 影响，PCM 字段/WAV 为证据；未录音 audible 输出 |
| Q10 exit 回调 | **PASS（br_exit 路径）** | 内容输入触发 guest `exit()` → `mythroad exit.` → `VMRP: game exit requested` / `frontend shutdown suppressed`，RC=0；`br_mr_exit` 直接动态触发 `NOT_TESTED`（共享 br_exit） |
| Q10 RetroArch 前端 | **PASS（启动/运行 smoke）** | 候选 RetroArch + M9 核 + `gxcb_n` 运行 8s 存活，loadCode/start_dsm 成功；按计划 SIGKILL 结束（RA_RC=137），未冒充 graceful exit |
| Q10 生命周期 | **PARTIAL** | 单次 load/unload/deinit 与 3 次独立进程启动 PASS，active_backend 正确清零；同进程 3 周期 cycle 2 在既有 `bridge_insert() failed 0x280004 exists.` 失败（`bridgeHashTable` 未清空，非 M9 改动，未授权改 bridge.c） |
| 内容边界 | 观察 | `wavtest_love/mixed1/mixed2` 360/600 帧 PASS；`wavtest_mahjong` 在内容特定 PC 发生 native ARM fault（非 M9 trampoline 崩溃，未在本轮修复） |
| BAR 认证/安装 | **BLOCKED** | 独立开发测试 BAR 生成且 barchecker rc=0（unsigned devMode）；受控环境注入单次尝试认证成功并发送 INSTALL，设备返回 `Device is not in the Development Mode.`；未安装、未重试、未改设备配置/应用；主机 `.deployData` 未变 |
| 设备完整性 | **PASS** | 测试根已删除；预/后 manifest 484 行，378/378 cksum 行一致；仅日期/错误前缀/存储统计变化；已安装应用/BAR 未变 |
| 主机基线完整性 | **PASS** | M8 证据 83/83 OK；M7 候选/历史 BAR 未变；RetroArch/Java worktrees 未变；MRP worktree clean `5b0918963a262da80d63433f3cbdbd585e79d5c9`；保护路径 newer=0；无 push/fetch/merge/rebase/tag |
| 独立 Reviewer | **PASS_WITH_NOTES** | 无剩余 MUST_FIX；1 项 MUST_FIX（runner `rm -rf` caller path）已由 MRP 提交 `5b091896…` 解决；主 Agent 已复核 Reviewer 未独立覆盖的 manifest/凭据/JSON 项；记录 `M9-REVIEWER-RESULT.md` |

**总体判定**：M8 阻断项（`vmrp_native_arm_call` 的 `active_backend` 解引用 SIGSEGV）已由最小修复解决，并在 Host/QNX/Q10 MIDI/no-MIDI/真实 PCM/退出回调和独立生命周期复验通过。由于同进程多周期存在既有桥接表状态污染失败、`br_mr_exit` 未有独立动态触发，MRP 状态保守记为 **`M9_MRP_FIXED_Q10_PARTIAL`**；BAR 因设备未处于 Development Mode 记 **`TEST_BAR_INSTALL_BLOCKED`**。未释放正式 BAR。

---

## 2. 输入与基线

- M8 证据根 commit：`26e16ed14ea4cf528c9f9b4d7d3cb1b318f79197`；M8 报告/证据完全保留未改（`SHA256SUMS.txt` 83/83 OK，SHA256 `aba05e00…`）。
- MRP M7 基线：`f9a96f1e8e7bfa2b7696d61e9687e519defd7924`（tree `a7623baf…`）；M9 生产修复 commit：`3bbc842f92bcf2d98d31d701e295b884296b3804`（tree `3dacd57a2becba2e6bb35c4f8c2542785579995d`）；最终 MRP HEAD：`5b0918963a262da80d63433f3cbdbd585e79d5c9`（tree `27dca3d2705375800b44229aec31549ee03c25ad`，仅追加 test runner 安全加固）。
- RetroArch/Java M7 提交保持：`244c8a9c…` / `308dc496…`；M7 finalized 候选与历史 BAR SHA256 未变（见 `M9-PRE-TEST-SNAPSHOT.md`）。
- M9 新候选仅由 MRP 已提交修复 tree 构建；RetroArch/Java 使用 M7 finalized 产物（仅用于测试 BAR 打包 payload/前端 smoke，未改其源码/提交）。

## 3. 根因与修复摘要

详见 `M9-ROOT-CAUSE-AND-FIX.md`：

- `.Lactive_backend_slot: .word active_backend` 的 `R_ARM_ABS32` 槽内容为 `&active_backend`；M7 改动只执行一次 `ldr lr, [lr]`，使 `lr` 指向变量本身而非 `NativeBackend *`，导致写坏 `.bss` 并在返回恢复栈指针后 SIGSEGV。
- 修复在 slot 加载后增加第二条 `ldr lr, [lr]`（MIDI 反汇编 `dcb8/dcbc`；no-MIDI `d3d0/d3d4`），保持 `text_relocs=0`/无 `DT_TEXTREL`。
- Host ARM 汇编级回归测试旧 asm rc=139、新 asm rc=0；runner 非空目录 guard rc=2（未删除内容）；lowpage 与 sanitizer 回归 PASS。

## 4. Q10 动态结果

详细矩阵见 `M9-TEST-MATRIX.md` / `checks/m9-matrix.json`。

### 4.1 加载/运行

- MIDI 候选 + `gxcb_n.mrp` 300 帧：`initVmrp ok`、`loadCode ok`、`bridge_ext_init ok`、`start_dsm 0`、`VIDEO_FIRST 320x320`、`RUN_END frames=300 video_frames=300 audio_frames=220500`、`FRONTEND_DONE`、`M9_RC=0`，无 SIGSEGV。
- no-MIDI 候选 + `gxcb_n.mrp` 300 帧：同上并 `M9_RC=0`，无 SIGSEGV。
- `wavtest_love` / `wavtest_mixed1` / `wavtest_mixed2`：360 帧基线均 `FRONTEND_DONE`/`M9_RC=0`；600 帧脚本输入 `input_hits=63`、`RUN_END frames=600`、`M9_RC=0`，无崩溃；这些内容 `audio_nonzero=0`，不冒充内容音频 PASS。
- 候选 RetroArch + M9 MIDI 核 + `gxcb_n.mrp`：8s 存活，`RA_RC=137`（测试按计划 SIGKILL）；日志有 dynamic core load、`VMRP: loadCode ok`、`bridge_ext_init ok`、`start_dsm 0x0`，无 SIGSEGV。未观察到 graceful 前端关闭，不与 8s 存活混淆。

### 4.2 MIDI 实际 PCM

`q10/logs/midi-probe.log`（夹具 `fixtures/m9_test_midi.mid`，181 B，`format=0 tracks=1 division=480 events=34 note_on=16 note_off=16 score_ms=4500.0`）：

- Direct：`MJ_START_RENDER` nonzero `88194/88200` peak 7854；`MJ_STOP_RENDER` zero；`MJ_RESUME_RENDER` nonzero `88196`；`MJ_UNLOAD_RENDER` zero。
- Integrated core：`CORE_MIDI_PLAY_PCM` nonzero `132292/132300` peak 7854；STOP zero；REPLAY nonzero；STOP2 zero；`MIDI_PROBE_DONE`。
- WAV `q10/logs/midi-probe.wav` 764,444 B 已复制到主机。
- **限制**：未录音验证实际扬声器可听输出（仅 PCM 回调/导出证据）；日志中 `VMRP: MIDI ...` 文本部分乱码来自既有 libretro `log_msg` varargs 不匹配，未修改无关日志代码。

### 4.3 退出回调

- `wavtest_love` 脚本输入触发 guest `exit()`（debug 核心桥接日志 `ext call exit()`、`mythroad exit.`），libretro 日志出现 `VMRP: game exit requested` 与 `VMRP: game ended; frontend shutdown suppressed`，`RUN_END frames=400`、`FRONTEND_DONE`、`M9_RC=0`。证明 VMRP 退出修复保留，未回退到进程 `exit(0)/exit(1)`。
- `br_mr_exit` 共享 `br_exit` 并追加 `SET_RET_V(MR_SUCCESS)`；本轮未发现内容直接调用 guest `mr_exit`，该直接动态子路径记 `NOT_TESTED`（静态代码审查保留）。

### 4.4 生命周期与限制

- 单进程单次（3 次独立进程运行，每次 `--cycles 1`）：`active_backend` 从 0 加载为非零、运行 120 帧视频/音频回调、unload 后 0、deinit 后 cleared=1，`LIFECYCLE_DONE`、`M9_RC=0`（`lifecycle-sep1..3.log`）。
- 同进程 `--cycles 3`：cycle 1 成功；cycle 2 在 `bridge_init()` 打印既有 `bridge_insert() failed 0x280004 exists.` 并退出（`lifecycle-midi.log/stdout`）。静态检查 `bridge.c` 的 `static BridgeHashEntry bridgeHashTable[1024]` 未在 `freeVmrp()`/`bridge_init()` 间清空，属既有全局状态污染，非 M9 改动；M9 源码授权范围仅 `backend_native_arm.S` 与必要测试，本轮未修改 `bridge.c`。
- `wavtest_mahjong` 内容特定故障：`Native ARM fault signal=11 pc=002BB542 address=08410859 instruction=69801C02`，`M9_RC=1`（`p-wavtest_mahjong.*`）；非 M8 的 `vmrp_native_arm_call+0x50` active_backend 崩溃，未在本轮修复/分析范围。

## 5. BAR 认证与测试包

详见 `M9-BAR-AUTH-DIAGNOSIS.md`。

- 测试包：`/home/orange/Work/m9-bar-work/RetroArch-BB10-M9-MRP-TEST-20261223.bar`，84,093,936 B，SHA256 `fe07cdde2708ea365ecc479c08d7bf392a988e12ef113a1b7685516e67a75a03`；`com.RetroArch.m9test` / `testDev_Arch_m9teste9b1b405` / version `1.3.6.9`；unsigned devMode，`barchecker` rc=0，signer verify 报 not RDK/AUTHOR signed；不纳入 Git，不标正式/已发布。
- 凭据仅通过 `SafeDeploy.java` 单次 `Q10_PASSWORD` 环境注入，反射设置密码并强制 memory cookie store；密码未进入 argv/文件/日志/manifest/文档；日志仅 `M9_DEPLOY_PASSWORD_ENV=supplied`；主机 `.deployData` 测试前后哈希一致。
- 单次安装尝试：认证成功并发送 `INSTALL`，设备返回 `Error: Device is not in the Development Mode. Switch to Development Mode from Security settings on the device.`；未安装、未重试、未切换 Developer Mode/证书/安全配置；`m9test` appdata/app 均 ABSENT；正式应用/历史 BAR 未变。BAR 状态 **`TEST_BAR_INSTALL_BLOCKED`**。
- 历史失败 `Authentication failed 1/5` 与当前成功认证对比：当前凭据已确认可用，历史失败发生在认证阶段，符合旧凭据不匹配/过期；未把历史具体密码值伪称已知。

## 6. 设备清理与完整性

- 仅删除 M9 测试根；`CLEANED_RC=0`，无残留进程；`m9test_app/Appdata` ABSENT。
- 预/后 manifest 各 484 行，378/378 cksum 行一致；diff 仅日期、CONTENT 段 shell 错误前缀、STORAGE 统计（5.7G→5.8G used / 44%→45%）；已安装 ELF cksum `3321294276 1841654` 未变；设备现有 BAR 未变。
- 主机：根 HEAD/tree/index/config 未变；M8 证据 SHA256SUMS 83/83 OK；M7 finalized/历史 BAR SHA256 未变；MRP worktree clean `5b091896`；RetroArch/Java worktree clean；保护路径 newer=0；未执行 git push/fetch/merge/rebase/cherry-pick/tag。
- `>2GiB` 文件测试按用户要求 `DEFERRED_BY_USER`，本轮未创建/测试。

## 7. 独立 Reviewer

**最终状态：`PASS_WITH_NOTES`**（独立只读 `reviewer` subagent；未修改文件/设备/Git；详见 `M9-REVIEWER-RESULT.md`）。

- **MUST_FIX（已解决）**：首轮指出 `tests/run_arm_trampoline_test.sh` 对调用者提供的 `BUILD` 路径执行 `rm -rf` 存在误删风险；MRP 追加提交 `5b091896…` 移除 `rm -rf`、拒绝非空/符号链接/非目录/不安全路径、默认 `mktemp -d`，并由主 Agent 复验旧 asm rc=139/新 asm rc=0、`/tmp/opencode` 非空目录拒绝 rc=2 且未删除内容；候选从最终 HEAD clean rebuild 逐字节一致。
- **最终验证**：Reviewer 核实生产 diff 仅第二次 `ldr lr,[lr]`、follow-up 仅测试 runner；候选 SHA/ELF（`text_relocs=0`、无 `DT_TEXTREL`、两 `ldr`）；Q10 原始日志的 MIDI/no-MIDI/wavtest/MIDI PCM/退出/生命周期/RetroArch smoke/Mahjong 区分；M9 120 项与 M8 83 项 SHA256SUMS；BAR 原始日志/SafeDeploy/前后检查；根文档 diff。无剩余 MUST_FIX。
- **NOTES**：Reviewer 未独立逐项比对 378 条 manifest cksum 行、全树凭据扫描、`.deployData` 哈希及最终 JSON 一致性；主 Agent 已独立执行并记录在 `M9-REVIEWER-RESULT.md` 与 `M9-POST-TEST-INTEGRITY.md`；Reviewer 临时文件仅在 `/tmp/opencode`。


## 8. 文件与证据索引

- 报告/矩阵/根因/环境/预快照/后完整性/BAR 诊断/Reviewer/结果清单：本目录 `M9-*.md`、`M9-RESULT-MANIFEST.json`。
- `candidates/` — M9 MIDI/no-MIDI 候选 ELF（SHA256 见上）。
- `host/` — ARM trampoline old-fail/new-pass、runner guard、lowpage/ASan 回归日志。
- `checks/` — QNX 构建/校验日志、ELF 检查、`qnx-*-build-*.log`、`elf-checks.txt`、`m9-matrix.json/md`、`manifest-verification.txt`、`host-integrity.txt`、`exit-debug400-extract.txt`。
- `q10/logs/` — Q10 各前端/内容/MIDI/退出/生命周期/帧 dump/RA 日志；`q10/frames/` — 帧截图 PNG。
- `device/pre/`、`device/post/`、`device/pre-bar.txt` — 设备 pre/post manifest、环境、清理、BAR 前后检查。
- `bar/` — 测试 BAR 元数据、manifest header、barchecker/signer/nativepackager 日志、单次安装日志与前后检查（不含凭据）。
- `tools/` — `m9_sha256`、`m9_midi_probe`、`m9_mrp_probe`、`m9_mrp_lifecycle`、`SafeDeploy.java` 及复现脚本源码/二进制。
- `fixtures/m9_test_midi.mid` — 合成 MIDI 夹具。
- `SHA256SUMS.txt` — 本证据目录归档校验（生成于最终提交前）。
- 根文档更新：`PROJECT-STATE.md` 第 23 节、`TASK_STATE.md` M9 摘要、`docs/INDEX.md`、`docs/validation/CODE-FIX-CANDIDATE-BASELINE.md` 第 8 节。

## 9. 后续建议（未执行）

1. 若需同进程多次 load/unload/deinit，需另获授权修复 `bridge.c` 全局桥接表/静态指针清理，并重新构建/验收；当前 M9 未改。
2. 若要动态覆盖 `br_mr_exit`，需安全合成 MRP 夹具或内容直接调用 guest `mr_exit`；防止用破坏性方式触发。
3. 若要完成测试 BAR 安装，需要用户明确授权开启 Development Mode 后重试或提供合法已签名测试包/调试令牌；仍不得覆盖正式应用/appdata。
4. 正式 BAR 仍需全体验收通过/例外批准；未修改历史/正式 BAR，不 push。
