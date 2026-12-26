# Q10 原生截图可行性与截图性能优化维护报告（2026-12-26）

> 独立维护任务报告；项目保持 `PROJECT-CLOSED / MAINTENANCE-ONLY`，不创建 M13，不修改 M11 正式基线/历史证据，未 push/tag。当前权威状态见 [`../../../PROJECT-STATE.md`](../../../PROJECT-STATE.md)。Q10 真机操作仅在当前任务明确授权范围内进行；未自动打开游戏、未触发/处理系统 `Allow` 弹窗、未安装/覆盖 BAR。

## 1. 任务范围与状态

目标：核查 Q10 自定义原生 ELF 执行失败的实际原因及 root 是否可解决；比较原生实现、旧 Python+PPM 实现与优化后实现，按实测决定最终实现；将截图设备端像素转换移出，优先直接传原始像素并在 Host 转换/PNG 编码；完成正确性、失败路径、真机性能、清理、文档与独立复核。

实现与真机验证状态：**`PASS — RAW RGBA STREAMING + HOST PNG IMPLEMENTED; Q10 CORRECTNESS/PERFORMANCE/CLEANUP VERIFIED`**。最终生产实现为 `tools/deploy/q10ctl` 1.4（无设备文件写入、无自定义 ELF、无 PathTrust 变更）：设备端仅用现有系统 Python 3.2 + `ctypes` 调用 `libscreen` 读取显示，直接流式输出原始 RGBA stride 缓冲；Host 校验、裁掉行 padding、RGBA→RGB 并 PNG 编码；`meta.json` 记录设备/Host/传输分阶段耗时。原生 `.so` 可行但需上传临时文件 + 运行时 PathTrust 标记，性能无显著优势，未用于生产。Q10 真机、临时文件清理、PathTrust 重启清除与最终归档校验已完成；独立只读审查结论 `ACCEPTED WITH NOTES`（唯一 SHOULD_FIX 为报告审查记录占位，已填实；无代码 MUST_FIX，见 §8）。

## 2. 原生 ELF/shared-library 执行可行性与 PathTrust 实证

### 2.1 失败原因

- 根因是 QNX **PathTrust**：在可写路径（`/accounts/...`、`/dev/shmem`、`/tmp`、`/var/tmp`、`/apps/.../native*`）放置/编译的自定义或复制 ELF 直接执行均返回 `Operation not permitted`；`root` UID 不绕过。
- `/proc/boot/pathtrust -q -t <file>` 对原始 `/base` 二进制返回 trusted；对复制/自定义文件返回 untrusted。设备 `/base/etc/rootfs.trusted` 为只读信任列表（含 `!` 路径项），未修改。
- `/proc/boot/pathtrust !<file>` 可返回 0 并使 `-t` 显示 trusted，但直接 ELF 执行仍为 `Operation not permitted`。尝试 `root`、`setuidgid apps`、`on -A allow,all` / `allow,able=72/73` / `deny,all` 等均未解决；bundled `on` 不识别 `untrusted_exec` 名称（`malformed`/`Invalid argument`），无法通过静态 ability 名称授予自定义 ELF 执行。
- 证据：`.work/q10-native-pathtrust.txt`、`q10-native-mark-matrix.txt`、`q10-native-abletests.txt`、`q10-native-priv-tests.txt`。

### 2.2 原生 shared library 可行性与代价

