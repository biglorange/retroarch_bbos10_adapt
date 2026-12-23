# BUILD-INFO 来源标记修正（2026-12-10）

类型：构建元数据维护；不改代码生成、不改 RC BAR、不重装设备。

## 缺陷

`scripts/build-retroarch-136.sh` 的 `BUILD-INFO.txt` 把 `upstream_commit` 写死为脚本常量
`RA_COMMIT=f6ebcef…`，但实际源码是 `79bfcb19 + P03`。参考构建与 LFS64 实验的
BUILD-INFO 都因此记录了错误来源（实验侧车已单独修正）。

## 修正（脚本 `scripts/build-retroarch-136.sh`）

`BUILD-INFO.txt` 改为从实际源码树生成：

| 字段 | 含义 |
|---|---|
| `source_head` | `git -C "$SRC" rev-parse HEAD`（实际提交） |
| `source_dirty` | 工作树是否有未提交改动（`no`/`yes`） |
| `source_status_count` | `git status --porcelain` 条目数 |
| `source_diff_sha256` | 工作树 `git diff` 的 SHA256（即补丁内容指纹） |
| `upstream_commit` | 现在等于 `source_head`（修正后语义） |
| `fetch_commit_if_cloned` | 仅当源码缺失、脚本自行 clone 时使用的上游提交（原常量语义） |
| `patch_dir_sha256` | `patches/retroarch-136-es2/*.patch` 汇总 SHA256 |

dirty / 无法确定来源的情况会被显式记录（不再依赖常量冒充）。

## 验证构建（2026-12-10，off32，非冻结输出目录）

`SKIP_PATCHES=1 ... --src /tmp/opencode/ra-base-79bfcb19` → rc=0，产物
`work/build/retroarch-136-off32/RetroArch`（非冻结目录）。BUILD-INFO 实际内容：

```
source_head=79bfcb19cef9a937dea337bc56dbf23a25bde2a2
source_dirty=yes
source_status_count=1
source_diff_sha256=f1bb1cb5823ac2b04b45be2f9dee01e9991f7293827d946d3130c505c83f9254
upstream_commit=79bfcb19cef9a937dea337bc56dbf23a25bde2a2
fetch_commit_if_cloned=f6ebcebfea83894a6f3aff6e98e6da6a7d00b23d
patch_dir_sha256=5943f52b402b09e65ecf1fd3d1c8ca92a5ed1bfa2701541f194a0cca84f667d3
```

`source_diff_sha256` 与 P03 补丁哈希一致，`source_status_count=1` 对应唯一改动
`gfx/drivers_context/qnx_ctx.c`。

产物对比（对冻结参考 ELF）：

- 大小同为 1,846,805 B；
- 节级差异仅 `.rodata` 与 `.note.gnu.build-id`；
- `.rodata` 的差异来自 `__DATE__`（`Dec  9 2026` → `Dec 10 2026`，等长替换），
  build-id 随内容派生；`.text`/`.data`/`.symtab`（除偏移）等均未变。

结论：脚本修正**不改变代码生成**；2026-12-10 的新产物身份不同仅因日期字符串。
该验证产物不归档为新身份、不替换冻结参考 ELF。

## 第三份归档副本（OneDrive 同步目录）

| 项 | 路径 |
|---|---|
| 参考构建归档 | `$ARCHIVE_ROOT/ra-archive-20261209/` |
| LFS64 实验归档 | `$ARCHIVE_ROOT/ra-lfs64-experiment-20261210/` |
| 设备全量备份 | `$ARCHIVE_ROOT/device-backup-20261210/ra-backup-20261210.tar.gz` |

校验：两个归档目录的 `sha256sum -c SHA256SUMS.txt` 全部 OK；备份文件 SHA256
`78e00fa21e12748008c94cd27f2a0fa72b495ad6d96b06e3355aff39a9c80e75` 与本地/NAS 一致。

## 未决

- 参考构建的历史 BUILD-INFO 仍保留旧常量标签（按约定不追溯修改）。
- `RA_COMMIT` 仍用于“源码缺失时 clone”的默认上游，语义已通过
  `fetch_commit_if_cloned` 明确标注。

## 路径注意

验证构建覆盖了 `ra136-adapt/work/build/retroarch-136-off32/RetroArch`。该文件现在是
**2026-12-10 验证产物**（1,846,805 B，sha256 `f5609a9a3ed328cf07385dc8d08999560484e67c2d2cd3d67ea325cff0397cc8`），
不再等于冻结参考身份。参考 ELF 的权威副本仍为
`/tmp/opencode/reference-freeze-20261209/RetroArch`（`32679a57…`）及其归档副本。
