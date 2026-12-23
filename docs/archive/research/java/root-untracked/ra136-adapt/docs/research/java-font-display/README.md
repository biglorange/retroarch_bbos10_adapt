# Java 字体清晰度与显示链研究归档

本目录是 BB10 RetroArch 1.3.6.3-ES2 + `nano_j2me` Java 字体清晰度研究的持久化入口，覆盖原始根因、固定 2× 方案、A-1/`may_alias` 优化、Q10 验证与 profiling、Stage C 显示链成本归因、零拷贝核查、C1/C2 后续研究，以及 D4 Java 字体清晰度最终成果与源码整合核验。

- 完整总结与当前决策：[`MASTER-REPORT.md`](MASTER-REPORT.md)
- 项目唯一权威状态：[`PROJECT-STATE.md`](../../../../PROJECT-STATE.md)（仓库根目录）
- 归档证据索引与校验：[`evidence/ARCHIVE-MANIFEST.md`](evidence/ARCHIVE-MANIFEST.md)、[`evidence/SHA256SUMS`](evidence/SHA256SUMS)

## 当前结论

1. **原始 1× 版本性能更适合 Q10**：Q10 XCB 场景约 69% 单核 CPU，固定 2× 约 102%。
2. **固定 2× 已证明改善字体清晰度，但全画面双份绘制造成显著性能代价**：Host 固定 2× 约 2.9–3.9× 于 1×，主要成本是逻辑 1× 与物理 2× 的重复绘制，而非单纯输出转换。
3. **当前不继续追求固定 2× 的局部性能优化**：A-1、`may_alias`、C1 均已冻结；固定 2× + A-1 仅保留为清晰度参考，不作默认方案。
4. **下一步**：在独立副本中开展有限范围、指标明确的原生 1× 字体栅格化研究；补充 C2 真实游戏样本（图片/精灵/透明/旋转/M3G 与文字的先后和遮挡），再评估有序分层合成是否值得进入原型。简单顶层文字 Overlay 违反 MIDP 绘制顺序和遮挡语义，不采用。
5. **D4 Java 字体清晰度项目已完成并关闭**：opt-in 125% 线性覆盖率增益（仅 MIDP TTF fontset 启用，原始 `nj_ttf` API 默认关闭）已通过 Q10 指定样本验收；源码效果已存在于 nano-j2me 正式 `bb10` 分支（源码引入提交 `915cc86e2d5854f35c0fd10d5191f8d76959bc86`，三个源码文件与 D4 版本逐字节一致），无需再次合入。根仓库混合提交 `f57df27c84790ae5549d3261978eb840b185118a` 不得整体移植。

## 文档导航

| 文档 | 内容 |
|---|---|
| [`MASTER-REPORT.md`](MASTER-REPORT.md) | 完整研究总结：含硬件背景、根因、固定 2×、Q10 性能、A-1、`may_alias`、Q10 profiling、Stage C、零拷贝、C1/C2、架构参考、风险、决策、D4 最终状态与索引 |
| [`OPT-STUDY-REPORT.md`](OPT-STUDY-REPORT.md) | 离线可行性研究：A-1/A-2、TTF 参数、倍率边界、1.0.2 历史对照 |
| [`A1-OFFLINE-VALIDATION.md`](A1-OFFLINE-VALIDATION.md) | A-1 实现、Host 完整回归、69/69 像素一致、性能 |
| [`QNX-CANDIDATE-BUILD-REPORT.md`](QNX-CANDIDATE-BUILD-REPORT.md) | A-1 QNX 交叉构建与 ELF 静态检查 |
| [`A1-HOTSPOT-ATTRIBUTION-REPORT.md`](A1-HOTSPOT-ATTRIBUTION-REPORT.md) | Host 热点归因：字形路径约 59%–62% 改善；QNX 反汇编发现 `memcpy@plt` |
| [`STAGE-B-Q10-VALIDATION.md`](STAGE-B-Q10-VALIDATION.md) | A-1 Stage B Q10 真机 A/B：图像/CPU/恢复边界 |
| [`A1-QNX-CODEGEN-EXPERIMENT-REPORT.md`](A1-QNX-CODEGEN-EXPERIMENT-REPORT.md) | `may_alias` 与对齐检查实验：QNX 反汇编 0 次调用、QEMU A9/A15 基准 |
| [`OFFLINE-RESULT-FREEZE.md`](OFFLINE-RESULT-FREEZE.md) | QNX 代码生成实验离线冻结记录与源码位置修正 |
| [`Q10-PROFILING-REPORT.md`](Q10-PROFILING-REPORT.md) | Q10 最小化 profiling：单轮有效数据及证据边界 |
| [`FINAL-RESULTS-FREEZE.md`](FINAL-RESULTS-FREEZE.md) | A-1/`may_alias`/Q10 profiling 最终冻结记录 |
| [`STAGE-C-DISPLAY-CHAIN-REPORT.md`](STAGE-C-DISPLAY-CHAIN-REPORT.md) | 固定 2× 输出链阶段成本拆分与 1× Host 诊断对照 |
| [`STAGE-C-FOLLOWUP-RA-FRAMEBUFFER-COMPOSITION.md`](STAGE-C-FOLLOWUP-RA-FRAMEBUFFER-COMPOSITION.md) | Q10 RA 1.3.6.3 软件 framebuffer 核查与有序合成架构研究 |
| [`STAGE-C-C1-C2-REPORT.md`](STAGE-C-C1-C2-REPORT.md) | C1 输出链原型（有限收益、已冻结）；C2 绘制顺序/覆盖/M3G 初版统计 |

