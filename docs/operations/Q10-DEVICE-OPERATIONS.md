# Q10 真机操作规范（强制）

> **强制必读**：任何涉及 Q10 真机的任务（包括只读查询、日志采集、部署、安装、启动/停止 RetroArch、配置/列表修改、截图、输入注入、直接启动内容）执行前必须完整阅读本文件，并同时阅读 [`../../tools/deploy/README-q10ctl.md`](../../tools/deploy/README-q10ctl.md) 与 [`../INDEX.md`](../INDEX.md)。
>
> **唯一权威**：本文件集中定义 Q10 真机的权限分级、授权边界、已验证能力、安全约束与操作流程。`AGENTS.md`/`AGENT-POLICY.md` 只保留摘要并链接本文件；工具细节/历史验证数据在 `README-q10ctl.md`；当前状态/构建身份在 [`../../PROJECT-STATE.md`](../../PROJECT-STATE.md)。
>
> **本规范不是常设授权**：当前任务必须明确包含 Q10 真机工作及范围。获得任务级授权后，按 §1 的权限分级执行；默认未授权时只读也不执行（但已授权任务内常规只读/有界测试自动化不再逐条要求额外“开发者权限”或逐次确认）。

## 1. 权限模型与核心边界

### 1.1 按真实权限与风险分级（任务级授权内的层级）

| 层级 | 范围（示例） | 执行要求 |
|---|---|---|
| **A. 常规只读与已授权测试自动化** | `q10ctl status`/`capture`/`collect-logs`/`live`/`finalize`/`screenshot`；`deploy-136.sh --check`、`migrate-content-136.sh --check`；SSH 只读文件/日志/进程检查；已授权测试计划内的 `q10ctl launch`、`q10ctl keep-awake`（有界运行期保持唤醒；`--background`/`--status`/`--stop` 为同一边界下的 Host 侧有界管理）、`q10ctl session`（绑定自动 keep-awake 的有界 Host 测试命令与归档）、`q10ctl key`、`q10ctl click`/`swipe`/`drag`/`multitouch`、root libscreen 截图检查点、测试期启动/停止 RetroArch、测试数据的备份/恢复/校验、无凭据屏幕锁定的有限上滑解锁尝试（每锁屏事件最多 2 次，§5；仅限无凭据上滑锁屏，密码锁屏自动解锁为 `BLOCKED — MANUAL INPUT REQUIRED`） | 属于当前任务明确授权的 Q10 测试范围即可直接执行，**不需要逐条再请求开发者/root 权限或人工确认**。`q10ctl` 内部使用既有固定 root SSH 密钥与单次 libscreen helper；`launch` 与 BAR 安装所需 `Q10_PASSWORD` 由环境变量提供。每次输入/启动/截图仍按各自规则写本地审计/归档。 |
| **B. 敏感写操作（需当前任务明确点名）** | `install-bar-136.sh` 安装 BAR（该脚本只提供安装，不提供卸载；卸载属于另行确认的敏感操作）；`deploy-136.sh --apply/--restore`；`migrate-content-136.sh --apply`；设备配置文件或用户数据的永久修改（超出测试备份恢复）；系统/安全/权限设置、PathTrust、host key 或密钥变更；重启设备；测试范围外的删除/清理 | 必须属于当前任务明确授权且最好点名的写操作；按工具实际权限需求执行（如 BarDeploy 需 `Q10_PASSWORD`）；执行前后只读核验身份/数据并记录结果；不得用参数绕过运行状态保护。 |
| **C. 禁止或必须人工交接** | 需要密码/凭据或未知验证的解锁（默认人工交接；如获当前任务明确授权开展受控密码输入研究，按 §5 记录，当前自动输入结论为 `BLOCKED — MANUAL INPUT REQUIRED`）、系统凭据、真实系统安全确认弹窗、未知界面、可能破坏用户数据且无法确认的操作、跳过 host key 校验、无界循环/重试、把测试范围扩大到未授权内容/设备 | 停止自动操作、保留现场、只读记录证据并交接（§7）。禁止绕过安全机制或无限重试。 |

说明：普通自动化（状态/日志/截图/启动/按键/触摸）不需要“开启开发者模式”或逐命令 root 许可；这些操作实际使用的权限已经封装在既有 `q10ctl` 传输与 helper 中，不修改持久安全配置。BAR 侧载仍按现有 BarDeploy 与设备开发状态要求执行（本次任务未授权安装新 BAR 时不得安装）。

### 1.2 始终保留的安全硬边界

