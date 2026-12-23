# LFS64 Experiment — Final Closure（2026-12-10）

**Verdict: SCOPED PASS**

**Classification: EXPERIMENTAL-LFS64-NOT-RELEASE**

## Verified results

The LFS64 experimental build passed all three device verification groups:

- **A — Target functionality:** FAT32 deep-directory enumeration passed, including
  complete filename-set comparison (SD root 16, `ROMS` 13 = 12 dirs + 1 TTF,
  `ROMS/Mrp` 23, `ROMS/Java/en` 8), stable navigation, and successful JAR execution.
- **B — Regression coverage:** core enumeration (20), representative MRP and Java
  execution, audio, save compatibility, Java save-state save/load, and application
  restarts passed. `007_James_Bond.mrp` still exits immediately — same
  content-specific failure as the reference build, unchanged by LFS64.
- **C — Stability:** application startup, core enumeration, MRP and Java execution,
  and save loading passed after a full device reboot.

The installed ELF SHA256 was verified unchanged before and after testing:
`6d939023d1413bbd0eb2ff24c5d3fb6ec6acd00dd6403e82617507509b898073`
(1,846,827 B).

## Scope and limitations

- This is a scoped experimental PASS, not a release qualification.
- The existing RC baseline remains unchanged.
- No new release baseline is established.
- No large-file support claim is made; `ftell()` remains 32-bit.
- This experiment does not establish complete 64-bit file-offset compatibility.
- This experiment does not validate or reproduce the original 2017 shipped binary.

## Unattributed observations

Two observations remain open and are not attributed to LFS64:

1. Java content font rendering appears blurrier than in the standalone 1.0.2 application.
2. Java BGM is silent on first entry until a mute/unmute operation.

Neither observation has an established causal connection to `off_t` or `readdir64`.
They are excluded from the LFS64 verdict.

## Rollback acceptance（2026-12-10 02:18，已执行）

### A. 安装产物完整性

| 项 | 值 |
|---|---|
| 安装 | RC BAR `73a063e79286b79d2c7b430ec2b296126a328afb5a377124a06098221f3730c3` → `result::success` |
| 设备读回 ELF | 1,841,654 B，sha256 `82571bfd2157c3d3f09a02b77d8fe139e7dc4894bed3112260c5cf0381ced94c` = 归档 RC ELF，**无实验版本残留** |
| 启动 | `-launchApp` → PID 24903921；核目录 20 个；RC ELF 与先前 RC Scoped PASS 验证的 ELF 哈希相同，故既有 RC 结论继续适用 |

### B. 用户数据完整性（回滚前后逐项比对，未用备份覆盖）

| 项 | 回滚前 | 回滚后 |
|---|---|---|
| `saves/` 文件 / 目录 | 206 / 55 | **206 / 55** |
| `system/vmrp/` 文件 / 目录 | 21 / 12 | **21 / 12** |
| `retroarch.cfg` | 51,516 B，cksum `1001670213` | **相同** |
| 全部 206 个存档文件的 cksum 列表 | — | **完全一致**（`diff` 无输出） |

快照：`/tmp/opencode/lfs64-exp/evidence/state-before-rc-rollback.txt`、
`state-after-rc-rollback.txt`。实验期间新增存档未丢失，未执行任何数据恢复操作。

### C. 回滚归档

| 证据 | 位置 |
|---|---|
| 回滚前/后状态快照 | 上表两个文件（含逐文件 cksum） |
| 安装与读回值 | 本文档 A 组 |
| RC BAR | `73a063e7…`（安装成功） |
| 实验 ELF / BAR | `6d939023…8073` / `86fa236e…dadae` |
| 实验归档 | NAS `$BACKUP_ROOT/ra-lfs64-experiment-20261210/`（16/16 OK） |
| 设备全量备份 | `ra-backup-20261210.tar.gz`，sha256 `78e00fa2…0e75`（本地 + NAS `04_BBOS/device-backup-20261210/`） |

## Archival and rollback summary

- Experiment documentation committed: `5b36f07`（A/B/C 结果）；本关闭文档随后单独提交（见 `git log`）。
- Experiment archive: NAS copy verified with `sha256sum -c` (all OK); the
  authoritative list and count live in `SHA256SUMS.txt` (the manifest itself is
  not part of its own list).
- Full device backup: verified locally and on NAS, includes `saves/` and `system/vmrp/`.
- RC rollback BAR: SHA256 verified and installed successfully.
- Final device state: RC baseline restored and verified (ELF + user data).

**Final disposition: LFS64 experiment closed as SCOPED PASS. Experimental artifacts
and evidence retained. No baseline upgrade authorized.**
