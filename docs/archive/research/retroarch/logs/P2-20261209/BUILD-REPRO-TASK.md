# 任务：让 BB10 RetroArch 1.3.6.3 的源码构建可复现（2026-12-09 起）

> 上下文压缩版。只保留本任务需要的信息。历史调查见
> `source-provenance-20261209.md`、`FAT32-READDIR64-EVIDENCE.md`。

## 目标

用公开可得的源码，复现出与线上 `native/RetroArch` 可解释、可重复的构建。
**不涉及**功能改进、设备安装、发布。

## 基线

| 项 | 值 |
|---|---|
| 源码基线 | `libretro/RetroArch` merge commit `79bfcb19cef9a937dea337bc56dbf23a25bde2a2`（2017-01-09，PR #4389） |
| PR 审计对象 | `a620e1f89ac64a6f5b2950c0aae10f8f478ca876`（`Lander-Emulation:qnx-bb10` head） |
| 原始产物 | `ra136-adapt/dist/RetroArch-1_3_6_3-ES2-ra136-20261207.bar` 内 `native/RetroArch`（1,841,654 B，未 strip） |
| 工具链 | `bb10-nanocoat/toolchain/bb10-env.sh`（NDK 10.3.1.995，qcc/gcc 4.6.3） |

原始编译参数取自线上二进制 `.GCC.command.line`：单 TU `griffin/griffin.c`、
`-O2 -fstack-protector-strong -mfloat-abi=softfp -mfpu=vfpv3-d16 -mthumb
-mlittle-endian -fPIE -frecord-gcc-switches -marm -mcpu=cortex-a9 -mfpu=neon
-std=gnu99`，宏集合见 §10 的复现脚本。**参数顺序不可重排**（`-mthumb`→`-marm`、
`-mfpu=vfpv3-d16`→`-mfpu=neon`，后者生效）。

## 已知阻断（独立补丁，逐条记录）

| 编号 | 位置 | 修复 | 状态 |
|---|---|---|---|
| P01 | `input/drivers/qnx_input.c` include 少一层 | `../../tasks/tasks_internal.h` | 不需要：79bfcb19 已含该 include |
| P02 | QNX `<strings.h>` 的 `index(s,c)` 宏撞 `json_sax_handlers::index` | 局部 `#undef index/rindex` | 不需要：该树无 `handlers->index` 用法 |
| P03 | `gfx/drivers_context/qnx_ctx.c:329` `video_monitor_get_fps` 少首参 | 传 `video_info`（上游 `f628472` 同形） | 已打（单行），编译 rc=0 |
| P04 | 其他编译器报告的声明/调用不一致 | 查明 upstream 后再改 | 待发现 |

## 硬约束

- upstream 目录只读；所有修改进 patches，编号固定。
- 不定义 `_FILE_OFFSET_BITS=64`（那是第二阶段 `qnx-es2-lfs64` 的事）。
- 多参数编译命令必须用 `sh -c`（执行环境是 zsh，`$VAR` 不分词）。
- 不 `rm -rf $VAR`；用字面路径或先校验。
- 未获授权：不 git commit/push、不装 BAR、不写设备。

## 门禁（全过才谈设备）

编译链接成功 / 两次干净构建可重复或差异可解释 / ELF 头段 ABI 符合 /
依赖无非预期项 / BB10 特征导入符号（`navigator_event_get_syskey_key`、
`_cmdname`、`system`）与特征字符串（`%s/shared/misc/retroarch`）得到解释 /
与原版二进制的重大差异均已解释。

## 进行中的步骤

1. 冻结原版证据（sha256、ELF 头/段/`.symtab`/字符串/反汇编）→ `/tmp/opencode/ra-baseline/`
2. `79bfcb19` 固定到独立目录，记录 `git rev-parse HEAD` + `git status --porcelain`
3. 打 P01–P04 → 单 TU 编译 + 链接 → syntax-only 审计
4. 证据表比对（先做两次构建自校准）

## 可重复性门禁：两次构建 sha256 不一致的根因（2026-12-09，已闭环）

结论：**不是代码/编译器非确定性，而是链接期 `.o` 路径被写进产物**。构建脚本无需改动。