- **用户数据保护**：测试前备份受影响配置/列表/存档（§6）；测试后恢复并校验；禁止在未确认归属时删除数据或备份。
- **操作审计**：`q10ctl key` 与触摸手势命令（`click`/`swipe`/`drag`/`multitouch`）每次调用追加 `out/logs/input-events.jsonl`；`launch`、`screenshot`、`capture`、`live`/`finalize` 写 Host run 归档与校验清单；报告记录命令参数、结果、截图/日志证据。
- **限次与异常停止**：同一启动方法每个失败场景最多 2 次（第二次须有新证据或修复）；不同启动方法须先分析前次证据；自动异常恢复最多 2 轮；无凭据屏幕锁定上滑解锁每锁屏事件最多 2 次（失败先分析再做第二次，仍失败停止交接，§5）；同一输入动作/相同失败无新证据不得重复；截图失败（exit 3）不是重试信号；禁止无界循环/重试（§7）。
- **凭据与传输**：SSH 始终 `-batch` + 固定 host key 校验；密码/密钥不入仓库、日志、报告或 Git；legacy BarDeploy 的 JVM argv `-password` 限制仅限明确授权的安装/启动命令，不得包入循环脚本或扩大到其他命令。
- **工具通用性**：`q10ctl` 不得为单个游戏/核心硬编码内容名、坐标、按键序列或遍历查找逻辑；测试内容/坐标由显式命令参数提供；游戏专用流程只存在于任务调用与报告中。
- **不隐藏失败**：失败尝试保留证据；不吞错误、不伪造 PASS、不弱化验证。

## 2. 设备连接、身份与凭据

- **连接方式**：现有 Tailscale SSH（`plink`/`pscp`，`-batch`，固定 host key `SHA256:OiFtjdurVikFuGGihdplNqdJhjxvKFQSNNigSVB0szU`；不得关闭校验或自动接受未知密钥）。
- **地址探测顺序**：
  - `q10ctl` 固定 `192.168.123.108` → `169.254.0.1` → `100.74.248.99`，不可覆盖（不支持 `Q10_HOST`/`Q10_HOSTS`）。
  - `deploy-136.sh` 默认 `169.254.0.1` → `192.168.123.108` → `100.74.248.99`，支持 `Q10_HOST`（显式指定）与 `Q10_HOSTS`。
  - `migrate-content-136.sh` 不自动探测，使用 `Q10_HOST`（及 `Q10_USER`/`Q10_KEY`/`Q10_HOSTKEY`）。
- **密钥**：`q10-root/keys/id_rsa.ppk`（受保护本地路径，不提交、不复制）。
- **设备密码**：仅由用户按需提供，仅用于当前已授权命令；不写入仓库/临时文件/日志/Git，不主动在命令行明文回显。`install-bar-136.sh` 与 `q10ctl launch` 的 legacy BarDeploy 会把 `Q10_PASSWORD` 作为 `-password` 传入 JVM argv（既有实现限制；`q10ctl` 对捕获输出做 `[REDACTED]`）；不得记录密码或把该限制扩大到其他命令。不得用 `Q10_SKIP_RUNNING_CHECK=1` 绕过运行状态保护。
- **当前 profile**：Package-Name `com.RetroArch`，Package-Id `gYABgCVlRf6IPt9rEjoC-3ISxas`，完整应用 ID `com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas`，version `1.3.6.3`；app 目录 `/apps/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas`；appdata 数据目录 `/accounts/1000/appdata/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/data`；cores 目录 `<appdata>/data/cores`；日志目录 `<appdata>/logs`；配置 `/accounts/1000/shared/misc/retroarch/retroarch.cfg`。正式 BAR 为 M11 unsigned release-mode sideload（身份见 `PROJECT-STATE.md`）；历史 1.0.2 profile 仅作非默认 legacy reference。
- **日志选择**：只读检查 `<appdata>/logs`，优先最新 `retroarch-YYYYMMDD-HHMMSS-PID.log`，仅在没有时间戳日志时回退历史名 `log`；无候选时 `collect-logs`/`finalize` fail closed。日志内容/存在性以真机实测为准。
- **传输通道一致性**：`deploy-136.sh`/`migrate-content-136.sh` 等其他通道的运行时性能采集同样遵守 §10 与 `AGENT-POLICY.md` §14；通道可用性分别评估，不因某一通道失败推断其他通道。

## 3. 工具能力与操作矩阵

所有工具均为主机侧脚本；下表“层级”对应 §1.1（A=任务授权范围内常规操作；B=需任务明确点名的敏感写操作）。完整参数/实现/证据引用见 [`README-q10ctl.md`](../../tools/deploy/README-q10ctl.md)。

