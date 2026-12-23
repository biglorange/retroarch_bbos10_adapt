# M10 — Q10 MRP 同进程多周期结果

日期：2026-12-23（HKT）
状态：**`FAIL` / `KNOWN_FAILURE`**（既有 `bridgeHashTable` 清理缺陷，非 M10/M9 改动范围）

## 1. 输入与隔离环境

- 设备：Q10 `BLACKBERRY-3959`，QNX 8.0.0/OS 10.3.3.3216。
- 隔离测试根：`/accounts/1000/appdata/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/data/m10-followup-20261223-1031`（测试后删除）。
- 候选：M9 MIDI `cores/vmrp_libretro_qnx.so` 306,731 B，SHA256 `d2f97b76dfeb9579dfff5af9f2e888b07c4c5b99c19c2125b77f8bf788b61987`（设备实测与 host 一致，见 `logs/mrp-setup.txt`）。
- 内容：`content/Mrp/wavtest_love.mrp` 309,344 B，SHA256 `8b5148bba2f892e341feabdb69dd3bb356347529cd2320fff186bb0fd597a5d8`。
- 共享 runtime：`system/cfunction.ext` 332,116 B，SHA256 `8f85e3cf8f0ed4a8e09eb658f9daba566989fbc06c510e4e76cd474dd275cad5`；`gb12.uc2`/`gb16.uc2` 只读副本。
- 工具：M9 `tools/m9_mrp_lifecycle`；执行方式 `on -u "101921000:10192,1000,1001,10193,411"`，隔离 `saves/multicycle`，`--cycles 2`。

## 2. 实际结果

`logs/mrp-multicycle.log` / `logs/mrp-multicycle.stdout` / `logs/mrp-multicycle-device-output.txt`：

- `LIFECYCLE_START ... cycles=2 active_backend_initial=0`
- **Cycle 1**：
  - `CYCLE 1 INIT active_backend=0`
  - `VMRP: loaded ...`
  - `CYCLE 1 LOADED active_backend=109d9a28`
  - `CYCLE 1 RUN frames=120 video_frames=120 audio_frames=88200 active_backend=109d9a28`
  - `CYCLE 1 UNLOAD active_backend=0`
  - `CYCLE 1 DEINIT active_backend_cleared=1`
- **Cycle 2**：
  - `CYCLE 2 INIT active_backend=0`
  - 再次进入 `bridge_init()` 后 `hooks_init()` 访问同一地址 `0x280004` 时输出既有错误：`bridge_insert() failed 0x280004 exists.`
  - 进程退出，`M9_RC=1`；cycle 2 未完成。
- 测试后无残留进程；`logs/mrp-multicycle-device-output.txt` 记录 before/after 时间、日志、RC。

## 3. 原因与边界

- `bridge.c` 的静态全局 `bridgeHashTable[1024]` 在 `freeVmrp()`/重新 `bridge_init()` 之间未清零，导致同进程第二次 `hooks_init()` 插入相同 guest 地址 `0x280004` 失败（既有实现；M9 已记录同样现象，M9 仅修改 `backend_native_arm.S` 与测试 runner）。
- M10 未修改 `bridge.c` 或任何生产源码；未修改 M9 证据/候选；该缺陷修复需另行授权并重新构建/验收。
- 本轮未声称同进程多周期 PASS；状态 **`FAIL` / `KNOWN_FAILURE`**。独立进程单次生命周期已由 M9 3 次独立进程验证 PASS（保留在 M9 证据中）。

## 4. 清理

- 隔离测试根已删除（`post/cleanup.txt`：`CLEANED_RC=0` / `testroot_after=ABSENT`），无残留进程，用户数据保持（见 `M10-POST-TEST-INTEGRITY.md`）。
