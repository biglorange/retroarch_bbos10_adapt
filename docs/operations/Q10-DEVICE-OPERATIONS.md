# Q10 真机操作规范（强制）

> **强制必读**：任何涉及 Q10 真机的任务（包括只读查询、日志采集、部署、安装、启动/停止 RetroArch、配置/列表修改、截图请求）执行前必须完整阅读本文件，并同时阅读 [`../../tools/deploy/README-q10ctl.md`](../../tools/deploy/README-q10ctl.md) 与 [`../INDEX.md`](../INDEX.md)。
>
> **本规范只定义边界，不是常设授权。** 每次 Q10 SSH 连接、停止/启动 RetroArch、读取/写入配置或列表、安装/部署，仍必须有当前任务的明确用户授权。默认只读。
>
> 项目当前状态见 [`../../PROJECT-STATE.md`](../../PROJECT-STATE.md)（`PROJECT-CLOSED / MAINTENANCE-ONLY`，不创建 M13）。

## 1. 核心原则

1. **默认只读**；任何设备写、安装、启动、停止、截图都必须属于当前已授权任务。
2. **命令启动/停止 RetroArch ≠ 可以自动打开游戏**。Q10 的游戏选择与打开必须由用户手工完成。
3. **系统授权和截图授权只能由用户手工确认**；Agent 不得自动点击、模拟按键、绕过或循环等待。
4. **遇到人工步骤必须暂停交接**，不得把“等待用户授权”当成设备失败而反复重试。
5. **一次授权一次受控操作**；记录结果与证据，失败先只读检查日志/进程，再决定是否需要用户介入。

## 2. 设备连接与只读事实

- 连接方式：现有 Tailscale SSH（`plink`/`pscp`，`-batch`，固定 host key `SHA256:OiFtjdurVikFuGGihdplNqdJhjxvKFQSNNigSVB0szU`，不得关闭 host key 校验或自动接受未知密钥）。
- 探测地址顺序按工具区分：
  - `q10ctl` 固定顺序 `192.168.123.108` → `169.254.0.1` → `100.74.248.99`，不可覆盖（不支持 `Q10_HOST`/`Q10_HOSTS`）。
  - `deploy-136.sh` 默认顺序 `169.254.0.1` → `192.168.123.108` → `100.74.248.99`，支持 `Q10_HOST`（显式指定、跳过探测）与 `Q10_HOSTS`（覆盖顺序）。
  - `migrate-content-136.sh` 不自动探测地址，使用 `Q10_HOST`（或 `Q10_USER`/`Q10_KEY`/`Q10_HOSTKEY` 环境变量）。
- 密钥：`q10-root/keys/id_rsa.ppk`（受保护本地路径，不提交、不复制）。
- 设备密码：仅由用户按需提供，仅用于当前已授权的安装/操作；**不得写入仓库文件、临时文件、日志或 Git，不得在命令回显/脚本中明文记录**。已知限制：`install-bar-136.sh` 调用 legacy BarDeploy 时会把 `Q10_PASSWORD` 作为 `-password` 参数传给 Java 进程，密码会出现在 JVM argv 中；这是该脚本的既有实现，仅在用户明确授权安装时使用，不得把它包装进日志/循环脚本，不得将此限制用于其他命令。不要在 shell 历史中内联密码，优先由用户在受控交互中提供环境变量。
- 当前正式应用包：Package-Id `gYABgCVlRf6IPt9rEjoC-3ISxas`，完整应用 ID `com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas`（`com.RetroArch`，版本 `1.3.6.3`）；正式 BAR 为 M11 unsigned release-mode sideload（见 `PROJECT-STATE.md`）。

## 3. 可通过命令执行的操作（仅在任务明确授权前提下）

