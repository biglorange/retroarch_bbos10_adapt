# Q10 真机操作规范（强制）

> **强制必读**：任何涉及 Q10 真机的任务（包括只读查询、日志采集、部署、安装、启动/停止 RetroArch、配置/列表修改、截图请求）执行前必须完整阅读本文件，并同时阅读 [`../../tools/deploy/README-q10ctl.md`](../../tools/deploy/README-q10ctl.md) 与 [`../INDEX.md`](../INDEX.md)。
>
> **本规范只定义边界，不是常设授权。** 每次 Q10 SSH 连接、停止/启动 RetroArch、读取/写入配置或列表、安装/部署、root libscreen 截图、按键/触摸输入注入、直接启动指定内容，仍必须有当前任务的明确用户授权。默认只读。
>
> **2026-12-26 Phase 1 明确授权补充**：当前维护任务已明确授权在尝试次数与防止无效循环约束下，使用 `q10ctl launch` 一次写入白名单一次性启动请求并经 BarDeploy 启动已安装应用、使用 `q10ctl key`/`click` 进行自动按键/触摸确认与受控真机验证，并在成功后更新本规范与工具说明。自动化仍受本规范第 1、4、6、7 节边界与限次约束；锁屏密码/系统凭据输入、未知界面盲点、无限重试仍禁止。
>
> 项目当前状态见 [`../../PROJECT-STATE.md`](../../PROJECT-STATE.md)（`PROJECT-CLOSED / MAINTENANCE-ONLY`，不创建 M13）。

## 1. 核心原则

1. **默认只读**；任何设备写、安装、启动、停止、截图、直接启动内容或输入注入都必须属于当前已授权任务。
2. **命令启动/停止 RetroArch 默认不等于可以自动打开游戏**。默认由用户手工选择/打开游戏；只有当前任务明确授权自动化验证时，才可使用 `q10ctl launch` 对白名单内容执行一次性的直接启动（见第 4 节），不得通过修改最近列表/播放列表/配置间接启动。
3. **系统授权/权限弹窗默认由用户手工确认**；只有在当前任务明确授权自动点击/确认、且已通过只读截图确认弹窗内容属于已知可确认对话框时，才可用 `q10ctl click`/`key` 做有界显式确认；锁屏、密码、凭据、未知权限请求一律停止并人工交接，不得绕过安全机制。
4. **遇到人工步骤/未知界面必须暂停交接**，不得把“等待用户授权”当成设备失败而反复重试；遇到锁屏、未知提示、可能破坏用户数据的情况停止操作并保留现场。
5. **一次授权一次受控操作**；记录结果与证据，失败先只读检查日志/进程，再决定是否需要用户介入。同一启动方法最多尝试 2 次且第二次须基于明确原因/修复；不同启动方法须先分析前次证据；自动异常恢复最多 2 轮；相同错误无新证据/修复/环境变化不得重复。
6. **root libscreen 截图/按键/触摸输入不是默认能力**：只能在当前任务明确授权下由 `q10ctl screenshot`/`capture`/`key`/`click` 显式执行；允许在明确授权下组成有界自动化测试，但每次输入/点击写本地审计，禁止无界循环、盲点未知界面、凭据输入与破坏性操作；系统 `screencapture`/手势 `Allow` 仍默认人工确认（显式授权且已确认对话框内容时例外，见 6.1）。

## 2. 设备连接与只读事实

- 连接方式：现有 Tailscale SSH（`plink`/`pscp`，`-batch`，固定 host key `SHA256:OiFtjdurVikFuGGihdplNqdJhjxvKFQSNNigSVB0szU`，不得关闭 host key 校验或自动接受未知密钥）。仓库现有传输路径还包括 `deploy-136.sh` 的 USB/链路本地与局域网 SSH 探测/`Q10_HOST` 显式地址、`migrate-content-136.sh` 的显式 `Q10_HOST` SSH 等；**所有通道的运行时性能采集统一遵守第 10 节和 [`AGENT-POLICY.md`](AGENT-POLICY.md) §14，不得各自实现矛盾策略**。通道可用性/可靠性/性能影响/安全约束分别评估，不得因某一通道失败推断其他通道。
- 探测地址顺序按工具区分：
  - `q10ctl` 固定顺序 `192.168.123.108` → `169.254.0.1` → `100.74.248.99`，不可覆盖（不支持 `Q10_HOST`/`Q10_HOSTS`）。
  - `deploy-136.sh` 默认顺序 `169.254.0.1` → `192.168.123.108` → `100.74.248.99`，支持 `Q10_HOST`（显式指定、跳过探测）与 `Q10_HOSTS`（覆盖顺序）。
  - `migrate-content-136.sh` 不自动探测地址，使用 `Q10_HOST`（或 `Q10_USER`/`Q10_KEY`/`Q10_HOSTKEY` 环境变量）。
- 密钥：`q10-root/keys/id_rsa.ppk`（受保护本地路径，不提交、不复制）。
- 设备密码：仅由用户按需提供，仅用于当前已授权的安装/操作；**不得写入仓库文件、临时文件、日志或 Git，不得在命令回显/脚本中明文记录**。已知限制：`install-bar-136.sh` 调用 legacy BarDeploy 安装、以及 `q10ctl launch` 调用同一 BarDeploy `-launchApp` 时，会把 `Q10_PASSWORD` 作为 `-password` 参数传给 Java 进程，密码会出现在 JVM argv 中；这是既有 BarDeploy 实现限制，仅可在用户明确授权的安装/启动命令中使用，不得把它包装进日志/循环脚本，不得将此限制扩大到其他命令。`q10ctl` 对 BarDeploy 输出做密码脱敏且不记录凭据；不要在 shell 历史中内联密码，优先由用户在受控交互中提供环境变量。
- 当前正式应用包：Package-Id `gYABgCVlRf6IPt9rEjoC-3ISxas`，完整应用 ID `com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas`（`com.RetroArch`，版本 `1.3.6.3`）；正式 BAR 为 M11 unsigned release-mode sideload（见 `PROJECT-STATE.md`）。