| 工具/命令 | 能力与边界 | 层级/记录 |
|---|---|---|
| `q10ctl status [--json]` | 只读探测 profile、连接、config 摘要、日志、进程、设备工具、core cksum/size（本地 `artifacts/cores/vmrp_libretro_qnx.so` 可读时动态计算期望值，缺失报 `unverified`） | A；只读 |
| `q10ctl capture --label <label> [--no-screenshot]` | 只读设备 + Host run 归档；默认 root libscreen 截图，`--no-screenshot` 跳过；截图失败 exit 3，不重试 | A；写 Host 归档 |
| `q10ctl collect-logs [--label <label>]` | 只读拉取当前日志到新 run 目录；无日志 fail closed；旧式一次性命令，不得测试期间循环调用 | A；写 Host 归档 |
| `q10ctl screenshot --label <label>` | root libscreen `screen_read_display` 读取主显示并写 Host PNG/meta/`SHA256SUMS`；设备只读、不触发系统 Allow 弹窗；失败 exit 3 | A；有界检查点/归档 |
| `q10ctl key (--key <name> \| --combo <k1+k2>) [--action tap\|down\|up] [--hold-ms <ms>]` | root libscreen `screen_inject_event` 注入键盘事件；命名键/显式 `0xHEX`；down/up/tap/combo（≤8 键，hold ≤5000 ms）；每次写 `out/logs/input-events.jsonl` 审计；不写设备文件 | A；每次审计；默认禁止凭据/未获授权的需密码锁屏/盲点未知界面（无凭据上滑解锁及经明确任务授权的受控密码输入研究见 §5） |
| `q10ctl click --x <px> --y <px> [--hold-ms <ms>]` | 共享触摸引擎单指点击（type 100 down → 102 release；有界 hold；`finally` 释放）；坐标显式提供；每次写审计 | A；每次审计；默认禁止凭据/未获授权的需密码锁屏/盲点未知界面（无凭据上滑解锁及经明确任务授权的受控密码输入研究见 §5） |
| `q10ctl swipe`/`drag` | 共享触摸引擎单指路径移动（`--from/--to` 或 `--path` 多路点；type 100/101/102；可选 start/end hold 覆盖长按移动/拖拽）；固定边界坐标 0..4095、路点≤16、steps≤32、duration/hold≤5000 ms、总事件≤512、总延迟≤15000 ms；每次写审计 | A；每次审计；默认禁止凭据/未获授权的需密码锁屏/盲点未知界面（无凭据上滑解锁及经明确任务授权的受控密码输入研究见 §5） |
| `q10ctl multitouch` | 共享触摸引擎多点同时触摸（显式 `--pointer id:x,y` 与可选 `--move id:x,y`；最多 8 个并发 id；同上有界事件/时长；`finally` 释放仍按下指针）；每次写审计 | A；每次审计；默认禁止凭据/未获授权的需密码锁屏/盲点未知界面（无凭据上滑解锁及经明确任务授权的受控密码输入研究见 §5） |
| `q10ctl keep-awake [--duration <seconds>] [--background\|--stop\|--status] [--run-id <id>]` | root libscreen `SCREEN_WINDOW_MANAGER_CONTEXT` 持有 16x16 透明 `SCREEN_PROPERTY_IDLE_MODE=KEEP_AWAKE` 窗口；默认 1800 s、最大 14400 s；仅在授权测试中使用；不写设备文件/PPS/持久配置，停止后销毁窗口并在新 context 验证显示 `KEEP_AWAKE` 计数严格回到基线（查询失败或不等即失败）；本地 SIGINT/SIGTERM 会终止本地 `plink` 进程并报告远端清理未确认；`--background` 启动独立 Host supervisor 持续保持（单一后台锁、归档 state/meta/log，支持 `--status` 读取 Host 状态与 `--stop` 定向 TERM 及独立 KEEP_AWAKES/helper pid 清理校验）；无需 `Q10_PASSWORD` | A（当前任务明确授权的自动化测试期）；结果 JSON/归档记录 |
| `q10ctl session --label <label> --duration <s> [--poll-interval <s>] -- <host-command...>` | Host 侧有界测试会话：记录测试前后只读设备状态/navigator/内存，自动启动并严格清理 keep-awake，运行 Host 命令并原样归档 `session/test.log`（不脱敏/无大小上限：不得在 session 内运行输出凭据的命令）；SIGINT/SIGTERM（exit 130）或 duration（exit 124）终止命令进程组并验证 keep-awake 清理；可选低频 `live` 轮询（附加 `device_state`/`process_metrics`）；不持有 collection lock（允许子命令 `launch`/`key` 等），不自动启动/停止内容；SIGKILL 无法触发清理，残留 helper 最长持窗至 duration 上限 | A（当前任务授权）；本地归档 |
| `q10ctl launch --content <device-path> [--core <name-or-path>]` | 校验白名单内容/核心路径；要求 RetroArch 未运行且无陈旧请求；原子写应用私有一次性 `<appdata>/data/q10-launch-request` 并回读；调用 BarDeploy `-launchApp` 一次（需 `Q10_PASSWORD`，输出脱敏）；等待 4 s 后核对进程运行与请求消费；写 Host run 归档（request/meta/SHA256SUMS）；不修改配置/列表，不重试 | A；每次显式启动记录；限次见 §4/§7 |
| `q10ctl live [--label ...] [--run-id ...] [--interval ...] [--duration ...]` | 测试期低频（默认 10 s，2–60 s；duration 默认 1800 s 最大 7200 s）有界只读轮询：进程、日志元数据/大小、过滤后的关键事件；不传完整日志/不压缩；单采集锁 | A；只读；不得自动启动/输入/截图 |
| `q10ctl finalize --run-id <id> --user-confirmed [--compression auto\|host\|device]` | 仅在用户确认测试结束后：稳定性检查、设备 size/cksum、一次性完整传输、Host 压缩/解压与校验归档；证据不完整 exit 4（不是 PASS） | A；只读设备 + Host 归档 |
| `deploy-136.sh --check` | 只读检查（固定摘要；UID/GID 未设置时从已安装 app 探测）；`--apply` 前检查 RetroArch 是否运行 | A（`--check`）/ B（`--apply`） |
| `deploy-136.sh --apply` / `--restore <backup-dir>` | 写设备：备份/合并配置/部署 cores/info/runtime/font/属主权限 或恢复备份 | B；需显式任务授权 |
| `install-bar-136.sh <device-ip> <bar-file>` | 校验 BAR manifest（`com.RetroArch`/`gYABgCVlRf6IPt9rEjoC-3ISxas`/`1.3.6.3`），需显式 BAR 路径（无默认 BAR/不回退旧 RC），经 BarDeploy 安装，需 `Q10_PASSWORD`；不自动启动应用 | B；需显式任务授权；密码/JVM argv 限制见 §2 |
| `migrate-content-136.sh --check` / `--apply` | `--check` 只读；`--apply` 复制 SD 内容到内部存储并改权限（需 `Q10_HOST`） | A（`--check`）/ B（`--apply`） |
| `build-cycle.sh <build\|check\|logs\|all\|deploy>` | 无默认子命令；`build`/`check`/`logs`/`all`（`WITH_DEVICE=1` 才拉日志，用 `q10ctl` 并核对本次 cycle run）；`deploy` 仅 `APPLY=1` 执行 `--apply` | A（非 deploy）/ B（deploy） |