证据（`/tmp/opencode/build-base-a` A、`build-base-b` B，同源 79bfcb19+P03、同参、同为 1,846,655 B）：

| 检查 | 结果 |
|---|---|
| `readelf -S` 节头表（32 节） | 完全一致 |
| 逐节 sha256（文件支撑节） | 只有 `.strtab` 不同 |
| 全文件 `cmp -l` | 仅 3 字节：0x1b660c/0x1b663b/0x1b666a，`'a'→'b'` |
| 四处 `.o`（griffin + 3 个 NEON） | 两边 sha256 完全相同 |
| `.GCC.command.line` / `.note.gnu.build-id` | A/B 相同 |

差异来源：`readelf -s` 中三个 `STT_FILE` 分别为
`/tmp/opencode/build-base-a/…neon.o` 与 `…build-base-b/…neon.o`。
三个 `.S` 目标自身无 FILE 符号，链接器按命令行上的 `.o` 路径合成 `STT_FILE`
（FACT：改名目录重链后符号随之改名；原版二进制同位置为 Windows 相对路径 `src\…o`）。

重链验证（仅链接，源码未动，`/tmp/opencode/relink-test/run.sh`）：

| 实验 | 结果 |
|---|---|
| 同一绝对路径连链两次 | 1,846,670 B，sha256 完全相同 → 同路径可复现 |
| 换第三目录名重链 | sha256 变化，`STT_FILE` 同步变为第三目录路径 → 假说可证伪且成立 |
| 相对路径（cwd 内 `./x.o`）重链 | 1,846,580 B，`STT_FILE` 为 `./x.o` |
| 与 A 比（仅路径长度 +15 B） | 只有 `.strtab`、`.symtab`（名字偏移）、`.note.gnu.build-id` 变化，其余节全部相同 |

规则（记录，暂不改脚本）：

- 可重复性门禁 = 同一 variant、同一固定产物目录重建两次，`sha256` 必须相等
  （脚本第 106 行 `$ROOT/work/build/retroarch-136-$_variant` 已满足）。
- 跨目录/跨机器的产物比对，除 `.strtab` 中三个 `STT_FILE` 路径及由名字偏移
  引起的 `.symtab`/`build-id` 变化外，其余必须逐字节相同。
- 与原版比对时，原版 `src\…o` 与本构建绝对路径的差异归入"已解释差异"，
  不属于代码差异。
- 构建脚本遗留风险（记录，暂不修）：第 115 行 `rm -rf "$_out"` 与
  "禁止 `rm -rf $VAR`" 规则冲突；第 120/140 行未加引号的多参数展开在 zsh
  下会分词错误，须经 `sh -c` 执行。

## 可重复性门禁：正式留档（2026-12-09）

用项目脚本原样运行（`SKIP_PATCHES=1 ... off32 --src /tmp/opencode/ra-base-79bfcb19`，
产物固定为 `ra136-adapt/work/build/retroarch-136-off32`）：

| 构建 | 大小 | sha256 |
|---|---:|---|
| #1 | 1,846,805 | `32679a573bdaed95b5fecb65b34ddc32c735df4eaab18ecbf94def9447073368` |
| #2 | 1,846,805 | `32679a573bdaed95b5fecb65b34ddc32c735df4eaab18ecbf94def9447073368` |
| #3（恢复性重建，见下） | 1,846,805 | `32679a573bdaed95b5fecb65b34ddc32c735df4eaab18ecbf94def9447073368` |

三次构建 `warning:`/`error:` 计数均为 0；`cmp` 逐字节相同。
性质：**same-environment repeatability（3/3）**——同源码状态、同工具链、同参数、
同固定路径；**不是**独立环境复现，也**不作**跨日期可重复声明。

与手工构建 A（`/tmp/opencode/build-base-a/RetroArch`，1,846,655 B）对比：相差 +150 B，
等于 3 个 NEON 目标路径名各长 50 字符；节级差异仅 `.strtab`、`.symtab`（名字偏移）、
`.note.gnu.build-id`。结论与上一节一致：**同路径可复现，跨路径差异仅为链接期路径名**。

## 证据表（原版 vs 门禁构建，2026-12-09）

生成脚本 `/tmp/opencode/evidence-table.sh`，输出 `/tmp/opencode/gate/evidence-table.md`。