## 3. 可通过命令执行的操作（仅在任务明确授权前提下）

- 可以通过现有 Tailscale SSH 连接设备。
- 可以使用命令正常停止 RetroArch。
- 可以使用命令启动或重新拉起 RetroArch（**仅限当前任务明确授权且非自动重试循环**；每次启动必须有明确测试目的，并记录启动结果；系统授权边界见第 5 节）。
- 可以读取设备状态、文件和日志（如 `pidin ar`、`cksum`、`ls`、读取 `retroarch.cfg`、日志文件）。
- 可以按已批准测试计划修改允许修改的配置。
- 在任务明确授权下，可以通过 `q10ctl screenshot`/`capture`（root libscreen `screen_read_display`）单次只读捕获当前显示；不触发 `screencapture` Allow 弹窗；不得自动/循环/批量执行。
- 在任务明确授权且非自动重试循环的前提下，可以通过 `q10ctl launch --content <device-path>` 写入一次性的白名单启动请求并通过 BarDeploy `-launchApp` 启动一次已安装应用，加载指定核心/内容（见第 4 节与 [`README-q10ctl.md`](../../tools/deploy/README-q10ctl.md)）；`Q10_PASSWORD` 由环境变量提供，不记录密码，应用已在运行时拒绝启动。
- 在任务明确授权且确有必要时，可以通过 `q10ctl key` 对当前聚焦界面做显式按键、组合键或明确授权下的有界自动化按键序列；通过 `q10ctl click --x --y` 注入单次触摸点击（down+release，带接触坐标/尺寸属性）用于已知控件/弹窗确认或明确授权的游戏内触摸交互；每次调用写本地 `out/logs/input-events.jsonl` 审计；禁止凭据/锁屏解锁/破坏性操作/无限盲点循环（见第 6.3 节）。
- 可以写入或更新最近游戏列表（例如 `content_history.lpl`），**仅用于记录和准备入口，默认不能作为自动启动游戏的手段**；直接启动使用显式一次性请求，不修改列表/播放列表/配置触发。测试后按备份恢复列表。
- 可以通过 SSH 观察运行状态和采集日志。

**明确禁止**：未经当前任务明确授权，不得自动打开游戏或自动确认弹窗；不得用命令/宏/循环/模拟输入绕过锁屏、凭据、未知权限请求或系统安全机制；不得把最近列表/配置修改当作间接启动手段；不得无新证据重复同一失败操作或进入无限重试循环。当前任务已明确授权的自动化仍须遵守限次与人工交接边界。

## 4. 游戏打开与直接启动

**默认仍由用户手工选择并打开游戏**；Agent 不得通过修改 `content_history.lpl`/播放列表/配置文件间接启动游戏。

- **显式自动化例外**：当前任务明确授权自动启动指定内容时，使用 `q10ctl launch --content <device-path>`；它只接受白名单内容根 `/accounts/1000/removable/sdcard/ROMS/` 或 `/accounts/1000/shared/misc/retroarch/content/` 下的绝对规范路径，核心限于 `<appdata>/data/cores/*.so`，要求 RetroArch 未运行，原子写入 `<appdata>/data/q10-launch-request`（应用私有，一次性），再通过 BarDeploy `-launchApp` 启动应用一次。
- **工具通用性硬约束**：不得为单个游戏/核心在 `q10ctl` 中硬编码内容名、坐标、遍历查找逻辑或点击流程；`launch` 的路径白名单与 `click --x/--y` 是通用机械能力，测试具体内容/坐标由显式命令参数提供并写入审计/报告。游戏专用流程只能存在于任务级调用和验证报告，不得进入工具默认行为。
- RetroArch `platform_qnx.c` 启动时以 `O_NOFOLLOW` 读取并移除该请求（≤2048 B、严格三行格式），校验路径/常规文件后按 `content + -L core` 加载；无效/缺失/越界请求被消费但不加载；历史正常菜单启动不受影响。
- 同一启动方法最多尝试 2 次，第二次必须有明确原因分析或修复；不同方法须先分析之前失败证据；不得反复重写播放列表、重启 RetroArch 或盲目重试。自动异常恢复最多 2 轮，失败后停止并保留现场。
- 可以准备测试所需内容路径和列表，但列表只用于记录/准备入口；默认不得通过列表间接启动。
- 启动后 Agent 可通过 SSH 观察进程、日志、root 截图及显式授权输入验证；未知界面、锁屏、凭据或未确认权限提示仍按第 1/5/7 节处理。

## 5. 更新 RetroArch 后的系统授权

更新 RetroArch 后，首次启动可能出现 BB10 系统授权请求，需要用户手工辅助。

- 在已获当前任务明确授权的前提下，Agent 每次计划内启动记录目的/PID/日志/是否出现授权请求，不进入无上限重试循环。
- 默认出现授权请求时停止自动操作并人工交接；若当前任务明确授权自动确认已观察到的已知对话框，须先用只读截图确认弹窗属于可确认内容，再执行有界一次 `q10ctl click`/`key` 并在报告中记录证据；未知弹窗/锁屏/凭据仍必须停止并保留现场，不得自动点击或绕过。
- 不得因为进程没有正常出现而无限重复启动；不得在授权状态不明时反复停止和拉起 RetroArch。

## 6. 截图与按键输入权限

### 6.1 系统截图（`screencapture` / 系统手势）— 人工 `Allow`

Q10 通过系统截图服务（如 `/base/bin/screencapture` 及其 PPS 入口，或系统截图手势）截图会触发系统授权弹窗。

