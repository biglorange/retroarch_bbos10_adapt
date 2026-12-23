# LFS64 Directory Compatibility Experiment（2026-12-10）

**状态：EXPERIMENTAL-LFS64-NOT-RELEASE —— 2026-12-10 已关闭（Scoped PASS）。**
关闭文档：`LFS64-EXPERIMENT-CLOSURE.md`。不是新基线，不是 RC，不得表述为“修复原版”。

目标：仅验证 FAT32 深层目录枚举问题能否通过 64 位 file-offset 接口
（`-D_FILE_OFFSET_BITS=64`）解决。参考构建与 RC 基线均保持冻结、不变。

## 1. 隔离

| 项 | 值 |
|---|---|
| 源码 | 独立 worktree `/tmp/opencode/lfs64-src`，detached HEAD `79bfcb19cef9a937dea337bc56dbf23a25bde2a2` + P03 |
| P03 | `/tmp/opencode/reference-freeze-20261209/P03.patch`，sha256 `f1bb1cb5823ac2b04b45be2f9dee01e9991f7293827d946d3130c505c83f9254` |
| 构建产物目录 | `/tmp/opencode/lfs64-exp/`（独立，不复用冻结目录） |
| 脚本内输出目录 | `ra136-adapt/work/build/retroarch-136-off64`（与 reference 的 `…-off32` 不同） |
| 包装脚本 | `/tmp/opencode/lfs64-build.sh`，sha256 `63782a0fe88840f69531b67dca5a652d609d068bb8ad5669ad7ec92b4301d3ff` |
| 标签文件 | `/tmp/opencode/lfs64-exp/LABEL.txt`（`EXPERIMENTAL-LFS64-NOT-RELEASE`） |

## 2. 构建身份

| 项 | 值 |
|---|---|
| ELF | `retroarch-lfs64-experimental.elf`，1,846,827 B，sha256 `6d939023d1413bbd0eb2ff24c5d3fb6ec6acd00dd6403e82617507509b898073` |
| BAR | `retroarch-lfs64-experimental.bar`，83,996,158 B，sha256 `86fa236ec5d96548c131a920b13cdf48d7dd8b37dc1079420051f778c95dadae` |
| BAR 内 ELF | 与上面 ELF 的 sha256 一致；包内权限 `0100555`；`blackberry-barchecker` rc=0 |
| 编译器 | `qcc -Vgcc_ntoarmv7le`，`4.6.3,gcc_ntoarmv7le` |
| 变量 | 仅新增 `-D_FILE_OFFSET_BITS=64`（见 ELF `.GCC.command.line`） |
| 日志 | `build.log` sha256 `fa2a355110df8172de5e58d2abeb596db52aab5601b79dffcdc901ce85d067a3`，0 warning / 0 error |
| BUILD-INFO | sha256 `21b3fadf76813badb840ad948226269a6cdb30ffbc40adca81d4b3204dd0f587` |

**已知记录缺陷（不影响本实验结论，但必须记录）**：`BUILD-INFO.txt` 的
`upstream_commit` 字段是构建脚本里的常量 `f6ebcef…`，**不是**本次实际源码
（`79bfcb19 + P03`）。reference 构建的 BUILD-INFO 同样存在该问题；以 worktree 的
`git rev-parse HEAD` + P03 哈希为准。脚本本轮不改。

## 3. 64 位接口生效证据

1. 编译期探针（`probe_off.c`，sha256 `3647251c…bbb0`，`sizeof(off_t)==8` 静态断言）：

   | 编译 | 结果 |
   |---|---|
   | 原开关（无 define） | **编译失败**：`size of array 'probe_offt' is negative` → `sizeof(off_t)=4` |
   | `-D_FILE_OFFSET_BITS=64` | **编译通过** → `sizeof(off_t)=8` |

2. 头文件机制：`$QNX_TARGET/usr/include/sys/platform.h:273-278` 按
   `_FILE_OFFSET_BITS == 64` 选择 64 位 off_t 路径。