节大小（字节，原版 → 门禁构建）：

| 节 | 原版 | 门禁 | 差 |
|---|---:|---:|---:|
| `.text` | 1,167,392 | 1,168,064 | +672 |
| `.rodata` | 392,644 | 394,572 | +1,928 |
| `.data` / `.bss` / `.ARM.attributes` | 6,588 / 360,496 / 53 | 相同 | 0 |
| `.GCC.command.line` | 1,367 | 1,592 | +225（仅路径拼写） |
| `.symtab` / `.strtab` | 127,984 / 105,342 | 128,352 / 105,805 | +368 / +463 |

符号集：定义函数原版 3152、门禁 3161，共有 3122，仅原版 30，仅门禁 39
（多为 `.isra`/`.constprop` 编号漂移，例如 `xmb_draw_items.isra.262.part.263` vs `.263`）。

加权复现率（权重 = 原版函数字节，仅共有符号）：

| 指标 | 结果 |
|---|---|
| 精确同尺寸 | 46.73% |
| ≤4 B | 49.78% |
| ≤8 B | 54.43% |
| ≤32 B | 86.62% |
| ≤128 B | 97.92% |
| 自校准：原版→原版 | 100.00% |
| 自校准：构建 A→门禁（纯路径差） | 100.00%（证明指标不受 `.strtab` 影响） |

偏差分布：154 个函数有尺寸差（占共有符号 4.9%），≥32 B 43 个、≥128 B 9 个、
≥512 B 0 个。最大者：`menu_animation_ctl` −300、`xmb_frame` +236、`gl_frame` +216、
`video_thread_loop` +212、`audio_driver_dsp_filter_init` +188、`menu_driver_ctl` −184。
所有 QNX 专有函数仍与原版逐字节同尺寸（上一节记录）。

已排除的解释（FACT）：

- 编译开关一致：`.GCC.command.line` 中 `-D/-f/-m/-O/-std` 共 65 项，两侧集合完全相同，
  差异只有 Windows/Linux 路径拼写与 `-nostdinc`/`-isystem` 表达方式。
- 编译器一致：两侧 `.comment` 均为 `GCC: (GNU) 4.6.3`，`qcc -V` 报 `4.6.3,gcc_ntoarmv7le`。
- 源码树一致：GitHub compare `a620e1f...79bfcb19` 文件差为 0（merge 树 == PR head 树）。
- 版本线一致：两侧字符串均含 `1.4.0`（"1.3.6.3-ES2" 是打包名，不是源码版本）。

未解释项（OPEN）：`.text`/`.rodata` 约 0.27% 的差异集中在通用 menu/video/audio 代码，
最可能来自原版构建所用源码快照与 `79bfcb19` 相差数个提交（或原版含未提交本地修改）。
`xmb_frame` 中原版 1 次、本构建 2 次 `bl string_is_equal`，说明内联/调用决策确有差异，
而非仅对齐填充。

状态：门禁“编译链接”PASS、“两次构建可重复”PASS、“与原版重大差异均已解释”**NOT VERIFIED**；
设备安装继续冻结。

## 原版差异机制证据 + 新的可重复性风险（2026-12-09 续）

### 1. 机制级证据：原版源码快照与 79bfcb19 不同（FACT）

对比两侧 `.rodata` 字符串集合（`strings -a -n 8`，原版 9176 条 / 本构建 9184 条）：

- 原版独有的菜单标签 `Aspect Ratio Index`：**79bfcb19 全树 0 命中**（`grep -r` 已确认），
  但原版二进制里存在。
- 本构建独有的 `Display History Tab`、`Display Import content Tab`、`Aspect ratio`
  等标签原版没有。
- 荷兰语条目也分叉：原版 `Geschatte Monitor Framerate` vs 本构建 `Beeldverhouding`。

结论：不是编译器/宿主机差异造成的代码形态变化，而是**不同源码修订**（菜单标签属于
编译期常量，无法由优化器生成或删除）。原版构建所用快照既缺少本树的若干新标签，
又含本树已被移除的旧标签。

### 2. Windows 宿主机实验不可行（记录）

