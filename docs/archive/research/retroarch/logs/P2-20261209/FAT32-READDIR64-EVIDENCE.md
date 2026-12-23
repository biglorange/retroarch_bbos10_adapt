# FAT32 + 32 位 readdir：readdir64 重建与验证证据（2026-12-09）

状态：**服务端验证 PASS；设备验证 PASS（2026-12-09，第三版前端）。**

设备结果：Q10 上直接浏览 FAT32 SD 卡 `ROMS/Mrp`(23)、`J2ME`(13)、`Java`(1)
正常列出，语言/GLUI 布局/字号正常。过程与两个插曲（配置路径、DPI）见
`device-verification-20261209.md`。

对象：BB10/Q10 上的 RetroArch 1.3.6.3-ES2 前端，以及 VMRP / nano_j2me 核心。

---

## 1. 问题回顾

- SD 卡挂载为 `dos (fat32)`；内置存储为 `qnx6`。
- 前端二进制导入 32 位 ABI 的 `readdir` / `stat` / `lseek` / `fopen`。
- `ROMS/Mrp`、`ROMS/J2ME`、`ROMS/Java` 这类目录中，条目位置（`d_offset`）
  超出 32 位 `dirent` ABI 的表示范围时，`readdir` 在 `.`/`..` 之后
  以 `EOVERFLOW` 结束，前端得到空目录 → 浏览器显示 “No Items”。
- 现行规避：内容放到 qnx6 `shared/misc/retroarch/content/`。

### 1.1 这是 RetroArch 被“限制成 32 位”造成的吗？不是

- 根因是**文件偏移宽度**，不是 CPU 位宽。QNX 默认不定义
  `_FILE_OFFSET_BITS`，于是 `__OFF_BITS__=32`：`off_t` 32 位，
  `readdir` 解析到 32 位 ABI 入口。**32 位程序完全可以用 64 位偏移**
  （本次修复就是这样做的），反过来说 64 位程序也可能踩 32 位接口。
- 因此这是**通用 ABI 坑**：任何没开 LFS 的 QNX 程序都会中招。
  实测本工作区里所有 ARM/QNX 二进制：

  ```
  readdir(32) = 97   readdir64 = 0   不使用 readdir = 394
  ```

  即“凡是要枚举目录的二进制，无一例外都是 32 位接口”，包括：
  - 旧 1.0.2 前端 `RetroArch-Cascades`（不是 1.3.6 引入的）；
  - `bbt/native/bbtunneld`（BB10 隧道守护进程）；
  - `q10_installer.bin`（设备安装器）；
  - `dosbox_libretro_qnx.so` 等第三方核心；
  - 我们的 VMRP / nano_j2me。
- 反例（说明“能修”且“不是 RA 特有”）：
  - 设备 `/base/bin/ls` 导入 `readdir64` —— QNX 系统工具是 LFS 编译的，
    所以**同一个目录 `ls` 能列、RA 不能列**，这正是最初定位时的对照；
  - 本仓库修复后产物导入 `readdir64`。
- 为什么先由 RA 暴露：它是**专门用来浏览 SD 卡大目录**的程序；
  安装器/隧道一般只列浅层或存档目录，簇很少落在 2 GiB 之后，属于“有坑但没踩到”。

## 2. 前端源码：找到了什么、缺什么

服务器上原本**没有**前端源码树，本次在 `/tmp/opencode/` 找到两份候选：

| 路径 | 内容 | 结论 |
|---|---|---|
| `/tmp/opencode/ra136-src` | `libretro/RetroArch` 官方 `v1.3.6`（commit `218d6f5`） | 不含 QNX 输入/视频驱动，不能直接用于 BB10 |
| `/tmp/opencode/ra136-shifty` | `ShiftyAxel/RetroArch` master 快照（commit `f6ebcebf`，2017-01-07） | 含 `pkg/qnx/bb10/.cproject`（BB10 工程）与 `input/drivers/qnx_input.c`、`gfx/drivers_context/bbqnx_ctx.c`；**本次构建基准** |

