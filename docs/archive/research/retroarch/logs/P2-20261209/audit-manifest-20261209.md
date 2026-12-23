# 审计清单（2026-12-09）

用途：文档与证据均未提交 git，本清单给出文件哈希与工作区状态快照，使审计记录本身可追溯。
本文件不包含自身哈希（写入后自哈希会变化）；如需校验，重算下表之外的文件即可。

## 1. 产物

| 文件 | 大小 (B) | SHA256 |
|---|---:|---|
| `/tmp/opencode/reference-freeze-20261209/RetroArch`（权威；`work/build/…-off32` 在 2026-12-10 已被验证构建覆盖，不再是该身份） | 1,846,805 | `32679a573bdaed95b5fecb65b34ddc32c735df4eaab18ecbf94def9447073368` |
| `/tmp/opencode/gate/RetroArch.1`（副本） | 1,846,805 | `32679a573bdaed95b5fecb65b34ddc32c735df4eaab18ecbf94def9447073368` |
| `/tmp/opencode/gate/RetroArch.2`（副本） | 1,846,805 | `32679a573bdaed95b5fecb65b34ddc32c735df4eaab18ecbf94def9447073368` |
| `/tmp/opencode/ra-baseline/RetroArch.orig`（原版） | 1,841,654 | `82571bfd2157c3d3f09a02b77d8fe139e7dc4894bed3112260c5cf0381ced94c` |
| `/tmp/opencode/reference-freeze-20261209/RetroArch`（冻结副本，0444） | 1,846,805 | `32679a573bdaed95b5fecb65b34ddc32c735df4eaab18ecbf94def9447073368` |
| `/tmp/opencode/ra-preflight-20261209/RetroArch-1_3_6_3-ES2-ref-32679a57.bar`（验证 BAR） | 83,996,115 | `adac68d0535e701a73e297054b6815933f0365cce19658f519ecffe244ee9636` |
| `ra136-adapt/dist/RetroArch-1_3_6_3-ES2-ra136-20261207.bar`（回滚基线） | 83,994,399 | `73a063e79286b79d2c7b430ec2b296126a328afb5a377124a06098221f3730c3` |

## 2. 文档与脚本

| 文件 | SHA256 |
|---|---|
| `ra136-adapt/scripts/build-retroarch-136.sh` | `7888658c2c4ce16c1fa9ff070f0afb29f96c301b1ea085109128b0b3d384ec27` |
| `ra136-adapt/logs/P2-20261209/BUILD-REPRO-TASK.md` | `2333f473aa2e4b902e01a312b0bb15f29fe47678359678999df11b754f5b7fc4` |
| `ra136-adapt/logs/P2-20261209/reference-build-claims-20261209.md` | `93ed50148a68d57aeda1536619e9b52f61df060ab08e8b1c1d597ae6e12681ba` |
| `ra136-adapt/logs/P2-20261209/device-preflight-20261209.md` | `2ed02551c7b1c61e2689c6001dccd628d0b7d6eba87c1783d6ea28617da8a770` |
| `ra136-adapt/logs/INDEX.md` | `3d94c8c715cd1749983abd9eb7bba0627af9cfe26a9a7678125faaa62556d682` |
| `TASK_STATE.md` | `80ba4dd92a19643af1c1ffdad63b5743882b32ca0315dd101d4992fbc0cf90d6` |

辅助脚本（`/tmp`，非仓库内）：

| 文件 | SHA256 |
|---|---|
| `/tmp/opencode/audit-calls.sh` | `9e3b613da7a78976ec58b95731dcf823d6bfedf322374b982a95096af30e8e87` |
| `/tmp/opencode/abi-gate.sh` | `903407ebc6140a83d472cac1b4dbb318271bc83310816da6a2b9976dda62938c` |
| `/tmp/opencode/evidence-table.sh` | `3fbe7e42098154cc6840b3e22f8b475697f16b456af311f8f69938fe56b092ae` |

## 3. 源码状态

| 项 | 值 |
|---|---|
| 基线仓库 | `/tmp/opencode/ra-base-79bfcb19` |
| HEAD | `79bfcb19cef9a937dea337bc56dbf23a25bde2a2` |
| 未提交改动 | 仅 P03：`gfx/drivers_context/qnx_ctx.c`（单行） |
| `git diff` 的 SHA256 | `f1bb1cb5823ac2b04b45be2f9dee01e9991f7293827d946d3130c505c83f9254` |

## 4. 项目工作区状态

| 项 | 值 |
|---|---|
| 项目仓库 HEAD | `a2d86ed0e5e801fb519c1a5281207daada7c516b` |
| `git status --porcelain` 条目数 | 16 |
| `git status --porcelain` 输出的 SHA256 | `db0f7f665f156748064fde75331fc632fc3d28714fa2a3f11b3471c01f1a2d42` |

说明：本次新增/修改的文档（`BUILD-REPRO-TASK.md`、`reference-build-claims-20261209.md`、
`INDEX.md`、`TASK_STATE.md`）均处于未提交状态；按要求未执行 `git commit`/`git push`。

## 5. 工具链

| 项 | 值 |
|---|---|
| `qcc -V` | `4.6.3,gcc_ntoarmv7le` |
| NDK | `bbndk` 10.3.1.12 host / target 10.3.1.995 |
| 编译器标识（产物 `.comment`） | `GCC: (GNU) 4.6.3`（与原版相同） |

## 6. 设备基线（后续验证用）

Q10、BB10 OS `10.3.3.3216`、SR `10.3.3.2137`。设备安装与任何设备写入仍需单独授权。

## 7. 归档（2026-12-09）

| 项 | 值 |
|---|---|
| 归档目录 | `/tmp/opencode/ra-archive-20261209/`（docs/、artifacts/、evidence/） |
| 第二份备份 | `/tmp/opencode/ra-archive-20261209-backup/`（同一磁盘，仅防误删；无异地副本） |
| 归档清单 | `SHA256SUMS.txt`（16 个文件，覆盖 docs/artifacts/evidence） |
| 验证 BAR | `artifacts/verification.bar`，`adac68d0535e701a73e297054b6815933f0365cce19658f519ecffe244ee9636`（verification-only，未签名） |
| 参考 ELF / 重启后读回 | `artifacts/reference-RetroArch` / `artifacts/postboot-readback-RetroArch`，均 `32679a573bdaed95b5fecb65b34ddc32c735df4eaab18ecbf94def9447073368` |
| 回滚基线 BAR | `artifacts/base-rc.bar`，`73a063e79286b79d2c7b430ec2b296126a328afb5a377124a06098221f3730c3` |
| 原始状态 | `evidence/git-status-porcelain.txt`、`git-diff.patch`、`git-HEAD.txt`、slog 摘录 |

## 8. RC 回滚与异盘归档（2026-12-09）

| 项 | 值 |
|---|---|
| RC 回滚 | `install-bar-136.sh` → `result::success`；读回 ELF `82571bfd2157c3d3f09a02b77d8fe139e7dc4894bed3112260c5cf0381ced94c`（1,841,654 B） |
| 回滚后启动 | `-launchApp` PID 30392550，进程存活 |
| 用户数据 | `retroarch.cfg` 51,516 B（cksum 1001670213，mtime 由应用回写）；`content_history.lpl` 4,128 B；`states/` 为空 |
| 异盘归档 | `$BACKUP_ROOT/ra-archive-20261209/`（NAS 192.168.123.7），`sha256sum -c` 全 OK，17 个文件 |
| 开发者模式 | 回滚后仍开启（未签名 BAR 安装前提）；建议日常使用前关闭 |
