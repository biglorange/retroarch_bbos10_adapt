# BB10 全仓库开发治理规范与文档版本引用统一（2026-12-24）

> 状态：一次性治理维护任务；项目保持 `PROJECT-CLOSED / MAINTENANCE-ONLY`，不创建 M13，不重新开放开发。
> 范围：根管理仓库文档/规则与 RetroArch、Java、MRP 独立子仓库的薄 `AGENTS.md` 入口；不修改产品源代码、不修改 `q10ctl`、不执行 Q10、不 push、不创建 Tag。

## 1. 规则落地

- 根 [`docs/operations/AGENT-POLICY.md`](../../operations/AGENT-POLICY.md) 新增：
  - §9 `Task Lifecycle and Documentation Governance`：任务分类与授权、MAINTENANCE-ONLY 与重新开放边界、启动检查、多 Agent 协作、文档更新职责表、关闭门禁、已完成任务回归规则。
  - §10 `Version Identity and Commit Reference Policy`：历史证据保留精确 hash；活跃文档不写死开发 HEAD；`PROJECT-STATE.md` 只保留必要正式/维护基线并注明核验日期；hash 清理分类边界。
  - §11 `Runtime Configuration and Tool Parameter Policy`：稳定常量/环境参数/安全约束分类、配置优先级、自动发现与 fail-closed 边界、凭据规则、日常审查项。
- 根 [`AGENTS.md`](../../../AGENTS.md)：明确根规则是跨仓库治理唯一来源、规则优先级与子仓库禁止性约束优先（含 NanoCoat `.noai`）；补充子仓库规则读取要求、任务生命周期/版本/参数摘要；不恢复根目录 `TASK_STATE.md`。
- [`PROJECT-STATE.md`](../../../PROJECT-STATE.md)：保持唯一权威当前状态；维护基线改为分支级状态并注明本机核验日期（不再追踪普通文档/Git HEAD）；精简 Q10 重复说明；登记下一维护任务 `PLANNED / NOT STARTED`。

## 2. 子仓库规则接入

- `projects/retroarch/AGENTS.md`：薄入口，引用根规则 GitHub URL 与本地父仓库相对路径；保留 `bb10-adapt/README.md` 的 LFS64/生命周期/host gates 规则。
- `projects/java/AGENTS.md`：薄入口；保留 `README.md`/`docs/`/`bb10-adapt/scripts/build-nano-136.sh` 的构建与 libretro 规则。
- `projects/mrp/AGENTS.md`：薄入口；保留 `BB10-ADAPTATION.md`/`Makefile.qnx*` 规则与 `br_exit`/`mr_exit` 回调约束。
- 以上三份文件已分别在各独立子仓库本地提交（未 push）：retroarch `bb10-adapt` `001df2d67`；java `bb10-clean` `23d206a6`；mrp `bb10-clean` `e6c59d0`。NanoCoat 未修改、未提交。
- `projects/nanocoat`：保留上游 clean-room `.noai`/`.copilotignore`（禁止 AI 使用）；未新增或修改任何 AI 生成规则文件，不创建空提交。根 `AGENTS.md` 与文档明确：Agent 不得在该子仓库自行工作，除非用户明确处理 `.noai` 政策；根治理不能放宽此限制。

## 3. 活跃文档 hash 分类与清理

原则：历史事实精确固定；当前运行状态动态识别；活跃文档不重复维护版本号；不全局替换，不改写历史结论。

- **已清理/改为动态或引用**：
  - `PROJECT-STATE.md`：移除普通维护 HEAD 精确表与历史 M11 commit 重复列表，改为分支级状态 + 核验日期 + 历史报告/证据引用；保留正式 BAR 产物大小与 SHA256 身份。
  - `projects/README.md`：移除过时推送 HEAD，改为分支/状态说明并指向 `PROJECT-STATE.md`。
  - `docs/REPOSITORY-MANAGEMENT.md`：移除重复的当前/历史完整 hash 表，改为分支级状态与归档/恢复文档引用。
  - `docs/INDEX.md`：JIT 实验分支条目移除 commit hash 细节，改为分支名 + 外部备份 README/manifest。
  - `docs/PROJECT-CLOSEOUT.md`：保留 M12 历史证据 hash 与正文，增加日期化编者注标注 §2/§11 为当时历史建议。
