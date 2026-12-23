# Java 字体原型源码快照最终处置说明（2026-12-22 M4 收尾）

本文件是 Java 字体实验 `proto/src` 来源审查、冗余判定和本轮物理清理的 canonical 处置记录。历史研究报告保持原文，不重写当时事实；本结论是 2026-12-22 独立审查及后续整理新增的结论。

## 1. 被处置对象

- 原始路径：`ra136-adapt/experiments/java-font/proto/src/`
- 清理前盘点：**1,336 个文件 / 36,553,687 B**，无 `.git` 目录，无 symlink。
- 该目录是历史 HD 原型源码快照，不是当前正式源码。

## 2. 历史来源与版本

- Java 原仓库历史标签：`v0.5.65`
  - annotated tag 对象：`a2d0f1971b2ea027e8ab57c11257358eaa8ff170`
  - 指向 commit：`4087b4370c12b3bff0d4c8ba6a7fa47ca3c6c6cb`
- 归档原型 patch：
  - 路径：`docs/archive/research/java/ra136-adapt/experiments/java-font/proto/hd-prototype.patch`
  - 大小：12,745 B
  - SHA256：`6cb6744c62d26805d147b24535dd8c49ce080ae9e336acf0714f6f1ad7f02148`
  - manifest 记录：`artifacts/manifests/research-archive-manifest.json` item 110（`DEDUPLICATED`）
- 归档正式补丁：`docs/archive/research/java/ra136-adapt/experiments/java-font/impl/formal-hd.patch`（manifest item 39，SHA256 `c6e1c7543eaffb626eaadfae8658f5dca3488676efd1da8563b10eec697dea8d`）

### 2.1 patch 与 `v0.5.65` 的真实关系

`hd-prototype.patch` **不是针对 vanilla `v0.5.65` 制作的补丁**：

- 对 vanilla `v0.5.65` 执行 `git apply --check` 失败；
- 对 clean 分支 HEAD 执行正向检查失败；
- 对 `proto/src/src/port/libretro/nj_port_libretro.c` 反向 `git apply --reverse --check` 通过；
- `proto/src` 相对 `v0.5.65` 仅以下 4 个文件不同：
  - `CMakeLists.txt`
  - `src/midp/nj_lib_midlet.c`
  - `src/midp/nj_lib_rms.c`
  - `src/port/libretro/nj_port_libretro.c`

因此 patch 的真实 old-side base 是：

> `v0.5.65` + BB10/QNX 适配及原型修改 − 本 patch 的 HD 修改。

`proto/src` 是应用 patch 后的 post-image，不能直接等同于 vanilla `v0.5.65`。

## 3. 与最新正式分支的对应结论

比较目标：`$WORKTREES_ROOT/java-bb10-clean`，branch `bb10-clean`，HEAD `16221d753b63a95883bc1190f79a69f948594a97`。

- `hd-prototype.patch` 的 14 个 hunk 中，除实验诊断 `NJ_HD_PROTO_LOGICAL_PPM` 外，正式 HD 功能均已进入 clean 分支并被改进或重写：
  - HD 字段、几何缩放、`hd_front` 分配；
  - pointer 映射、`display_present` fallback；
  - 物理帧接收 `lr_display_hd`；
  - port `display_hd` / `render_scale` 注册；
  - 状态恢复、释放和 present 复制；
  - 相关实现见 `c22fe36f`（BB10/QNX runtime/build adaptation）。