- 已确认：`screencapture` 通过 `/pps/services/dialog/system-control` 的 `AlertDialog` 请求用户确认（`screencapture.confirmation.title/body`，按钮 `Deny`/`Allow`）；这是系统级人工授权，Agent 不得代替用户确认。
- **系统截图实现路径（实测日志）**：物理截图组合/系统截图由 `nowplaying` 等系统层触发 `msg::screenPhotoSave` 到 `/pps/services/multimedia/screencapture/control`，`screencapture` 保存 PNG 到 `/accounts/1000/shared/camera/IMG_*.png` 并显示对话框/通知；因此它会产生设备存储写入、系统 UI 交互和后续文件提取需求。该路径默认只允许用户明确授权的一次性人工/受控测试；只有在当前任务明确授权自动化且已确认弹窗内容时，才可按第 5 节执行有界显式确认（不得盲点/循环）；不得作为常规截图采集机制。
- 在已获当前任务明确授权的前提下，Agent 最多可请求一次系统截图。
- **每次系统截图都需要用户单独手动确认 `Allow`**；一次授权只对应用户确认的那次截图。
- 默认不得自动点击 `Allow` 或通过 `q10ctl key`/`click`、命令、模拟输入、直接写 PPS 或修改配置自动确认/绕过；若当前任务明确授权自动确认且已通过只读截图确认弹窗内容，可按第 5 节执行有界显式确认并记录证据（Phase 1 未触发/未验证系统 `screencapture` Allow 完整链路，标 `NOT TESTED`）。
- 不得批量请求截图，不得反复等待或重试授权；未得到当前截图的用户授权前，不得继续请求下一张截图。
- 不得因未取得系统截图而循环请求、重试或改用其它自动化绕过方式。
- 截图不是每项任务的必需步骤；优先使用 SSH、系统日志和文件检查完成能够完成的验证。

### 6.2 root libscreen 截图（`q10ctl screenshot` / `capture`）

2026-12-26 在授权范围内实测确认：root 可以通过 QNX `libscreen` 显示管理器上下文直接读取主显示缓冲，不经过 `screencapture` PPS，不触发也不点击系统 `Allow` 弹窗。

- **权限/API 事实**：`screen_create_context(SCREEN_DISPLAY_MANAGER_CONTEXT)` 要求进程有效 UID 为 root 且对 `/dev/screen/.dpymgr` 有读写权限（设备 `root` 满足）；`libscreen.so.1` 已存在；`screen_read_display()` 将显示内容读入 RGBA8888 pixmap（实测显示 720×720，2 个 display，主显示索引 0，stride 2944；Q10/armle 上该格式回读字节序为小端 BGRA，而非 R 在首字节）。`screen_create_context`、`screen_get_*`、`screen_create_pixmap*`、`screen_set_pixmap_property_iv`、`screen_read_display` 均返回 0。
- **设备端实现方式（`q10ctl` 1.4）**：使用设备现有系统 Python 3.2 + `ctypes` 调用 `libscreen`。BB10 Python 对 euid 0 禁用 `-c` 并限制脚本主路径到 trusted path，因此由 root SSH 通过系统 `/base/bin/on -A allow,setuid,all,inherit` 仅对单次帮助脚本进程树授予 `PROCMGR_AID_SETUID`，再以 `setuidgid apps` 启动系统 Python、从 SSH stdin 读取固定帮助脚本，脚本调用 `os.setuid(0)` 恢复 root euid 后加载 `libscreen`（真机重启后实测直接 `setuidgid` 方式会 EPERM，`on` 进程级能力恢复且不修改持久安全配置）；`screen_read_display` 后以 `ctypes.string_at` 一次性读取原始 BGRA stride 缓冲（QNX RGBA8888 小端回读；元数据记录 `pixel_order=BGRA`），并通过有界 `os.write` 分块直接写 SSH stdout，设备端不再做逐像素转换；不创建设备文件、不修改 `pathtrust`/`/etc/rootfs.trusted`、不放自定义 ELF、不写设备系统目录。Host 端校验宽/高/stride/格式/字节序/字节数，去除行 padding、BGRA→RGB 转换并编码 PNG/写归档；2026-12-26 Phase 0 发现并修复旧实现把字节0当R造成红/蓝交换的问题（Q10 蓝色主屏/界面曾被截成橙色）。
- **授权边界**：仅在当前任务明确授权时，由 `q10ctl screenshot` 或 `q10ctl capture`（默认含截图，`--no-screenshot` 可跳过）显式执行；每次调用生成本地 `out/logs/test-runs/<run_id>/` 归档（`screenshot.png`、`meta.json` 含 `device/transport/host` 分阶段 `timings`、`SHA256SUMS`），设备侧只读。不得自动、循环或批量截图；截图失败返回退出码 `3`，不得当作重试信号循环执行。
- **原生 helper 可行性（2026-12-26，不用于生产）**：QNX PathTrust 阻止 writable 路径自定义 ELF 直接执行；`/proc/boot/pathtrust -t` 可查信任状态，`/proc/boot/pathtrust !<file>` 可运行时标记文件并由已信任系统 Python `dlopen` 已标记 `.so`，但直接 ELF 执行仍被拒；该运行时信任状态/inode 标记直到重启才清除，且需上传临时 `.so`。实测原生 `.so` 外层 wall 3.085–4.433s（设备 total 0.685–2.334s，读取 ~12ms，setup ~4ms）与优化后 Python 原始流 3.233–8.128s helper session 无显著设备侧优势（网络/session 主导），故生产实现保留无设备文件写入的 Python 原始 RGBA 流式方案；原生测试临时文件已清理，运行时 PathTrust 标记经用户授权正常重启清除，重启后验证旧临时路径新建文件为 untrusted/执行被拒、遗留数 0（证据见维护报告）。
- **与模拟按键/系统截图比较与当前性能（2026-12-26 实测）**：root libscreen 方法单条命令直接返回 Host PNG，无设备文件写入、无弹窗、无需取回/清理；优化后（raw BGRA 流式 + Host 转换/PNG）7 次真机试验命令端到端 wall 4.42–10.42s（中位数 5.73s；旧逐像素 Python 实现约 12.8–14.0s），helper session 2.99–8.13s，设备 `screen_read_display` 12–13ms、设备 total 0.73–3.30s（含 stdout/SSH 背压），Host 转换+PNG ~0.074–0.109s，归档 `timings` 记录各阶段；试验间差异主要来自连接/传输/session 开销（2.2–4.8s），不再由设备像素转换主导。`q10ctl key` 注入 `volume-up+volume-down` 组合键虽 5.1s 返回 rc=0，但未触发系统截图（无 camera 新文件、无 `nowplaying`/`screencapture` 日志、无 PPS/界面变化），且若触发系统路径还会写入设备 Camera、显示对话框并需要额外读取/清理。故 root libscreen 截图更方便、步骤与设备副作用更少且更适合无交互维护；系统完整截图链路（触发+允许/等待+取回/清理）耗时未测（`NOT TESTED`），不作实测端到端速度声明。
- **不替代系统授权**：root libscreen 截图是独立特权读取路径，不授权、不代替也不掩盖第 6.1 节的系统截图 `Allow` 流程；若存在待处理系统授权弹窗，不得用 root 截图继续绕过或自动处理。涉及 `screencapture` 手势/系统截图授权时仍按 6.1 人工交接。