- **保留并明确用途**：
  - `docs/RECOVERY.md`：历史保留分支精确值标注为 rollback/recovery anchor（非当前 HEAD/构建门禁）；保留 NanoCoat 远端 URL 与首次独立发布历史锚点。
  - `docs/validation/**`、`docs/archive/**`、`artifacts/**`：历史验证/结项证据，原样保留。
  - `docs/architecture/**` 历史快照 hash、`docs/BUILD-ENVIRONMENT.md`/`docs/TOOLCHAIN-REFERENCE.md` 工具链锁定/镜像 digest、`projects/repositories.json` audit-only 快照字段、`projects/retroarch/bb10-adapt/tests/code-fixes/test-build-retroarch-136.sh` 测试夹具、子项目上游 provenance/release 文档：保留用途与边界，不清理。
- **未修改**：`projects/repositories.json` audit 字段、`docs/validation/**`、`docs/archive/**`、`artifacts/**`、产品源码、`q10ctl`、构建脚本。

## 4. q10ctl 只读盘点（下一项任务依据）

- `tools/deploy/q10ctl` 仍硬编码旧 1.0.2 应用 ID `com.emulator.RetroArch.gYABgGbiAsHyL2aFoZigjT1w8pA`、旧 core/config/log 路径与旧 core 期望 `2536367622/300204`，与当前正式包 `com.RetroArch`（Package-Id `gYABgCVlRf6IPt9rEjoC-3ISxas`）不符，`status` 的 core/config missing/mismatch 可能误报；进程检测基于 `pidin ar` 进程名，不依赖旧包 ID。
- 固定 host key、SSH 用户 `root`、密钥路径 `q10-root/keys/id_rsa.ppk`、固定地址顺序 `192.168.123.108 → 169.254.0.1 → 100.74.248.99`、固定 Tailscale IP、超时/日志上限等均写死；仅 `PLINK/PSCP/Q10_MAX_LOG_BYTES` 可覆盖；地址顺序与 `deploy-136.sh` 不同。
- 只读边界正确：仅 `status/capture/collect-logs`；无 launch/输入注入/权限处理/截图执行/设备写；`capture` 截图 `blocked`/exit 3 为预期结果；`DEVICE_TMP=/tmp/q10_capture` 定义未使用且 docstring 与 README“无设备写”不一致；`capture` 会写主机归档，需与设备只读区分。
- 相邻工具问题（记录为后续范围候选）：`deploy-136.sh` 头注释 UID/GID 过时、`install-bar-136.sh` 默认 BAR 仍是旧 RC 且密码经 legacy BarDeploy JVM argv 传递、`build-cycle.sh` 的 `WITH_DEVICE=1` 调用路径 `tools/build/q10ctl` 错误且 `latest` 选择可能取错 run。
- 本轮只读盘点，未修改或执行 `q10ctl`，未连接设备。

## 5. 下一项独立任务

> 本节为规划时点快照；任务状态的唯一权威当前来源是根 `PROJECT-STATE.md`。

