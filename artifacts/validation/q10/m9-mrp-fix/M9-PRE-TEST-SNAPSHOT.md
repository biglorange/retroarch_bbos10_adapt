# M9 — 测试前快照与基线

日期：2026-12-23（HKT）
测试前主机快照：`checks/pre-test-host.txt`（2026-12-23T08:24:42+08:00）
设备预快照：`device/pre/device-pre-snapshot.txt`、`device/pre/pre-manifest.txt`（08:36:30 HKT）、`device/pre/environment-extra.txt`、`device/pre/developer-install-probe.txt`

## 1. 设备测试前状态

- 设备身份：`BLACKBERRY-3959`，QNX 8.0.0，OS `10.3.3.3216`，`armle`。
- 已安装 RetroArch ELF：1,841,654 B，cksum `3321294276 1841654`。
- 已安装/共享 BAR：`RetroArch-1_3_6_3-ES2-ra136-20261207.bar`，83,994,399 B，mtime Dec 07 23:22。
- 无 RetroArch / Java / MRP / M9 进程。
- 用户配置、cores（20 个，含 VMRP 306,639 B cksum `2524938555`）、info、saves、states、content 等已记录在 484 行 `pre-manifest.txt`；378 个 cksum 行作为测试后对比基线。
- 设备 appdata 无 `com.RetroArch.m9test`；测试根 `.../data/m9-mrp-fix-20261223-083737` 在本轮创建，测试结束后删除。

## 2. 主机与项目基线

根仓库：

- 分支 `master`，HEAD `26e16ed14ea4cf528c9f9b4d7d3cb1b318f79197`，tree `824c17bd6ffb4136351b534589838858738a685e`。
- staged=0；modified=61；untracked=1105；`.git/index` SHA256 `bc512f0a28ce28f44ec4366369ca94dee1bee0dc970270e11ae14454dbb01966`；`.git/config` SHA256 `bf9c616bcad7e1764e88192d70958f0dd465d5bf286a3ee6f47cfbd5013b9dfe`（测试前基线）。
- M8 证据 `artifacts/validation/q10/m8-unified-acceptance/SHA256SUMS.txt`：83 行全部 OK，SHA256 `aba05e0050f77e463365981c50e945bd5783988d1e1e2319bc60539e91632904`。

独立 feature worktrees：

| Worktree | Branch | HEAD | Tree | 状态 |
|---|---|---|---|---|
| `retroarch-fixes` | `fix/bb10-retroarch-qnx-hardening` | `244c8a9ced5f22af911df64dbeb5809280172e4a` | `66e02ff2051337892780928b37f97e50666afdaf` | clean |
| `mrp-fixes` | `fix/bb10-mrp-qnx-pic` | `f9a96f1e8e7bfa2b7696d61e9687e519defd7924`（M9 修改前） | `a7623baf1b18eced04cca84a48a4aeaac30bb6ee` | clean |
| `java-fixes` | `fix/bb10-java-libretro-environment` | `308dc496ddfda5f1d2504b807ab922289d5aa47a` | `8a17ee8dde6b7b72a2ad597102bfb7840d969fc9` | clean |

M7 finalized 候选（M9 未修改）：

- RetroArch：1,847,285 B，`22526f3e148f6678c1ff8be0bcfe34011f19772791ea7881df35d353b44b703f`
- MRP MIDI：306,765 B，`220a0749f2e1e6be9aa4663615dfdb9c01f1ac4d9ea7f5a2900fa38fc3fb9c58`
- MRP no-MIDI：274,637 B，`291162978116fd7e7e2347f9134bbac49667734286104935dc88404310f51e3e`
- Java：2,957,635 B，`d8056bd96303ba73f1cf8eeed61b743f1e463909bead3276dc6b6c448973c4fa`

历史 BAR（不可变）：

- `fd222763a8948579f7cbcf71f27987d00331fb4dc85df0b651fcd4df9c9440dd`（release-lfs64）
- `73a063e79286b79d2c7b430ec2b296126a328afb5a377124a06098221f3730c3`（RC 20261207）

## 3. 保护边界

未触碰受保护路径：`bb10-mrp/`、`bb10-nanocoat/`、`q10-root/`、`Games/Java/`、`.upstream-git/`、`.opencode/`、`evidence/`、`ra136-adapt/docs/research/java-font-display/stage-d/`、外部 worktree `/home/orange/.local/share/opencode/worktree/86795f/jit-armv7`。M8 报告/证据与历史 BAR 保持原样。

## 4. 允许/禁止边界

- 允许：仅修改 MRP feature worktree 的 `backend_native_arm.S` 和必要测试；Host/QNX 测试；Q10 隔离测试根动态测试；BAR 认证诊断及一次隔离测试 BAR 安装尝试；根仓库 M9 证据/文档精确提交。
- 禁止：push/fetch/merge/rebase/cherry-pick/tag/history rewrite；修改 RetroArch/Java M7 提交或历史 BAR/M8 证据；切换/重设设备 Developer Mode/certs/keys；多次失败密码重试；写入受保护目录；测试 >2GiB 文件（`DEFERRED_BY_USER`）；在文件/日志/manifest/argv 持久化密码。
- 本轮未执行任何 git push/fetch/merge/rebase/cherry-pick/tag，也未改写历史。
