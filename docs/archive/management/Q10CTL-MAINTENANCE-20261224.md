# Q10CTL 运行参数、版本识别与过时硬编码清理（2026-12-24）

> 状态：**`COMPLETED`**（本地维护任务；项目保持 `PROJECT-CLOSED / MAINTENANCE-ONLY`，不创建 M13）。
> Q10 真机验证：**`NOT TESTED`**（未连接设备、未执行远程命令、未安装 BAR、未修改设备）。
> 本任务更新根仓库 Q10CTL/部署工具、离线测试与维护文档；未修改子项目源码、`q10ctl` 之外的产品代码或受保护正式 BAR。

## 1. 任务目标与范围

- 修正 Q10CTL 当前版本身份/布局识别：当前正式包为 `com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas`（Package-Id `gYABgCVlRf6IPt9rEjoC-3ISxas`，version `1.3.6.3`）；旧 1.0.2 仅保留为明确命名的非默认 legacy reference，不作为默认值。
- 整理运行参数并保持安全边界：仅允许 `PLINK`、`PSCP`、`Q10_MAX_LOG_BYTES` 外部覆盖；SSH 用户/密钥/host key/地址顺序/profile 路径固定，不可由环境变量覆盖。
- 处理未使用的 `DEVICE_TMP` 与过时设备写描述。
- `install-bar-136.sh`：显式 BAR 必需、无默认/回退旧 RC BAR；通过 BAR `META-INF/MANIFEST.MF` 校验身份/版本；失败在 BarDeploy 之前 fail closed。
- `build-cycle.sh`：修复 Q10CTL 路径；取消全局 latest run 选择，按当前 cycle label/JSON/`meta.json` 绑定并校验 run。
- 校正 `deploy-136.sh` 的 UID/GID 头注释以匹配实际自动探测逻辑。
- 补充实际行为离线测试，并同步 Q10 操作规范、工具说明、`PROJECT-STATE.md` 与索引。

## 2. 版本识别依据

- 当前 1.3.6.3 应用身份与路径依据：
  - `tools/deploy/deploy-136.sh`：`APP_ID="com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas"`；`DATA_DIR=/accounts/1000/appdata/<APP_ID>/data`；`CORE_DIR=$DATA_DIR/cores`；`CONFIG_FILE=/accounts/1000/shared/misc/retroarch/retroarch.cfg`。
  - M11 报告/结项记录：Package-Id `gYABgCVlRf6IPt9rEjoC-3ISxas`、完整应用 ID `com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas`、version `1.3.6.3`。
  - `artifacts/cores/vmrp_libretro_qnx.so` 实际大小 307,122 B，POSIX cksum `2095846700`（纯 Python cksum 与系统 `cksum` 一致）。
- 核心期望值不再写死旧 1.0.2 的 `2536367622 / 300204`；当前由本地 `artifacts/cores/vmrp_libretro_qnx.so` 动态计算；本地 artifact 缺失时 `core.match=null` 且 `checks.core=unverified`（不虚报 match，不回落旧值）。
- 日志布局依据：统一日志维护报告记录 1.3.6.3 默认日志目录 `<appdata>/logs`；`log_to_file` 默认关闭；启用后每次生成 `retroarch-YYYYMMDD-HHMMSS-PID.log`。因此当前 profile 只固定日志目录 `/accounts/1000/appdata/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/logs`，只读探测仅枚举该目录中固定名 `log` 与 `retroarch-YYYYMMDD-HHMMSS-PID.log`，优先当前格式（按时间戳/PID/冲突后缀数值排序），历史固定名 `log` 仅作 fallback；路径必须严格位于 profile 日志目录内；无候选则 logs missing/`collect-logs` fail closed。未假定固定 `logs/log` 已真机验证；设备端实际日志文件存在性/文件名标为 **`NOT VERIFIED` / `NOT TESTED`**。

## 3. 实际修改文件与关键修复

- `tools/deploy/q10ctl`：
  - 新增 `CURRENT_PROFILE`（`retroarch-1.3.6.3`）与 `LEGACY_1_0_2_PROFILE`（仅参考、不默认、不可环境覆盖）；`PROFILE = CURRENT_PROFILE`。
  - `PROBE_SCRIPT` 注入 profile 路径占位符；`build_status` 输出当前 profile、当前 core/config 路径、日志目录只读发现（`LOG_ENTRY`）与 `checks.logs`；`status` 增加 profile 信息。
  - 新增纯 Python POSIX `cksum` 与 `expected_core_identity()`；移除旧 `EXPECTED_CORE_CKSUM/SIZE` 默认常量；删除未使用 `DEVICE_TMP` 与设备临时目录描述。
  - `pull_log` 接收探测选中的日志路径；无日志候选 fail closed；保留 `-batch`/`-hostkey`/固定 key/user/地址/超时；仅读取 `PLINK`/`PSCP`/`Q10_MAX_LOG_BYTES`。