- 未标记 `.so` 由系统 Python `ctypes.CDLL()` 加载返回 `Not permitted`。
- 经 `/proc/boot/pathtrust !<so>` 标记后，已信任系统 Python 可 `dlopen` 并调用 C 函数（探针返回 4242）；最小原生截图库（`q10shot.c`/`q10shot.so`，约 12.8 KiB，链接 `libscreen.so.1`）可读取 720×720 屏幕并通过 `write()` 输出 raw RGBA，与 Python raw 输出字节一致（SHA256 `639c8e7c43dd6114178836be3ee3d0ed415293000da1de0b3540dbf01423bd62`）。
- 该方案要求上传临时 `.so` 到设备可写存储并在运行时修改 PathTrust 信任状态；删除文件不会立即清除运行时信任（inode 复用实验可见残留，`trust-persist-test.txt`），无 untrust 命令，只能重启清除。属于设备安全状态副作用且增加部署步骤，因此**不作为生产实现**，仅作可行性/性能对照。
- 原生 `.so` 原型外层 wall 3.085–4.433 s（初始对照 3.748 s；设备 total 0.685–2.334 s、setup ~4 ms、读取 ~12 ms、write 0.659–2.300 s）；与优化后 Python raw 的 helper session 2.99–8.13 s 及设备 total 0.73–3.30 s 相比，设备读取同为 ~12 ms，差异主要来自网络/SSH 背压，未体现稳定净收益，额外引入临时 `.so` 与 PathTrust 代价不划算。
- 设备临时测试目录 `/accounts/1000/shared/misc/q10-native-shot-test-20261226/` 与 `/dev/shmem/q10_native_echo_test` 等已清理；测试期间未修改 `/base/etc/rootfs.trusted` 或持久安全配置。经用户授权正常重启 Q10 后验证：旧临时路径不存在，新建到该路径的文件 `pathtrust -t` 为 untrusted、直接执行为 `Operation not permitted`，确认运行时信任状态已清除；临时文件扫描 0。证据：`post-reboot-device.txt`、`trust-persist-test.txt`、`final-device-state.txt`、`final-cleanup-check3.txt`、`final-cleanup-check4.txt`。

## 3. 最终实现（`tools/deploy/q10ctl` 1.4）

- **设备端读取与传输**：root SSH 使用系统 `/base/bin/on -A allow,setuid,all,inherit /usr/bin/setuidgid apps /usr/bin/python3.2`（`PYTHONHOME=/usr`）启动系统 Python，从 SSH stdin 读取固定只读帮助脚本；脚本 `os.setuid(0)` 恢复 root euid 后以 `ctypes` 加载 `libscreen.so.1`，创建 `SCREEN_DISPLAY_MANAGER_CONTEXT`（flags 8），创建 RGBA8888 native/read/write pixmap，调用 `screen_read_display` 读取主显示，用 `ctypes.string_at` 一次性取原始 stride 缓冲，再用 64 KiB `os.write` 循环写到 SSH stdout。设备端不再逐像素 Python 循环、不创建任何设备文件。
- **重启后 bootstrap 适配**：正常重启后实测原先直接 `setuidgid apps` → `os.setuid(0)` 返回 `OSError: [Errno 1] Operation not permitted`（首次 post-reboot 截图失败退出码 3，已归档）；改用系统 `/base/bin/on -A allow,setuid,all,inherit` 仅向单次 helper 进程树授予 `PROCMGR_AID_SETUID` 能力后成功，未修改持久设备安全配置。证据：`.work/q10-native/post-reboot-setuid.txt`、`on-ability-tests.txt`、`post-reboot-shot.json` 与修复后成功归档。
- **Host 校验与转换**：校验 helper 元数据 `ok/format=RGBA8888/raw_bytes/width/height/stride`、原始流字节数与上限（dim≤4096、pixels≤16M、raw bytes≤64 MiB）；按 `stride` 裁掉行 padding，以字节切片取 R/G/B 丢弃 alpha，stdlib `zlib`/`struct` 编码 PNG，写 `screenshot.png`/`meta.json`/`SHA256SUMS`（不覆盖既有 run）。
- **失败路径**：helper 非零、非 RGBA8888、长度不符、尺寸/stride/字节超限、归档写失败均返回 `screenshot.status=failed` 且截图失败退出码 3，不循环重试；离线测试覆盖格式/长度/参数错误与失败归档保留。
- **验证范围**：设备端脚本为固定只读 stdin 输入，不落盘、不执行 `screencapture`、不触碰 PPS 对话框、不注入按键；`q10ctl key` 共用同一 bootstrap，更新后未在真机再次注入按键（见 §10）。Host 端归档包含 `timings.device`（setup/read/copy/write/total）、`timings.transport`（helper session 与非设备开销）和 `timings.host`（convert/png/write/total）。

## 4. 性能对比（Q10 真机实测）

