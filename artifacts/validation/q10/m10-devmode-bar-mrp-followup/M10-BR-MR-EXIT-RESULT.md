# M10 — `br_mr_exit` 直接动态触发结果

日期：2026-12-23（HKT）
状态：**`PASS`**（安全测试夹具；未修改生产源码/`bridge.c`/内容/BAR）

## 1. 背景与目标

M9 已通过 `wavtest_love` 输入触发 guest `exit()` → `dsm_require_funcs[0x8]` → `br_exit`（M9 `M9-MRP-07` PASS），但 `br_mr_exit`（`mr_table[0xD8]`，共享 `br_exit` 并追加 `SET_RET_V(MR_SUCCESS)`）没有独立动态触发，M9 记为 `NOT_TESTED`。本轮在 Q10 隔离测试根构造安全夹具，直接调用 `mr_table[0xD8]` 并验证：

1. 实际进入 `br_mr_exit`（debug 核心桥接日志 `ext call mr_exit()`）；
2. `br_mr_exit` 返回 `MR_SUCCESS`（0），未返回错误、未回退到进程 `exit(0)/exit(1)`；
3. 退出请求回调生效（`VMRP: game exit requested` / `game ended; frontend shutdown suppressed`），前端未异常终止；后续 load/unload/deinit 正常完成（`FRONTEND_DONE`、RC=0）；
4. 测试后可清理，无残留进程。

## 2. 安全夹具设计（仅测试副本）

- 源：`ra136-adapt/runtime/cfunction.ext`（332,116 B，SHA256 `8f85e3cf8f0ed4a8e09eb658f9daba566989fbc06c510e4e76cd474dd275cad5`），未修改原文件。
- 输出：`fixtures/m10_mr_exit_probe_cfunction.ext`（332,164 B，SHA256 `a7685e3a2a1776af4ba7b9fdb1c0fc6aa9f3c284f5b12cbaffb89944c3ec3221`），仅在隔离测试根作为 `system/cfunction.ext` 使用。
- 修改：
  - 文件偏移 `0x8`（`CODE_ADDRESS+8=0x80008`，`mr_c_function_load` 入口）改为 `b 0xD1154`（`ea014451`）。
  - 文件尾部追加 12 条 ARM 指令 stub（地址 `0xD1154`，见 `checks/mr-exit-probe-disasm.txt`）：
    ```
    push {r0-r5, ip, lr}
    ldr  r0, =0x80000
    ldr  r0, [r0]            ; [CODE_ADDRESS] = mr_table
    ldr  r1, [r0, #0xD8]     ; mr_table[0xD8] = bridge br_mr_exit hook
    blx  r1                  ; 直接进入 br_mr_exit
    cmp  r0, #0              ; 期望 MR_SUCCESS
    bne  fail                ; 非 0 -> udf #0 故意故障
    pop  {r0-r5, ip, lr}
    push {r3, r4, r5, lr}    ; 原入口指令
    b    0x8000c             ; 恢复原 loader
    .word 0x00080000
    fail: udf #0
    ```
  - 若 `br_mr_exit` 未返回 0，则执行 `udf #0` 使探针失败；因此探针 RC=0/`FRONTEND_DONE` 同时验证返回值为 `MR_SUCCESS`。
- 重建脚本：`tools/build_mr_exit_probe.py`（从源 `cfunction.ext` 重建，`cmp` 与归档夹具逐字节一致，`REBUILD_IDENTICAL`）。
- 未修改生产源码、`bridge.c`、内容、正式/test BAR；夹具仅用于隔离测试根，归档在 M10 证据目录。

## 3. Q10 实际执行

### 3.1 Debug 核心（桥接入口日志）

- 核心：`tools/m9_debug_vmrp.so`（307,335 B，SHA256 `d1a3ebebbc01ada3085a0c9b8913047ab05de1793a2440585a39e4cf071fb121`；M9 源码 worktree `5b0918963a262da80d63433f3cbdbd585e79d5c9` 的 `-DDEBUG` 构建，M9 证据 `logs/m9-debug-core-build.log`）；设备实测 SHA 一致。
- 内容：`wavtest_love.mrp`（M10 testroot 1 只读副本，SHA `8b5148bb…a5d8`）。
- 环境：M8 前端探针 `m9_mrp_probe`（`M8_SYSTEM_DIR` 指向含夹具的 `probe_system`，新 `M8_SAVE_DIR`，120 帧，debug LOG 开启）。
- 证据：`logs/mr-exit-probe.stdout`（2,420,572 B）与 `logs/mr-exit-probe.log`（738 B）：
  - stdout 行 48：`   -> bridge: ext call mr_exit()`
  - stdout 行 49：`mythroad exit.`
  - frontend log：`VMRP: game exit requested`、`VMRP: loaded ...`、`LOADED`、`VIDEO_FIRST frame=1 width=320 height=320 pitch=640`、`VMRP: game ended; frontend shutdown suppressed`、`RUN_END frames=120 ... video_frames=120 audio_frames=88200`、`FRONTEND_DONE`。
  - stdout 末行：`M10_RC=0`（stub R0 断言通过；若失败会 `udf #0` 终止）。
  - 无残留进程；测试后隔离根删除。

### 3.2 M9 MIDI 生产候选（固定候选实际复验）

- 核心：M9 MIDI 候选 `vmrp_libretro_qnx.so`（306,731 B，SHA256 `d2f97b76dfeb9579dfff5af9f2e888b07c4c5b99c19c2125b77f8bf788b61987`）；设备实测 SHA 一致。
- 内容：`gxcb_n.mrp`（394,612 B，SHA256 `0347f9ddfa564d06f331ee65d638113e873e432235139bdc348585989802ea60`；host/device 一致）。
- 证据：`logs/mr-exit-prod.log`（744 B）/ `logs/mr-exit-prod.stdout`（1,583 B）：
  - `VMRP: game exit requested`、`VMRP: loaded ...`、`LOADED`、`VIDEO_FIRST frame=1 width=320 height=320 pitch=640`、`VMRP: game ended; frontend shutdown suppressed`、`RUN_END frames=120 ... video_frames=120 audio_frames=88200`、`FRONTEND_DONE`、`M10_RC=0`。
  - 非 DEBUG 核心不打印 `ext call mr_exit()`，但同一 fixture + 同一 `mr_table[0xD8]` 调用路径与 stub R0 断言生效（否则 `udf #0`/非 0 RC）；结合 debug 运行证明具体入口。
- 无残留进程；隔离测试根已删除。

## 4. 结论

- `br_mr_exit` 直接动态触发：**`PASS`**。
- 未修改生产源码/`bridge.c`/M9 候选/M9 证据/内容/BAR；无内存破坏/任意地址跳转/不安全注入；测试夹具仅测试副本。
- 证据文件：`logs/mr-exit-probe.*`、`logs/mr-exit-prod.*`、`checks/mr-exit-probe.txt`、`checks/mr-exit-probe-disasm.txt`、`fixtures/m10_mr_exit_probe_cfunction.ext`、`tools/build_mr_exit_probe.py`、`tools/m9_debug_vmrp.so`。