- `NJ_HD_PROTO_LOGICAL_PPM` PPM dump 属于已废弃的实验诊断功能，clean 不保留；归档冻结/审查文档已明确正式版不得保留。
- prototype 在 XRGB8888/bpp=4 fallback 路径存在像素格式不一致缺陷：`hd_front` 按 `bpp` 分配，但 prototype 写入按 RGB565 2 bytes、部分清零按 2N 字节，而 state/present 复制按 `bpp`。clean 已改为支持 bpp=2/4 并按实际格式处理，修复该问题。
- `proto/src` 相对 `v0.5.65` 的其他三个文件修改（CMake option/QNX socket、MIDlet 帧预算、RMS 诊断）也均已在 clean 分支对应位置覆盖。
- D4 TTF coverage boost 已通过 `f825081e` 进入 clean 分支（涉及 `src/gfx/nj_font_ttf.c`、`src/gfx/nj_ttf.c`、`src/gfx/nj_ttf.h`），proto 快照中没有该实现；D4 与 HD patch 代码层正交，proto 快照不是最新源码基线。

## 4. 最终结论

**`REDUNDANT_AFTER_DOCUMENTATION`**

- 代码层面：`proto/src` 已冗余，没有需要继续提取或独立保留的有效源码实现。
- 文档层面：保留本处置说明、已有 `v0.5.65` 标签、归档 patch、manifest 及 `JAVA-FONT-HD-*` 研究报告，作为历史来源与审查证据。
- 后续正式源码唯一依据：
  - Java 正式仓库 `projects/java` 当前正式源码；
  - `$WORKTREES_ROOT/java-bb10-clean`（branch `bb10-clean`）开发分支。

## 5. 本轮备份与恢复验证

- 备份目录：`$BACKUP_ROOT/BB10-<external-backup>`
- NFS 来源：`$NFS_BACKUP_SOURCE`（`nfs4`）
- 归档：`ra136-adapt-experiments.tar`，96,675,840 B，SHA256 `f4a486795f53a53d0162b9e054ebde068192fb2655b6c84d30a5d346d1929745`
- 恢复演练：在 `/tmp` 解包并逐项比较 **1,646 个非保护文件 / 93,343,535 B**，文件 SHA256、权限、空目录全部一致，错误数 0；`sha256sum -c` 1,646/1,646 OK。
- 保护的 `ra136-adapt/experiments/java-font/impl/evidence/` 未进入该归档，也未在清理中移动、修改或删除，保留原位。
- 备份自身的 `SHA256SUMS` 校验通过；恢复方法见同目录 `SHA256SUMS` 与备份说明。

## 6. 本轮实际整理结果

- 已在备份校验和恢复演练通过后，物理删除 `ra136-adapt/experiments/java-font/proto/src/`（1,336 文件 / 36,553,687 B）。
- 已清理生成目录：`java-font/build/`（202 文件 / 31,451,516 B）、`java-font/proto/build/`（99 文件 / 16,384,368 B）。
- 已清理生成二进制和缓存：`tools/font_metrics`、`tools/libretro_harness`、`impl/tools/harness_impl`、`proto/tools_test_frontend`、`tools/__pycache__/`、`mrp-font/__pycache__/`。
- 已归档保留：
  - 原型构建/配置日志 `proto/build.log`、`proto/configure.log` → `docs/archive/research/java/ra136-adapt/experiments/java-font/proto/`
  - 历史 fixture `fixtures/system/nano_j2me/font.ttf` → `artifacts/archive/research/java/ra136-adapt/experiments/java-font/fixtures/system/nano_j2me/font.ttf`（SHA256 `57133c311b1d525394d759b99d71d102d7a3160fac4d1cc96ff77958babf72ca`）
- 保护的 `java-font/impl/evidence/` 保留原位，不纳入本轮物理清理。
- 本轮未执行 Git commit/tag/push，未修改正式源码仓库或保护区。

## 7. 历史研究报告与当前结论的边界

既有 `JAVA-FONT-HD-PREIMPLEMENTATION-AUDIT.md`、`JAVA-FONT-HD-DESIGN-FREEZE.md`、`JAVA-FONT-HD-IMPLEMENTATION-REPORT.md`、`JAVA-FONT-HD-STATIC-REVIEW.md` 等报告记录的是当时设计与实验事实，未重写；本文件记录后续源码对应审查、bpp=4 修复确认及最终处置结果。研究目录入口见 [`INDEX.md`](INDEX.md)。
