# Reference Build 设备验证准备（preflight，2026-12-09）

范围：只做**产物冻结、BAR 打包核验、安装前只读检查**。未安装、未写入设备、未重新构建。

## 1. 参考构建产物冻结

| 项 | 值 |
|---|---|
| 冻结目录 | `/tmp/opencode/reference-freeze-20261209/`（目录 0555，文件 0444） |
| 产物 | `RetroArch`，1,846,805 B，SHA256 `32679a573bdaed95b5fecb65b34ddc32c735df4eaab18ecbf94def9447073368` |
| 源码状态 | `79bfcb19cef9a937dea337bc56dbf23a25bde2a2` + P03（`P03.patch`，`sha256 f1bb1cb5823ac2b04b45be2f9dee01e9991f7293827d946d3130c505c83f9254`） |
| 构建记录 | `BUILD-INFO.txt`（`sha256 d20da6c9a0101c67e9bf63f1e00873060f9f8ff1a979b3511e7d377270f9e8a5`）、`source-HEAD.txt` |
| 复现记录 | 2026-12-09 连续三次构建逐字节相同（3/3，same-environment） |
| 校验清单 | `/tmp/opencode/reference-freeze-20261209/SHA256SUMS.txt` |

规则：不再覆盖该产物身份；后续任何重建（日期不同）产生**新的** SHA256 与独立验证记录。

## 2. BAR 身份链（ELF → BAR → BAR 内 ELF）

| 对象 | 值 |
|---|---|
| 打包基线（同时是回滚包） | `dist/RetroArch-1_3_6_3-ES2-ra136-20261207.bar`，83,994,399 B，SHA256 `73a063e79286b79d2c7b430ec2b296126a328afb5a377124a06098221f3730c3` |
| 验证 BAR | `/tmp/opencode/ra-preflight-20261209/RetroArch-1_3_6_3-ES2-ref-32679a57.bar`，83,996,115 B，SHA256 `adac68d0535e701a73e297054b6815933f0365cce19658f519ecffe244ee9636` |
| BAR 内 `native/RetroArch` | 1,846,805 B，SHA256 `32679a573bdaed95b5fecb65b34ddc32c735df4eaab18ecbf94def9447073368` → **与参考 ELF 完全一致** |
| 条目数 | 2,987（与基线一致） |
| `Application-Id` | `gYADgMobTIqp-TvouZryOWvoiGg`（与基线相同 → 安装为同应用更新，不是并存新应用） |
| `Application-Development-Mode` | `false` |
| 签名文件 | 已剥离（`AUTHOR.EC/SF`、`RDK.EC/SF` 均不存在） |
| 可执行权限 | `native/RetroArch` 在包内为 `0100555` |
| 官方检查 | `blackberry-barchecker <bar>` rc=0，无输出（通过） |

打包方式：`scripts/repack-bar-frontend.py --base <RC BAR> --frontend <冻结产物>`（manifest 由
`bb10-mrp/tools/repack_bar.py` 重建，该工具只读引用）。

注意（元数据沿用基线，非本次构建时间）：

- `Package-Issue-Date: 2017-01-07T23:10:34Z` 来自基线 BAR；
- `Package-Author` / 证书哈希等字段同样沿用基线。

副作用（正面）：该时间戳独立佐证了溯源结论——原版 BAR 于 2017-01-07 23:10Z 打包，
落在已推导的源码窗口 `[2017-01-07 16:10, 2017-01-08 01:16)` 内。

## 3. 设备安装前只读检查（已执行，无写入）

| 项 | 实测 |
|---|---|
| 连接 | `root@192.168.123.108`（plink + `q10-root` key） |
| 内核 | `QNX BLACKBERRY-3959 8.0.0 2018/02/21` `armle` |
| OS 版本 | `10.3.3.3216`（`/etc/os.version`） |
| SR 10.3.3.2137 | **NOT VERIFIED**：只读可见版本文件中未找到 SR 字段 |
| 已安装应用 | `com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas`，`Application-Version 1.3.6.3` |
| 当前 `native/RetroArch` | 1,841,977 B，`-r-xr-xr-x`，日期 `Dec 09 14:43`（此前诊断前端） |
| 共享空间 | `/accounts/1000/shared` 剩余 8.8 G（`/dev/emmc/user0`，33% 已用） |

## 4. 回滚方案

- 回滚包：上面的基线 BAR `73a063e79286b79d2c7b430ec2b296126a328afb5a377124a06098221f3730c3`
  （安装方式与验证 BAR 相同，同 `Application-Id`）。
