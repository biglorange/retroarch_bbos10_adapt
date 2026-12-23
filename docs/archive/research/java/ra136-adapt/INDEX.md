# Java 字体研究归档索引

本目录保存 BB10 RetroArch 1.3.6 + `nano_j2me` Java 字体清晰度与 HD 原型研究资料。根仓库权威状态见 [`PROJECT-STATE.md`](../../../../../PROJECT-STATE.md)。

## 历史来源与版本

- [`JAVA-FONT-ROOT-CAUSE.md`](JAVA-FONT-ROOT-CAUSE.md) — Java 字体清晰度根因研究。
- [`JAVA-FONT-FIX-PLAN.md`](JAVA-FONT-FIX-PLAN.md) — 修复方案与范围。
- [`docs/research/java-font-display/README.md`](docs/research/java-font-display/README.md) — 显示链、性能与证据研究入口。
- [`experiments/java-font/README.md`](experiments/java-font/README.md) — 离线实验套件说明（历史路径说明保留）。
- 历史源码基线：Java 原仓库 `projects/java` 的 annotated tag `v0.5.65`（commit `4087b4370c12b3bff0d4c8ba6a7fa47ca3c6c6cb`）。

## HD 原型设计与实现

- [`JAVA-FONT-HD-DESIGN-FREEZE.md`](JAVA-FONT-HD-DESIGN-FREEZE.md) — HD 原型设计冻结与边界。
- [`JAVA-FONT-HD-PREIMPLEMENTATION-AUDIT.md`](JAVA-FONT-HD-PREIMPLEMENTATION-AUDIT.md) — 实现前源码审查与最小原型验证。
- [`JAVA-FONT-HD-IMPLEMENTATION-REPORT.md`](JAVA-FONT-HD-IMPLEMENTATION-REPORT.md) — 实现与验证报告。
- [`experiments/java-font/impl/README.md`](experiments/java-font/impl/README.md) — 正式补丁说明与生成方式。
- [`experiments/java-font/impl/formal-hd.patch`](experiments/java-font/impl/formal-hd.patch) — 归档正式 HD 补丁。
- [`experiments/java-font/proto/hd-prototype.patch`](experiments/java-font/proto/hd-prototype.patch) — 归档 HD 原型补丁（旧基线为 `v0.5.65` 派生修改树，不是 vanilla `v0.5.65`）。
- [`experiments/java-font/proto/run_prototype.sh`](experiments/java-font/proto/run_prototype.sh) — 原型重建脚本（历史来源记录）。
- [`experiments/java-font/proto/build.log`](experiments/java-font/proto/build.log)、[`experiments/java-font/proto/configure.log`](experiments/java-font/proto/configure.log) — 本轮归档的原型构建/配置日志。

## 静态审查

- [`JAVA-FONT-HD-STATIC-REVIEW.md`](JAVA-FONT-HD-STATIC-REVIEW.md) — HD 正式补丁两轮静态审查。
- [`JAVA-FONT-PROTO-SNAPSHOT-DISPOSITION.md`](JAVA-FONT-PROTO-SNAPSHOT-DISPOSITION.md) — 原型源码快照来源复核、bpp=4 缺陷与 clean 修复结论。

## 实验结果与证据

- `docs/research/java-font-display/` — Java 字体显示链、固定 2×、A-1、`may_alias`、C1/C2 等研究报告。
- `artifacts/archive/research/java/ra136-adapt/experiments/java-font/` — 原始输出、图片、fixture、prototype/formal validation 数据与日志。
- `artifacts/archive/research/java/ra136-adapt/experiments/java-font/fixtures/system/nano_j2me/font.ttf` — 历史实验 TTF fixture（SHA256 `57133c311b1d525394d759b99d71d102d7a3160fac4d1cc96ff77958babf72ca`）。
- `artifacts/manifests/research-archive-manifest.json` — 全量归档路径、大小、SHA256 与来源记录。

## 最终处置结论

- [`JAVA-FONT-PROTO-SNAPSHOT-DISPOSITION.md`](JAVA-FONT-PROTO-SNAPSHOT-DISPOSITION.md) — 最终分类 **`REDUNDANT_AFTER_DOCUMENTATION`**；`proto/src` 已完成来源审查并已移出工作区，历史证据由 `v0.5.65` 标签、归档 patch、manifest 和本目录研究记录保留。
- 正式源码唯一依据：`projects/java` 当前正式源码与 `java-bb10-clean`（`bb10-clean`）开发分支。