既有项目根目录设计/实现文档仍在 `ra136-adapt/`，由 `MASTER-REPORT.md` 使用相对路径链接：

- [`JAVA-FONT-ROOT-CAUSE.md`](../../../JAVA-FONT-ROOT-CAUSE.md)
- [`JAVA-FONT-FIX-PLAN.md`](../../../JAVA-FONT-FIX-PLAN.md)
- [`JAVA-FONT-HD-DESIGN-FREEZE.md`](../../../JAVA-FONT-HD-DESIGN-FREEZE.md)
- [`JAVA-FONT-HD-PREIMPLEMENTATION-AUDIT.md`](../../../JAVA-FONT-HD-PREIMPLEMENTATION-AUDIT.md)
- [`JAVA-FONT-HD-IMPLEMENTATION-REPORT.md`](../../../JAVA-FONT-HD-IMPLEMENTATION-REPORT.md)
- [`JAVA-FONT-HD-STATIC-REVIEW.md`](../../../JAVA-FONT-HD-STATIC-REVIEW.md)
- [`JAVA-VS-MRP-FONT-PIPELINE.md`](../../../JAVA-VS-MRP-FONT-PIPELINE.md)
- [`experiments/java-font/README.md`](../../../experiments/java-font/README.md)
- [`experiments/mrp-font/README.md`](../../../experiments/mrp-font/README.md)

## 证据追溯

阶段报告按原文复制自 `/tmp/opencode/`，复制前后 SHA256 已逐个对照；原始 `/tmp` 报告保持不动。小体积关键证据（JSON 摘要、patch、Q10 文本摘要等）归档在 [`evidence/`](evidence/)，来源映射和未归档的大体积原始日志/二进制/截图说明见 [`evidence/ARCHIVE-MANIFEST.md`](evidence/ARCHIVE-MANIFEST.md)。

归档校验：

```sh
cd ra136-adapt/docs/research/java-font-display
sha256sum -c evidence/SHA256SUMS
```

证据等级必须严格区分：

- **Q10 真机**：固定 2× 视觉、Q10 CPU、Stage B、Q10 profiling、设备恢复；
- **Host 实跑**：清晰度指标、A-1/may_alias 像素一致、C1/C2 夹具统计、Stage C 阶段占比；
- **QEMU 离线**：QNX GCC 4.6.3 目标架构字形代码生成相对基准；
- **静态源码/反汇编**：字体链路、显示链、RA framebuffer 接口、冻结二进制身份；
- **架构推断/未验证**：有序分层合成、脏区域缓存、GLES/FBO 等尚未实现的原型方向。

Host/QEMU 数据不能替代 Q10 真机结论；C2 夹具统计不能当作真实游戏普遍规律。

## 冻结与权限边界

- 原始 1×：生产性能基准。
- 固定 2×：字体清晰度验证通过，但 Q10 性能代价明显，仅保留实验基准。
- A-1：字体效果已验证，Q10 整体收益未证明，冻结。
- A-1 + `may_alias`：QNX 离线代码生成改善已验证，Q10 收益未证明，冻结。
- C1：有限收益输出链原型完成，冻结。
- C2：初版统计工具完成，真实游戏样本覆盖不足。
- D4：COMPLETED — Q10 指定样本验收通过；源码效果已存在于 nano-j2me `bb10`（`915cc86e`），无需再次合入。
- 除 D4 已存在的源码效果外，正式源码合入：未授权。
- Q10 设备操作：当前未授权。
- BAR 构建/发布：未授权。
- Git commit/push/tag：未授权。

下一步工作入口见 [`MASTER-REPORT.md`](MASTER-REPORT.md) 第 14 节。