### 6.3 root libscreen 按键/触摸输入注入（`q10ctl key` / `q10ctl click`）

2026-12-26 在授权范围内实测确认：root 可以通过 QNX `libscreen` 特权输入上下文注入键盘按键与触摸点击事件（非模拟物理 HID 设备）。

- **API/权限事实**：`screen_create_context(SCREEN_INPUT_PROVIDER_CONTEXT)` 要求对 `/dev/screen/.provider` 有读写权限（root 满足；`SCREEN_WINDOW_MANAGER_CONTEXT` 需 `/dev/screen/.winmgr` 读写，可作为 fallback）。`screen_create_event()` + `screen_set_event_property_iv()`（`TYPE=SCREEN_EVENT_KEYBOARD`、`KEY_FLAGS=SYM_VALID|CAP_VALID` + down 时 `KEY_DOWN`、`KEY_CAP=<QNX keycode>`、`KEY_SYM=<QNX keycode>`、`KEY_MODIFIERS=0`、`SEQUENCE_ID`）后调用 `screen_inject_event(display, ev)` 返回 0。实测 Q10 主显示索引 0 可注入。2026-12-26 Phase 0 发现并修复旧实现只设 `KEY_SYM`/`SYM_VALID`、未设 `KEY_CAP`/`CAP_VALID` 的缺陷（RetroArch `qnx_input` 读取 `SCREEN_PROPERTY_KEY_CAP`；缺省/未初始化的 CAP 与游戏内注入触发意外退出的机制一致，证据支持但未做隔离 A/B 证明唯一触发因素）；修复后游戏内 `shift` 成功打开 RetroArch 快捷菜单、F1 (`0xF0BE`) 关闭回游戏，未破坏运行。
- **触摸点击（`click`，2026-12-26 Phase 1 实测）**：同一 root Python 上下文调用 `screen_create_event()`，先设 `TYPE=SCREEN_EVENT_MTOUCH_TOUCH(100)`/`MTOUCH_RELEASE(102)`、`DEVICE_INDEX=10`、`TOUCH_ID=0`、`TOUCH_ORIENTATION=1`、`TOUCH_PRESSURE=1`、`TOUCH_TYPE=FINGER(0)`、`SEQUENCE_ID`，再设 `POSITION(35)`/`SIZE(40)`/`SOURCE_POSITION(41)`/`SOURCE_SIZE(42)` 为 `{x,y}` 与 `{5,5}`，`screen_inject_event(display, ev)` 均返回 0；属性顺序必须先 `TYPE` 后位置/尺寸数组（先设数组会返回失败）。`q10ctl click --x <px> --y <px> [--hold-ms 80]` 执行 down → hold → release（finally 保证尝试 release）并写 `out/logs/input-events.jsonl`。真机验证：在直接启动的《神兽传说》声音选择画面（720×720 截图 SHA256 `8d50b7e5...`，显示“是否开启声音?/开启/关闭”）按住 300 ms 点击 `(580,690)`“关闭”，截图变为标题画面 SHA256 `f474df89...`；错误/失败尝试与属性诊断保存在 `.work/q10-phase0-followup/`（1–2 次旧属性仅 rc=0 无界面变化；第 3 次因数组先于 `TYPE` 设置 rc=-1 未注入；修正顺序并补齐位置/尺寸属性后成功）。
- **Q10 键符号**：Q10 物理键 map 中 `back=0xF232`（`KEYCODE_AC_BACK`）、`menu=0xF067`、`send=0xF221`、`end=0xF222`；标准字母/数字为 ASCII（`a=0x61`），功能键来自 `sys/keycodes.h`（`volume-up=0xF21D`、`volume-down=0xF21E`、`return=0xF00D`、`space=0x20` 等）。`q10ctl key` 支持 `--action tap|down|up`、`--combo k1+k2...`、`--hold-ms`；down 与 up 必须成对（`tap`/`combo` 在设备脚本内保证 down 后尝试 up；显式 `down` 后须另行 `up`），combo 按顺序 down、反序 up。
- **授权边界**：`q10ctl key`/`click` 是 UI 影响型设备操作。仅限当前任务明确授权且确有验证/操作需求时显式调用；允许在明确授权下用于已知控件/弹窗确认及有界自动化测试序列，每次调用写 `out/logs/input-events.jsonl` 审计；同一动作失败最多按限次规则重试并须有新证据/修复/环境变化，禁止无界循环、盲点未知界面、自动解锁/凭据输入、修改用户数据/破坏性动作或绕过安全机制。按键/点击可能改变锁屏/焦点/前台界面，必须在报告中记录；发现状态变化应在授权下恢复并评估残余影响。
- **测试限制与比较结论**：仅做授权范围内的非破坏性按键/触摸验证（实测 `a` 打开搜索后以 `back` 恢复；Phase 0 修复后游戏内 `shift` 打开菜单、`0xF0BE` 关闭回游戏、`backspace` 从空快捷菜单返回主菜单；Phase 1 在直接启动的游戏中用 `shift`/F1 开关 RetroArch 主菜单，并用 `click (580,690)` 确认游戏自身“是否开启声音?”提示并返回标题画面）。2026-12-26 用户明确授权的截图比较测试中，一次 `q10ctl key --combo volume-up+volume-down --hold-ms 2000`（libscreen 注入 rc=0）**未触发**系统截图：无新 camera 文件、`/pps/services/multimedia/screencapture/status` 未变、无 `nowplaying`/`screencapture` 新日志、无对话框、界面无变化；`screen_inject_event` 只进入聚焦窗口/屏幕层，不能触发 `nowplaying`/物理按键层的系统截图快捷键。root libscreen 截图直接读取显示，是当前推荐路径。Phase 1 实际遇到了设备自动锁屏与后台任务界面：锁屏密码/解锁未尝试，停止自动操作并由用户手工解锁（记录为人工交接）；解锁后游戏声音提示已由 `click` 确认，系统 `Allow` 弹窗完整链路仍未触发/未测（`NOT TESTED`）。
- 传输失败/超时必须停止并只读检查，不循环重试；如发生异常或状态不明，暂停并人工交接。