### 2.1 构建方式的硬证据

线上前端 `/tmp/opencode/ra_bin/RetroArch`（= BAR 里的 `native/RetroArch`，
1,841,654 B，未 strip）带 `.GCC.command.line` 段，记录了**原始完整编译命令**：

```text
-Wall -Wno-switch -Wno-parentheses -Wno-unused
-I.../target_10_3_1_995/qnx6/usr/include/freetype2
-I.../target-override/usr/include
-I.../libretro-common/include
-DHAVE_RPNG -DHAVE_LIBRETRODB -DHAVE_CHEEVOS -DHAVE_FREETYPE -DHAVE_NEON
-DHAVE_NULLINPUT -DWANT_MINIZ -DHAVE_OPENGL -DUSING_GL20 -D__STDC_CONSTANT_MACROS
-DHAVE_BB10 -DHAVE_EGL -DHAVE_RJPEG -DHAVE_RBMP -DHAVE_RTGA -DHAVE_DYLIB
-DHAVE_ALSA -DRARCH_INTERNAL -DHAVE_XMB -DHAVE_SHADERPIPELINE -DHAVE_MATERIALUI
-DHAVE_RGUI -DHAVE_MENU -DRARCH_MOBILE -DSINC_LOWER_QUALITY -DHAVE_FBO
-DHAVE_GRIFFIN -DHAVE_LANGEXTRA -D__LIBRETRO__ -DHAVE_DYNAMIC -DHAVE_ZLIB
-DHAVE_OPENGLES -DHAVE_OPENGLES2 -DHAVE_AL -DHAVE_THREADS -DHAVE_OVERLAY
-DHAVE_GLSL -DHAVE_NETWORKING -D_FORTIFY_SOURCE=2
-O2 -fstack-protector-strong -mfloat-abi=softfp -mfpu=vfpv3-d16 -mthumb
-mlittle-endian -nostdinc -fPIE -frecord-gcc-switches -marm -mcpu=cortex-a9
-mfpu=neon -std=gnu99
-isystem C:/bbndk/target_10_3_1_995/qnx6/usr/include
-isystem C:/bbndk/host_10_3_1_12/win32/x86/usr/lib/gcc/arm-unknown-nto-qnx8.0.0eabi/4.6.3/include
griffin/griffin.c            <- 单编译单元（HAVE_GRIFFIN）
```

要点：

- 原始构建是 **单个 TU**（`griffin/griffin.c` #include 其余全部 .c），
  GCC **4.6.3**，`-O2 -fPIE -mcpu=cortex-a9 -mfpu=neon`。
- 本机 NDK（`bb10-nanocoat/toolchain/bbndk`）恰好同时提供 4.6.3 与 4.8.3，
  本次用 `qcc -Vgcc_ntoarmv7le`（4.6.3）对齐。
- `.cproject` 里提交的 defines 比真实命令少了 `HAVE_CHEEVOS`、
  `HAVE_LIBRETRODB`、`HAVE_NETWORKING` 等 —— 说明作者本地改过工程但没提交。
  本次以**二进制里的命令行为准**。

### 2.2 与线上二进制的差异（重要）

对比 `/tmp/opencode/ra_bin/RetroArch` 与本次基线构建的导入符号表：

| 仅线上二进制有 | 仅本次基线有 |
|---|---|
| `_cmdname`、`navigator_event_get_syskey_key`、`system` | `getpid`、`readlink` |

`navigator_event_get_syskey_key` 是 BB10 navigator 硬件键（音量/电源侧键）
处理，公开仓库所有分支（master/staging/msr_temp/…）都**没有**这段代码，
`git log -S` 也搜不到。结论：

- **1.3.6.3-ES2 的确切源码树未公开**；`ShiftyAxel` master `f6ebceb`
  是最接近的可获得状态，差异集中在 BB10 navigator 硬件键与少量 libc 调用。