所有新截图均为 720×720、RGBA8888、`display_count=2`、`display_index=0`、`stride=2944`、原始缓冲 2,119,680 B；旧 PPM 原始为 1,555,215 B（P6 头 + RGB888）。时间单位 ms，除“wall”外均为各阶段自报。

| 实现 | 试验数 | 命令端到端 wall | helper SSH session | 设备阶段 | Host 阶段 |
|---|---|---|---|---|---|
| 旧 `q10ctl` 1.3：设备逐像素 RGBA→RGB PPM | 基线对照 | 12,777 / 13,035 / 13,996 | 11,413 / 11,577 / 11,772 | 约 11.4–11.8 s 主要耗在 Python 逐像素转换（旧元数据无分阶段） | PNG 编码/写入短，未单独保留旧 timings |
| 原生 `.so` 原型（需上传 + PathTrust 标记，不用于生产） | 4 | 3,085–4,433（含初始 3,748） | 外层 plink 即 3,085–4,433 | setup ~4，read ~12.09，write 659–2,300，total 685–2,334 | Host 仅保存 raw/无 PNG 管线 |
| **最终 `q10ctl` 1.4：raw RGBA 流 + Host PNG** | **7**（3 次重启前、4 次重启后含最终加固版） | **4,419–10,421**（外部 wall，中位数 5,725；内部 `command_total_ms` 4,327–10,333，中位数 5,638） | **2,991–8,128**（中位数 4,326；非设备开销 2,152–4,825） | setup 10.07–14.10，read 12.09–13.09，copy 8.06–9.07，write 700.8–3,273.3，total 733.2–3,303.5 | convert 3.24–7.30，png 70.26–101.58，write 0.14–0.17，total 73.90–109.13 |

- 旧实现基线证据：`.work/q10-native/old-baseline.json`（run `20261225T194238Z-q10-perf-old-baseline-7a1250`，wall 13,035 ms、helper 11,577.1 ms、PNG 509,113 B SHA256 `e47187ca...`）；前序任务两次基线 13,996/12,777 ms（见旧报告）。
- 注：端到端 wall 为 shell 外部实测毫秒（含主机进程启动）；归档 `meta.json` 的 `command_total_ms` 为工具内部从命令入口到归档完成（4,327–10,333 ms，中位数 5,638 ms）；helper 为归档 `duration_ms`。
- 新实现 7 次试运行归档：重启前 `out/logs/test-runs/20261225T194510Z-q10-perf-raw-v1-5b49d1`、`...194517Z-q10-perf-raw-v2-fc11e1`、`...194522Z-q10-perf-raw-v3-864d5c`；重启后 `20261226T020041Z-q10-native-raw-postreboot2-64e75d`、`20261226T020107Z-q10-native-raw-postreboot-v2-65a813`、`20261226T020115Z-q10-native-raw-postreboot-v3-8ede43`，最终加固版 `20261226T020351Z-q10-native-raw-final-06df2d`。汇总 `.work/q10-native/q10ctl-raw-runs/summary.txt`、`post-reboot-runs/summary.txt`、`final-shot.json`。
- 关键结论：设备端 ~11 s 的逐像素 Python 循环已完全消除；`screen_read_display` 仅约 12–13 ms，设备 copy 约 8–9 ms，Host 处理约 74–109 ms；端到端剩余时间由 SSH/连接建立、传输会话与设备 stdout/SSH 背压决定，且试验间波动明显（设备 write 0.70–3.27 s、helper 2.99–8.13 s）。稳定收益是移除设备 CPU 像素循环、把转换/PNG 移到 Host；对网络抖动不能作固定上限承诺。证据链与运行归档校验见 §5/§7。

## 5. 正确性、可靠性与真机验证

