# M10 — 测试后清理与完整性

日期：2026-12-23（HKT）
结论：**`USER_DATA_PRESERVED` / `HOST_BASELINE_PRESERVED`**

## 1. 设备清理

仅删除 M10 隔离测试根与临时诊断文件：

- `.../data/m10-followup-20261223-1031`：11:04 清理返回 `CLEANED_RC=0` / `testroot_after=ABSENT`；11:08 最终记录为 `CLEANED_ABSENT=1` / `testroot_after=ABSENT`（已不存在）。
- `.../data/m10-mr-exit-prod-20261223-1110`：11:08 清理返回 `CLEANED_RC=0` / `testroot_after=ABSENT`。
- `/dev/shmem/m10-slog-1025.txt`：已删除，`shmem_after=ABSENT`。
- 设备后续检查（`post/cleanup.txt`）：`m9test_app=ABSENT`、`m9test_appdata=ABSENT`；`find /accounts/1000/appdata`、`find /apps` 无 `m9test`；无 `RetroArch|m9test|vmrp|m9_mrp` 残留进程（`NO_TEST_PROCS`）。
- 设备屏幕最终 `curr_window::none`、`isDeviceLocked::notLocked`（测试后未再执行 UI 操作）；存储 `5.8G used / 7.3G avail / 45%`，与测试前一致。

## 2. 设备用户数据对比

- 基线：`artifacts/validation/q10/m9-mrp-fix/device/post/post-manifest.txt`（M9 post，最近完整用户数据清单）。
- M10 post：`post/post-manifest.txt`（使用与 M9/M8 相同的 `m8_pre_snapshot.sh` 生成，11:08:11 HKT，484 行）。
- 自动对比：`post/post-cksum-lines.txt` 与 `post/m9post-cksum-lines.txt` 各 **378** 行；`diff` 为空（`post/checksum-diff-vs-m9post.txt` 0 行）；**378/378 cksum 行一致**。
- manifest diff（`post/m9post-vs-m10post-diff.txt`）仅 2 处：
  1. `===DATE` 09:46:33 → 11:08:11 HKT；
  2. `===SHARED_TOP` 中 `/accounts/1000/shared/misc` 目录 mtime Dec 20 12:41 → Dec 23 10:10。
- 正式应用 ELF 不变：1,841,654 B，cksum `3321294276 1841654`；设备 BAR 不变：83,994,399 B，cksum `3095863513 83994399`。
- 说明：测试 BAR 以独立包 `com.RetroArch.m9test.testDev_Arch_m9teste9b1b405` 安装/启动，其自身 appdata 已随卸载删除；应用日志显示其读取/保存配置指向用户共享 `misc/retroarch` 路径，但 `retroarch.cfg`（`1799757427 51508`）与 `content_history.lpl`（`360420767 5988`）等 378 个 cksum 行均与 M9 post 基线完全一致，仅目录/文件 mtime 变化，内容未变。未发现任何额外/丢失用户文件。
- 用户数据结论：**`USER_DATA_PRESERVED`**。

## 3. 主机与 M9 基线完整性

`checks/host-integrity.txt`、`checks/candidate-integrity.txt`：

- 根仓库：分支 `master`，HEAD `16c6d08a212a7a4b4c533abd618e6c7347ba155f`，tree `948f3c17412383603bf4b6e97ca9260c36d226de`，staged=0；`.git/index` SHA256 `76154930b1963f0b09706ff2fae16ce2e1ee4efa457feb6e1090f7492c04d05d`；`.git/config` SHA256 `bf9c616bcad7e1764e88192d70958f0dd465d5bf286a3ee6f47cfbd5013b9dfe`（与 M10 开始一致）。
- 独立 worktrees：RetroArch `244c8a9c…`/tree `66e02ff2…` clean；Java `308dc496…`/tree `8a17ee8d…` clean；MRP `5b091896…`/tree `27dca3d2…` clean。
- M9 证据：`SHA256SUMS.txt` 120/120 OK，SHA256 `c4813f72fb8a7691c2180673552ca50e280f97650231b209ab84d25cee274af8` 未变；M9 候选 MIDI `d2f97b76…` / no-MIDI `53f72c76…`、M9 测试 BAR `fe07cdde…`（84,093,936 B）未变；M9 证据目录/文件未被改写。
- M8 证据：`SHA256SUMS.txt` 83/83 OK，SHA256 `aba05e0050f77e463365981c50e945bd5783988d1e1e2319bc60539e91632904` 未变。
- M7 finalized 候选、历史 BAR SHA256 未变（见 `checks/candidate-integrity.txt`）。
- 保护路径扫描（`bb10-mrp`、`bb10-nanocoat`、`q10-root`、`Games/Java`、`.upstream-git`、`.opencode`）：自 M10 开始时间（2026-12-23 10:11 HKT）起 `protected_newer_count=0`。
- 主机 `/home/orange/.deployData`：30 B，mtime `1797953214`，SHA256 `ce673593b59acb5cc0425a5b99bf6bd4cfe6ac238257af4822d32a3716ebacaa` 未变。
- M10 仅新增 `artifacts/validation/q10/m10-devmode-bar-mrp-followup/` 及根文档更新；未把既有 61 modified/1105 untracked 用户改动纳入 M10 提交；提交前递归扫描 M10 证据/根文档确认无凭据字符串；未执行 push/fetch/merge/rebase/cherry-pick/tag。

## 4. 未执行/限制

- MIDI 实际可听扬声器输出 `NOT_TESTED`（仅沿用 M9 PCM/WAV 证据）。
- 测试 BAR 启动为手动完成首次权限允许/点击图标，未做内容加载测试/截图；无屏幕截图（D4 manual-Allow 约束）。
- 同进程 MRP 多周期仍 `FAIL`/`KNOWN_FAILURE`（既有 `bridgeHashTable`，未改源码）。
- 正式 BAR 未制作/签名/发布，保持 `NOT_RELEASED`。