ChatGPT 建议的“同树换宿主重编”依赖 Windows QCC 工具链；本机只有 Linux NDK
（`host_10_3_1_12/linux/x86`），无法执行。改用上面的字符串差分作为低成本判别，
已足以否证“同树不同宿主”假设（宿主机不会改变菜单标签常量集合）。

### 3. `__DATE__` 编译期常量（新风险，FACT）

源码三处使用 `__DATE__`（`retroarch.c:245`、`retroarch.c:1030`、
`menu/menu_displaylist.c:531`），产物 `.rodata` 中实际出现 `Dec  9 2026`。
因此**跨天重建必然不同**；当前两次构建 sha256 相同只说明同日内可重复。

处理选项（未实施，待定）：

- A. 参考构建固定日期：`-D__DATE__="\"Jan  9 2017\""`（GCC 4.6 可接受，但会进入
  `.GCC.command.line`，需在证据表中登记）。
- B. 明确记录“跨天仅日期字符串差异”，门禁按同一天内两次构建判定。

### 4. 结论更新

- “同树不同宿主/不同编译器”假设：**否证**（菜单标签常量集合不同）。
- “原版 = 邻近但不同的源码快照”：**机制级成立**；具体提交未定位。
- 参考构建（79bfcb19 + P03）的 same-environment repeatability 成立（2026-12-09，3/3）。

### 5. 假说的廉价反证（0 命中，2026-12-09）

`Aspect Ratio Index` 在以下范围全部 0 命中：

- 79bfcb19 全树文本 grep；
- 同树二进制安全 grep（覆盖生成文件/资源）；
- `ra136-adapt/patches/`、`ra136-adapt/dist/`（含 BAR/资源）。

该字符串只存在于原版二进制的 `.rodata`。编译期常量不可能由宿主/优化器生成，
因此“原版来自不同源码输入”成立；但仅证明输入分歧，不证明是某个更晚的上游提交
（仍可能是未提交本地修改或不同本地化输入）。

### 6. 日期策略：采用 Option B（记录，不改构建）

保留从原版恢复的 65 项开关不变（注入 `-D__DATE__` 会改写 `.GCC.command.line`，
污染编译器配置证据）。门禁定义为：同源码、同编译器与开关、同产物路径、**同一日历日**
两次构建必须字节相同；跨天差异登记为已知环境变化，不作跨天可重复声明。

### 7. ELF/ABI 与导入符号门禁（2026-12-09）：PASS

原版 vs 门禁构建（`/tmp/opencode/abi-gate.sh`）：

| 项 | 原版 | 门禁构建 | 判定 |
|---|---|---|---|
| ELF class / type | ELF32 / DYN | 同 | 一致 |
| Machine | ARM | 同 | 一致 |
| Entry point | 0x99f8 | 0x99f8 | 一致 |
| e_flags | 0x5000202（EABI5, soft-float） | 同 | 一致 |
| 程序头类型序列 | PHDR,INTERP,2×LOAD,DYNAMIC,NOTE,NOTE,GNU_RELRO | 同 | 一致 |
| INTERP | off/addr/size/flags 全同 | 同 | 一致 |
| NEEDED | 13 个（asound/bps/c/EGL/freetype/GLESv2/m/OpenAL/packageinfo/png16/screen/socket/z） | 同 | 一致 |
| 动态导入符号（UND） | 315 | 315 | 集合完全相同（双向差集为空） |
| `navigator_event_get_syskey_key` | 1 | 1 | 一致 |
| `_cmdname` | 1 | 1 | 一致 |
| `system` | 1 | 1 | 一致 |
| 特征字符串 `%s/shared/misc/retroarch` | 1 | 1 | 一致 |
| `.ARM.attributes` | 53 B, sha256 `d063454b0b2c311386b8a79366bd5b17225a295fe2f2dded875de0eefcae168e` | 同 | 字节相同 |

注意：ABI 通过只说明二进制兼容，**不代表源码同一性或历史来源一致**。

### 8. 门禁总状态（2026-12-09）

| 门禁 | 状态 |
|---|---|
| 编译/链接 | PASS |
| 自身可重复性（same-environment，2026-12-09，3/3） | PASS |
| 跨日期可重复性 | NOT CLAIMED（`__DATE__`，Option B；源码无 `__TIME__`） |
| 静态 ELF/架构/ABI 指纹 | PASS |
| 导入符号/特征符号 | PASS |
| 原版源码归属 | FAIL（基线树不含原版标签） |
| 原版快照定位 | OPEN |
| 设备安装 | 冻结 |

