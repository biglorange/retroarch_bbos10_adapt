# 前端源码溯源结论（2026-12-09）

状态：**已确认“公开源码 ≠ 发布产物”**。此前基于 `Lander-Emulation/RetroArch@master`
的移植路线前提不成立。本文件只记录结论与证据，不代表已修复。

---

## 1. 仓库身份

| 项 | 值 |
|---|---|
| 旧地址 | `https://github.com/ShiftyAxel/RetroArch` |
| 现地址 | `https://github.com/Lander-Emulation/RetroArch`（GitHub 301 跳转，同一仓库） |
| 性质 | `fork=true`，parent 为 `libretro/RetroArch` |
| 元数据 | `created_at 2017-01-07`，`pushed_at 2017-01-11` |
| refs 一致性 | 两个 URL 的 66 个 ref 逐字节一致 |

## 2. 关键发现：发布代码来自 PR #4389，不在 master

- PR：`libretro/RetroArch#4389 "Updated BB10/QNX Support"`，作者 `ProfLander`
  （即 ShiftyAxel / Lander-Emulation），**2017-01-09 合并**，
  merge commit `79bfcb19cef9a937dea337bc56dbf23a25bde2a2`，
  head `Lander-Emulation:qnx-bb10` = `a620e1f89ac64a6f5b2950c0aae10f8f478ca876`。
- 线上二进制里三处“master 没有”的特征，在 PR 树中逐一命中：

| 线上二进制特征 | PR #4389 中的位置 |
|---|---|
| 导入 `navigator_event_get_syskey_key` | `input/drivers/qnx_input.c:593` |
| 字符串 `%s/shared/misc/retroarch` | `frontend/drivers/platform_qnx.c:70` |
| 导入 `_cmdname` | `file_path_special.c:252` |

- `master`（`f6ebceb`）里这三样**都不存在**；`git log -S` 也查不到
  `shared/misc/retroarch` 曾出现在 `frontend/drivers/platform_qnx.c`。

## 3. 三个候选树的实际编译结果

编译参数取自线上 `native/RetroArch` 的 `.GCC.command.line`
（单 TU `griffin/griffin.c`、gcc 4.6.3、`-O2 -fPIE -mcpu=cortex-a9 -mfpu=neon`、
`-DWANT_MINIZ -DHAVE_ZLIB -DHAVE_EGL` 等），off32（不加 `_FILE_OFFSET_BITS`）：

| 候选 | 结果 |
|---|---|
| `master` f6ebceb（此前采用） | 编不过，需 2 处使能补丁（`qnx_input.c` include 少一层、`jsonsax.c` 的 QNX `index` 宏）；且缺第 2 节三项代码 |
| PR head `a620e1f` | 编不过：`gfx/drivers_context/qnx_ctx.c:329` 调 `video_monitor_get_fps(buf, size, buf_fps, size_fps)`，但该树中该函数已是 5 参数（首参 `video_frame_info_t`）→ 分支与自身 base 不自洽 |
| merge `79bfcb1` | 同一处错误，同样编不过 |

**结论（FACT）**：三个公开候选都无法用发布参数直接编出；作者本地树仍有未推送修改。
这与发布文章里“把改动整理成 commit 再提 PR”“Update 1½: ES2 编译配置被 ES3 覆盖后重做”
一致。

### 3.1 一次过程性错误（记录以免重犯）

中途两次“编译失败”是命令错误，不是源码问题：执行环境是 **zsh**，
`$DEF` 不加引号时 zsh **不做分词**，整串被当作一个参数，导致
`HAVE_ZLIB`/`HAVE_EGL` 未生效（表现为 `crc32_table` 重定义、`EGLint` 未知）。
改用 `sh -c` 后错误只剩上表那一处。**后续所有多参数编译命令必须用 `sh -c`
或显式数组，不能依赖 zsh 分词。**

## 4. 文章里此前被忽略的事实

- **首次运行会把核心文件解包到可写目录，表现为“卡在 space invader 图标约 30 秒”**
  （作者原话）。公开树中未找到对应代码，当前“内容加载卡死”排查未考虑这条路径。
- 发布有 **ES2 / ES3 两套构建配置**；作者明确说 ES2 的编译设置曾被 ES3 覆盖，
  导致图形驱动起不来。我们只按 ES2 一套参数验证。
- 作者当时计划中的事项（buildbot 兼容、Cascades UI）未完成，发布后工作停止。

## 5. 对既有工作的影响

- 设备已验证通过的部分仍是事实：`-D_FILE_OFFSET_BITS=64` 后 SD 卡
  `ROMS/Mrp`(23)/`J2ME`(13)/`Java`(1) 正常列出，语言/GLUI/字号正常。