- `tools/deploy/install-bar-136.sh`：
  - 改为必须恰好 2 个位置参数 `<device-ip> <bar-file>`；删除默认旧 RC BAR 与无效 `Q10_HOST` 回退。
  - BAR 路径存在/可读、解析绝对路径；读取 ZIP `META-INF/MANIFEST.MF` 解析 key→value，要求 Package-Name/Package-Id/Package-Version/Application-Version 唯一且精确匹配当前正式身份/版本；畸形 ZIP、缺 manifest、重复/冲突字段、错误身份/版本全部在 BarDeploy 前拒绝。
  - 保持不写/不覆盖 BAR、密码只经当前授权环境使用（既有 legacy BarDeploy JVM argv 限制仍在文档保留）。
- `tools/deploy/build-cycle.sh`：
  - `Q10CTL="$DEPLOY_DIR/q10ctl"`（不再错误指向 `tools/build/q10ctl`）。
  - `collect_logs` 生成唯一 cycle label，调用 `q10ctl collect-logs --label ... --json`；新增 `select_cycle_run` 解析 JSON，校验 `ok/kind/label/run_id/run_dir` 位于预期 test-runs 根、非 symlink、目录存在；校验 `meta.json` 的 `run_id/label/kind/tool.name/status.ok/run_dir` 及 `logs/log` 存在；失败 fail closed，不使用全局 latest 目录。
  - 修复 usage/LOG_ROOT 注释。
- `tools/deploy/deploy-136.sh`：仅修正 UID/GID 注释为“未设置时从已安装 app native 目录 owner 探测”；未改逻辑。
- 测试：
  - 新增 `tools/deploy/test-q10ctl.py`：覆盖当前 1.3.6.3 profile/路径、legacy 非默认、动态 core 期望与旧 cksum mismatch、缺失 artifact fail closed、日志候选选择/legacy fallback/无候选失败、允许/禁止环境覆盖、SSH `-batch`/pinned hostkey、`pull_log` 使用发现路径、非法路径拒绝。
  - `tools/deploy/selfcheck.sh`：扩充 q10ctl 测试调用、install-bar 缺参/错误版本/身份/重复字段/畸形/缺 manifest/真实 M11 BAR 元数据（fake Java，不触设备）/绝对路径传递、build-cycle 路径/run 校验（标签、meta 标签/status/missing/symlink/越界拒绝）/collect_logs、detect_ids、UID/GID 注释、受保护 M11 BAR SHA256 不变。
  - `tools/build/check-deploy-tools.sh`：加入离线 selfcheck/tests 执行；保持不访问设备。
- 文档：
  - `tools/deploy/README-q10ctl.md`：同步当前 profile/路径/动态 core/日志只读发现/参数边界/无设备写/测试与 `NOT TESTED` 状态。
  - `docs/operations/Q10-DEVICE-OPERATIONS.md`：更新工具矩阵与已知限制，移除旧 1.0.2 默认误报描述、默认旧 RC BAR 与 build-cycle 路径待核对描述。
  - `PROJECT-STATE.md`：维护任务更新为 `COMPLETED`，记录 Q10CTL 维护事实与报告链接。
  - `docs/INDEX.md`：登记本报告。
  - `AGENTS.md`：同步 Q10CTL 当前 profile/动态 core/日志只读发现能力说明（§8 独立提交已先行完成，不在本提交中）。

## 4. 参数与安全边界

- 外部覆盖仅 `PLINK`、`PSCP`、`Q10_MAX_LOG_BYTES`；SSH 用户 `root`、默认密钥 `q10-root/keys/id_rsa.ppk`、pinned host key `SHA256:...B0szU`、固定探测地址顺序 `192.168.123.108 → 169.254.0.1 → 100.74.248.99`、profile 身份/路径不可由环境变量覆盖。
- 所有 plink/pscp 调用保留 `-batch` 与 `-hostkey`；未增加关闭 host key 校验的入口；未读取/打印密码。
- 设备只读边界保持：无 launch、输入注入、kill/reboot、权限处理、可靠截图、core dump；无设备临时目录写入；`DEVICE_TMP` 已删除。
- 不覆盖/删除/重建受保护正式 M11 BAR；最终验证其 SHA256 保持 `9b1063953f5a5c5e0026a8558dc0684bc7b01ee084ad9dcf022da544e2443ddf`。
- Q10 设备未访问；无 SSH/plink/pscp 对设备执行；测试仅使用 fake host tool 与离线数据。