- 补充（2026-12-09 ChatGPT 复核后核实）：该符号由 BB10 系统库
  `libbps.so.3` 导出（NDK `nm -D` 确认；`libscreen`/`libpackageinfo`/`libc`
  都没有），所以**实现不在 RetroArch**，缺的是 `input/drivers/qnx_input.c`
  一类的**调用点**。
- 该差异与 readdir/off_t 无关，但不影响结论、影响发布：见 §7 风险。

## 3. 修复内容

### 3.1 编译参数（真正的修复）

QNX 头文件由 `_FILE_OFFSET_BITS` 推导 `__OFF_BITS__`
（`$QNX_TARGET/usr/include/sys/platform.h`）。32 位 ARM 上：

- 默认（未定义）→ `__OFF_BITS__=32` → `dirent.h` 里
  `readdir` 被 `__ALIAS64` 指向 **32 位 ABI 的 `readdir`**；
- `-D_FILE_OFFSET_BITS=64` → `__OFF_BITS__=64` → `__EXT_FUNCALIAS64`
  生效，`readdir` 声明直接 alias 到 **`readdir64`**，同时
  `stat→stat64`、`lseek→lseek64`、`fopen→fopen64`、`open→open64`。

所以**不需要**再手写 `-D__OFF_BITS__=64`（platform.h 会定义它，重复定义反而
有告警风险）；只要 `-D_FILE_OFFSET_BITS=64`。

### 3.2 两个构建使能补丁（与修复无关，仅让这份源码能在 QNX 头文件下编译）

`patches/retroarch-136-es2/0001-qnx-build-fixes.patch`：

1. `input/drivers/qnx_input.c`：`"../tasks/tasks_internal.h"` →
   `"../../tasks/tasks_internal.h"`（相对路径少一层，原样必编译失败）。
2. `libretro-common/formats/json/jsonsax.c`：QNX `<strings.h>` 把
   `index`/`rindex` 定义成宏，而 `json_sax_handlers` 有个成员叫 `index`，
   `handlers->index(...)` 被宏改写后报 “expected identifier”。补
   `#undef index` / `#undef rindex`（本文件不使用这两个函数）。

补丁不含任何行为改动；`git apply --check` 与重复 `patch` 均验证通过。

### 3.3 脚本

| 脚本 | 作用 |
|---|---|
| `scripts/build-retroarch-136.sh [off32\|off64\|both]` | 用第 2.1 节的原始参数重建前端；源码缺失时自动 clone `ShiftyAxel/RetroArch@f6ebceb` 并打补丁；输出到 `work/build/retroarch-136-<variant>/` |
| `scripts/check-offbits-abi.sh BEFORE AFTER` | 对比两个二进制的 `readdir/stat/lseek/open/fopen` 等入口用的是 32 位还是 `*64` 符号 |
| `scripts/build-cores-off64.sh [vmrp\|nano\|both]` | 只读 `bb10-mrp/` 源码，在 `work/build/` 内用 `-D_FILE_OFFSET_BITS=64` 重建两个核心（不写 `bb10-mrp/dist/`） |

## 4. 静态 ABI 验证

### 4.1 前端

```
$ scripts/check-offbits-abi.sh work/build/retroarch-136-off32/RetroArch \
                               work/build/retroarch-136-off64/RetroArch
api        before         after
readdir    readdir        readdir64
stat       stat           stat64
lseek      lseek          lseek64
open       open           open64
fopen      fopen          fopen64
== imported-symbol delta
   - fopen   + fopen64
   - lseek   + lseek64
   - open    + open64
   - readdir + readdir64
   - stat    + stat64
RESULT: PASS
```

- 导入符号表**只有这 5 处**变化；没有其他符号增删。
- 导出符号（25 个）与 `DT_NEEDED`（13 个库）在 off32/off64 之间**完全一致**，
  说明依赖与对外接口未变。
- 基线（off32）与线上二进制的导入表一致（差异即 §2.2 的版本漂移）。