- 但“公开树 + 自写 0002 补丁”**不能作为发布基础**：它不是发布源码，
  内容加载卡死很可能正源于缺失的那部分平台代码。
- 诊断版前端仍装在设备上（`1,841,977 B / cksum 631263602`），
  clean v3（`1,841,998 B / cksum 925758116`）与 RC 包均可回滚。

## 6. 决策（2026-12-09，用户）

1. **放弃把前端重构作为发布路径**；`readdir64` 成果作为**未发布实验**保留
   （代码、补丁、验证证据保留在仓库，不进发布制品）。
2. 改以 **PR #4389（`a620e1f` / merge `79bfcb1`）为基线**，补齐少量不自洽点，
   目标先把**构建做成可复现、可运行**，再谈功能与发布。
3. 在“源码→产物”对应关系被量化验证之前，不做新的设备安装。

## 7. 下一步（待执行，均离线）

1. 用符号表量化 PR 树与线上二进制的对应关系（同名符号数、同大小比例），
   作为“血统正确”的客观判据。
2. 逐个修掉 PR 树的不自洽点（目前只发现 `video_monitor_get_fps` 一处），
   每修一处记录原因，避免再次变成“猜着改”。
3. 复现构建：off32 与线上二进制对齐（大小/符号/字符串），再产 off64 版本。
4. 只有在构建可复现、符号匹配达标后，才讨论设备验证与发布。

## 8. 复现命令（只读）

```sh
# 取 PR head / merge 树
git init /tmp/opencode/ra-pr4389 && cd /tmp/opencode/ra-pr4389
git fetch --depth 1 https://github.com/libretro/RetroArch.git refs/pull/4389/head
git checkout FETCH_HEAD -- .

# 取合并提交
mkdir -p /tmp/opencode/ra-pr4389-merge && cd /tmp/opencode/ra-pr4389-merge
git init -q . && git fetch --depth 1 https://github.com/libretro/RetroArch.git \
  79bfcb19cef9a937dea337bc56dbf23a25bde2a2 && git checkout FETCH_HEAD -- .
```

---

## 9. 外部复核（ChatGPT，2026-12-09）与据此确定的计划

工具态：chatgpt_ask 仍 300 s 超时，由用户转贴全文。以下为采纳的结论。

### 9.1 基线选择

- **历史源码基线**：merge commit `79bfcb19cef9a937dea337bc56dbf23a25bde2a2`。
- **审计对象**：PR head `a620e1f89ac64a6f5b2950c0aae10f8f478ca876`。
- 审计时必须同时保留三个 SHA，不能混用：
  `P = a620e1f`、`M = 79bfcb19^1`、`B = merge-base(M, P)`。
- **不做 graft**：单 TU（`griffin.c`）下 `static` 可见性、宏顺序、头/实现版本
  互相耦合，把 BB10 文件贴到 `master` 会得到一个不对应任何历史状态的单 TU。
  若必须回移 master 的某个修复，按独立补丁处理并记录 upstream commit。

### 9.2 已知编译阻断与修复（独立补丁，逐条可追溯）

| 编号 | 问题 | 修复 |
|---|---|---|
| P01 | `qnx_input.c` 的 `../tasks/tasks_internal.h` 少一层 | 改为 `../../tasks/...`（PR 树已正确；master 需要） |
| P02 | QNX `<strings.h>` 的 `index(s,c)` 宏与 `json_sax_handlers::index` 冲突 | 局部 `#undef index/rindex`，不改成员名、不改系统头 |
| P03 | `gfx/drivers_context/qnx_ctx.c:329` 调 `video_monitor_get_fps` 少首参 | 传入回调已有的 `video_info`（最小一行） |
| P04 | 其他编译器明确报告的声明/调用不一致 | 查明 upstream 来源后再改，不猜 |

**P03 已用上游提交本地核实**：`libretro/RetroArch@f628472`
（2017-01-12 "Fix forgotten parameter of video_monitor_get_fps"）的改动就是
`video_monitor_get_fps(buf, ...)` → `video_monitor_get_fps(video_info, buf, ...)`，
与 P03 同形。不得用 `video_frame_info_t v = {0}` 之类占位绕过。

### 9.3 一次性 API 审计方法（替代“编一次报一个错”）

1. 取三个引用：`B = merge-base(79bfcb19^1, a620e1f)`、`P = a620e1f`、`M = 79bfcb19^1`。
2. 双向 diff：`git diff B..P`（PR 自己改了什么）与 `git diff B..M`（同期 master 改了什么）。
3. 对 diff 中出现的每个签名变化（参数个数/类型/顺序、返回类型、回调 typedef、
   结构体成员增删、函数变宏/内联），用 `git grep` 在 P 与 M 各盘一次调用点。