## 7. 人工交接与防止自动化死循环

当任务涉及需要人类完成的 Q10 操作时，Agent **必须将任务暂停在明确的人机交接点**。

交接内容必须包括：

1. **需要用户执行的具体动作**（例如：在 Q10 上手工打开指定游戏 / 在系统弹窗点击 `Allow` / 确认某次截图授权）。
2. **为什么需要用户执行**（例如：系统授权只能人工确认 / 游戏打开必须人工选择 / 截图每次需单独授权）。
3. **完成后用户应如何告知 Agent**（例如：回复“已打开游戏”“已点击 Allow”“当前截图已授权”）。

等待用户完成后再继续。

- 不得把等待用户授权解释为设备操作失败。
- 锁屏/解锁密码、未知权限请求、可能破坏用户数据或无法确认内容的界面仍必须人工交接：停止设备操作、保留现场、只读记录证据，不得用自动点击/按键、模拟输入、重试或修改列表绕过。
- 在用户已明确授权自动确认且已通过只读截图确认的已知对话框场景，可按第 5/6 节有限次执行并记录审计/截图；超出授权或出现新未知界面时立即暂停交接。
- 任何情况下都不得进入无限重试循环（包括重启 RetroArch、重新安装、重复截图、反复修改配置/播放列表）；失败后按“停止自动重试 → 只读检查日志/进程/截图 → 报告并交接”处理。

### 交接示例

> **需要你在 Q10 上手工操作**：请在设备上打开 RetroArch 并手工选择游戏 `xxx`。
> **原因**：Agent 不能自动打开游戏，也不能通过修改播放列表间接触发加载。
> **完成后请回复**：“游戏已打开（当前界面在 xxx）”。收到后 Agent 会通过 SSH 只读观察进程与日志继续验证。

## 8. 现有工具的真实能力与授权边界

本仓库内 Q10 相关工具均为主机侧脚本；默认没有自动启动/自动确认步骤；只有在当前任务明确授权自动化测试后才可使用 `q10ctl launch`/`key`/`click`，且必须遵守限次、审计、截图确认与人工交接规则（见第 4、6、7 节）。