- 可以通过现有 Tailscale SSH 连接设备。
- 可以使用命令正常停止 RetroArch。
- 可以使用命令启动或重新拉起 RetroArch（**仅限当前任务明确授权且非自动重试循环**；每次启动必须有明确测试目的，并记录启动结果；系统授权边界见第 5 节）。
- 可以读取设备状态、文件和日志（如 `pidin ar`、`cksum`、`ls`、读取 `retroarch.cfg`、日志文件）。
- 可以按已批准测试计划修改允许修改的配置。
- 可以写入或更新最近游戏列表（例如 `content_history.lpl`），**仅用于记录和准备入口，不能作为自动启动游戏的手段**。
- 可以通过 SSH 观察运行状态和采集日志。

**明确禁止**：命令停止/启动 RetroArch 不代表可以自动打开游戏；不得用任何命令、脚本、宏、模拟按键、UI 自动化或其他方式自动打开游戏。

## 4. 不允许自动打开游戏

Q10 的游戏选择和打开**必须由用户手工完成**。

- Agent 不能通过命令、脚本、宏、模拟按键、UI 自动化或其他方式自动打开游戏。
- 不得通过修改最近游戏列表、播放列表或配置文件来间接触发游戏加载。
- 更新最近游戏列表只允许用于记录和准备入口，不能将其作为自动启动游戏的手段。
- Agent 可以准备测试所需的内容路径和列表。
- 用户必须在 Q10 上手工选择并打开指定游戏。
- 游戏打开后，Agent 可以通过 SSH 观察进程和日志，继续执行不涉及 UI 操作的验证。
- 不得因为游戏没有自动打开，就反复修改播放列表、重新启动 RetroArch 或尝试其他自动化方法。
- 历史报告中出现的“自动 launch/多次启动/多周期”是过去受控验证记录，不是可自行复现的授权；不得据此编写自动启动循环。

## 5. 更新 RetroArch 后的系统授权

更新 RetroArch 后，首次启动可能出现 BB10 系统授权请求，需要用户手工辅助。

- 在已获当前任务明确授权的前提下，Agent 最多执行**一次**计划内的 RetroArch 启动命令。
- 如果系统出现授权请求，必须**停止后续自动操作**，明确告知用户需要手工处理。
- 必须等待用户手工确认 `Allow` 后，Agent 才能继续观察和执行后续步骤；等待期间只允许只读检查日志/进程，不得继续启动或执行后续设备操作。
- 不得自动点击、模拟按键或绕过系统授权。
- 不得因为进程没有正常出现而无限重复启动。
- 不得在授权状态不明时反复停止和拉起 RetroArch。
- 每次启动都应有明确测试目的，并记录启动结果（时间、命令目的、PID/进程状态、日志位置、是否出现授权请求）。
- 如果一次启动未能完成，应先只读检查日志和进程状态，再判断是否需要用户参与，**不得进入无上限的重试循环**。

## 6. 截图权限

Q10 截图会触发系统授权弹窗。

- 在已获当前任务明确授权的前提下，Agent 可以在必要时请求一次截图。
- **每次截图都需要用户单独手动确认 `Allow`**。
- 一次授权只对应用户确认的那次截图。
- 不得自动点击 `Allow`。
- 不得批量请求截图，也不得反复等待或重试授权。
- 未得到当前截图的用户授权前，不得继续请求下一张截图。
- 不得因未取得截图而循环请求、重试或改用其他方式绕过授权。
- 截图不是每项任务的必需步骤；优先使用 SSH、系统日志和文件检查完成能够完成的验证。

工具补充：`tools/deploy/q10ctl capture` 的截图路径在 Phase 1 为 `blocked`（没有安全可用的命令行截图工具），会记录 blocker 并返回退出码 `3`，同时归档日志。**`blocked`/exit 3 是预期结果，不得反复执行 `capture` 试图“等到截图成功”。**

## 7. 人工交接与防止自动化死循环

当任务涉及需要人类完成的 Q10 操作时，Agent **必须将任务暂停在明确的人机交接点**。

交接内容必须包括：