## 原版快照定位（2026-12-09，结论：定到时间窗，字节级不可达）

方法：用 `.rodata` 字符串与函数 ABI 形态作“版本探针”，无需重编（候选树重编失败，见 §4）。

### 1. 可用探针（全部实测）

| 探针 | 引入/移除提交 | 日期 | 原版 | 本构建 |
|---|---|---|---|---|
| `Menu wallpaper` | 4e037cbe68 引入 | 2017-01-07 16:10 | 有 | 有 |
| `bokeh` / `Bokeh` | c57ab8f37a 引入 | 2017-01-08 01:16 | 无 | 有 |
| `Display … Tab`（`Show Tab` 改名） | c6988fbda7 | 2017-01-08 01:23 | 无 | 有 |
| `Aspect Ratio Index` | 9080ba00a8 移除 | 2017-01-08 06:40 | 有（旧名） | 无 |
| `Estimated Monitor Framerate` | 106ab9b42b | 2017-01-08 06:42 | 无（旧译名） | 有 |
| `gfx_ctx_qnx_swap_buffers` 尺寸 | 6b3cc9068d “Pass video_info to swap_buffers” | 2017-01-09 13:59 | **4 B**（空实现） | 20 B |
| `video_monitor_get_fps` 首参 | 36fb6776b2 | 2017-01-09 14:42 | 旧签名（故 `/tmp` 树需 P03） | 新签名 |
| 版本号 `1.4.0` | bc31a7d1be | 2017-01-07 03:45 | 有 | 有 |

### 2. 结论：原版 master 基线在 2017-01-07 16:10 ≤ base < 2017-01-08 01:16

补充佐证（2026-12-09 新证据）：原版 RC BAR 的 manifest 写着
`Package-Issue-Date: 2017-01-07T23:10:34Z`，即原版 BAR 于 2017-01-07 23:10Z 打包，
落在上述窗口内，且当天 16:10 之后。

最可能的基线提交是 `f6ebcef`（2017-01-07 17:52，作者 fork `Lander-Emulation/RetroArch`
的 master 至今仍停在 `f6ebcef`），叠加作者当时尚未 rebase 的 `qnx-bb10` 分支。

这同时解释了全部“重大差异”：原始构建早于 2017-01-08 的菜单改名/Bokeh 提交和
2017-01-09 的 video 驱动 API 重构（settings 指针 → `video_info` 参数），故
`gl_frame`(+216)、`video_driver_frame`(+148)、`video_thread_loop`(+212)、
`menu_animation_ctl`(−300)、`xmb_frame`(+236) 等系统性偏移；而 QNX 驱动函数形态
保持不变（`swap_buffers` 4 B 空实现是直接证据）。

### 3. 为什么无法做到字节级复现

- PR 分支在合入前被 rebase（13 个提交全部改写为 2017-01-09 20:24–20:26），
  原 pre-rebase 提交已被 force-push 抹除；GitHub PR 事件/比较接口不再提供旧 SHA。
- 因此“2017-01-07 的 QNX 分支源码”在公开 refs 中不存在。

### 4. 候选树重编尝试（失败，记录原因）

尝试：`f6ebcef` 全树 + 从 `79bfcb19` 覆盖 PR 修改的 23 个文件 → 编译失败：

- `libretro-common/audio/dsp_filter.c` 缺失：该提交树中 `libretro-common` 是 gitlink，
  `git archive` 不含子模块内容；
- 接口错配：overlay 里的 `gfx/drivers_context/qnx_ctx.c` 是 rebase 后版本，使用
  `video_frame_info_t` 与 `gfx_ctx_qnx_swap_buffers/update_window_title` 新成员，
  而 `f6ebcef` 的 `gfx/drivers/gl.c`、`video_context_driver.h` 仍是旧接口。

即“新 QNX 文件 + 旧 master”在接口层不可拼接；要复现需旧分支源码，正好是已丢失的部分。

### 5. 状态