| 构建 | 字节数 | SHA256 前 16 |
|---|---:|---|
| 线上 `native/RetroArch` | 1,841,654 | `82571bfd2157c3d3` |
| off32 基线 | 1,837,657 | `3e35a2d4159ebd57` |
| off64（修复） | 1,837,691 | `cf8c7d07312e26d0` |

可重复性：同一源码路径下重复构建得到**字节相同**的产物（上面两个 SHA256 在
两次独立构建中一致）。从不同目录构建时只有 `__FILE__` 路径字符串会变，
产物相差几十字节，代码不变。

### 4.2 目标侧头文件证据（armle-v7，同一份源码两种模式）

`tests/offbits-fuse/probe-offbits-abigen.sh` 用真实 NDK 编译并反汇编：

```
mode     call targets
off32    readdir->readdir  stat->stat  lseek->lseek  open->open  fopen->fopen
off64    readdir->readdir64 stat->stat64 lseek->lseek64 open->open64 fopen->fopen64

off32    probe_off_t_size=4  probe_off_bits=32  probe_dirent_size=24
off64    probe_off_t_size=8  probe_off_bits=64  probe_dirent_size=24
```

即：`off_t` 由 4 变 8 字节，且标准名全部落到 `*64` 入口。

### 4.3 核心（按同样方式评估/重建）

```
VMRP   306,639 B -> 311,279 B   readdir/stat/lseek/open/fopen -> *64   PASS
nano   2,895,899 B -> 2,895,881 B   readdir/stat/fstat/open/fopen/statvfs -> *64  PASS
```

- 两个核心都确实导入了 32 位 `readdir`：
  - VMRP：`fileLib.c::my_opendir/my_readdir` → `mr_findStart`（MRP 游戏列目录）；
  - nano：`nj_library.c`、`nj_lib_rms.c`（RecordStore 目录枚举）、
    `nj_port_android.c`（libretro 不编译）。
- 核心侧的暴露面只在“游戏自己枚举目录”时出现；前端浏览器不再需要核心参与。
- 重建已证明可行且 ABI 差异仅限 off_t 家族（VMRP 另有 `mmap→mmap64`
  与两处内联差异），**但本轮不部署核心**：核心是已验收的 RC 制品，
  改它属于额外回归面，且当前无法设备验证。

## 5. 行为复现（真实内核 + 真实 libc）

`tests/offbits-fuse/`：

- `fuse_bigoff.c`：FUSE 只读目录，8 个条目，可把 `d_off` cookie 设成任意值；
- `scan_dir.c`：与 `libretro-common/file/retro_dirent.c` + `lists/dir_list.c`
  同形的 `opendir()/while(readdir())` 扫描；
- 三种构建：`-m32`（等同线上 32 位 ABI）、`-m32 -D_FILE_OFFSET_BITS=64`
  （等同修复后）、`-m64`（参照）。

```
$ tests/offbits-fuse/run-offbits-test.sh
== pass control (cookies from 3)
   scan32     entries_real=8 errno=0  PASS
   scan32lfs  entries_real=8 errno=0  PASS
   scan64     entries_real=8 errno=0  PASS

== pass edge31 (cookies from 0x7ffffff0)
   scan32     entries_real=8 errno=0  PASS     <- 2^31-1 仍在有符号 32 位内
   scan32lfs  entries_real=8 errno=0  PASS
   scan64     entries_real=8 errno=0  PASS

== pass edge31p (cookies from 0x80000000)
   scan32     entries_real=0 errno=75 PASS     <- 2^31 起立刻 EOVERFLOW
   scan32lfs  entries_real=8 errno=0  PASS
   scan64     entries_real=8 errno=0  PASS

== pass bigoff (cookies from 0x200000000)
   scan32     entries_real=0 errno=75 PASS
   scan32lfs  entries_real=8 errno=0  PASS
   scan64     entries_real=8 errno=0  PASS
RESULT: PASS
```

`errno=75` = `EOVERFLOW`。32 位构建的原始输出只有：

```
  [01] ino=4294967295 off=1  .
  [02] ino=4294967295 off=2  ..
entries_total=2 entries_real=0 last_errno=75 (Value too large for defined data type)
```