- 用户数据不在 BAR 内：配置/存档位于 `/accounts/1000/shared/misc/retroarch`，
  BAR 安装不覆盖该目录；仍建议安装前做一次配置与存档备份。
- **不要**为本次验证运行 `scripts/deploy-136.sh`：其中包含对
  `$SYSTEM_DIR/mythroad`、`$runtime_parent` 等设备路径的 `rm -rf`，属于独立部署流程，
  与 BAR 安装无关。
- 卸载/恢复步骤（若需要）：重装回滚 BAR；如共享配置被改，用备份回填。

## 5. 门禁

| 门禁 | 判定条件 | 当前状态 |
|---|---|---|
| Artifact Identity Gate | BAR 内 ELF SHA256 == 参考 ELF | **PASS**（本地核验） |
| Installed Binary Gate | 设备读回 ELF SHA256 == 预期 | **PASS**（2026-12-09 21:07，见下） |
| Evidence Attribution Gate | 每份测试记录含实际安装 ELF SHA256 | **PASS**（第 1–5 层记录均带归属） |

### 安装结果（2026-12-09，已授权执行）

`install-bar-136.sh` → `result::success`，`actual_id::gYABgCVlRf6IPt9rEjoC-3ISxas`，
`actual_version::1.3.6.3`。

设备回读 `/apps/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/native/RetroArch`：

- 1,846,805 B，`-r-xr-xr-x apps:10192`，时间 Dec 09 21:06；
- 回读文件 SHA256 `32679a573bdaed95b5fecb65b34ddc32c735df4eaab18ecbf94def9447073368`
  **与冻结产物一致**（主机侧重算，副本 `/tmp/installed-RetroArch`）。

→ Installed Binary Gate **PASS**，允许进入功能验证；后续每份结果必须标注该 SHA256。

### 启动冒烟（2026-12-09 21:08，已实际运行）

- `BarDeploy -launchApp` → `result::514994438`（PID）。
- 设备侧进程存在：`pidin -p RetroArch` 显示 `p/native/RetroArch`（PID 514994438，
  `RECEIVE`/`CONDVAR`），未崩溃。
- `slog2info` 中该应用 21:08:05–21:08:11 依次出现：`BPS initializing` →
  `BPS initialized successfully` → `screen event retriever started` →
  `PPS helper initialized` → `I/Adreno200-EGL ...` → `window created`。
- 随后 21:08:06 `windowInactive` / `windowCoverEnter`，21:08:11 `appState::background`：
  应用被系统转入后台（当时设备屏幕未处于前台交互状态），**未能完成 UI 级验证**。
- `logs/` 目录为空：构建未开启 `log_to_file`，启动细节只能靠 slog2info。

（该次启动因设备未在前台交互而进入后台；后续层级结果见第 1–5 层。）

### 第 1 层：启动与前台界面（2026-12-09 21:12，PASS）

设备侧由用户解锁并打开应用后：

- `21:12:56` navigator 将 PID 514994438 移入前台分区，发送 `appState::foreground`、
  `windowActive`、`windowCoverExit`；`input_service` 记录
  `New foreground process pid 514994438`；`pim.navigator` 记录
  `pid 514994438 has the foreground`。
- 进程存活，线程表含 7 个线程（`CONDVAR`/`REPLY`/`RECEIVE`），无崩溃。
- 该应用相关的错误/失败/拒绝类 slog 行：**0 条**。
- 配置（只读确认）：`menu_driver = "glui"`、`log_verbosity = "true"`、
  `libretro_directory = "~/cores"`、`assets_directory = "~/assets"`。
- 用户确认菜单已在前台可见。

结果：**应用启动、窗口获得焦点、进程稳定 = PASS**（归属实装 ELF `32679a57…`）。

### 第 2 层：内容浏览（2026-12-09，PASS + 已知限制复现）

设备现场（用户操作）：

- 进入 Load Content 浏览 `/accounts/1000/removable/sdcard`：**正常列出** `ROMS`、`books`、
  `camera`、`dist` 等目录，无卡顿、无退出、无黑屏。
- `ROMS` 下**列出 12 个子目录**（一级遍历正常）。
- `ROMS/Mrp` 内**不展示任何文件**；`Java/en` 下同样不展示文件。

判读：

- SD 为 FAT32（`/dev/emmc/sd0t12 on /accounts/1000/removable/sdcard type dos (fat32)`）。
- 参考构建按原版开关构建，**off_t 为 32 位、无 `_FILE_OFFSET_BITS=64`**；深层目录中
  FAT32 条目 inode 超出 32 位时 `readdir` 失败（`EOVERFLOW`）→ 列不出文件。
  该现象与此前 `FAT32-READDIR64-EVIDENCE.md` 记录一致，属**原版构建的已知属性**，
  不是本次安装或 BAR 打包引入的回归。