3. 最终 ELF 动态导入符号差分（ref → lfs64，均为 315 个 UND）：

   | 新增 | 消失 |
   |---|---|
   | `readdir64`、`stat64`、`lseek64`、`fopen64`、`open64` | `readdir`、`stat`、`lseek`、`fopen`、`open` |

   即 off_t 相关 API 全部切换到 64 位符号，无同一族 32/64 混用
   （ELF 中不再导入 `readdir`/`stat`/`lseek`/`fopen`/`open` 的 32 位版本）。

4. ABI 备注：`ftell`（返回 `long`）与 `opendir`（`DIR*`，QNX 无 64 位别名）在两个
   构建中均保持原样；`ftell` 的 32 位限制是**参考构建既有的**，不是 LFS64 引入。
   源码中 `ftell` 使用点 13 处（`movie.c`、`libretro-common/streams/file_stream.c` 等），
   若后续做大文件场景需单独评估，不在本实验目标内。

5. 尺寸变化：1,846,805 B（reference）→ 1,846,827 B（+22 B），与 API 切换一致。

## 4. 冻结基线未改变（构建前后核对）

| 产物 | SHA256 |
|---|---|
| reference ELF | `32679a573bdaed95b5fecb65b34ddc32c735df4eaab18ecbf94def9447073368` |
| verification BAR | `adac68d0535e701a73e297054b6815933f0365cce19658f519ecffe244ee9636` |
| RC 基线 BAR | `73a063e79286b79d2c7b430ec2b296126a328afb5a377124a06098221f3730c3` |

## 5. 设备测试计划（未执行；安装需单独授权）

安装前须再次确认：Application-Id 相同（`gYADgMobTIqp-…`）→ 会**替换**当前 RC 应用；
需 RC BAR、配置与存档可回滚。

### A. 目标问题

| 检查 | 期望 |
|---|---|
| SD 根目录 | 原样正常 |
| `ROMS` | **13 个条目完整**（12 目录 + 1 个 `FZPingXYSJW.TTF` 文件），按名称集合比对 |
| `ROMS/Mrp` | 23 个条目完整 |
| `ROMS/Java/en` | 8 个文件完整 |
| 附加 | 文件名正确、无重复/截断、可进入/返回、可打开内容 |

通过条件：三处深度目录均正确枚举，按**完整名称集合**比对（SD 根 16 项、`ROMS` 13 项、`ROMS/Mrp` 23 项、`ROMS/Java/en` 8 项），不只比数量。

### B. 回归（复用已 PASS 样本）

启动/菜单、20 核枚举、`fceumm` 实载、MRP 3 个 PASS 样本、Java（AC + nano_j2me）、
音频、存档写入+读取+重载、输入与退出、两次应用重启。

### C. 稳定性

一次整机重启后：启动、内容加载、存档读取。

## 6. 结论边界

1. 深度目录 PASS 只能得出 `LFS64 directory fix verified`。
2. 回归全 PASS 只能得出 `LFS64 experiment: Scoped PASS`。
3. **不得**自动升级为新 baseline / RC；升级需另行走完整回归、可重复性、静态 ABI
   检查、证据归档与独立批准。

## 7. 当前状态

- 构建与静态验证：完成（构建成功、64 位接口生效、冻结基线未变）。
- BAR：已打包并通过本地核验，**未安装**。
- 设备：仍为 RC 基线；本轮未写设备。
- 归档：实验产物暂存 `/tmp/opencode/lfs64-exp/`，待设备阶段结束后统一归档。

## 8. 安装前门禁（2026-12-10，已完成）

1. **实验归档**

   | 项 | 值 |
   |---|---|
   | 本地归档 | `/tmp/opencode/ra-lfs64-experiment-20261210/`（artifacts/、evidence/、docs/） |
   | 清单 | `SHA256SUMS.txt`，16 个文件，sha256 `c9d78753db7e837c0bd8799ede343eee949ad7a1719acdb62dc908efd4707dbd` |
   | 异盘副本 | `$BACKUP_ROOT/ra-lfs64-experiment-20261210/`（NAS `$NFS_HOST`），`sha256sum -c` 全部 OK（数量见 `SHA256SUMS.txt`） |