- 名称：**`Q10CTL 运行参数、版本识别与过时硬编码清理`**
- 状态（规划时点）：**`PLANNED / NOT STARTED`**（需独立任务授权；不自动开始、不重新开放项目、不创建 M13）
- 范围（明确涉及文件，需独立授权后修改）：
  - `tools/deploy/q10ctl`：移除/隔离旧 1.0.2 固定开发前置常量；动态或按当前正式布局识别 app/core/config/log，旧版本仅显式 legacy profile；统一模块 docstring/`DEVICE_TMP` 与实际只读行为，区分设备只读与主机归档写入。
  - 集中管理应用包身份、路径、设备地址/用户/密钥/host key 与超时等参数，明确 CLI/env/default 优先级；不提供绕过安全约束的参数。
  - 保留产物/发布严格身份校验与既有安全边界（只读、不自动打开游戏、不自动点击 Allow、截图 blocked、不无限重试）。
  - 同步 `tools/deploy/README-q10ctl.md`、`docs/operations/Q10-DEVICE-OPERATIONS.md` 与脚本实际行为。
  - 关联工具默认值/路径修正（同一任务或经授权拆分记录）：`tools/deploy/install-bar-136.sh` 未显式指定 BAR 时必须拒绝执行，不得静默回退旧 RC BAR；`tools/deploy/build-cycle.sh` 的 `WITH_DEVICE=1` q10ctl 路径与本次 run 选择；`tools/deploy/deploy-136.sh` 过时 UID/GID 头注释。
  - 不纳入本任务：产品源码、根治理规则重构、Q10 真机验收（除非另获明确授权）。
- 验收目标：
  1. 对当前 1.3.6 布局模拟数据，`status` 正确定位 core/config/log 并给出准确 match/missing；旧 1.0.2 不默认参与判定，不再稳定误报。
  2. 参数优先级/默认/覆盖方式有文档与离线测试；host key 校验不可关闭；无设备写/launch/输入注入/自动授权。
  3. `build-cycle.sh logs`/`WITH_DEVICE=1` 路径正确且只取本次 run；`install-bar-136.sh` 无显式 BAR 时 fail closed（不得回退旧 RC）；旧默认/过时注释清理或明确弃用说明。
  4. 文档与实现一致；未执行的真机验证标 `NOT TESTED`；不连接 Q10、不改产品源码、不 push。

## 6. 咨询与审查记录

- ChatGPT 初始咨询（2026-12-24）：建议确认任务状态/生命周期、PROJECT-STATE 仅保留当前+必要基线、活跃文档去重复 hash、最小参数配置、子仓库薄入口；已采纳。其提示的 AGENT-POLICY 编号/截图描述疑点经核对未发现串接/矛盾。
- 第一轮独立规则设计审查：MUST_FIX 全部吸收（Java 入口路径修正；NanoCoat `.noai` 禁止性约束优先且不伪造提交；提交授权与仅指定文件；完整 hash 分类清单与历史 M11 引用迁移；运行时参数 legacy 例外与适用范围）。SHOULD_FIX 采纳（生命周期按任务规模裁剪、PROJECT-STATE 不扩展成任务板、结项报告仅加日期化编者注、子仓库链接措辞说明镜像可能滞后、报告自洽）。
- 第二轮独立审查：
  - 视角 1（文档治理/任务生命周期/状态来源）：**PASS，无 MUST_FIX**；5 项 SHOULD_FIX 已处理（规则优先级与禁止性约束合并到最高层；PROJECT-STATE 区分保护路径与子仓库授权修改；AGENT-POLICY 当前状态改为条件化表述；报告移除悬空引用并标注提交状态；报告规划状态注明以 PROJECT-STATE 为准）。
  - 视角 2（版本引用/参数配置/跨仓库继承）：**PASS，无 MUST_FIX**；2 项 SHOULD_FIX 已处理（报告记录子仓库 `AGENTS.md` 本地提交状态；下一任务明确涉及文件与验收边界）。
- ChatGPT 最终复核：治理主体 PASS；提出 1 项 MUST_FIX（`install-bar-136.sh` 无显式 BAR 时仍默认旧 RC BAR）与 3 项 SHOULD_FIX（q10ctl docstring/README 一致性、build-cycle 路径与 run 选择、RECOVERY 缩写 OID）。处理：本轮不改工具脚本，已在下一任务范围/验收中明确“无显式 BAR 时拒绝执行、build-cycle/q10ctl 路径与 run 选择、q10ctl 文档一致性”，并将 RECOVERY 历史恢复锚点补全为完整 OID。
- 验证：Markdown 相对链接检查（活跃文档与本轮新增/修改文件）无坏链；`git diff --check` 通过；`./build.sh check` 无设备访问。未执行产品构建/真机测试（`NOT TESTED`，本任务仅文档与规则）。