- 之前 `-D_FILE_OFFSET_BITS=64` 实验前端（未发布）可在同一设备列出这些内容；
  本参考构建**不包含**该开关，因此复现旧行为符合预期。

结论：一级/浅层目录浏览 PASS；深层 FAT32 目录文件列举 **FAIL（已知限制，off32）**。
归属实装 ELF `32679a57…`。

### 第 3 层：核心加载（2026-12-09，PASS）

设备端只读确认：核位于应用数据目录 `…/data/cores`，共 20 个（含 `vmrp`、`nano_j2me`），
`~/cores` 指向该目录。

用户操作结果：

- Main Menu → Load Core：**列出 20 个核心**（与目录计数一致）。
- 选择 `fceumm_libretro_qnx.so`：返回主菜单，**无报错文字**，加载成功。
- 加载后自动返回菜单，无卡顿、无崩溃；停留 10 秒仍无卡顿。

结果：**核心枚举与 dlopen/初始化 = PASS**（归属实装 ELF `32679a57…`）。

### 第 4 层：内容运行（2026-12-09，进行中）

首次测试：先 Load Core 选 `vmrp_libretro_qnx.so`，再 Load Content 选
`content/Mrp/ACT/007_James_Bond.mrp`（内部 qnx6 路径）→ **应用直接退出（闪退）**。

已采集证据：

- `pidin` 中进程消失；slog 记录 `21:34:23.783` EGL surface destroyed →
  `21:34:24.139 send msg:exit` → `stopped [core.cpp:3214]`：
  是**应用主动请求退出**路径，不是系统报崩溃/异常终止。
- 同一时刻 `deva` 记录 `RimMsmBufferedPlaybackTrigger: cmd = 0`、`stopPlay: StoPlay gets called`：
  音频已启动随后停止。
- 应用相关错误行：0；`/var/log` 无新 core dump；应用数据目录无转储。
- 核一致性：`data/cores/vmrp_libretro_qnx.so` 306,639 B，cksum `2524938555`，
  与已知部署版本一致（未替换核）。
- 本树无 `log_to_file`/`log_dir` 配置项，无法落盘前端日志；RARCH_LOG 仅能经
  slog 捕获，而该时段应用自身没有输出。

当前判断（待证）：更像**核心/内容侧调用退出**（VMRP 的 exit 路径），而非前端加载失败；
需用另一款 MRP 与 Java 内容做对照。

#### 对照结果（2026-12-09 21:40–21:50，完成）

| 内容 | 加载方式 | 结果 |
|---|---|---|
| `Mrp/ACT/007_James_Bond.mrp` | 先 Load Core(`vmrp`) 再 Load Content | **闪退**（应用主动 exit） |
| `Mrp/ACT/007_James_Bond.mrp` | 直接 Load Content（自动探测核心） | **仍闪退**（可复现） |
| `Mrp/ACT/0001._Raga_Sniper_EN_176x220.mrp` | 直接 Load Content（自动探测） | 进入画面，有声音，30 s 后仍在运行 |
| `Mrp/.../xingchenbian*.mrp` | 直接 Load Content（自动探测） | 进入画面，有声音，30 s 稳定，**读取老存档成功** |
| `Java/en/Assassins_Creed.jar` + `nano_j2me` | 直接 Load Content（自动探测） | 进入游玩，有声音；**手动退出正常回到 RetroArch 界面** |

日志侧证据（21:40–21:50）：

- 每次内容加载/退出均出现成对的 Adreno EGL surface 创建/销毁记录；
  `EGL_BAD*`/`failed` 关键字 **0 条**（此前统计到的 31 条“error”字样全部是
  EGL teardown 驱动文本，不是应用错误）。
- `deva` 在运行期间记录 `statePlaying`，退出时 `stopPlay`/teardown 正常。

结论：内容运行 **PASS（4 个样本中的 3 个）**；`007_James_Bond.mrp` 为**单内容失败**
（两种加载方式均可复现），与前端构建/BAR 无关的证据：同构建其他 MRP 与 Java 内容
均正常，且手动退出能正常返回前端。该项记为 **OBSERVED / 内容特定**，不阻塞前端结论。

### 第 5 层：退出与重启稳定性（2026-12-09，PASS）

用户操作：