### 3.1 已验证技术能力与真实限制

- **root libscreen 截图**：设备系统 Python 3.2 + `ctypes`/`libscreen.so.1`，由 root SSH 通过 `/base/bin/on -A allow,setuid,all,inherit /usr/bin/setuidgid apps /usr/bin/python3.2` 只对单次 helper 进程树授予 `PROCMGR_AID_SETUID`，stdin 注入固定脚本并 `os.setuid(0)`；`SCREEN_DISPLAY_MANAGER_CONTEXT`（flags 8）+ RGBA8888 pixmap + `screen_read_display`，实测 720×720、2 displays、index 0、stride 2944、raw 2,119,680 B；Q10/armle 上 RGBA8888 回读字节序为小端 **BGRA**，helper 64 KiB 分块流式输出，Host 校验/裁 padding/转 RGB/编码 PNG。设备端无文件写入、无自定义 ELF、不调用 `screencapture`、不写 PPS、不触发/点击系统 `Allow`；helper 不修改持久安全设置。`key`/`click`/`swipe`/`drag`/`multitouch` 复用同一 helper bootstrap 与 `SCREEN_INPUT_PROVIDER_CONTEXT`（flags 2，fallback `SCREEN_WINDOW_MANAGER_CONTEXT` flags 1）。
- **键盘注入（`key`）**：`SCREEN_EVENT_KEYBOARD` 事件同时设置 `KEY_CAP`、`KEY_SYM`、`KEY_FLAGS=SYM_VALID|CAP_VALID|(KEY_DOWN for down)`、`KEY_MODIFIERS=0`、`SEQUENCE_ID`；Phase 0 修复了仅设 SYM 未设 CAP 的缺陷（RetroArch `qnx_input` 读取 CAP）。命名键包含字母/数字/return/backspace/arrows/home/menu/send/end/back/volume/mute/power/shift/ctrl/alt/caps-lock 等及 `0xHEX`；`tap`/`combo` 在 finally 尝试 up，显式 `down` 需另行 `up`。`out/logs/input-events.jsonl` 写入每次调用结果；exit `0` 仅表示注入调用返回成功且审计写入，不保证 UI 行为；`1` 注入/传输/部分释放/审计失败；`2` 参数错误。
- **触摸注入（`click`/`swipe`/`drag`/`multitouch`）**：共享有界 pointer 事件引擎，属性顺序 `TYPE` → `DEVICE_INDEX`/`TOUCH_ID`/`TOUCH_ORIENTATION`/`TOUCH_PRESSURE`/`TOUCH_TYPE`/`SEQUENCE_ID` → `POSITION`/`SIZE`/`SOURCE_POSITION`/`SOURCE_SIZE` 数组（数组先于 TYPE 会失败）；事件 type 100 down/101 move/102 release；`click` down 后 hold（默认 80 ms，最大 5000 ms）；`swipe`/`drag` 沿显式路径插值移动，`drag --hold-ms` 可做长按移动；`multitouch` 按显式 pointer id 同时按下/移动/释放（最多 8 个）；固定边界：坐标 `0..4095`、路点≤16、steps 1..32、duration/hold 0..5000 ms、事件≤512、总延迟≤15000 ms；`finally` 尝试释放仍按下指针；坐标/路径/键值由调用者显式提供；exit 同 `key`，`swipe`/`drag`/`multitouch` 审计 schema 为 `q10ctl/touch-event/1`。
- **无凭据屏幕锁定上滑解锁（2026-12-26 Phase 3 真机验证）**：仅当锁屏为无凭据上滑锁屏（时钟/相机/锁孔画面，无密码或凭据输入）时，单次自下而上的上滑手势（`q10ctl swipe`，坐标由操作者按当前 720×720 屏幕显式提供）可将 `passwordLocked`/`screenLocked` 转为 `notLocked` 并显示应用网格；Phase 3 真机 2 个锁屏事件各 1 次尝试成功（共 2 次尝试，0 失败）。每锁屏事件最多 2 次尝试；若出现密码/凭据输入、未知界面或 2 次失败则停止并按 §7 人工交接。**该能力仅适用于无凭据上滑锁屏；密码锁屏自动输入已验证为 `BLOCKED — MANUAL INPUT REQUIRED`（§5），不得将无凭据上滑成功外推到密码锁屏。**
- **直接启动（`launch`）**：内容白名单根 `/accounts/1000/removable/sdcard/ROMS/`、`/accounts/1000/shared/misc/retroarch/content/`（或 user_path/content，设备端实现）与 `<appdata>/data/cores/*.so`；Host `q10ctl` 做词法校验，设备端 `platform_qnx.c` 做权威文件系统校验；请求文件 `O_NOFOLLOW` 常规文件 ≤2048 B、读取后 unlink 消费、严格三行 `version=1`/`core=/content=`、逐级 `lstat` 拒绝符号链接父目录；无效/缺失请求被消费/忽略并记录警告，不影响普通菜单启动。`launch` 拒绝 RetroArch 已运行/陈旧请求，工具内不重试，不修改配置/列表；RetroArch 自身可能在启动/退出时更新 `content_history.lpl`（§6 备份恢复）。
- **限制**：`q10ctl` 实现十四个命令（上表）；不支持直接 kill/reboot/通用无界 UI 自动化/任意权限或系统配置修改；不读取 `content_history.lpl`；设备无 `gzip`（设备端压缩路径离线验证，真机不可用，`finalize` 实际使用 Host 压缩）；`screenshot`/`capture` 失败 exit 3 不是重试信号；`key`/`click` 可能改变焦点/锁屏状态；`launch` 不单独证明画面/功能，需结合日志/截图；`keep-awake --background` 单后台 supervisor、总时长仍 ≤14400 s，`session` 同时长上限与 keep-awake 一致；运行时性能采集见 §10。
- **外部覆盖**：仅 `PLINK`、`PSCP`、`Q10_MAX_LOG_BYTES`；SSH 用户 `root`、密钥路径、pinned host key、固定地址顺序、profile 身份/路径不可由环境变量覆盖；`Q10_MAX_LOG_BYTES` 非负整数（默认 33554432，0 禁用裁剪；仅 legacy `capture`/`collect-logs` 裁剪，`finalize` 始终完整归档）。