1. **需要用户执行的具体动作**（例如：在 Q10 上手工打开指定游戏 / 在系统弹窗点击 `Allow` / 确认某次截图授权）。
2. **为什么需要用户执行**（例如：系统授权只能人工确认 / 游戏打开必须人工选择 / 截图每次需单独授权）。
3. **完成后用户应如何告知 Agent**（例如：回复“已打开游戏”“已点击 Allow”“当前截图已授权”）。

等待用户完成后再继续。

- 不得把等待用户授权解释为设备操作失败。
- 不得通过重复启动、重复截图、模拟输入或其他手段绕过人工步骤。
- 不得在未收到用户完成确认前自动进入下一轮设备操作。
- 单次失败后的标准顺序：停止自动重试 → 只读检查日志/进程状态 → 向用户报告事实与缺失证据 → 必要时发起明确交接。
- 任何情况下都不得进入无限重试循环（包括重启 RetroArch、重新安装、重复截图、反复修改配置/播放列表）。

### 交接示例

> **需要你在 Q10 上手工操作**：请在设备上打开 RetroArch 并手工选择游戏 `xxx`。
> **原因**：Agent 不能自动打开游戏，也不能通过修改播放列表间接触发加载。
> **完成后请回复**：“游戏已打开（当前界面在 xxx）”。收到后 Agent 会通过 SSH 只读观察进程与日志继续验证。

## 8. 现有工具的真实能力与授权边界

本仓库内 Q10 相关工具均为主机侧脚本；**没有任何脚本会自动打开游戏、注入输入、处理系统授权或可靠截图**。

| 工具/命令 | 能力与边界 | 授权要求 |
|---|---|---|
| `tools/deploy/q10ctl status [--json]` | 只读探测当前 1.3.6.3 profile：hostname、core cksum/size（期望值由本地 artifact 动态计算，缺失时 `unverified`）、config 摘要、日志目录只读发现（优先最新 `retroarch-*.log`，否则 legacy `log` fallback）、RetroArch 进程 | 只读限制范围；仍须当前任务明确授权 |
| `tools/deploy/q10ctl capture --label <label> [--no-screenshot]` | 只读设备 + 写本地 run 归档（logs/meta/SHA256SUMS）；默认截图只记录 `blocked`/exit 3；**不执行截图命令、无设备临时目录写入** | 只读设备；仍须当前任务明确授权；不得循环重试 |
| `tools/deploy/q10ctl collect-logs [--label <label>]` | 只读发现并拉取当前 profile 日志到本地 run 目录；无可用日志时 fail closed，exit 非 0 | 只读设备；仍须当前任务明确授权 |
| `tools/deploy/deploy-136.sh --check` | 只读检查（固定摘要输出；`--apply` 前检查 RetroArch 是否运行；UID/GID 未设置时从已安装 app 的 native 目录属主探测） | 只读限制范围；仍须当前任务明确授权，不构成常设放行 |
| `tools/deploy/deploy-136.sh --apply` | 写设备：备份、合并配置、部署 cores/info/runtime/font、改属主权限 | **需显式用户授权** |
| `tools/deploy/deploy-136.sh --restore <backup-dir>` | 写设备：恢复备份 | **需显式用户授权** |
| `tools/deploy/install-bar-136.sh <device-ip> <bar-file>` | 主机侧 BarDeploy 安装 BAR；需要用户提供 `Q10_PASSWORD`（Java 8 + 旧 TLSv1）；**两个参数均为必填，无默认 BAR，不回退旧 RC BAR**；先校验 BAR `META-INF/MANIFEST.MF` 的 Package-Name/Package-Id/Package-Version/Application-Version（当前要求 `com.RetroArch` / `gYABgCVlRf6IPt9rEjoC-3ISxas` / `1.3.6.3`），校验失败不调用 BarDeploy | **需显式用户授权**；必须显式传入目标 BAR 路径，禁止无参/少参使用；不自动启动应用；注意第 2 节密码/JVM argv 已知限制 |
| `tools/deploy/migrate-content-136.sh --check` / `--apply` | `--check` 只读；`--apply` 写设备：复制 SD 内容到内部存储并改权限；地址需 `Q10_HOST` | 只读检查/写入均须当前任务明确授权；`--apply` **需显式用户授权** |
| `tools/deploy/build-cycle.sh <build\|check\|logs\|all\|deploy>` | 无默认子命令（无参数退出用法）；`build` 构建、`check` 调 `--check`、`logs` 只读拉日志、`all` 构建+检查（`WITH_DEVICE=1` 才拉日志）、`deploy` 仅在 `APPLY=1` 时执行 `--apply`；`WITH_DEVICE=1` 使用 `tools/deploy/q10ctl`，按本次 cycle label 校验返回的 JSON 与 `meta.json`/run 根，不使用全局 latest 目录 | 当前任务明确授权后使用；`deploy`/`APPLY=1` **需显式用户授权**；不用于绕过默认只读 |