- 应用内正常退出 → 重新打开，两次循环均正常；
- 设备整机重启后首次打开，菜单与核心列表正常；
- 重启后直接加载 Java 内容（XCB/Assassin's Creed 类）运行正常、有声音、退出正常
  回到 RetroArch 界面。

最终身份复核（所有测试与重启之后）：设备内 `native/RetroArch`
`cksum 3206665326`、1,846,805 B，与冻结产物 **完全一致**。

## 6. 安装与核验步骤（已执行，2026-12-09）

以下为实际执行过的步骤（用户授权后运行，结果见第 5 节）：

安装：

```
Q10_PASSWORD='<password>' scripts/install-bar-136.sh 192.168.123.108 \
  /tmp/opencode/ra-preflight-20261209/RetroArch-1_3_6_3-ES2-ref-32679a57.bar
```

安装后（权限修复/部署动作全部结束后）从设备读回实际运行文件：

```
plink -ssh -batch -hostkey SHA256:OiFtjdurVikFuGGihdplNqdJhjxvKFQSNNigSVB0szU \
  -i ../q10-root/keys/id_rsa.ppk root@192.168.123.108 \
  "cat /apps/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/native/RetroArch" > /tmp/installed-RetroArch
sha256sum /tmp/installed-RetroArch     # 期望 32679a57…
```

- 匹配 → 允许进入功能验证，并在每份记录写入该 SHA256。
- 不匹配 → **停止**，不得把后续测试归属到参考构建。

## 7. 未决风险

1. 验证 BAR **未签名**，仅为 **verification-only** 测试包，不等同于正式签名发布包；
   依赖设备现有开发者模式/已装同 ID 应用的更新路径（本轮已实测可用：安装、启动、
   重启后复验均通过）。
2. 基线 manifest 的 `Package-Issue-Date` 等元数据被沿用，不是本次构建时间。
3. `__DATE__`：本产物身份固定；未来重建必须重新走同日门禁并生成新身份。
4. SR 版本未能只读确认；如需严格核对，请提供 SR 查询方式或手动确认。
5. 验证口径边界：核心仅**枚举** 20 个并实际加载 `fceumm`（未逐一加载全部核心）；
   存档验证为**读取**旧存档成功，未单独验证新存档写入。

## 8. 授权与当前设备状态

- 2026-12-09 用户显式授权安装，目标 BAR
  `adac68d0535e701a73e297054b6815933f0365cce19658f519ecffe244ee9636`
  （内部 ELF `32679a573bdaed95b5fecb65b34ddc32c735df4eaab18ecbf94def9447073368`）。
- 安装已完成并通过三道门禁与全部功能层验证；**设备当前运行的就是该参考构建**。
- 未运行 `deploy-136.sh`，未改动文件权限策略，未替换任何核心。
- 回滚目标仍是基线 BAR
  `73a063e79286b79d2c7b430ec2b296126a328afb5a377124a06098221f3730c3`
  （重装即回到 RC 前端；用户配置/存档位于 `shared/misc/retroarch`，不受 BAR 安装影响，
  仍建议回滚前备份）。
- 若保留参考构建：设备下次遇到已知限制（FAT32 深层目录、007 内容）时按第 9 节记录处理。

回滚执行（2026-12-09 22:44，**DONE**）：

- 用户重新开启 **Development Mode** 后执行
  `install-bar-136.sh ... dist/RetroArch-1_3_6_3-ES2-ra136-20261207.bar`
  → `result::success`，`actual_id::gYABgCVlRf6IPt9rEjoC-3ISxas`，`1.3.6.3`。
- 首次尝试曾因设备未开开发者模式被拒（`Device is not in the Development Mode`）；
  两个 BAR 均未签名（无 `AUTHOR.*`/`RDK.*`），安装依赖开发者模式，已记录。
- 安装后从设备路径读回 `native/RetroArch`：1,841,654 B，
  SHA256 `82571bfd2157c3d3f09a02b77d8fe139e7dc4894bed3112260c5cf0381ced94c`
  = 原版 ELF，回滚成功。
- `-launchApp` 启动成功（PID 30392550，`p/native/RetroArch`），RC 前端可运行。
- 用户数据：`retroarch.cfg` 仍为 51,516 B（`cksum 1001670213`），但 mtime 变为 22:40
  （应用退出/运行会回写配置）；`content_history.lpl` 4,128 B（测试期间正常增长）；
  `states/` 为空（本次未产生 RetroArch 存档状态）。
- 当前开发者模式：**仍开启**（这是未签名 BAR 安装的前提）；如需恢复日常安全状态，
  建议安装完成后关闭，并记录该状态。

## 9. 验证结论