## 5. 验证与测试结果

- `python3 tools/deploy/test-q10ctl.py`：**PASS**（62 passed, 0 failed）。
- `sh tools/deploy/selfcheck.sh`：**PASS**（59 passed, 0 failed, 1 known-skip 并发限制）。
- `./build.sh check`：**PASS**（`ENV_CHECK=PASS`，rc=0；包含离线 deploy selfcheck/tests）。
- Bash/Shell 语法、`git diff --check`、JSON 语法：**PASS**。
- 受保护 M11 BAR SHA256 前后一致：**PASS**。
- Q10 真机操作/日志实际路径/在线 core cksum：**NOT TESTED**（无设备授权且任务禁止连接）。
- 其他子项目/产品构建：未修改，不重跑；**NOT TESTED**（本任务不涉及）。

## 6. 独立审查记录

- **阶段 A（实施方案审查）**：独立只读子 Agent Reviewer 审阅源码/diff/测试；结论含 MUST_FIX 1 项（日志路径证据冲突）与 SHOULD_FIX（install-bar 参数/`Q10_HOST` 语义、BAR 重复字段、测试薄弱点）。处理：改为 `<appdata>/logs` 只读日志发现（仅固定 `log`/`retroarch-*.log`，优先最新时间戳日志、`log` fallback，无候选 fail closed）；install-bar 改为精确 2 参数并拒绝重复/冲突字段；扩展测试覆盖真实 M11 BAR 元数据、symbolic-link/meta 缺失等。
- **阶段 B（实施后代码审查）**：独立只读子 Agent Reviewer 审阅完整 working-tree diff/源码/测试/文档；MUST_FIX 1 项：BAR manifest 未按 JAR section/续行/大小写语义解析（可绕过或误拒）。SHOULD_FIX：日志路径目录约束、同时间戳/PID/后缀数值排序、`Q10_MAX_LOG_BYTES` 非法值清晰失败、测试覆盖缺口、README 精确描述。已全部修复并补测试（真实 M11 BAR 通过，重复/大小写重复/per-entry-only/畸形/缺 manifest 拒绝，续行接受；日志越界拒绝；非法/负数字节上限 exit 2、0 明确禁用裁剪；build-cycle meta/run/traversal/symlink/logs 缺失测试）。
- **阶段 C（修复后独立复审）**：同一独立只读子 Agent Reviewer 复核后无阻断性 MUST_FIX；提出 SHOULD_FIX：同 section 非 required 重复属性拒绝、required 字段必须位于同一 Package/Application section、报告同步、负数字节上限测试；已修复并补测试（`duplicate-other.bar`、`split-package.bar`、负数 Q10_MAX_LOG_BYTES）。最终离线结果：test-q10ctl.py 62/0，selfcheck.sh 59/0/1 known-skip，`./build.sh check` PASS；M11 BAR SHA 未变。
- **阶段 D（提交前暂存 diff 审查）**：独立只读子 Agent Reviewer 审阅 staged diff（13 个任务文件），结论 **PASS**，无 MUST_FIX/SHOULD_FIX；确认不包含 AGENTS §8（已独立提交 A）、无子项目/受保护路径/正式 BAR/秘密信息修改；保留 NOT_VERIFIED 项：Q10 真机实际路径/在线校验、真实 BarDeploy 运行时 manifest 解析、完整构建未由 Reviewer 独立复跑。

## 7. Git 与边界

- 独立提交 A（用户 AGENTS.md §8 手改）：`449bf01d5741c465286353cfdc44f6d92e50a74b` — `docs: refine context and cost guidance`。
- 独立提交 B（本维护任务）：根仓库 `main` 本地维护提交（包含本报告与 Q10CTL 修改，未 push）；提交 hash 见最终验收报告与 `git log`。
- 未修改 RetroArch/Java/MRP 子仓库；未修改 `q10-root/`、`Games/`、`.upstream-git/`、`.opencode/`、`ra136-adapt/` 受保护路径；未修改 Q10 设备；未执行 push/fetch/tag/远端操作。

## 8. 未解决/后续建议

- Q10 真机端当前 1.3.6.3 日志文件名/存在性、在线 core cksum、配置路径在实际设备上的确认：**NOT TESTED**；需在后续获授权真机任务中进行只读 `status`/`collect-logs` 验证。
- 其余无本任务范围内未解决 MUST_FIX；如后续设备布局变化，应通过明确授权维护任务更新 profile 与离线测试，不修改旧历史证据。
