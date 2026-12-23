# M10 — 测试前快照与基线

日期：2026-12-23（HKT）
主机预快照：`pre/device-pre-snapshot.txt`（设备侧）、`M10-PRE-TEST-SNAPSHOT.md` 本文件记录的 host 基线；原始 `M10-PRE-TEST-SNAPSHOT.md.tmp` 记录 host 快照时间 `2026-12-23T10:11:35+08:00`（已整合到本文件并清理临时文件）。
设备预快照：`pre/device-pre-snapshot.txt`、`pre/pre-install-device.txt`、`pre/pre-install-verification.txt`、`pre/deploy-diag.log`。

## 1. 主机与仓库基线（M10 开始）

- 根仓库：分支 `master`，HEAD `16c6d08a212a7a4b4c533abd618e6c7347ba155f`，tree `948f3c17412383603bf4b6e97ca9260c36d226de`，staged=0，modified=61，untracked=1105（pre-existing dirty；M10 仅新增本证据目录与 M10 文档更新，不混入用户已有未提交内容）。
- `.git/index` SHA256 `76154930b1963f0b09706ff2fae16ce2e1ee4efa457feb6e1090f7492c04d05d`；`.git/config` SHA256 `bf9c616bcad7e1764e88192d70958f0dd465d5bf286a3ee6f47cfbd5013b9dfe`。
- MRP worktree `/home/orange/Work/00_Code/01_BB10-worktrees/mrp-fixes`：分支 `fix/bb10-mrp-qnx-pic`，HEAD `5b0918963a262da80d63433f3cbdbd585e79d5c9`，tree `27dca3d2705375800b44229aec31549ee03c25ad`，clean；M9 生产修复 commit `3bbc842f92bcf2d98d31d701e295b884296b3804` 与 test runner 加固 `5b091896…` 均在。
- RetroArch M7 worktree clean `244c8a9ced5f22af911df64dbeb5809280172e4a` / tree `66e02ff2051337892780928b37f97e50666afdaf`。
- Java M7 worktree clean `308dc496ddfda5f1d2504b807ab922289d5aa47a` / tree `8a17ee8dde6b7b72a2ad597102bfb7840d969fc9`。
- M9 证据目录 `artifacts/validation/q10/m9-mrp-fix/`：`SHA256SUMS.txt` 120 项，SHA256 `c4813f72fb8a7691c2180673552ca50e280f97650231b209ab84d25cee274af8`；M8 证据 `SHA256SUMS.txt` 83 项，SHA256 `aba05e0050f77e463365981c50e945bd5783988d1e1e2319bc60539e91632904`。
- M9 候选：MIDI `d2f97b76dfeb9579dfff5af9f2e888b07c4c5b99c19c2125b77f8bf788b61987`（306,731 B）；no-MIDI `53f72c76a931635637408922f9d3fcd19d4be10c5cf7488a00dd298482e4d555`（274,603 B）。
- M9 测试 BAR：`/home/orange/Work/m9-bar-work/RetroArch-BB10-M9-MRP-TEST-20261223.bar`，84,093,936 B，SHA256 `fe07cdde2708ea365ecc479c08d7bf392a988e12ef113a1b7685516e67a75a03`。
- 历史/正式 BAR：`fd222763a8948579f7cbcf71f27987d00331fb4dc85df0b651fcd4df9c9440dd`（release-lfs64）、`73a063e79286b79d2c7b430ec2b296126a328afb5a377124a06098221f3730c3`（RC 20261207）；M7 finalized 候选 hash 与 M9 报告一致（见 `checks/candidate-integrity.txt`）。
- 主机 `/home/orange/.deployData`：30 B，mtime `1797953214`，SHA256 `ce673593b59acb5cc0425a5b99bf6bd4cfe6ac238257af4822d32a3716ebacaa`。

## 2. 设备测试前状态

`pre/device-pre-snapshot.txt`（10:11:54 HKT）：

- 设备 `BLACKBERRY-3959`，QNX 8.0.0 `MSM8960_V3.2.1.1_F_R084_Rev:12 armle`，OS `10.3.3.3216`。
- 存储 `/dev/emmc/user0 13G 5.8G 7.3G 45% /`。
- 已安装正式应用 `/apps/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/native/RetroArch`，1,841,654 B，cksum `3321294276 1841654`。
- 设备 BAR `/accounts/1000/shared/downloads/RetroArch-1_3_6_3-ES2-ra136-20261207.bar`，83,994,399 B，cksum `3095863513 83994399`。
- `m9test_app=ABSENT`、`m9test_appdata=ABSENT`；无 RetroArch/MRP 进程。
- 用户数据基线：M9 post manifest（`artifacts/validation/q10/m9-mrp-fix/device/post/post-manifest.txt`，484 行，378 个 cksum 行）作为最近完整用户数据基线；M10 预检查确认正式应用/BAR/存储一致，M10 测试前未修改用户文件。M10 post manifest 与之对比 378/378 cksum 行一致（见 `M10-POST-TEST-INTEGRITY.md`）。

## 3. Developer Mode 与测试 BAR 预检查

- `pre/deploy-diag.log`：`[n]@devmode`、`dev_mode_enabled:b:true`、`dev_mode_expiration::10d`、`dev_mode_waiting:b:true`、`debug_token_installed:b:false`、`debug_token_validation_error::no debug token found`；已安装应用列表不含 `m9test`。
- `pre/pre-install-verification.txt`：BAR SHA256 `fe07cdde…75a03` / 84,093,936 B；`Package-Name: com.RetroArch.m9test`、`Package-Id`/`Application-Id: testDev_Arch_m9teste9b1b405`、version `1.3.6.9`、`Application-Development-Mode: true`；deployData 前后 hash `ce673593…acaa`。
- 预安装设备快照：`m9test_app=ABSENT`、`m9test_appdata=ABSENT`、正式应用/共享 BAR 不变、无进程、存储 5.8G used/7.3G avail。

## 4. 保护边界

未修改受保护路径（`bb10-mrp/`、`bb10-nanocoat/`、`q10-root/`、`Games/Java/`、`.upstream-git/`、`.opencode/`、`evidence/`、`ra136-adapt/docs/research/java-font-display/stage-d/`）；未修改 M9/M8 证据、历史 BAR、M7 候选、M9/M7 feature worktrees；未执行 push/fetch/merge/rebase/cherry-pick/tag。M10 仅新增本证据目录、更新根状态文档，并在隔离设备测试根/测试应用操作，测试后清理。