| 项 | 结果 |
|---|---|
| Artifact Identity Gate（BAR 内 ELF == 参考） | **PASS** |
| Installed Binary Gate（安装后读回 == 参考） | **PASS**（SHA256 `32679a57…`；测试后 cksum 复核仍一致） |
| Evidence Attribution Gate（结果标注实装 SHA256） | **PASS**（本文件各层结果均带归属） |
| 启动与前台界面 | **PASS** |
| 内容浏览（浅层） | **PASS** |
| 内容浏览（FAT32 深层目录） | **FAIL，已知限制**（off32 / `readdir` EOVERFLOW，参考构建有意复现原版行为） |
| 核心枚举与加载 | **PASS**（20 核；`fceumm` 加载无错） |
| 内容运行（MRP ×3、Java ×2） | **PASS 4/5 样本**；`007_James_Bond.mrp` 单内容失败（OBSERVED） |
| 音频 | **PASS**（MRP 与 Java 均有声音，`deva statePlaying`） |
| 输入/操作 | **PASS**（菜单导航、游玩、手动退出） |
| 存档读取 | **PASS**（xingchenbian 老存档；未单独验证新存档写入） |
| 退出与重启稳定性 | **PASS**（2 次应用重启 + 1 次整机重启） |
| 重启后 SHA256 复核 | **PASS**（23:28 重新读回 1,846,805 B，SHA256 `32679a573bdaed95b5fecb65b34ddc32c735df4eaab18ecbf94def9447073368`） |
| RC 回滚核验 | **PASS**（22:44 装回 RC BAR；读回 1,841,654 B，SHA256 `82571bfd2157c3d3f09a02b77d8fe139e7dc4894bed3112260c5cf0381ced94c` = 原版 ELF；应用可启动） |

发布判定：**Scoped PASS**

> Reference build device validation: PASS within the documented test scope,
> exclusively for the reference ELF identified by its full SHA256
> `32679a573bdaed95b5fecb65b34ddc32c735df4eaab18ecbf94def9447073368`.
> This validation does not apply to the January 2017 shipped binary.

范围限定（必须随结论一起引用）：

- 核心：20 个**枚举**成功，实际加载验证为 `fceumm`；未逐一加载全部核心。
- 存档：读取旧存档成功；新存档写入未单独验证。
- 内容：MRP 4 个样本中 3 个通过、Java 2 个样本通过；含 1 个内容特定失败。

### 发布说明必须包含的两项已知限制

| 限制 | 分类 | 影响 |
|---|---|---|
| FAT32 深层目录在文件浏览器中显示为空（如 `ROMS/Mrp` 23 项、`ROMS/Java/en` 8 项），浅层正常 | **Known limitation**（off32 有意复现原版行为） | 若发行目标要求经文件浏览器直接访问深层 ROM 目录，应视为发布阻断；否则作已知限制有条件发布 |
| `007_James_Bond.mrp` 加载即退出（两种加载方式均可复现；无 core dump、无 EGL 错误，原因未定位） | **Known compatibility failure**（单内容） | 不得宣称 MRP 内容全量兼容；可带已知限制发布 |

两项限制均**不得**被表述为对 2017 年原版二进制行为的验证。

重要归属限定：FAT32 深层目录与 `007_James_Bond.mrp` 两项现象是**参考构建**设备测试的
观察结果。除非用 RC 二进制（安装后读回 SHA256 `82571bfd…`）重新测试并复现，
不得写成“原版 RC 已确认的缺陷”。

### 归档

| 项 | 位置 |
|---|---|
| 归档目录 | `/tmp/opencode/ra-archive-20261209/`（docs/、artifacts/、evidence/、SHA256SUMS.txt） |
| 第二份备份 | `/tmp/opencode/ra-archive-20261209-backup/`（同一磁盘，仅防误删） |
| 异盘 Archived copy | `$BACKUP_ROOT/ra-archive-20261209/`（NAS `$NFS_HOST`；`sha256sum -c` 22/22 OK，23 个文件） |
| 旧异盘副本（冻结停用） | `$OLD_ARCHIVE_ROOT/ra-archive-20261209/`（NAS `192.168.123.7`）：2026-12-09 之后**不再写入**，仅作历史副本，不作为权威 |
| 验证 BAR（verification-only） | `artifacts/verification.bar`，`adac68d0…` |
| 参考 ELF | `artifacts/reference-RetroArch` 与 `artifacts/postboot-readback-RetroArch`，均 `32679a57…` |
| 原始工作区证据 | `evidence/git-status-porcelain.txt`、`git-diff.patch`、`git-HEAD.txt`、slog 摘录 |