| 工具/命令 | 能力与边界 | 授权要求 |
|---|---|---|
| `tools/deploy/q10ctl status [--json]` | 只读探测当前 1.3.6.3 profile：hostname、core cksum/size（期望值由本地 artifact 动态计算，缺失时 `unverified`）、config 摘要、日志目录只读发现（优先最新 `retroarch-*.log`，否则 legacy `log` fallback）、RetroArch 进程 | 只读限制范围；仍须当前任务明确授权 |
| `tools/deploy/q10ctl capture --label <label> [--no-screenshot]` | 只读设备 + 写本地 run 归档；默认用 root libscreen `screen_read_display` 捕获主显示到 `screenshot.png`；`--no-screenshot` 跳过；截图失败 exit 3（不循环重试）；无设备临时目录写入 | 只读设备；显式任务授权；单次执行，不得循环；不得用于绕过系统 Allow 弹窗 |
| `tools/deploy/q10ctl screenshot --label <label>` | 仅 root libscreen 截图到本地新 run 归档（`screenshot.png`/`meta.json`/`SHA256SUMS`）；设备只读；不触发/不点击 `screencapture` Allow 弹窗；失败 exit 3 | 仅显式任务授权；单次执行；不得自动/循环/批量；不替代系统截图人工授权 |
| `tools/deploy/q10ctl key (--key <name> \| --combo <k1+k2>) [--action tap\|down\|up] [--hold-ms <ms>] [--label <label>]` | 通过 root libscreen `SCREEN_INPUT_PROVIDER_CONTEXT` + `screen_inject_event` 注入键盘事件；支持 down/up/tap/combo（最多 8 键、hold ≤5000 ms）；写本地 `out/logs/input-events.jsonl` 审计；无设备文件写入 | **需当前任务明确授权**；显式非破坏性/有界自动化验证；每次审计；禁止无界循环、凭据/锁屏、破坏性操作或未授权弹窗确认 |
| `tools/deploy/q10ctl click --x <px> --y <px> [--hold-ms <ms>] [--label <label>]` | 通过 root libscreen `SCREEN_INPUT_PROVIDER_CONTEXT` 注入单次触摸 down/release（event type 100/102，位置/尺寸/源坐标/触摸 ID/序号属性），finally 尝试 release；写本地 `input-events.jsonl` 审计；无设备文件写入 | **需当前任务明确授权**；已知控件/弹窗/游戏触摸验证或有界自动化；每次审计；盲点未知界面/锁屏/未授权弹窗禁止；失败不循环 |
| `tools/deploy/q10ctl launch --content <device-path> [--core <name-or-path>] [--label <label>]` | 校验白名单内容/核心路径，要求 RetroArch 未运行；原子写入应用私有 `<appdata>/data/q10-launch-request` 并回读校验；用 BarDeploy `-launchApp` 启动已安装应用一次（需 `Q10_PASSWORD`，密码脱敏不入日志）；等待并核对进程运行与请求已消费；写 run 归档（request/meta/SHA256SUMS）；不修改配置/列表，不重试 | **需当前任务明确授权自动化启动**；每次显式一次；同一方法最多 2 次且第二次须有证据/修复；未知界面/锁屏/权限弹窗按第 5/7 节停止交接；拒绝已运行/越界路径 |
| `tools/deploy/q10ctl collect-logs [--label <label>]` | 只读发现并拉取当前 profile 日志到本地 run 目录；无可用日志时 fail closed，exit 非 0；为一次性快照，不得在测试期间循环调用 | 只读设备；仍须当前任务明确授权 |
| `tools/deploy/q10ctl live [--label ...] [--run-id ...] [--interval ...] [--duration ...]` | 测试期间低频（默认 10 s，2–60 s）、有界增量只读轮询：进程状态、日志元数据/大小变化、过滤后的关键事件；不传完整日志、不压缩；运行目录 `out/logs/test-runs/<run_id>/`，单采集任务锁 | 只读设备；仍须当前任务明确授权；不得自动启动/输入/截图 |
| `tools/deploy/q10ctl finalize --run-id <id> --user-confirmed [--compression auto|host|device]` | 仅用户确认测试结束后执行：检查日志稳定性/进程、设备端元数据与 cksum、一次性完整传输（device gzip stream 或 host pscp）、本地压缩/解压、size/cksum/SHA256 校验与归档；证据不完整 exit 4 | 只读设备 + Host 本地归档；仍须当前任务明确授权；不得在测试期间执行 |
| `tools/deploy/deploy-136.sh --check` | 只读检查（固定摘要输出；`--apply` 前检查 RetroArch 是否运行；UID/GID 未设置时从已安装 app 的 native 目录属主探测） | 只读限制范围；仍须当前任务明确授权，不构成常设放行 |
| `tools/deploy/deploy-136.sh --apply` | 写设备：备份、合并配置、部署 cores/info/runtime/font、改属主权限 | **需显式用户授权** |
| `tools/deploy/deploy-136.sh --restore <backup-dir>` | 写设备：恢复备份 | **需显式用户授权** |
| `tools/deploy/install-bar-136.sh <device-ip> <bar-file>` | 主机侧 BarDeploy 安装 BAR；需要用户提供 `Q10_PASSWORD`（Java 8 + 旧 TLSv1）；**两个参数均为必填，无默认 BAR，不回退旧 RC BAR**；先校验 BAR `META-INF/MANIFEST.MF` 的 Package-Name/Package-Id/Package-Version/Application-Version（当前要求 `com.RetroArch` / `gYABgCVlRf6IPt9rEjoC-3ISxas` / `1.3.6.3`），校验失败不调用 BarDeploy | **需显式用户授权**；必须显式传入目标 BAR 路径，禁止无参/少参使用；不自动启动应用；注意第 2 节密码/JVM argv 已知限制 |
| `tools/deploy/migrate-content-136.sh --check` / `--apply` | `--check` 只读；`--apply` 写设备：复制 SD 内容到内部存储并改权限；地址需 `Q10_HOST` | 只读检查/写入均须当前任务明确授权；`--apply` **需显式用户授权** |
| `tools/deploy/build-cycle.sh <build\|check\|logs\|all\|deploy>` | 无默认子命令（无参数退出用法）；`build` 构建、`check` 调 `--check`、`logs` 只读拉日志、`all` 构建+检查（`WITH_DEVICE=1` 才拉日志）、`deploy` 仅在 `APPLY=1` 时执行 `--apply`；`WITH_DEVICE=1` 使用 `tools/deploy/q10ctl`，按本次 cycle label 校验返回的 JSON 与 `meta.json`/run 根，不使用全局 latest 目录 | 当前任务明确授权后使用；`deploy`/`APPLY=1` **需显式用户授权**；不用于绕过默认只读 |

### 已知工具限制（必须知道）

