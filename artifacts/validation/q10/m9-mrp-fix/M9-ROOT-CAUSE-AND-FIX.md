# M9 — MRP Native ARM `active_backend` 根因与修复

日期：2026-12-23（HKT）
源码基线：M7 MRP feature commit `f9a96f1e8e7bfa2b7696d61e9687e519defd7924`（tree `a7623baf1b18eced04cca84a48a4aeaac30bb6ee`）
M9 生产修复 commit：`3bbc842f92bcf2d98d31d701e295b884296b3804`（tree `3dacd57a2becba2e6bb35c4f8c2542785579995d`，message `fix(qnx): correctly dereference active backend in ARM trampoline`）
M9 最终 MRP feature HEAD：`5b0918963a262da80d63433f3cbdbd585e79d5c9`（tree `27dca3d2705375800b44229aec31549ee03c25ad`，仅追加 test runner 安全加固 commit，产品源码未变）

## 1. 结论

**根因已确认**：`backend_native_arm.S` 中 `vmrp_native_arm_call()` 的 PIC 数据槽

```asm
.Lactive_backend_slot:
    .word active_backend
```

经 `R_ARM_ABS32` 重定位后，槽内保存的是 **`active_backend` 变量的地址**，而不是 `NativeBackend *` 值。M7 的 TEXTREL 消除改动把原 `ldr lr, =active_backend; ldr lr, [lr]` 改成通过 PC-relative 取槽地址后只执行一次 `ldr lr, [lr]`，于是 `lr` 得到 `&active_backend`，随后 `stmia lr, ...` / `str` 写坏 `.bss`，返回路径从错误基址读取并恢复损坏的栈指针，最终在返回 `pop` 时崩溃（M8 记录 `SIGSEGV vmrp_native_arm_call+0x50`，`ref=0`）。

**修复**：只补上缺失的第二次解引用，保持数据槽和 TEXTREL 消除不变：

```asm
    ldr     lr, 2f
3:
    add     lr, pc, lr
    ldr     lr, [lr]        @ slot holds &active_backend
    ldr     lr, [lr]        @ lr = active_backend (NativeBackend *)
```

`backend_native_arm.S` 净修改 1 行（+2/-1 注释/指令）。未修改桥接表、libretro 生命周期、MIDI 或任何无关源文件。

## 2. 源码提交内容

生产修复 commit `3bbc842f92bcf2d98d31d701e295b884296b3804` 相对 `f9a96f1e...` 共 4 个文件、+300/-1 行：

- `backend_native_arm.S`：增加第二次 `ldr lr, [lr]`。
- `tests/arm_native_trampoline_test.S`：ARM APCS/guest 返回路径汇编夹具。
- `tests/arm_native_trampoline_test.c`：验证指针解引用、guest 上下文、host callee-saved 寄存器、SP 恢复、重复调用、`active_backend` 切换与清零状态。
- `tests/run_arm_trampoline_test.sh`：QCC 汇编 + `ld.lld` 静态链接 ARM 测试，使用 host `qemu-arm-static` 执行。


追加测试 commit `5b0918963a262da80d63433f3cbdbd585e79d5c9`（tree `27dca3d2705375800b44229aec31549ee03c25ad`）仅修改 `tests/run_arm_trampoline_test.sh`：移除对调用者提供的 `BUILD` 路径的 `rm -rf`，拒绝根/仓库/非空/符号链接/非目录路径，默认改用 `mktemp -d`；产品源码与候选 ELF 不受影响。

MRP feature worktree `/home/orange/Work/00_Code/01_BB10-worktrees/mrp-fixes` 在最终 HEAD `5b0918963a262da80d63433f3cbdbd585e79d5c9` 保持 clean（dirty=0、staged=0）。未修改 M7 提交、`projects/mrp`、`bb10-mrp/`、MIDI 模块或 Dynarmic。

## 3. Host 回归验证

- 使用旧 M7 `backend_native_arm.S`（仅作临时对照，未提交）执行同一 ARM 测试：`SIGSEGV`，`ARM_NATIVE_TRAMPOLINE_TEST_FAIL rc=139`（`host/trampoline-old-fail.log`）。
- 使用修复后的提交版 `backend_native_arm.S`：`PASS`，`ARM_NATIVE_TRAMPOLINE_TEST_PASS`（`host/trampoline-new-pass.log`）。
- Runner 安全加固验证：传入非空 `/tmp/opencode` 被拒绝（rc=2，未删除任何内容）；新默认路径用 `mktemp -d`（`host/trampoline-runner-guard.log`）。
- 既有 lowpage 解码测试 33/33 PASS，ASan/UBSan 版本 PASS（`host/lowpage-test.log`、`host/lowpage-asan-test.log`）。
- QNX 候选构建日志：MIDI 68 warnings / 0 errors；no-MIDI 68 warnings / 0 errors（`checks/qnx-*-build-final.log`）；两候选分别 306,731 B / 274,603 B，SHA256 见下。

## 4. QNX 产物与 ELF 验证

| 候选 | 大小 | SHA256 | 导出 |
|---|---:|---|---|
| `candidates/vmrp_libretro_qnx.so` | 306,731 B | `d2f97b76dfeb9579dfff5af9f2e888b07c4c5b99c19c2125b77f8bf788b61987` | 25 `retro_*` + 14 `mj_*` |
| `candidates/vmrp_libretro_qnx_nomidi.so` | 274,603 B | `53f72c76a931635637408922f9d3fcd19d4be10c5cf7488a00dd298482e4d555` | 25 `retro_*` + 0 `mj_*` |