这与设备上“`opendir` 成功、`readdir` 只回 `.`/`..`、浏览器 No Items”**同形**；
失败边界正好落在 `0x7fffffff → 0x80000000`，与“`off_t` 是有符号 32 位”一致
（此边界用例经 ChatGPT 复核后补测，记录见 `chatgpt-consult-20261209.md`）。

限制（复核后收紧的表述）：

- 这是 host glibc 上的**故障类别**等价复现（32 位 `dirent` 装不下目录 cookie
  → `EOVERFLOW`）；QNX 侧机制有 QNX 官方 Large File Support 文档支持
  （32 位 `dirent` 保留 `d_ino_hi`/`d_offset_hi`，libc 范围检查后返回
  `EOVERFLOW`），不只是从 Linux 类推。
- **仍未证实**：`fs-dos.so` 在 FAT32 上把 `d_offset` 编码成什么
  （卷内物理偏移 / 簇 cookie）。单目录受 64K 条目限制（约 2 MiB），
  所以“目录逻辑偏移溢出”物理上不可能，必须有更大范围的 cookie 才符合本结论。
  这一件只能靠设备实测补上（见 §7）。

### 5.1 这些目录是怎么写进 SD 卡的（用户补充，2026-12-09）

用户说明：`ROMS/Mrp`、`ROMS/J2ME`、`ROMS/Java` 这批内容**不是**用手机或在
PC 上正常拷卡，而是**通过命令直接写进手机 SD 卡**（shell/scp 一类路径，
即由设备上的 dosfs 驱动创建目录项）。

这条信息对归因的意义：

- 三个失败目录都是**后写入**的；而 `ROMS/FC` 等早期目录正常。若
  `d_offset` 是卷内位置类 cookie，**“写得越晚、簇越靠后”正好解释了
  “为什么恰好是这三个目录”**——与内容类型（MRP/Java）无关。
- 与既有观测自洽：失败目录子项 inode 约 247k–260k，量级像**簇号**而不是
  字节数。若 `d_offset ≈ 簇号 × 簇大小`，按 16–32 KiB 簇算约 3.8–7.6 GiB，
  远超 2 GiB（`0x80000000`），正好落在 32 位 `off_t` 溢出的区间。
  这是**量级一致性检查，不是证明**。

可证伪的预测（都能在设备上用只读或最小写入验证，均需授权）：

| 预测 | 操作 | 若成立的预期 |
|---|---|---|
| P1 位置相关 | 删掉一个失败目录后原样重拷（簇会重新分配） | 行为可能随重拷改变（恢复可浏览或换一种失败），但**不预设**会落到低处；不改变也不否定假设 |
| P2 卡尾必坏 | 把卡写到接近满，在末尾新建目录并拷几个文件 | *若*新目录的簇落在 2 GiB 之后（分配策略未公开，属不确定项），新目录也应 “No Items” |
| P3 量级 | 只读探针读失败目录的 64 位 `d_offset`/`d_ino` + `df`/簇大小 | `d_offset > 2^31`，`d_ino×簇大小` 同量级 |
| P4 对照 | 同批文件在另一个目录（新格式化卡或空闲区） | 若落到低偏移则可正常浏览；落在高位则同样失败——**只能说明位置相关，不保证成功** |

对结论的影响：

- **不改变修复**（`readdir64` 与目录位置无关，修好后任意偏移都能列）。
- **改变规避方案的可靠性表述**：把内容放 SD 卡任意目录都不可靠，
  只要簇落在 2 GiB 之后就会复发；qnx6 `content/` 仍是当前唯一稳定规避。
- 也说明为什么“迁到 qnx6 就好了”——不是权限或格式差异，而是 qnx6 上
  目录位置 cookie 不会超过 32 位。

### 5.2 “删掉看不到的文件再重新拷贝”能修好吗

结论：**可能碰巧好，但不是修复，也不可靠。**