- **尺寸/格式/stride**：真机实测 720×720、RGBA8888、display_count=2、主显示 index 0、stride 2944（每行 padding 64 B），raw 2,119,680 B；alpha 观测 255（原型检查）；Host 按 `stride` 裁掉行 padding 后取 RGB，已生成有效 PNG。
- **颜色/方向/像素一致性**：旧 PPM 基线截图（`out/logs/test-runs/20261225T194238Z-q10-perf-old-baseline-7a1250/screenshot.png`，509,113 B，SHA256 `e47187ca...`）与重启前 raw 实现三次输出（均为 509,064 B，SHA256 `a47635aa...`）逐像素比较：仅右上角动态状态区 504 像素（24 行，x=674–711、y=7–32）因状态图标变化不同，其余 517,896 像素完全一致（最大通道差来自状态区图标），颜色/方向/stride 裁剪正确。raw 实现 PNG 与独立 `pyraw2.bin`（raw SHA256 `34b727a2...`）Host 转换 PNG（SHA256 `a47635aa...`）字节完全相同；原生 `.so` raw 与 Python raw（`native.raw`/`pyraw.bin`，SHA256 `639c8e7c...`）字节完全相同。证据：`.work/q10-native/correctness-compare.txt`。
- **重启后/最终截图**：重启后成功捕获主界面（629,690 B，SHA256 `c2ec7350...`）；后续两次运行相同画面 PNG 均 629,620 B / `8be44c10...`；最终加固版截图捕获锁屏界面（720×720，515,367 B，SHA256 `f3102220...`，raw SHA256 `9a4e3e2c...`），画面内容与 Q10 当前锁屏一致（时间/日期/状态栏）。每次 `SHA256SUMS` 均 `sha256sum -c` 通过。
- **归档完整性**：最终 run `20261226T020351Z-q10-native-raw-final-06df2d` 含 `meta.json`（SHA256 `91c6aee4...`）与 `screenshot.png`（`f3102220...`）；`SHA256SUMS` 校验 OK。完整归档/校验状态见 §7。
- **失败路径与离线测试**：`tools/deploy/test-q10ctl.py` **142 passed, 0 failed**，覆盖 raw 格式/stride/尺寸/字节校验、长度不匹配、格式不符、失败归档、截图文法为 raw+`os.write` 且不含 PPM/P6、按键既有回归等；`tools/deploy/selfcheck.sh` **59 passed, 0 failed, 1 skipped**（既有并发 prune KNOWN LIMITATION）；`./build.sh check` **ENV_CHECK=PASS**；`./build.sh test` **HOST_GATES_PASS / QNX_HOST_REGRESSIONS_PASS / BASIC_TESTS 19 passed, 0 failed**。
- **设备状态与清理**：重启后最终只读复核：`/dev/shmem/q10*`、`/var/tmp/q10*`、`/accounts/1000/shared/misc/q10*`、RetroArch appdata `cores/q10*`、`/apps/q10*` 计数均为 0；`/accounts/1000/shared/misc/q10-native-shot-test-20261226` 不存在；`/accounts/1000/shared/camera` 仍有 12 个既有文件；`/pps/services/multimedia/screencapture/status` 为 `state:c:none`（重启后状态）；RetroArch 未运行；无残留 `find`/`slog2info`/plink helper 进程。未触发/确认任何系统 Allow 弹窗，未打开游戏，未安装/覆盖 BAR，未修改 M11 或持久安全配置。证据：`.work/q10-native/final-device-state.txt`、`final-cleanup-check3.txt`、`final-cleanup-check4.txt`、`cleanup-verify2.txt`。
- **说明**：最终截图前设备因空闲回到锁屏（非 Agent 注入按键/弹窗；未执行任何输入注入）；随后未再改变 UI。`q10ctl key` 在 bootstrap 更新后未真机重跑（`NOT TESTED`），共享命令语法已由离线测试覆盖。

## 6. 临时文件、PathTrust 与设备边界

- 设备任务目录与 `/dev/shmem/q10_native_echo_test` 中 `hello`、`echo`、`echo_suid`、`libq10test*.so`、`trustcheck.so` 等已删除；首次删除后仍检测到运行时信任残留/inode 复用影响，故按用户授权正常重启 Q10 清除。重启后复核旧路径新建 echo 为 untrusted/执行拒绝，随后删除并确认临时文件计数 0。
- 未修改 `/base/etc/rootfs.trusted`、设备安全策略、appdata、Camera、RetroArch 配置或 M11 正式 BAR；未启动/停止 RetroArch、未打开游戏、未注入系统 Allow 处理。
- Host 临时证据与原型位于忽略目录 `.work/q10-native/`，运行归档位于 `out/logs/test-runs/`，均未入 Git。

