# 设备最终状态快照（2026-12-10，LFS64 阶段关闭后）

用于未来回归时区分“设备/环境变化”与“代码变化”。本快照只读采集，未写设备。

| 项 | 值 |
|---|---|
| 设备 | BlackBerry Q10 |
| OS | `10.3.3.3216`（SR 未只读确认） |
| 前端应用 | `com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas`，`Application-Version 1.3.6.3` |
| 安装包 | RC BAR `73a063e79286b79d2c7b430ec2b296126a328afb5a377124a06098221f3730c3` |
| 实装 ELF | `/apps/…/native/RetroArch`，1,841,654 B，cksum `3321294276`，sha256 `82571bfd2157c3d3f09a02b77d8fe139e7dc4894bed3112260c5cf0381ced94c` |
| 核心数量 | 20（`appdata/…/data/cores`） |
| `saves/` | 206 个文件 / 55 个目录 |
| `system/vmrp/` | 21 个文件 / 12 个目录 |
| `retroarch.cfg` | 51,516 B，cksum `1001670213` |
| Developer Mode | **ENABLED — intentional, required for unsigned BAR installation** |
| 数据完整性 | 回滚前后 206 个存档 cksum 逐一相同（见 `lfs64-exp/evidence/state-*.txt`） |

关联证据：

- 实验关闭：`LFS64-EXPERIMENT-CLOSURE.md`
- 实验归档（NAS）：`$BACKUP_ROOT/ra-lfs64-experiment-20261210/`
  （校验以 `SHA256SUMS.txt` 为准，`sha256sum -c` 全部 OK；清单自身不计入其列表）
- 设备全量备份：`04_BBOS/device-backup-20261210/ra-backup-20261210.tar.gz`，
  sha256 `78e00fa21e12748008c94cd27f2a0fa72b495ad6d96b06e3355aff39a9c80e75`
- 第三份归档（OneDrive 同步目录，2026-12-10）：
  `$ARCHIVE_ROOT/`
  （参考归档、实验归档、设备备份；两份归档 `sha256sum -c` 全 OK）
- RC 基线验证记录：`device-preflight-20261209.md`（9 节）