2. **BUILD-INFO 元数据修正（仅实验包）**

   - 已确认 BAR 内**不含** BUILD-INFO（它是 sidecar 文件），因此 BAR 无需重打包，
     BAR SHA256 仍为 `86fa236e…dadae`，内部 ELF 仍为 `6d939023…8073`。
   - 新增 `BUILD-INFO.corrected.txt`（sha256 `050c4ab9…c4d`），写入真实源码身份：
     worktree `79bfcb19` + P03（patch sha256 `f1bb1cb5…254`），并注明原
     `upstream_commit` 是脚本常量、非源码身份。
   - 参考构建的 BUILD-INFO 错误标签**保持原样**，作为历史记录，不追溯修改。

3. **设备备份与回滚材料（含存档目录）**

   | 项 | 值 |
   |---|---|
   | 备份范围 | 整个 `shared/misc/retroarch`（排除 `logs/`、`ra-trace.log`）：含 `retroarch.cfg`、`content_history.lpl`、`config/`、`content/`、`saves/`、`system/`（含 `system/vmrp/`、`mythroad/`、`nano_j2me/`）、`states/`、`bios/`、`cheats/`、`database/`、`playlists/`、`remaps/`、`thumbnails/` 等 |
   | 备份文件 | `ra-backup-20261210.tar.gz`，820,422,089 B，sha256 `78e00fa21e12748008c94cd27f2a0fa72b495ad6d96b06e3355aff39a9c80e75` |
   | 条目覆盖 | 2,611 个 tar 条目；`saves/` 257、`system/` 48（其中 `system/vmrp/` 33）、`content/` 1,879、`states/` 1、`config/` 2 |
   | 本地 | `/tmp/opencode/device-backup-20261210/ra-backup-20261210.tar.gz` |
   | 异盘 | `$BACKUP_ROOT/device-backup-20261210/ra-backup-20261210.tar.gz`（NAS，sha256 与本地一致） |
   | 当前 RC 实装 | cksum `3321294276`，1,841,654 B，sha256 `82571bfd…` |
   | 回滚包 | `dist/RetroArch-1_3_6_3-ES2-ra136-20261207.bar`，`73a063e7…`（已验证可安装） |

   过程记录：先前两次“流式 tar 到主机”的备份在传输尾部被截断
   （`gzip -t` 通过但 `tar tf` 报 Unexpected EOF），已全部丢弃；最终备份改为
   **设备端生成完整 tar → 传输 → 主机 cksum 与设备 cksum 一致
   （`3109764640` / 928,655,360 B）→ 压缩并计算 SHA256**，并完成 tar 完整性校验。
   设备端临时 tar 已删除。

4. **独立枚举基线（设备原生 `/base/bin/ls`，已存原始列表）**

   | 目录 | 条目数 | 说明 |
   |---|---:|---|
   | SD 根 | 16 | 含 `System Volume Information` |
   | `ROMS` | 13 | **12 个子目录** + 1 个 `.TTF` 文件 |
   | `ROMS/Mrp` | 23 | 全部为目录 |
   | `ROMS/Java/en` | 8 | 文件 |

   原始文件名列表：`evidence/enum-sd-*.txt`（应用内枚举将逐名比对，不只比数量）。

5. 安装授权：**尚未获得**。设备仍运行 RC 基线，本轮除只读查询与备份外未写设备。

## 9. 安装与初始核验（2026-12-10 01:19）

| 项 | 结果 |
|---|---|
| 安装 | `result::success`，`actual_id::gYABgCVlRf6IPt9rEjoC-3ISxas`，`1.3.6.3` |
| 读回 ELF | 1,846,827 B，sha256 `6d939023d1413bbd0eb2ff24c5d3fb6ec6acd00dd6403e82617507509b898073` **== 实验 ELF** |
| 启动 | `-launchApp` → PID 56180857；`pidin` 进程存活 |
| 下一步 | FAT32 深层目录（名称集合比对）+ 回归测试；结果待填 |


### A 组结果：FAT32 深层目录（2026-12-10，PASS）

用户现场核对（Load Content 浏览 SD FAT32）：

| # | 检查 | 结果 |
|---|---|---|
| 1 | SD 根 / `ROMS` / `ROMS/Mrp` / `ROMS/Java/en` 条目数与基线一致 | PASS |
| 2 | `ROMS` 中可见 `FZPingXYSJW.TTF`（非只显示目录） | PASS |
| 3 | 深层目录无缺项/重复/乱码 | PASS |
| 4 | 进入/返回/再次进入一致 | PASS |
| 5 | 从 `ROMS/Java/en` 打开 `.jar` 并进入游戏 | PASS |