- 触发条件与**目录数据簇在卷上的位置**有关；删掉重建会触发新的目录簇分配，
  但**分配到哪里不可预测**：BB10 `fs-dos.so` 的簇分配策略没有公开说明
  （文档只提到 FAT32 FSInfo 里有“下一个空闲簇”提示，以及 `fsi` 的几种模式，
  不能据此推出具体策略）。可能落回高位、也可能落到低位。
- 因此仅凭“删拷后暂时能看见了”，**不能证明根因消失**：可能是位置变了，
  也可能是目录簇链变了碰巧绕开。
- 即使这次好了，也没有任何机制保证下次写入不会再次触发。不能当交付方案。
- 若要验证位置假设，用下面更安全的做法，**不要先删原目录**：
  1. 新建一个空目录，把同一批文件拷进去，作为“位置变化”的对照
     （不预设它会分配到低处——FAT32 里**目录名顺序 ≠ 数据簇物理位置**）；
  2. 用 RA 浏览器看新目录能否列出；
  3. 用 `ls` 对照。
- 结果解读（注意每条能证明什么）：

| 结果 | 能说明什么 |
|---|---|
| 新目录 RA 正常、原目录仍空 | 支持“与目录分配位置/布局有关”，但**尚未**证明是 `d_offset` 越界 |
| 新旧目录都空 | **不能**据此否定偏移假设，需要测量 `d_offset` |
| 新旧目录都正常 | 本次没复现，**不能**证明问题已修复 |

- 更划算的第一步其实是**同一个目录上直接对比 `ls` 与 RA**：`ls` 用
  `readdir64`、RA 用 32 位 `readdir`，结果不同就进一步支持 ABI 方向。
  但要确认“是不是 `d_offset` 越界”，仍需测 64 位 `d_offset`，或确认旧接口
  确实拿到 `EOVERFLOW`（`readdir()` 返回 NULL 时 EOF 与错误必须用 `errno` 区分）。
- 长期稳定目前有两条现实路径：前端用 `readdir64` 重编（已完成服务端验证，
  待设备授权），或继续把内容放在 qnx6 `content/`。
  这不是理论上仅有的两种做法（也可以改文件系统侧或改目录枚举实现），
  只是当前最现实的两类。

## 6. 回归检查

- 前端 off32/off64 均编译、链接通过（单 TU libretro-common + cheevos + GL/EGL）。
- 导出符号、`DT_NEEDED`、`libretro` 相关编译宏未变；只多了
  `-D_FILE_OFFSET_BITS=64`。
- 核心只换了同一个 flag，未改源码、未改其他编译参数。
- 本轮**未改** `deploy-136.sh`、`build_cycle.sh`、`q10ctl` 等输出层脚本，
  因此未触发 `selfcheck.sh` 要求；实际操作中也未运行设备脚本。
- 未写设备、未重建 BAR、未替换核心、未改 `bb10-mrp/` 与 `bb10-nanocoat/`。

## 7. 风险与未验证项

1. **源码不是 1.3.6.3-ES2 原树**（§2.2）。线上二进制导入的
   `navigator_event_get_syskey_key` 由 BB10 系统库 `libbps.so.3` 提供
   （已用 NDK `nm -D` 确认），但**调用点在 RetroArch 源码里**，公开树没有，
   线上二进制也没有任何本地 `*syskey*` 函数（说明调用写在现有 qnx 输入代码里）。
   因此用它发布的 BAR 会**少这条硬件键事件处理**。上设备前必须确认
   音量/侧键、旋转/暂停行为，或补回该调用点。
2. **未做设备验证**：真实 FAT32 SD 上的大 `d_offset` 行为、以及
   `_FILE_OFFSET_BITS=64` 对视频/输入/音频驱动无副作用，都还没有实机证据。
3. **`fs-dos.so` 的 `d_offset` 编码未证实**：QNX 官方文档确认 32 位
   `readdir` 会 `EOVERFLOW`，但 FAT32 上 `d_offset` 是卷内物理位置还是簇 cookie
   没有公开说明。设备侧应先用探针实测失败目录的 64 位 `d_offset`/`d_ino`
   （探针设计见 `chatgpt-consult-20261209.md` 轮次 2），再决定是否需要别的处理。