### 已知工具限制（必须知道）

- `q10ctl` 只实现 Phase 1 三个命令，**不支持** launch、kill/reboot、输入注入、GUI 自动化、权限处理、可靠截图、core dump 收集；也**不读取 `content_history.lpl`**，不能宣称它能获取最近游戏列表。
- `q10ctl` 当前默认 profile 为 `retroarch-1.3.6.3`（Package-Name `com.RetroArch`，Package-Id `gYABgCVlRf6IPt9rEjoC-3ISxas`，完整应用 ID `com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas`，version `1.3.6.3`）；旧 1.0.2 身份/路径/校验值仅保留为明确命名的非默认 legacy reference，不能作为当前默认或被环境变量选择。当前 core 期望值在本地 `artifacts/cores/vmrp_libretro_qnx.so` 可读时动态计算（当前 `2095846700 / 307122`），本地 artifact 缺失时报告 `unverified`，不得据此去“修复设备”、重装或循环启动；当前状态以 `deploy-136.sh --check` 与直接只读 SSH 检查为准。
- 当前日志路径不能假定固定 `logs/log`：`<appdata>/logs` 中优先选择最新 `retroarch-YYYYMMDD-HHMMSS-PID.log`，只在没有时间戳日志时回退历史固定名 `log`；无候选则 logs missing/collect fails closed。当前 1.3.6.3 profile 的设备端日志文件名/存在性在本次离线维护中**未进行真机验证（NOT TESTED）**。
- 外部覆盖仅支持 `PLINK`、`PSCP`、`Q10_MAX_LOG_BYTES`；SSH 用户 `root`、密钥路径、pinned host key、固定地址顺序、profile 身份/路径不可由环境变量覆盖。
- `deploy-136.sh` 的 `Q10_SKIP_RUNNING_CHECK=1` 仅用于脚本测试，**不得**用来绕过“RetroArch 正在运行”保护。
- `q10ctl capture` 的截图 `blocked`/exit 3 是 Phase 1 已知结果，不是失败重试信号。

## 9. 相关文档与历史证据

- 工具说明：[`../../tools/deploy/README-q10ctl.md`](../../tools/deploy/README-q10ctl.md)
- 构建与验证（不执行任何 Q10 操作）：[`../BUILD-AND-VALIDATION.md`](../BUILD-AND-VALIDATION.md)
- 当前状态与正式 BAR：[`../../PROJECT-STATE.md`](../../PROJECT-STATE.md)
- M12 结项报告（历史）：[`../PROJECT-CLOSEOUT.md`](../PROJECT-CLOSEOUT.md)
- 2026-12-24 Q10 最小人工验证：[`../archive/management/QNX-LIFECYCLE-LFS64-MAINTENANCE-20261224.md`](../archive/management/QNX-LIFECYCLE-LFS64-MAINTENANCE-20261224.md)
- M8–M11 历史证据：`artifacts/validation/q10/`