结论：三处深度目录全部逐名匹配 → **`LFS64 directory fix verified`（A 组 PASS）**。

### 观察项：Java 内容字体清晰度（OBSERVED，归属未定）

用户反馈：在验证构建中打开 Java 内容（XCB）时，游戏内字体比现有 1.0.2 版本更模糊；
已用 1.0.2 版本对照，确认差异存在。

- 现状：仅记录现象，**未归因**；渲染与 `off_t`/`readdir64` 无直接机制关联，
  需对照测试（同内容在 reference 构建 + 相同配置下是否同样模糊）才能判断是否与
  LFS64 相关。
- 不阻塞 A 组结论；列入后续回归观察项。

### B 组结果：回归（2026-12-10，PASS）

| # | 检查 | 结果 |
|---|---|---|
| 1 | Load Core 列出 20 个核心；`fceumm` 加载成功、无报错 | PASS |
| 2.1 | `0001._Raga_Sniper_EN_176x220.mrp` 进入、有声音、30 s 稳定 | PASS |
| 2.2 | `xingchenbian*.mrp` 进入、有声音、读取老存档成功 | PASS |
| 2.3 | `007_James_Bond.mrp` **仍然闪退**（与 reference 构建一致，内容特定） | PASS（预期一致） |
| 3 | `Assassins_Creed.jar` + `nano_j2me` 进入、有声音、退出回前端 | PASS |
| 4 | 游戏内存档可读取；MRP 核心不支持 save state；Java 支持 RA 保存/读取状态 | PASS（存档写入路径已验证读取成功） |
| 5 | 两次应用重启后菜单与核心列表正常 | PASS |

观察项（OBSERVED，归属未定）：

- Java 内容首次进入时 BGM 无声，需手动静音再取消后才出声；LFS64 与渲染/音频路径
  无直接机制关联，需在 reference 构建上对照同一内容才能判断是否既有行为。
- Java 内容字体清晰度低于 1.0.2 独立版本（见 A 组观察项）。

### C 组结果：整机重启复验（2026-12-10，PASS）

- 设备重启后打开 RetroArch：启动正常，核心列表 **20 个**。
- MRP（XCB）与 Java（XCB）均正常运行，存档读取正常。

## 10. 实验结论

| 项 | 结果 |
|---|---|
| A 目标：FAT32 深层目录 | **PASS**（SD 根 16 / `ROMS` 13 / `ROMS/Mrp` 23 / `ROMS/Java/en` 8，按名称集合比对） |
| B 回归 | **PASS**（20 核、`fceumm`、MRP 2/2 既有样本、Java、音频、存档读取、两次重启；`007` 仍为内容特定闪退） |
| C 稳定性 | **PASS**（整机重启后启动、内容、存档、20 核均正常） |
| 总体判定 | **`LFS64 experiment: Scoped PASS`** |

可声称（严格限定）：

> LFS64 directory fix verified on the tested Q10 configuration: FAT32 deep
> directories (`ROMS`, `ROMS/Mrp`, `ROMS/Java/en`) enumerate correctly with the
> experimental `-D_FILE_OFFSET_BITS=64` build, and the previously passing
> regression scope still passes. This is an experimental result for the ELF
> identified by SHA256 `6d939023d1413bbd0eb2ff24c5d3fb6ec6acd00dd6403e82617507509b898073`;
> it is not a new baseline, not a release candidate, and does not claim general
> large-file support (`ftell()` remains the 32-bit interface).

禁止声称：新基线 / RC / 正式发布；完整 LFS64 大文件支持；原版二进制行为改变。

未决观察项（OBSERVED，均未归因于 LFS64）：

1. Java 内容内字体清晰度低于 1.0.2 独立版本（需 reference 构建同内容对照）；
2. Java 内容首次进入 BGM 无声，需静音开关一次（需 reference 构建对照）。

安装后状态：设备当前运行实验构建（读回 SHA256 `6d939023…8073`）；
回滚包为 RC BAR `73a063e7…`，回滚后应读回 `82571bfd…`。