4. 其他驱动（GL/EGL/ALSA/OpenAL）内部若也用了 `off_t` 结构体并且与系统库
   交换，理论上存在 ABI 不一致；本次符号表显示只影响 libc 入口，
   但只能在设备上确认。
5. 核心的 64 位重建已验证 ABI，但未做功能回归（尤其 nano 的 RecordStore 枚举）。
6. `telldir/seekdir/dircntl` 仍是 32 位 `long` 接口：全树**无**这三者调用，
   本程序不涉及；若后续代码引入目录位置保存，不能依赖它们。
7. `fseeko/ftello` 全树**不存在**；`file_stream.c` 的 `fseek/ftell` 分支被
   `HAVE_BUFFERED_IO` 包住且该宏未定义，实际走 `lseek()`（本构建即 `lseek64`），
   主路径是 64 位安全的。`movie.c`、`libretro-db/c_converter.c` 仍用
   `fseek/ftell`（`long` 32 位）——**改动前 `off_t` 本来就是 32 位，属既有局限、
   非本次回归**；仅影响 >2 GiB 的录像/数据库文件。

## 8. 部署/回滚（待授权，本轮不执行）

前置：先在设备上完成 §7.1 的按键确认，或补回 syskey 代码。

1. 构建：`scripts/build-retroarch-136.sh off64` → `work/build/retroarch-136-off64/RetroArch`
2. 用现有 RC BAR 复制一份，只替换 `native/RetroArch`，重新签名打包
   （**这一步属于“重建发布 BAR”，需要显式授权**）。
3. 安装前记录：`appworld`/`bar` 安装包 ID `com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas`。
4. 设备验证最小集：
   - SD 卡 `ROMS/Mrp`、`ROMS/J2ME`、`ROMS/Java` 直接浏览能列出文件；
   - 从 SD 卡启动一个 MRP、一个 JAR（中文名各一个）；
   - 视频/缩放、音频、按键、菜单与退出流程与当前 RC 一致。
5. 回滚：重新安装现有 RC BAR
   `dist/RetroArch-1_3_6_3-ES2-ra136-20261207.bar`
   （SHA256 `73a063e79286b79d2c7b430ec2b296126a328afb5a377124a06098221f3730c3`），
   配置无需回滚（本轮不改 `retroarch.cfg`）。

## 9. 复现命令

```sh
cd ra136-adapt
scripts/build-retroarch-136.sh both
scripts/check-offbits-abi.sh work/build/retroarch-136-off32/RetroArch \
                             work/build/retroarch-136-off64/RetroArch
tests/offbits-fuse/probe-offbits-abigen.sh
tests/offbits-fuse/run-offbits-test.sh
scripts/build-cores-off64.sh both        # 仅评估，不部署
```

原始日志在 `/tmp/opencode/`（offbits、offbits-abigen、相关 build.mk 日志），
仓库只保留结论与可复现脚本。

## 10. 外部复核（ChatGPT）

- `chatgpt-consult-20261209.md`：两轮问答 + 每轮本地核实结果。
  关键点：QNX 官方 Large File Support 文档确认 32 位 `readdir` 会
  `EOVERFLOW`（不是从 glibc 类推）；`-D_FILE_OFFSET_BITS=64` 是官方路径、
  不应手写 `__OFF_BITS__`；`fs-dos.so` 的 `d_offset` 编码仍未证实。
- 依其建议补测了 2^31 边界（`0x7ffffff0` 正常 / `0x80000000` 失败），
  并核实了 `navigator_event_get_syskey_key` 的来源（`libbps.so.3`）、
  `fseeko/ftello`、`telldir/seekdir` 的实际使用情况（见 §7.6/§7.7）。
- 结论未因复核而改变修复方向，但把“FAT32 失效原因”的表述收紧为
  **“libc 机制已证实 + fs-dos 编码未证实”**。