## 4. 直接启动、输入与截图自动化

### 4.1 直接启动

- 直接启动已通过真机验证（MRP《神兽传说》加载、异常停止后恢复），是已授权 Q10 测试的**标准启动方式**；手工通过界面启动仍可作为人工步骤或回退。
- 使用 `q10ctl launch --content <白名单路径> [--core <核心名或路径>]`：每次启动前确认 RetroArch 未运行；启动后通过日志/进程/截图确认加载结果；不得通过修改 `content_history.lpl`/播放列表/配置间接启动；不得为单游戏在工具内硬编码路径。
- 同一启动方法每个失败场景最多尝试 2 次，第二次必须基于前次证据/修复；不同方法须先分析前次证据；自动异常恢复最多 2 轮；达到上限后停止并报告，不盲目重试。正常测试会话内按计划启动不同内容不视为异常重试，但每次必须记录。
- 未知界面、需要密码/凭据的锁屏、真实系统安全弹窗按 §5/§7 处理；无凭据上滑锁屏按 §5 最多 2 次上滑尝试（密码锁屏自动输入为 `BLOCKED — MANUAL INPUT REQUIRED`）。

### 4.2 键盘与触摸输入自动化

- `q10ctl key` / `q10ctl click` 已真机验证（RetroArch 菜单切换、游戏自身声音提示确认、通用按键注入）；`swipe`/`drag`/`multitouch` 共享同一有界触摸引擎（Phase 3 真机验证记录见对应报告）。在已授权测试计划内可执行有界自动化验证序列，每个按键/触摸手势都写本地审计；坐标/路径/键值必须由命令参数显式传入，工具实现保持游戏无关。
- 执行前检查当前界面截图或已有证据，只对确认的已知界面操作；涉及未知界面/弹窗/需要密码或凭据的锁屏/破坏性按钮默认必须停止交接（经当前任务明确授权的受控密码输入研究按 §5 记录，当前密码锁屏自动输入结论 `BLOCKED — MANUAL INPUT REQUIRED`）；按键/点击后记录截图/日志结果并评估状态变化。
- 同一动作/序列无界面效果时最多按限次分析（第 2 次须有新证据/修复），不得连续盲试；输入注入退出码 0 不等于 UI 行为符合预期。
- **已验证输入兼容性（2026-12-26 Phase 2）**：MRP《神兽传说》经 `q10ctl launch` + `key`/`click` 验证四向/确认/取消/软键/RetroArch 热键/触摸；Java core 通过《植物大战僵尸》《贪吃蛇3》《Pac-Man》验证键盘/游戏按键，并经 `multitouchdemo.jar` fixture 验证修复后的指针计数/坐标（单指；修复见 `projects/retroarch` `bad00947c`）。不同游戏支持差异与未测项见 [`../archive/management/Q10-PHASE2-POLICY-INPUT-COMPATIBILITY-20261226.md`](../archive/management/Q10-PHASE2-POLICY-INPUT-COMPATIBILITY-20261226.md)；不得把单一核心/游戏结果推断到其他内容。
- **已验证输入兼容性（2026-12-26 Phase 3）**：`q10ctl` 1.7 触摸引擎在 `multitouchdemo.jar` 上验证了 click、路径 swipe、长按 drag、双指静态与移动（`MPT events=2→15→23→25→41`；核心 pointer/multitouch 通路，不代表游戏支持）；`devicedemo.jar` 验证 QNX keymap `Tab`→SOFT_LEFT（-6）、`Backspace`→SOFT_RIGHT（-7）、`Escape`→CLEAR（-8）核心回调，`minus`/`equals` 经 Host LUT 回归与真机注入审计验证（Java 无对应 key 映射）；注意当前设备配置 `input_exit_emulator="escape"`，注入 `Escape` 同时触发 RetroArch 正常退出热键。MRP 退出/Java 退出/其他核心关闭内容均归一化到主菜单（见 Phase 3 报告）；Java 游戏级点击响应（Snake3 打开 Player name）不等同坐标命中映射，MRP《愤怒的小鸟》拖拽尝试伴随 VMRP native ARM fault（游戏/内容级故障记录，未重试）。详见 [`../archive/management/Q10-PHASE3-INPUT-STATE-RELIABILITY-20261226.md`](../archive/management/Q10-PHASE3-INPUT-STATE-RELIABILITY-20261226.md)。
- 输入映射/核心实现事实以 `projects/retroarch`/`projects/java`/`projects/mrp` 源码与实测日志为准；不同核心/游戏结果不得互相推断。

