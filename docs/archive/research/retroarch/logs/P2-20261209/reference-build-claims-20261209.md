# 参考构建身份与可声称口径（2026-12-09）

用途：把“公开可重建的参考构建”和“2017-01 原版二进制”作为**两个不同对象**固定下来，
避免把前者的 PASS 误读成后者的 PASS。设备验证结论只能归属于实际安装的那个二进制。

来源证据与逐函数归因见 `BUILD-REPRO-TASK.md`（同目录）。

## 1. 两个对象

| 项 | Shipped original | Public reference rebuild |
|---|---|---|
| 文件 | `/tmp/opencode/ra-baseline/RetroArch.orig` | `ra136-adapt/work/build/retroarch-136-off32/RetroArch`（副本 `/tmp/opencode/gate/RetroArch.1|2`） |
| 大小 | 1,841,654 B | 1,846,805 B |
| SHA256 | `82571bfd2157c3d3f09a02b77d8fe139e7dc4894bed3112260c5cf0381ced94c` | `32679a573bdaed95b5fecb65b34ddc32c735df4eaab18ecbf94def9447073368` |
| 源码来源 | 不可得：2017-01-07 16:10 – 01-08 01:16 之间的 master 基线 + 作者 pre-rebase `qnx-bb10` 分支（已被 force-push 抹除） | `libretro/RetroArch` merge `79bfcb19cef9a937dea337bc56dbf23a25bde2a2` + P03 单行补丁 |
| 与对方关系 | — | **非字节相同**；差异已按上游提交逐项归因（见任务日志） |

原版时间窗证据：含 `Menu wallpaper`（01-07 16:10 引入）、缺 `bokeh`（01-08 01:16）、
缺 `Display … Tab`（01-08 01:23）、含 `Aspect Ratio Index`（01-08 06:40 移除）、
含旧荷兰语 `Geschatte Monitor Framerate`、`gfx_ctx_qnx_swap_buffers` 为 4 B 空实现
（01-09 13:59 才加 `video_info` 参数）、调用 `rarch_dsp_filter_new`
（01-09 11:41 才改名 `retro_dsp_*`）。

## 2. 参考构建清单（可复现输入）

| 项 | 值 |
|---|---|
| 源码提交 | `79bfcb19cef9a937dea337bc56dbf23a25bde2a2`（PR #4389 merge） |
| 补丁 | P03：`gfx/drivers_context/qnx_ctx.c:328`，`video_monitor_get_fps(buf, …)` → `video_monitor_get_fps(video_info, buf, …)`（上游 `f628472` 同形） |
| 工具链 | `qcc -Vgcc_ntoarmv7le`，`qcc -V` = `4.6.3,gcc_ntoarmv7le`；NDK `10.3.1.995` / host `10.3.1.12` |
| 预定义 | 从原版 `.GCC.command.line` 恢复的 65 项 `-D/-f/-m/-O/-std` 开关，本构建与原版**集合完全相同** |
| 构建脚本 | `scripts/build-retroarch-136.sh off32 --src /tmp/opencode/ra-base-79bfcb19`（`SKIP_PATCHES=1`） |
| 固定输出路径 | `ra136-adapt/work/build/retroarch-136-off32` |
| 单 TU | `griffin/griffin.c` + 3 个 NEON 汇编目标 |
| 链接库 | `-lbps -lpackageinfo -lsocket -lasound -lOpenAL -lpng -lc -lz -lscreen -lEGL -lGLESv2 -lfreetype -lm` |

## 3. 静态验证结果（static ELF/architecture/ABI fingerprint checks，仅对上面的 SHA256 有效）

| 项 | 结果 |
|---|---|
| ELF 头 | ELF32、DYN、ARM、entry `0x99f8`、`e_flags 0x5000202`（EABI5, soft-float），与原版一致 |
| 程序头 | PHDR, INTERP, 2×LOAD, DYNAMIC, NOTE, NOTE, GNU_RELRO，与原版一致 |
| NEEDED | 13 个库，与原版完全相同 |
| 未定义符号 | 315 个，与原版**集合完全相同**（双向差集为空） |
| BB10 特征 | `navigator_event_get_syskey_key`、`_cmdname`、`system`、`%s/shared/misc/retroarch` 均存在 |
| `.ARM.attributes` | 53 B，与原版字节相同（`d063454b0b2c311386b8a79366bd5b17225a295fe2f2dded875de0eefcae168e`） |
| 可重复性 | 2026-12-09 同一源码状态、同一工具链、同参数、同一固定输出路径连续三次构建，产物逐字节相同（3/3，1,846,805 B，同一 SHA256）；属 **same-environment repeatability**，非独立环境复现 |

可重复性边界：

- 跨输出路径：仅 `.strtab` 中 3 个 `STT_FILE` 路径名、`.symtab`（名字偏移）、
  `.note.gnu.build-id` 不同，其余节逐字节相同。
- 跨天：源码使用 `__DATE__`（`retroarch.c:245`、`:1030`、
  `menu/menu_displaylist.c:531`），**跨天重建必然不同**；按 Option B 不作跨天可重复声明。

## 4. 与原版的已知差异（机制已归因，但范围有限）

- 审计范围：仅 **2 个 QNX 函数 + 9 个最大偏差函数 + 1 个零差异对照函数**
  （`menu_entries_get_title`，176 == 176），**不等于**全 ELF 指令级审计，
  也不代表所有函数、数据段、机器码无未解释差异。