- 原版快照：**已定位到时间窗**（2017-01-07 16:10 – 2017-01-08 01:16），最可能 `f6ebcef`。
- 字节级等价：**NOT ACHIEVABLE**（公开 refs 不含 pre-rebase 分支源码）。
- 原版源码归属：由 FAIL 调整为 **ATTRIBUTED（时间窗证据）**，仍非 PROVEN。

## 靶向对照与收尾（2026-12-09，溯源阶段冻结）

### 1. 审计方法

不做候选提交暴力重编（已证明不可唯一恢复）。改为：对偏差最大的函数做
“调用目标多重集差分”（`bl` 目标、去掉 `.isra/.constprop/.part/.cold` 后缀后比较），
再用上游提交历史核对。脚本：`/tmp/opencode/audit-calls.sh`。

### 2. 逐函数归因结果

| 函数 | 尺寸 原版→本构建 | 调用集差异 | 归因 |
|---|---|---|---|
| `gfx_ctx_qnx_swap_buffers` | 4 → 20 | 无 | `6b3cc9068d`（01-09 13:59）加 `video_info` 参数 |
| `gfx_ctx_qnx_update_window_title` | 176 → 208 | 无 | `36fb6776b2`（01-09 14:42）`video_monitor_get_fps` 加首参 → 即 P03 |
| `audio_driver_dsp_filter_init` | 68 → 256 | 原版 `rarch_dsp_filter_new`；本构建 `retro_dsp_filter_new` 等 | `d3b818a16a`（11:22）移入 libretro-common、`03adb6fd3a`（11:41）改名 |
| `menu_driver_ctl` | 5932 → 5748 | 新增 `menu_shader_manager_free` | `78608f4c46`（01-09 02:28）起新建 `menu_shader_manager_*` |
| `gl_frame` | 3348 → 3564 | 完全相同 | 01-09 视频参数重构（`be2f921ee2`/`6b3cc9068d`/`c086a18ceb`） |
| `video_thread_loop` | 1824 → 2036 | 完全相同 | 同上 |
| `video_driver_frame` | 1008 → 1156 | 完全相同 | 同上 |
| `gl_renderchain_render` | 1612 → 1760 | 完全相同 | 同上 |
| `menu_animation_ctl` | 2556 → 2256 | 完全相同 | 01-08 菜单重构 |
| `xmb_frame` | 4924 → 5160 | 仅多 1 次 `string_is_equal` | 01-08 `menu_entries` 改动 |
| `menu_cbs_init_bind_left` | 2532 → 2668 | 新增 `msg_hash_to_str`、`string_is_equal` | 01-08 tab 标签改名 `c6988fbda7` |
| `menu_entries_get_title` | 176 → 176 | 无 | 完全一致 |

附带事实：`libretro-common` 在两侧皆为普通目录但内容不同（树 SHA `c79dd71e` @01-07
vs `44460091` @01-09），DSP 过滤器搬家即由此产生。

### 3. 范围限定（必须保留的措辞）

- 本表覆盖 **2 个 QNX 函数 + 9 个最大偏差函数 + 1 个零差异对照函数**
  （`menu_entries_get_title`，176 == 176），**不等于**全 ELF 指令级审计，也不代表
  所有函数、数据段、机器码无未解释差异。
- 表中的上游提交是 **plausible upstream correspondence**：解释“公开重建版与原版
  为何不同”，**不是** shipped binary 来源的证明；且 01-09 提交晚于推定时间窗。
- 明确否定项：未完成全 ELF 指令级审计；未证明两个二进制功能等价；
  reference build 的设备结果不得推广到 shipped binary。
- 因此定性限定为：**当前公开材料下无法建立原版精确来源与字节级复现**
  （不是绝对化的“历史上不可重建”）。

### 4. 冻结

溯源阶段在此冻结。参考构建身份、可声称/禁止声称条款、设备报告模板见
`reference-build-claims-20261209.md`。设备安装仍需单独授权。

补充（同日）：候选树重编尝试清空了 `work/build/retroarch-136-off32`，随后用
`79bfcb19 + P03` 在同一固定路径重建第三次，得到同样的
`32679a573bdaed95b5fecb65b34ddc32c735df4eaab18ecbf94def9447073368`
（1,846,805 B，0 warning/0 error），权威副本另存于 `/tmp/opencode/gate/RetroArch.1|2`。