### 4.3 截图检查点

- root libscreen 截图是标准截图路径，**不需要系统 Allow**；无需等待或确认系统截图弹窗。
- 在测试计划内按检查点进行有界截图（如操作前、关键操作后），每次调用创建新的 `out/logs/test-runs/<run_id>/` 归档（`screenshot.png`、`meta.json`、`SHA256SUMS`），设备只读；不要无目的循环截图或轮询；截图失败 exit 3 记录后停止分析，不循环重试。
- `q10ctl capture` 默认附带截图并归档状态/日志；`--no-screenshot` 可跳过；设备端无写入。

## 5. 系统授权、弹窗与锁屏边界

- **无凭据屏幕锁定上滑解锁（仅限无凭据上滑锁屏）**：若锁屏仅为时钟/相机/锁孔画面且没有密码/凭据输入要求，可用 `q10ctl swipe` 执行一次自下而上的有界上滑手势尝试解锁（坐标由操作者按当前屏幕显式传入，工具不硬编码）；每锁屏事件最多 2 次尝试，第 2 次前必须先检查截图/导航状态分析前次原因，无新证据不得重复；解锁后以截图与 `isDeviceLocked::notLocked` 核验。若出现密码/凭据输入、密码拒绝、真实系统安全确认或未知界面，立即停止并按 §7 人工交接。**该能力不代表密码锁屏可自动解锁。**
- **密码锁屏自动解锁（`BLOCKED — MANUAL INPUT REQUIRED`）**：2026-12-26 Phase 3 收尾阶段在用户明确授权下进行了一次受控密码输入验证（密码仅从用户授权文件经环境变量读取，不写入仓库/日志/审计/报告）。设备处于 `isDeviceLocked::passwordLocked` 时，root libscreen `screen_inject_event` 的键盘事件未到达导航器锁屏密码输入路径：1 次完整密码提交（8 位数字 + Return，注入事件全部 rc=0）后界面无变化、状态保持 `passwordLocked`（证据见 Phase 3 报告 §6.2）。该尝试为用户授权、非越权。**结论：自动输入密码解锁暂不可行，`BLOCKED — MANUAL INPUT REQUIRED`；不得将无凭据上滑解锁的成功扩大解释为密码锁屏也能自动解锁。**按用户指示不再继续尝试密码注入、虚拟键盘或其他密码提交方式；未获新的明确任务授权前不得重复。默认禁止自动输入/猜测锁屏密码或凭据。
- **设备当前锁屏配置（2026-12-26 用户确认；本次固化未执行 Q10 操作，也不授权修改设备设置）**：已改回**图片解锁**方式；自动锁定超时临时调整为 **2 分钟**（2026-12-26 Security Timer Reset 研究任务配置）。未来在获得明确任务授权后，可研究是否能通过合规的系统设置、测试流程或其他可靠方式减少自动锁定对长时间自动化测试的干扰；仅允许在明确授权的测试任务中使用有界 `q10ctl keep-awake` 运行期保持唤醒，不修改设备持久锁屏配置，也不授权修改设备安全设置。
- **真实系统安全确认/权限请求**：一律停止自动操作并人工交接（§7），不得用 `q10ctl click`/触摸手势/`key` 自动点击确认、绕过或规避；需要密码/凭据的解锁、系统凭据、未知权限请求、可能破坏用户数据的界面同样停止并交接。
- **系统 `screencapture`/截图手势**：`q10ctl` 不调用该系统路径（root libscreen 截图已满足自动化需求，不触发 Allow）。如任务明确要求使用系统 `screencapture`，该路径会产生设备照片/系统弹窗等副作用，其系统 Allow 确认默认人工；不得作为常规自动化截图机制，也不得自动点击/绕过 Allow。完整系统链路当前未作为自动化支持项验证。
- **应用/游戏自身对话框**（例如游戏声音选择）：在任务授权且已确认界面的前提下可由 `q10ctl key`/触摸手势处理，保留点击前后截图/审计。
- **未知/状态不明界面**：停止输入、保留现场、只读截图/日志记录后交接。