- 表中的上游提交属于 **plausible upstream correspondence（合理的上游对应）**：
  它们解释“公开重建版与原版为何不同”，**不是** shipped binary 来源的证明；
  且 01-09 的提交晚于原版时间窗（01-07 16:10 – 01-08 01:16）。
- 明确否定项：
  - 未完成全 ELF 指令级审计；
  - 未证明两个二进制功能等价；
  - reference build 的任何设备结果**不得**推广到 shipped binary。

## 5. 可声称 / 禁止声称

允许（英文定稿）：

> Publicly reconstructable RetroArch 1.4.0-era BB10 reference build. Repeatable under
> the documented source revision, P03 patch, toolchain, build flags and fixed build
> path: three consecutive builds on 2026-12-09 produced byte-identical artifacts (3/3).
> Cross-date reproducibility has not been established. Passes the recorded static
> ELF/architecture/ABI fingerprint checks and has an identical undefined-symbol set
> (315/315) against the stated comparator; this is a static fingerprint comparison,
> not proof of full ABI compatibility or runtime equivalence. The artifact is not
> byte-identical to the January 2017 shipped binary. The pre-rebase source snapshot is
> unavailable in public references; therefore the shipped binary's exact source
> provenance and byte-for-byte reconstruction cannot currently be established from
> public materials.

允许（中文）：

> 公开可重建的 RetroArch 1.4.0 系 BB10 参考构建。在已记录的源码修订、P03 补丁、
> 工具链、编译开关与固定构建路径下可重复：2026-12-09 连续三次构建产物逐字节相同
> （3/3）；**跨日期可重复性未建立**。通过已记录的静态 ELF/架构/ABI 指纹检查，且与
> 所述对照对象的未定义符号集合完全相同（315/315）；该比较是静态指纹比对，**不**
> 等于完整 ABI 兼容或运行时等价。该产物与 2017-01 的原版二进制非字节相同；其
> pre-rebase 源码快照在公开引用中不可得，因此原版的精确源码归属与字节级复现目前
> 无法由公开材料建立。

禁止声称：

- 复现了原版二进制 / 与原版二进制等价；
- 恢复了原版源码快照或其精确提交；
- 原版来源已 PROVEN；
- 用“UND 集合相同”等同于完整 ABI 或运行时等价；
- 已完成全 ELF 指令级审计 / 已证明两个二进制功能等价；
- reference build 的设备 PASS 可推广到 shipped binary。

## 6. 设备验证：安装前最小材料与报告要求

设备基线：Q10、OS 10.3.3.3216、SR 10.3.3.2137。

| 必需项目 | 内容 |
|---|---|
| 产物身份 | BAR 完整 SHA256、内部 ELF SHA256、文件大小 |
| 构建身份 | 完整源码 revision、P03、工具链、参数、环境记录 |
| 回滚方案 | 已验证的旧版安装包、卸载/恢复步骤、配置与存档备份 |
| 安装前检查 | 设备型号、BB10 OS/SR、剩余空间、目标路径 |
| 安装后核验 | 从设备实际安装路径读回 ELF 并重算 SHA256 |
| 运行证据 | 测试步骤、配置与资源版本、权限记录、原始日志与崩溃信息 |
| 结果归属 | 每份设备报告记录实际安装的 ELF SHA256 |

设备验证状态（2026-12-09）：参考构建（实装 SHA256 `32679a57…`）已完成安装与
第 1–5 层验证，结论为 **Scoped PASS**（范围见 `device-preflight-20261209.md` 第 9 节：
核心仅枚举 20 个并实际加载 `fceumm`；存档仅验证读取；内容 4/5 MRP + Java 样本通过）。
该结论**仅**适用于实装 SHA256 对应的参考构建，不适用于 2017-01 原版二进制。

安装所用的 BAR 为**未签名 verification-only 测试包**，不得作为正式签名发布包引用。

回滚状态（2026-12-09 22:44）：设备已装回 RC BAR，读回 ELF
`82571bfd2157c3d3f09a02b77d8fe139e7dc4894bed3112260c5cf0381ced94c`
（1,841,654 B，等于原版），应用可启动。回滚只证明“恢复了指定 RC 产物”，
不改变原版历史溯源结论。

已知限制归属：FAT32 深层目录与 `007_James_Bond.mrp` 仅由**参考构建**测出；
未用 RC 二进制复测，不得表述为原版 RC 的已确认缺陷。

强制条款：

1. 必须记录**实际安装/运行的 ELF SHA256**（以及大小）；**不得**用 BAR 的 SHA256
   代替运行 ELF 的身份确认。
2. 该 SHA256 必须在**所有部署脚本执行完毕、文件权限修复完成之后**读取。
3. 必须原文写入：

   > Device test results apply exclusively to the tested public reference rebuild
   > identified by the recorded SHA256. They do not validate the original January 2017
   > shipped binary, its provenance, or its runtime behavior.

4. 报告分三章：**静态检查** / **设备运行结果** / **历史溯源结论**，互不合并。
5. 任何回滚目标（RC BAR）与本次参考构建必须分列，不得混用结论。

## 7. 未决与风险

- 原版精确快照：仅在“公开材料下不可建立”的意义上关闭；若日后获得作者本地副本，
  可重启溯源。
- `__DATE__` 未固定（源码 3 处；已确认**无** `__TIME__` 使用）：跨日期构建可能改变
  产物；这不影响 2026-12-09 已取得的三次构建证据。
- `work/build/retroarch-136-off32` 可被脚本清空；权威副本另存 `/tmp/opencode/gate/`。
- 文档尚未提交；审计可追溯性依赖 `audit-manifest-20261209.md` 中的文件哈希与
  git 状态快照。