4. 诊断构建：保留原始参数，另加
   `-Werror=implicit-function-declaration -Werror=implicit-int -Werror=return-type
   -Werror=incompatible-pointer-types -Wstrict-prototypes -Wold-style-definition
   -fsyntax-only`，对**整个 `griffin.c`** 跑一遍（单 TU 才有意义）。
   注意：`-fsyntax-only` 通过 ≠ 能链接；ctags/cscope 只用于建立清单，
   类型检查交给编译器。

### 9.4 源码↔产物对应关系的门禁（证据权重）

不要只用“同名同大小符号占比”。采用分项证据表：

| 证据 | 权重 |
|---|---|
| `.GCC.command.line` 与宏集合一致 | 非常高 |
| BB10 特征导入符号（`navigator_event_get_syskey_key`/`_cmdname`/`system`） | 非常高 |
| 关键 QNX 函数反汇编（input 映射、ctx init、window title、路径构造、首启解包、核心加载） | 非常高 |
| 特征路径字符串（`%s/shared/misc/retroarch` 等） | 高 |
| 代码体积加权的大小匹配率 `Σsize(matched)/Σsize(comparable)` | 高 |
| 符号数量匹配率 | 中 |
| ELF section 大小 | 中 |
| 普通 UI 字符串 | 低–中 |

- 必须区分 global / local(static) / weak / 编译器生成符号 / undefined，
  undefined 不计入匹配率；`.isra/.constprop/.part` 保留原名，另做规范化名关联。
- **先自校准**：同一源码、同一工具链、同一参数构建两次，测出本地可复现的
  匹配率基准，再拿它与线上二进制比。没有自校准就不设绝对阈值。
- 原始命令行里 `-mthumb` 与 `-marm`、`-mfpu=vfpv3-d16` 与 `-mfpu=neon`
  同时出现，**后者覆盖前者**；必须保留原始参数顺序，不得重排/去重。

### 9.5 首次运行解包（provenance gap）

作者原文确认首启会把部分文件解包到可写目录并“卡在 space invader 约 30 秒”，
公开树中未找到实现。排查顺序（只读）：
1. `unzip -l` 原版 BAR，找压缩资源/内置核心/首启初始化文件/资源目录。
2. `strings` 找 extract/unzip/archive 及 `.zip/.dat/.db/.ttf` 等；
   重点看 `system` 这个导入的交叉引用（它也可能用于别处）。
3. 反汇编定位调用 `system` 的函数，看它拼的命令串与路径。
4. 首次运行后对比可写目录与包内文件（文件名 + SHA256），确认对应关系。
判定标准（全部满足才算确认）：包内有待提取文件、二进制含源/目标路径、
首启后目标目录出现、文件一致、存在“已提取”标记或幂等机制。
**当前定性**：首启解包缺失不能作为 content-load 挂死的首要解释（核心已 dlopen、
`retro_init` 已成功、挂起在 `DRIVER_INIT_ALL` 之后），但必须先解释这个缺口。

### 9.6 两套构建配置（严格分离）

| 配置 | 宏 | 用途 |
|---|---|---|
| `qnx-es2-reference` | 不定义 `_FILE_OFFSET_BITS=64` | 复现原版 |
| `qnx-es2-lfs64` | 定义 `_FILE_OFFSET_BITS=64` | FAT32/大文件增强实验（readdir64 成果） |

原版 `.GCC.command.line` 不含 `_FILE_OFFSET_BITS=64`，因此任何带该宏的产物
都不能表述为“复现原版”。两者共享基线与 P01–P04 修复，但产物、hash、符号表、
测试记录必须分开。

### 9.7 硬门禁（未通过前不安装设备）

源码固定且补丁可追溯 / 单 TU 编译链接成功 / 两次干净构建可重复或差异可解释 /
ELF 头段与 ABI 符合预期 / 动态依赖无非预期项 / BB10 特征导入符号得到解释 /
特征字符串得到解释 / BAR 资源与运行时目标路径对应 / 已审计调用点无未解决不一致 /
**与原版二进制的重大差异均已解释**。

## 10. 下一步（离线，按序）

1. 冻结证据：原版 BAR/ELF 的 sha256、ELF 头/段/符号/字符串/反汇编快照
   （`.symtab` 必须保留，原版未 strip）。
2. 固定 `79bfcb19` 到独立 worktree，记录 `git rev-parse HEAD` 与
   `git status --porcelain`；upstream 目录只读，修改只进 patches。
3. 打 P01–P04，完成完整单 TU 编译 + 链接；再用 9.3 的 syntax-only 诊断跑一遍
   找剩余不一致。
4. 用 9.4 的证据表把新构建与原版二进制比对；**先做两次构建自校准**。
5. 只有门禁全过，才讨论设备验证；`_FILE_OFFSET_BITS=64` 作为第二阶段独立配置。