## 6. 用户数据保护与恢复

- 任何可能启动/操作游戏、配置、列表或存档的 Q10 测试前，先只读盘点并备份受影响数据（至少：`retroarch.cfg`、`retroarch-core-options.cfg`、`content_history.lpl`、相关 `saves/` 目录；保留 cksum/size 或 Host 副本/压缩归档）。不得覆盖或删除既有历史备份。
- 启动/退出可能使 RetroArch 更新 `content_history.lpl` 或游戏写存档；测试结束后必须按备份恢复被测试改动的配置/列表/存档（除非任务明确要保留新存档），并再次只读校验 cksum/size 与备份一致；确认测试游戏存档目录未产生未授权的永久变化。
- 清理仅限本次任务创建且确认归属的临时请求/测试文件（如 `q10-launch-request` 已被 RetroArch 消费删除；不得删除系统/用户文件或历史备份）；保留全部日志、截图、审计与校验信息。
- 正常结束测试会话时停止 RetroArch（优先正常停止/按任务授权方式）；最终只读核验无残留进程、无临时请求、camera/PPS 等未被意外改动，并记录最终设备状态。

## 7. 人工交接、限次与异常停止

需要人类完成的 Q10 操作必须暂停在明确交接点，说明：

1. **具体动作**（例如：输入锁屏密码 / 确认真实系统权限弹窗 / 手工打开游戏作为回退）。
2. **为什么需要人工**（例如：密码锁屏自动输入当前 `BLOCKED — MANUAL INPUT REQUIRED`，需人工输入；真实系统安全确认需要用户判断；未知界面无法确认内容；无凭据上滑解锁尝试已达 2 次上限）。
3. **完成后如何告知 Agent**（例如：回复“已解锁，当前在主屏”）。