- `q10ctl` 实现 `status`/`capture`/`collect-logs`/`live`/`finalize`/`screenshot`/`key`/`click`/`launch` 九个命令；`status`/`capture`/`collect-logs`/`live`/`finalize`/`screenshot` 设备侧只读（截图/归档写 Host），`key`/`click` 仅通过既有 root 权限 + libscreen 特权输入上下文注入显式事件并写本地审计，`launch` 写应用私有一次性启动请求并调用 BarDeploy `-launchApp` 启动应用一次（不修改配置/列表/内容，需 `Q10_PASSWORD` 且输出脱敏）；不支持 kill/reboot、任意权限修改、core dump 收集或通用无界 UI 自动化；也**不读取 `content_history.lpl`**，不能宣称它能获取最近游戏列表。`live`/`finalize` 只读进程/日志/元数据；最终压缩可流式在设备端 `gzip -c` 到 SSH stdout 或 Host 端执行。`screenshot`/`capture` 的 root libscreen 截图不调用 `/base/bin/screencapture`、不触发 PPS `system-control` 对话；系统截图路径默认仍需人工 `Allow`（显式授权且已确认弹窗内容按 6.1）。`key`/`click` 不写入系统/配置/设备文件；本地审计追加到 `out/logs/input-events.jsonl`（忽略目录）。`launch` 只接受白名单内容/核心路径，拒绝 RetroArch 已运行/越界请求，失败保留 Host run 归档且不自动重试。
- root libscreen 截图/按键/触摸能力的技术实现边界：设备端无自定义 ELF、无设备脚本文件；由 root SSH 通过系统 `/base/bin/on -A allow,setuid,all,inherit` 仅向单次帮助脚本进程树授予 `PROCMGR_AID_SETUID`，再以 `setuidgid apps` 启动系统 Python 3.2（`PYTHONHOME=/usr`）、从 stdin 读取固定帮助脚本并 `os.setuid(0)` 后通过 `ctypes` 调用 `/usr/lib/libscreen.so.1`；依赖 Q10 现有 root 权限、`/dev/screen/.dpymgr`（截图）或 `.provider`/`.winmgr`（按键/触摸）访问权限及系统 Python。`click` 事件属性先设 `TYPE` 再设位置/尺寸数组；未修改 `pathtrust`、`/etc/rootfs.trusted`、设备安全策略或任何 APK/appdata 文件（`launch` 仅写应用私有一次性启动请求并随后被 RetroArch 消费删除）；`on` 能力仅作用于该次 helper 进程，非持久配置。
- `q10ctl` 当前默认 profile 为 `retroarch-1.3.6.3`（Package-Name `com.RetroArch`，Package-Id `gYABgCVlRf6IPt9rEjoC-3ISxas`，完整应用 ID `com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas`，version `1.3.6.3`）；旧 1.0.2 身份/路径/校验值仅保留为明确命名的非默认 legacy reference，不能作为当前默认或被环境变量选择。当前 core 期望值在本地 `artifacts/cores/vmrp_libretro_qnx.so` 可读时动态计算（当前 `2095846700 / 307122`），本地 artifact 缺失时报告 `unverified`，不得据此去“修复设备”、重装或循环启动；当前状态以 `deploy-136.sh --check` 与直接只读 SSH 检查为准。
- 当前日志路径不能假定固定 `logs/log`：`<appdata>/logs` 中优先选择最新 `retroarch-YYYYMMDD-HHMMSS-PID.log`，只在没有时间戳日志时回退历史固定名 `log`；无候选则 logs missing/collect/finalize fails closed。当前 1.3.6.3 profile 的设备端日志文件名/存在性/实时过滤字段需以真机实测为准；未实测项标记 `NOT TESTED`。
- 外部覆盖仅支持 `PLINK`、`PSCP`、`Q10_MAX_LOG_BYTES`；SSH 用户 `root`、密钥路径、pinned host key、固定地址顺序、profile 身份/路径不可由环境变量覆盖。`live`/`finalize` 不增加任何主机/密钥/地址覆盖。
- `deploy-136.sh` 的 `Q10_SKIP_RUNNING_CHECK=1` 仅用于脚本测试，**不得**用来绕过“RetroArch 正在运行”保护。
- `q10ctl capture`/`screenshot` 截图失败退出码 `3` 表示本次捕获失败/不可用，**不是重试信号**；不得循环调用。`screenshot` 成功时退出码 `0`。
- `q10ctl key`/`click` 退出码 `0` 表示服务注入调用均返回成功（仍不等于 UI 行为符合预期）；`1` 为不可达/传输/注入失败，`2` 为参数错误。禁止将 `key`/`click` 用作无界 GUI 自动化、热键循环或未授权弹窗处理；在明确授权和限次规则下可用于有界验证/已知 UI 确认。`key`/`click` 可能改变当前焦点/锁屏状态（实测 `a` 可从锁屏/主界面打开搜索，`back` 可返回），操作前须确认授权范围并在报告中记录状态变化。`q10ctl launch` 退出码 `0` 表示启动请求已写入并消费、BarDeploy 返回成功且进程运行（不单独证明游戏画面/功能；需结合日志/截图），`1` 为启动/校验/运行失败，`2` 为参数/缺少 `Q10_PASSWORD`。
- `q10ctl` 的启动请求仅写 `<appdata>/data/q10-launch-request`（应用私有，≤2048 B，读取后删除）；不得手工用该文件绕过白名单直接加载其他核心/内容；当前验证使用《神兽传说》MRP + `gsscs` 保存，其他游戏/核心未验证。
- `q10ctl live`/`finalize` 退出码 `4` 表示最终归档已生成但证据不完整（日志仍变化/校验不一致等），**不是 PASS**；不得把 `4` 当作成功证据。

## 9. 相关文档与历史证据

- 工具说明：[`../../tools/deploy/README-q10ctl.md`](../../tools/deploy/README-q10ctl.md)
- 构建与验证（不执行任何 Q10 操作）：[`../BUILD-AND-VALIDATION.md`](../BUILD-AND-VALIDATION.md)
- 当前状态与正式 BAR：[`../../PROJECT-STATE.md`](../../PROJECT-STATE.md)
- 通用治理规则（所有设备/通道）：[`AGENT-POLICY.md`](AGENT-POLICY.md) §14
- M12 结项报告（历史）：[`../PROJECT-CLOSEOUT.md`](../PROJECT-CLOSEOUT.md)
- 2026-12-24 Q10 最小人工验证：[`../archive/management/QNX-LIFECYCLE-LFS64-MAINTENANCE-20261224.md`](../archive/management/QNX-LIFECYCLE-LFS64-MAINTENANCE-20261224.md)
- 2026-12-26 Q10 root 截图/按键能力与多仓库集成：[`../archive/management/Q10-ROOT-CAPTURE-INPUT-INTEGRATION-20261226.md`](../archive/management/Q10-ROOT-CAPTURE-INPUT-INTEGRATION-20261226.md)
- 2026-12-26 Q10 原生截图可行性与截图性能优化：[`../archive/management/Q10-NATIVE-SCREENSHOT-OPTIMIZATION-20261226.md`](../archive/management/Q10-NATIVE-SCREENSHOT-OPTIMIZATION-20261226.md)
- M8–M11 历史证据：`artifacts/validation/q10/`

## 10. Q10 运行时性能采集规范（强制）

> 本节为 Q10 对 [`AGENT-POLICY.md`](AGENT-POLICY.md) §14 的专项落实；不改变本规范前述授权边界。任何 Q10 真机命令仍需当前任务明确授权。

### 10.1 RetroArch 本地日志记录原则

- 测试期间完整运行日志由 Q10 本地 RetroArch 自身文件日志机制记录（`log_to_file` 开启时写入 `<appdata>/logs`，每次运行 `retroarch-YYYYMMDD-HHMMSS-PID.log`；仅无时间戳日志时兼容旧固定名 `log`）。不得用高频上传/远端日志替代本地完整记录。
- Agent 不得修改 `retroarch.cfg`、核心二进制、游戏内容或设备日志来“启用/修复”日志；若日志未开启或路径/内容异常，只读记录现状，按任务授权边界向用户报告需要用户决定的事项。
- 日志内容/文件名/可读性必须以真机实测为准；历史报告、离线测试、其他版本日志只能作为参考，不能冒充当前设备实测。