## 7. 验证证据与记录

| 检查/证据 | 结果 | 位置与 SHA256/说明 |
|---|---|---|
| 离线测试（最终） | **PASS**：142 passed, 0 failed | `.work/q10-native/q10ctl-tests-final.log`（SHA256 `06a40e4f...`） |
| `selfcheck.sh`（最终） | **PASS**：59 passed, 0 failed, 1 skipped | `.work/q10-native/selfcheck-final.log`（SHA256 `339b152e...`） |
| `./build.sh check` | **PASS**：`ENV_CHECK=PASS` | `.work/q10-native/build-check-final.log`（SHA256 `2698f5a7...`） |
| `./build.sh test` | **PASS**：`HOST_GATES_PASS`、`QNX_HOST_REGRESSIONS_PASS`、`BASIC_TESTS 19 passed, 0 failed` | `.work/q10-native/build-test-final.log`（SHA256 `9856f307...`） |
| 旧实现基线真机 | **PASS（基线）**：wall 13,035 ms，helper 11,577.1 ms，PNG 509,113 B SHA256 `e47187ca...` | `.work/q10-native/old-baseline.json`；归档 `out/logs/test-runs/20261225T194238Z-q10-perf-old-baseline-7a1250` |
| 新实现真机多轮（7 次） | **PASS**：全部 720×720 PNG、`SHA256SUMS` 校验通过；端到端 wall 4.419–10.421 s（内部 `command_total_ms` 4.327–10.333 s）；Host total 73.9–109.1 ms | `.work/q10-native/q10ctl-raw-runs/`、`post-reboot-runs/`、`final-shot.json`；归档目录见 §4 |
| 最终加固版真机归档 | **PASS**：PNG 515,367 B SHA256 `f3102220...`；raw 2,119,680 B SHA256 `9a4e3e2c...`；`SHA256SUMS` OK | `out/logs/test-runs/20261226T020351Z-q10-native-raw-final-06df2d/` |
| 正确性像素比较 | **PASS**：旧 PPM vs raw 新实现仅状态区 504 像素差异（24 行），其余 517,896 像素一致；Py/Native raw SHA 相同；raw Host PNG 与独立转换一致 | `.work/q10-native/correctness-compare.txt`；`pyraw2_host.png`；`runs/native_*.bin`/`pyraw*.bin` |
| 原生可行性证据 | **PASS（可行性，不生产化）**：直接 ELF 始终 EPERM（root/on/标记后）；标记 `.so` 可 dlopen；临时文件已清理 | `.work/q10-native-pathtrust.txt`、`q10-native-mark-matrix.txt`、`q10-native-abletests.txt`、`q10-native-priv-tests.txt`、`q10-native-dlopen-test.out`、`q10shot.c/.so` |
| 重启清理/最终设备状态 | **PASS**：PathTrust 重启后清除验证；临时文件计数 0；camera 12；无 RA/弹窗/残留进程 | `.work/q10-native/post-reboot-device.txt`、`final-device-state.txt`、`final-cleanup-check3.txt`、`final-cleanup-check4.txt`、`trust-persist-test.txt` |
| 独立只读审查 | **`ACCEPTED WITH NOTES`**：无代码 MUST_FIX；唯一 SHOULD_FIX（报告 §8 审查记录占位）已填实；主 Agent 同时校正外部/内部 wall 口径；定向复审确认见 §8 | Reviewer 会话 `ses_d4fe41a2bffeVvLwtZYXp6JHTC`；审查范围见 §8 |

## 8. 独立只读审查记录

