# M9 — 测试后清理与完整性

日期：2026-12-23（HKT）
结论：**`USER_DATA_PRESERVED` / `HOST_BASELINE_PRESERVED`**

## 1. 设备清理

- 仅删除 M9 隔离测试根：
  `/accounts/1000/appdata/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/data/m9-mrp-fix-20261223-083737`
- `device/post/cleanup.txt`：`CLEANED_RC=0`，随后 `testroot_after=ABSENT`；无 `RetroArch|vmrp|m9_` 残留进程。
- BAR 安装失败未创建 `com.RetroArch.m9test` appdata/应用目录；`device/post/environment-post.txt` 与 `bar/post-install-check.txt` 均确认 `m9test_appdata=ABSENT`、`m9test_app=ABSENT`。
- 设备当前 `curr_window::none`、`isDeviceLocked::screenLocked`、`idleMode::idle`；存储 5.8G used / 7.3G avail（测试前 5.7G / 7.4G；测试期间临时目录与日志已删除）。

## 2. 设备预/后 manifest 对比

对比文件：`device/pre/pre-manifest.txt` 与 `device/post/post-manifest.txt`；自动摘要 `checks/manifest-verification.txt`；原始 diff `device/post/manifest-diff.txt`。

- 各 **484 行**；PRE/POST 各 **378 个 cksum 行**（APP/CFG/CORES/INFO/SAVES/STATES），全部 **378/378 行一致**。
- 差异仅 6 行（`diff_lines=6`）：
  1. 时间戳（08:36:30 → 09:46:33 HKT）；
  2. `===CONTENT` 段由设备缺少 `head` 造成的 shell 错误前缀 `sh:` → `/bin/sh:`；
  3. `===STORAGE` 统计变化（5.7G/7.4G/44% → 5.8G/7.3G/45%）。
- 无任何用户配置文件、core、info、saves、states、`/accounts/1000/shared` 根目录 mtime 或 content_history cksum 变化。
- 已安装应用 ELF 仍为 1,841,654 B、cksum `3321294276 1841654`；设备现有 BAR 83,994,399 B、mtime Dec 07 23:22 未变。

## 3. 主机完整性

`checks/host-integrity.txt`：

- 根仓库：分支 `master`，HEAD `26e16ed14ea4cf528c9f9b4d7d3cb1b318f79197`，tree `824c17bd6ffb4136351b534589838858738a685e`，staged=0；`.git/index` SHA256 与测试前 `bc512f0a...` 相同；`.git/config` SHA256 与测试前 `bf9c616b...` 相同（M9 新增证据写入前）。
- 独立 worktrees：RetroArch `244c8a9c...`/tree `66e02ff2...` clean；Java `308dc496...`/tree `8a17ee8d...` clean；MRP `5b091896...`/tree `27dca3d2...` clean（生产修复 `3bbc842f...` + test runner 加固两 commit）。
- M8 证据：`SHA256SUMS.txt` 83 行全部 `OK`，SHA256 `aba05e0050f77e463365981c50e945bd5783988d1e1e2319bc60539e91632904` 未变；M8 报告/证据未改写。
- M7 finalized 候选 SHA256/大小未变（见 `M9-PRE-TEST-SNAPSHOT.md`）。
- 历史 BAR SHA256 保持：
  - `fd222763a8948579f7cbcf71f27987d00331fb4dc85df0b651fcd4df9c9440dd`
  - `73a063e79286b79d2c7b430ec2b296126a328afb5a377124a06098221f3730c3`
- 受保护路径扫描（`bb10-mrp`、`bb10-nanocoat`、`q10-root`、`Games/Java`、`.upstream-git`、`.opencode`、`ra136-adapt/docs/research/java-font-display/stage-d`）自 M9 开始时间（2026-12-23 08:24 HKT）起 `newer=0`；`evidence/` 不存在/未触碰。
- 主机 `/home/orange/.deployData` 测试前/后 SHA256 一致 `ce673593...`，未写入凭据文件。
- M9 期间根仓库仅新增 `artifacts/validation/q10/m9-mrp-fix/` 证据目录并更新 M9 文档；未把用户已有未提交改动纳入 M9 提交（后续 commit 精确暂存 M9 路径）。提交前已对证据目录与文档执行完整递归扫描，确认不含密码字符串；主机 `.deployData` 前后 SHA256 一致。

## 4. 未执行/延后项

- >2GiB ROM/文件测试按用户边界记录 `DEFERRED_BY_USER`，本轮未创建/测试大文件。
- BAR 测试包未安装（`TEST_BAR_INSTALL_BLOCKED`，设备未处于 Development Mode）；未切换设备安全设置。
- 正式 BAR 未制作、未签名、未发布；历史 BAR 未变。