### 10.2 测试期间实时采集原则

- 优先使用现有 Host 侧 `q10ctl live`（或等价的只读 Host 轮询实现）通过现有 SSH 低频读取：
  - 仅读 RetroArch 进程存在/状态、当前日志文件是否存在/大小/修改时间/短指纹、以及从已提交字节偏移之后的**有界增量字节**（硬上限：单次 4096 B、积压超过 131072 B 时只取尾部并标记跳过量、SSH 超时 12 s、默认间隔 10 s、最小 2 s、最大 60 s、durations 有上限）。
  - Host 侧按真实日志格式过滤（错误/崩溃、警告、初始化/核心加载/运行阶段、VMRP 生命周期、真实存在的性能字段）并去重；不得实时传输完整日志、大量普通调试输出或高频重连，不得引入 Q10 常驻守护进程/设备临时文件。
  - 第一版实时偏移/状态必须能处理日志首次出现、增长、截断、替换、轮转/改名、RetroArch 重启、连接中断、偏移丢失：新日志与旧日志不得拼接；无法确认时标记 resync 并重新同步。
  - 同一时刻最多一个采集任务（Host 单采集锁）；失败记录原因、保留此前有效状态；SSH 失败/超时不得影响 Q10 本地记录，也不得自动中断游戏/RetroArch。实时信息缺失不得伪造测试成功/失败结论。
- 不得使用 `capture`/`collect-logs` 在测试期间反复拉取完整日志（每次都会创建新的 run archive）；不得在测试期间进行完整日志压缩。

### 10.3 测试结束判定原则

- 必须区分并分别记录：**游戏/测试结束**（由用户确认）、**RetroArch 进程退出/仍在运行**、**日志停止写入/仍在变化**、**SSH 连接中断/恢复**；这些状态不能互相替代。
- 测试由用户控制；运行时性能采集本身不得自动启动/停止 RetroArch、自动打开/切换游戏、模拟按键/点击或使用 UI 自动化。若无法可靠判断测试结束，必须保持“等待人工确认”，不得自动执行最终采集并标记成功。当前任务明确授权的独立启动/输入验证不属于运行时采集工具，按第 4/5/6 节执行并记录。
- 只有用户明确确认测试结束后，才允许运行 `q10ctl finalize --run-id <id> --user-confirmed`（必须带显式确认参数；无该参数时工具拒绝且不访问设备）。

### 10.4 最终完整日志采集、压缩和传输要求

1. 停止实时采集（`live` 退出/释放锁）。
2. `finalize` 只读检查进程与日志状态：两次读取（间隔 `--stability-wait`，默认 2 s）比较路径/大小/mtime/`cksum` 判断是否仍在变化；记录 RetroArch 进程状态（运行与否不自动等于游戏是否结束）。
3. 记录设备端日志文件名/路径/大小/修改时间/`cksum`（设备无 `sha256sum` 时用 `cksum`）及设备压缩工具/存储信息。
4. 压缩位置必须根据真机测试（CPU 负载、存储空间、`gzip` 可用性和实测耗时）决定：
   - 设备端压缩：`gzip -c "$LOG"` 直接流式输出到现有 SSH stdout，主机接收 `.gz` 并解压校验；不创建设备临时文件、不额外占用设备存储（若真机 `gzip` 不可用或明显不适宜则改用 Host 压缩）。
   - Host 端压缩：一次性 `pscp` 拉取完整原始日志到 Host 后再压缩；不得把 Host 压缩描述成减少网络传输量。
5. 最终传输必须单次完成并校验：Host 计算的原始日志大小与 POSIX `cksum` 必须与设备端记录一致；Host 另算原始与压缩文件 SHA256；传输后再次只读检查设备日志路径/大小/mtime/`cksum` 未变化；保留完整原始日志、压缩包、`final.json`/`meta.json`/`SHA256SUMS` 与实时记录关联。原始日志/设备文件不得修改或删除。
6. 若校验不一致、日志仍在变化、轮转/路径不明确、传输后状态无法确认或压缩不可用：必须标记证据不完整（`finalize` exit 4 或明确失败），不得判定 PASS；保留已有有效数据和失败尝试记录，不覆盖旧归档。

### 10.5 归档与错误处理

- 运行归档位于 `out/logs/test-runs/<run_id>/`（不进 Git，不覆盖旧 run，不清理旧归档）：`meta.json`、`final.json`、`SHA256SUMS`、`live/live-state.json`、`live/live-polls.jsonl`、`live/live-events.jsonl`、`live/final-attempts.jsonl`、`logs/log`、`logs/log.gz`（见 [`README-q10ctl.md`](../../tools/deploy/README-q10ctl.md)）。
- 采集失败保留此前有效快照与错误记录；不得用无限重试或高频循环掩盖失败；同一时间仅一个采集任务（`.q10ctl.lock`，仅当确认旧 owner pid 不存在时才恢复陈旧锁）。
- 实时/最终归档必须包含 run_id、时间、连接地址尝试记录（不含密钥/密码）、设备 profile、日志元数据与最终校验状态。

### 10.6 SSH/设备安全与验证边界

- 所有 SSH/SCP 必须 `-batch` + 固定 Host Key 校验（不得关闭/自动接受未知密钥）；不得打印/写入密钥或密码；不得新增覆盖主机/密钥/地址顺序的环境变量机制；不得修改设备系统/安全设置。
- 运行时性能采集自身不得自动启动/停止 RetroArch、切换内容或调用 `q10ctl key`/`click`/`launch`/`screenshot`（它们不属于采集机制）；系统授权弹窗仍不得由采集流程处理。当前任务另行明确授权的直接启动/输入/截图/有界自动化验证按第 4、5、6 节执行并单独记录审计；所有设备操作仍遵守限次/交接/安全边界。
- 真机验证必须实际完成对应项目；无法实测的能力（某压缩路径、某工具、某连接通道、某场景）标记 `NOT TESTED`/`BLOCKED` 并说明原因，不得以离线测试/模拟日志冒充真机验证。