- 两份 ELF 均 `text_reloc_sections=0`、`text_relocs=0`，无 `DT_TEXTREL`；`active_backend` 重定位保留在非 text 的 `.data`/GOT（`R_ARM_ABS32` 槽 + `R_ARM_GLOB_DAT`）。
- MIDI 候选 `vmrp_native_arm_call` 在 `dcb8`/`dcbc` 为连续两条 `ldr lr, [lr]`，no-MIDI 在 `d3d0`/`d3d4` 为连续两条 `ldr lr, [lr]`。
- 候选从最终 MRP HEAD `5b0918963a262da80d63433f3cbdbd585e79d5c9`（27dca3d2705375800b44229aec31549ee03c25ad）在 `/tmp/opencode/m9-mrp-build/{midi,nomidi}` 重新 clean build 并与候选逐字节一致（`checks/qnx-*-build-final.log`）；原始构建/校验日志 `qnx-*-build-committed.log`、`qnx-*-build-verify.log` 保留。完整 ELF 摘要见 `checks/elf-checks.txt`。
- 设备侧 SHA256（`q10/logs/device-candidate-sha256.txt`）与上述 host SHA256 完全一致。

## 5. Q10 动态验证结论

- **MIDI 核**：`gxcb_n.mrp` 加载后运行 300 帧，`initVmrp/loadCode/bridge_ext_init/start_dsm` 成功，`RUN_END frames=300`、`FRONTEND_DONE`、`M9_RC=0`，无 SIGSEGV（`q10/logs/gxcb-probe.*`）。
- **no-MIDI 核**：`gxcb_n.mrp` 同样加载/运行 300 帧并 `M9_RC=0`，无崩溃（`q10/logs/nomidi-gxcb.*`）。
- **其他内容**：`wavtest_love`、`wavtest_mixed1`、`wavtest_mixed2` 360 帧均 `FRONTEND_DONE`/`M9_RC=0`；600 帧脚本输入测试 `input_hits=63` 且无崩溃（这些内容本轮 `audio_nonzero=0`，不据此声称内容音频）。
- **MIDI 实际 PCM**：`m9_midi_probe` 在 Q10 上直接 `mj_*` 路径和集成 core `MIDI_PLAY_PCM` 路径均产生非零 PCM（峰值 7,854；如 direct START nonzero=88,194/88,200，integrated PLAY nonzero=132,292/132,300；STOP 后全零），并生成 764,444 B WAV。日志中部分 `VMRP: MIDI ...` 文本因既有 libretro `log_msg` varargs 不匹配而显示乱码，统计以实际 PCM 字段/WAV 为准。
- **退出回调（`br_exit` 路径）**：`wavtest_love` 脚本输入触发 guest `ext call exit()`，核心输出 `mythroad exit.`，libretro 日志记录 `VMRP: game exit requested` 与 `VMRP: game ended; frontend shutdown suppressed`，`M9_RC=0`；未回退到进程 `exit(0)/exit(1)`（`q10/logs/exit-debug400.log`、`checks/exit-debug400-extract.txt`）。`br_mr_exit` 共用 `br_exit` 且返回 `MR_SUCCESS`，本轮未观察到内容单独调用 guest `mr_exit` 的动态触发，保留为静态覆盖/未单独动态验证。
- **RetroArch 前端**：候选 RetroArch + M9 MIDI 核 + `gxcb_n.mrp` 8s 内保持存活，日志完成 `loadCode`/`bridge_ext_init`/`start_dsm`，无 SIGSEGV；测试按计划 `SIGKILL` 结束（`RA_RC=137`，`q10/logs/ra-mrp-gxcb.log`、`.meta`）。正常前端 `SHUTDOWN` 在 M8 已用 probe core 验证 PASS；MRP 核按既有策略抑制前端 shutdown，未把 kill 结束冒充 graceful exit。
- **生命周期**：单进程单次 `retro_init/load/run/unload/deinit` 成功且 `active_backend` 从 `0` 变为非零、unload 后回到 `0`、deinit 后确认为 `0`；3 次**独立进程**启动均 `LIFECYCLE_DONE`、`M9_RC=0`。
- **同进程多周期限制（未修复/超出 M9 授权范围）**：同一进程内连续第 2 个 `retro_load_game` 在 `bridge_init()` 触发既有 `bridge_insert() failed 0x280004 exists.` 并退出。`bridge.c` 的 `static BridgeHashEntry bridgeHashTable[1024]` 在 `freeVmrp()`/`bridge_init()` 间未清空；该行为不是 M9 两次解引用改动引入，M9 未获授权修改 `bridge.c`，也不在本次最小修复内改动。故同进程多周期记为 **FAIL/限制**，独立进程多启动记为 **PASS**（`q10/logs/lifecycle-midi.*`、`lifecycle-sep1..3.*`）。

## 6. 结论状态

本修复解决了 M8 确认的 `active_backend` 解引用崩溃并完成 Q10 MIDI/no-MIDI/音频/退出/生命周期动态复验；因同进程多周期生命周期的既有失败、`br_mr_exit` 未单独动态触发等已记录限制，M9 MRP 总体状态记为 **`M9_MRP_FIXED_Q10_PARTIAL`**（详见 `M9-TEST-MATRIX.md` 与 `M9-REPORT.md`）。未声称正式 BAR 或未测试项 PASS。