- **审查者/会话**：独立只读 Reviewer（OpenCode 子 Agent `reviewer`，会话 `ses_d4fe41a2bffeVvLwtZYXp6JHTC`），只读，未修改文件、未执行 shell/构建/设备操作。
- **总体结论**：**`ACCEPTED WITH NOTES`**。
- **审查范围**：完整核心 diff（`q10ctl` 截图/转换/归档代码与 `test-q10ctl.py` 对应测试）、`README-q10ctl.md`、`PROJECT-STATE.md`、`docs/INDEX.md`、`Q10-DEVICE-OPERATIONS.md` 更新、本报告、像素比较/最终截图 JSON/测试与构建日志尾部、重启后 `setuid` 失败与 `on` ability/清理/PathTrust 证据；未逐项重跑全部 7 次归档或全部 PathTrust 原始证据。
- **发现**：
  - `MUST_FIX`：无。
  - `SHOULD_FIX`（1，流程项）：审查时本报告 §8 为待填占位（§7 对应行亦为待填）；要求将审查结论与修复记录填实后闭环报告。**已修复**：本节已填入实际审查记录与问题处理，并同步更新 §7/§1/状态文档；主 Agent 复核时同时将两处计时口径校正为一致的外部端到端 wall（4,419–10,421 ms，中位数 5,725 ms；内部 `command_total_ms` 单独标注 4,327–10,333 ms）。
  - `OPTIONAL`：无。
- **NOT_VERIFIED**：Reviewer 未重新执行 Q10 操作、测试、构建或重算归档哈希；设备/归档结论依据报告与抽查证据；Reviewer 抽查的代码/边界/文档/证据一致性未发现实现或治理问题（raw RGBA stride/padding 转换、失败返回、归档 timings、`on` 进程级能力说明均一致）。
- **定向复审**：审查者收到填实后的 §8/§7/计时更正后做定向确认，确认无残留占位/不一致并维持 `ACCEPTED WITH NOTES`（详见提交闭环记录）。

## 9. 未测项、风险与后续

- **系统截图 Allow 路径**：未调用 `screencapture`、未请求/代替人工 `Allow`、未测系统完整截图链路耗时；root libscreen 路径不替代系统授权流程。
- **键注入**：bootstrap 改为 `on -A allow,setuid,all,inherit` 后未真机重新执行 `q10ctl key`（`NOT TESTED`）；既有真机按键验证来自更新前实现（同一 bootstrap 结构）；离线按键测试全部通过。
- **性能波动**：SSH/连接/session 开销与 stdout 背压造成 4.42–10.42 s 试验间波动；不同网络路径/固件可能不同；收益结论是移除设备 ~11 s 像素循环并稳定降低设备 CPU/处理时间，不是固定端到端上限。
- **环境/固件依赖**：依赖 Q10 10.3.3 现有 root SSH、系统 Python 3.2/libscreen、`/base/bin/on`；固件差异或缺失会 fail closed，不修改设备安全设置兜底。
- **其他未测**：未在 Q10 验证其他 BB10 固件、未修改/测试 `rootfs.trusted`、未做自动/循环截图（明确禁止）、未打开游戏/RetroArch、未安装/测试 BAR、未修改 M11；原生 `.so` 仅作可行性实验且信任残留清理依赖本次授权重启。
- **离线既有局限**：`selfcheck.sh` 并发 prune 1 项按 `KNOWN LIMITATION` 跳过；构建/测试仅证明 Host/构建门禁，不等于 Q10 游戏运行验证。

## 10. 修改文件与 Git 状态

- 根仓库任务起点：`main` HEAD `56bfd50`（上轮闭环提交，工作区干净）。
- 本任务修改：`tools/deploy/q10ctl`（1.4，raw RGBA 流式、Host 转换/PNG、阶段 timings、bootstrap `on` 能力、边界校验）、`tools/deploy/test-q10ctl.py`（raw RGBA/错误路径/归档回归，142 passed）、`tools/deploy/README-q10ctl.md`、`docs/operations/Q10-DEVICE-OPERATIONS.md`、`PROJECT-STATE.md`、`docs/INDEX.md`、本报告。
- 任务闭环本地提交：上述修改与本报告同一本地提交（未 push、未创建/移动 Tag、未改远端），提交后根工作区干净；提交后精确 hash 以 `git log -1` 与最终任务报告为准。
- 未修改子仓库源码/分支/历史；未提交 `out/`、`.work/`、设备归档、临时证据；未改 M11 正式 BAR/历史报告。