等待用户不是设备失败，不得用重复启动/截图/模拟输入绕过。

- **必须立即停止并交接**：需要密码/凭据或未知验证的锁屏、凭据、真实系统安全确认/未知权限弹窗、未知界面、可能破坏用户数据的操作、传输/状态连续异常且无新证据、达到启动/恢复/无凭据上滑解锁限次。
- **自动异常恢复**：仅在当前任务授权且符合限次规则时执行；异常停止（如 `kill`）测试必须明确属于任务范围、记录 PID/信号/无新 core dump 与状态，异常后恢复最多 2 轮。
- **不隐藏失败**：失败尝试、日志、截图、审计保留；报告中区分 `PASS`/`PASS WITH ISSUES`/`FAIL`/`NOT TESTED`/`NOT VERIFIED`。
- **禁止**：无新证据重复同一失败命令、无限重试/循环、在未知界面盲点、未获当前任务明确授权时自动输入/处理凭据或需要密码的锁屏、猜测/试错锁屏密码、未经新授权继续密码注入/虚拟键盘或其他密码提交方式、无凭据上滑解锁超过 2 次尝试、修改列表/配置间接启动、绕过 host key/安全机制。

## 9. 验证、报告与相关文档

- 真机验证必须实际执行对应操作；未执行/证据不足的能力标 `NOT TESTED`/`NOT VERIFIED`，不得以离线测试/模拟冒充真机结果。
- 每个维护任务形成报告（放入 `docs/archive/management/` 并在 `docs/INDEX.md` 登记），记录修改、命令参数、截图/日志/归档、数据校验、失败尝试、限次使用、未测项与独立审查结果；当前状态只在 `PROJECT-STATE.md` 更新。

### 相关文档与历史证据

- 工具说明与实现/验证细节：[`../../tools/deploy/README-q10ctl.md`](../../tools/deploy/README-q10ctl.md)
- 构建与验证（不执行 Q10 操作）：[`../BUILD-AND-VALIDATION.md`](../BUILD-AND-VALIDATION.md)
- 当前状态/正式 BAR/Q10 当前构建：[`../../PROJECT-STATE.md`](../../PROJECT-STATE.md)
- 通用治理规则（所有设备/通道）：[`AGENT-POLICY.md`](AGENT-POLICY.md)
- M11 结项报告（历史）：[`../PROJECT-CLOSEOUT.md`](../PROJECT-CLOSEOUT.md)
- Q10 维护报告与证据：`docs/archive/management/Q10-*.md`、`QNX-*.md`、`MRP-*.md`；M8–M11 历史证据：`artifacts/validation/q10/`。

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
- 运行时性能采集自身不得自动启动/停止 RetroArch、切换内容或调用 `q10ctl key`/触摸手势/`launch`/`screenshot`（它们不属于采集机制）；系统授权弹窗仍不得由采集流程处理。当前任务另行明确授权的直接启动/输入/截图/有界自动化验证按第 4、5、6 节执行并单独记录审计；所有设备操作仍遵守限次/交接/安全边界。
- 真机验证必须实际完成对应项目；无法实测的能力（某压缩路径、某工具、某连接通道、某场景）标记 `NOT TESTED`/`BLOCKED` 并说明原因，不得以离线测试/模拟日志冒充真机验证。
