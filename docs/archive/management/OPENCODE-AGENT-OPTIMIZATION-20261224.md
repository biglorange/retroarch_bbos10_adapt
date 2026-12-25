# OpenCode Agent 配置研究、优化与验证（2026-12-24）

- 状态：`COMPLETED`（本地维护，未提交；不改变 `PROJECT-CLOSED / MAINTENANCE-ONLY`，不创建 M13）。
- 仓库：`/home/orange/Work/00_Code/01_BB10`；分支 `main`；HEAD `51323992899b9b86fe42019c45ca0b82e4048145`。
- OpenCode：`v2.6.7`（`/usr/bin/opencode`，Anomaly `anomalyco/opencode` tag `v2.6.7` 源码实核）。
- 起始工作区：已有此前治理任务未提交修改（`AGENTS.md`、`PROJECT-STATE.md`、`docs/INDEX.md`、`docs/PROJECT-STRUCTURE.md`、`docs/operations/AGENT-POLICY.md`、未跟踪 `opencode.json` 与 `docs/archive/management/AGENT-GOVERNANCE-20261224.md`），已保留并在其上增量修改。
- 未执行：Git commit/push/tag/远端、子仓库修改、Q10/设备、BAR 构建/安装。

## A. 执行环境

- OpenCode 版本：`2.6.7`。
- 工作区：`/home/orange/Work/00_Code/01_BB10`。
- 当前分支/HEAD：`main` / `51323992899b9b86fe42019c45ca0b82e4048145`。
- 当前会话：`ses_d58ad970fffdIQnsyGb94ExuI9`，`build`，实际模型 `opencode-go/deepseek-v4.1-flash#default`。
- 修改前工作区：存在上一治理任务未提交修改（见上），本任务未回滚；全局配置修改前备份在 `/tmp/opencode/global-opencode-before-20261224.json`（仓库外）。

## B. 实际配置基线

### 配置加载与覆盖

`opencode debug config` 实际来源（按优先级从低到高合并）：

1. 内置 provider catalog。
2. `/home/orange/.config/opencode/opencode.json`（全局）。
3. `/home/orange/Work/00_Code/01_BB10/opencode.json`（项目根，覆盖全局）。
4. `/home/orange/.opencode/opencode.json` 与项目 `.opencode/opencode.json`：均仅声明 `$schema`，无 Agent/模型覆盖。
5. `/etc/opencode/` 目录：未发现额外配置。

- 项目 `.opencode/` 为保护路径且被忽略，未修改。
- 全局配置原始键：`model`、`small_model`、`permissions`、`agents`、`mcp`、`commands`、`plugins` 等；未读取/输出任何凭据。

### 修改前实际 Agent 与模型

| Agent | Mode | 模型来源与实际模型 | 作用域/说明 |
|---|---|---|---|
| `build` | primary | 全局根 `model` → `opencode-go/deepseek-v4.1-flash` | 当前主会话实际模型，已由 session API 确认 |
| `plan` | primary | 无显式模型；继承会话/全局默认 → `deepseek-v4.1-flash` | 编辑默认拒绝（计划目录除外），shell 受全局权限控制；未改动 |
| `explore` | subagent | 无显式模型；继承父会话模型 → `deepseek-v4.1-flash` | 修改前仅继承内置权限（shell 允许）与内置提示词 |
| `reviewer` | subagent | 全局 `agents.reviewer.model` → `opencode-go/gpt-6-luna` | 项目根仅覆盖提示词/步骤/权限；修改前 steps=8、默认拒绝只读 |
| `compaction` | hidden primary | 无显式模型；源码回退会话模型 → `deepseek-v4.1-flash` | 内置摘要提示词；项目根原未配置 Compaction 参数 |
| `general` | subagent | 无显式模型；继承父会话模型 | 内置通用子 Agent，权限继承全局；未改动 |
| `mrp-integrator` | subagent | 全局 `opencode-go/gpt-6-luna`，steps=40 | MRP 专用历史 Agent，历史会话使用 1 次；不在根仓库任务中改动 |
| `title` | hidden primary | 修改前半迁移 `small_model` → `opencode/deepseek-v4.1-flash-free` | 隐藏内部 Agent，免费小模型生成标题 |

### 修改前旧字段/冲突

- 全局 `reviewer` 原始配置使用 V1 字段：`prompt`、`temperature`、`tools`（`tools` 为旧的 read=true 等布尔表），V2 下 `temperature`/`tools` 被忽略；`prompt` 经 V1 迁移虽可解析，但字段本身已过时。
- 全局 `small_model` 为 V1 兼容字段，规范化后迁移为隐藏 `title` 模型；原始文件仍保留旧字段。
- 项目根 `opencode.json` 原只有 `reviewer` 覆盖（steps=8、只读权限），无 `explore` 只读收紧、`compaction` 参数；归入本任务统一配置。
- `agents.*.request` 不是当前 V2 模型参数入口（官方文档注明 session runner 保留但未随模型请求发送）；本次未使用该字段设置模型参数。

## C. 研究结论

### 配置/权限/Agent 机制（v2.6.7 实核）

- 项目根 `opencode.json` 覆盖全局配置并合并；Agent 权限列表按规则顺序追加，**最后匹配规则生效**；权限默认无匹配时为 `ask`，显式默认拒绝可覆盖全局放宽规则。
- 子 Agent 由 `subagent` 工具创建独立 child session（带 `parentID`），独立上下文、不自动看到父对话；模型选择：显式 `model` > `agent.model` > 父会话模型（由 `session/runner/model` 与 `tool/subagent` 源码核实）。
- 权限对实际工具目录生效：Reviewer 的默认拒绝+只读放行使其子会话只出现只读工具定义，无 `edit`/`shell`/`execute`/`subagent`；Explore 同样配置为无写工具。
- **权限匹配细节（源码核验）**：v2.6.7 `grep` 工具的权限校验资源是用户请求的正则 `input.pattern`，不是搜索路径（`packages/core/src/tool/plugin/grep.ts`）；因此无法通过 `grep` 权限规则阻止按路径读取 `.env`。为兑现 `.env` 边界，Explore/Reviewer 不放行 `grep`，保留 `read`（对 `.env`/`.env.*` 拒绝）与 `glob`；这是有意的安全取舍（内容搜索改为 glob 定位后 read 必要文件）。
- `steps` 是模型步骤上限；此前 Reviewer 继承全局 3 步导致首次调用未产出结论，项目级 `steps: 8` 后完成审查；本任务保持 8。
- 隐藏 Agent 不是安全边界；必须通过 `permissions` 控制。

### Compaction 机制（v2.6.7 源码实核）

- 项目配置支持 `compaction.auto`、`background`、`keep.tokens`、`buffer`；默认值：`auto=true`、`background=true`、`keep.tokens=15000`、`buffer` 15%（且至少 16k，窗口过小时按实现回退）。
- 自动触发点按 `inputWindow = min(limit.input, limit.context)` 计算，预留 15% 窗口：当前 `deepseek-v4.1-flash` 输入窗口 1,000,000 → 自动触发点 850,000，预留 150,000；实际会话 API 验证 `compactionTrigger=850000`、`reserve=150000`。
- `background`：在触发点前 60k 左右使用已缓存的 prompt 前缀预写摘要；摘要未使用也计费；摘要保存在内存，重启丢失；缓存过期/历史变化会弃用重写。
- 摘要模型：源码 `selectModel` 使用 `agents.compaction.model`（若配置且可解析）否则回退会话模型；**不读取 `agents.compaction.system` 作为摘要提示词**。
- 摘要提示词由内置 `SUMMARY_TEMPLATE`/`buildPrompt` 生成（Objective、Requirements、Decisions、Work State Completed/Active/Blocked、Next Move、Relevant Files、Important Context 等），并带格式校验/一次 NUDGE 重试；当前 v2.6.7 无标准配置项可替换该提示词。
- `keep.tokens` 是摘要后保留的近期原文预算，不是摘要长度；`buffer` 是输入窗口预留比例/空间，不是固定触发阈值。
- 原生 Provider Compaction 仅部分 Provider/模型支持；本机默认使用本地摘要路径（当前模型未启用 native）。
- Compaction 是有损摘要：摘要可能遗漏早期约束/细节；必须结合仓库持久化检查点（治理规则见 `AGENT-POLICY.md` §3.1）。

### 模型与成本数据

当前可用模型目录（`/api/model`，单价为目录 USD/1M tokens 相对值，不等于实际账单）：

| 模型 | 上下文/输入/输出限制 | 目录成本 input/output/cache read/cache write | 能力/结论 |
|---|---|---|---|
| `opencode-go/deepseek-v4.1-flash` | 1,000,000 / 1,000,000 / 384,000 | 0.15 / 0.60 / 0.003 / 0 | tools、reasoning low/high/max、text+image；当前主模型，1M 窗口与缓存低成本适合主 Agent |
| `opencode-go/gpt-6-luna` | 400,000 / 272,000 / 128,000 | 0.10 / 0.50 / 0.01 / 0.125（>272k 输入档 0.20/0.75/0.02/0.25） | tools/freeform、text+image+pdf；当前 Reviewer 模型，跨模型独立审查保留 |
| `opencode-go/deepseek-v4.1-flash-fast` | 1,000,000 / - / 384,000 | 0.30 / 1.20 / 0.006 / 0 | 更快但单价高 2 倍，无质量对比证据，未采用 |
| `opencode-go/hy4-flash` | 1,048,576 / 983,040 / 65,536 | 0.07 / 0.281 / 0.003 / 0 | 更低价、输出上限较低；无质量/兼容性测试，不作为主模型替换依据 |
| `opencode-go/deepseek-v4-pro` | 1,000,000 / - / 384,000 | 0.66 / 1.98 / 0.022 / 0 | 更贵，无证据需升级；保留按需升级原则 |

- 全局 `opencode stats --json --cost` 查询时点：60 sessions、96 subagents、25,617 steps；Token：`input=151,915,115`、`output=11,318,011`、`reasoning=14,486,450`、`cache.read=6,722,609,748`、`cache.write=2,194,011`、`cost=0`。
- 按模型目录价做 Tier-1 粗算（非账单）：累计约 $49.9；其中主模型 `deepseek-v4.1-flash` 约 $47.7（绝大部分，约 95%+）；`gpt-6-luna`（Reviewer/mrp）约 $0.47；`kimi-k3.1-pro-fast` 约 $1.28；`glm-5.4` 约 $0.42；免费模型为 0 目录价。**实际 Provider 返回 cost=0，无法换算实际订阅/账单金额，不能宣称节省比例。**
- 当前主会话查询时点快照（`/tmp/opencode/task2-token-evidence.json`，非最终累计）：`cost=0`；tokens `input=802,006`、`output=59,335`、`reasoning=93,596`、`cache.read=26,370,048`、`cache.write=0`。
- 本任务验证会话：Explore `ses_d588389beffe0ac9pGS7V5KzAy`：tokens input=5,923/output=1,060/reasoning=14/cache.read=4,608/write=0，模型 `deepseek-v4.1-flash`，观测工具仅 `read`；Compaction 自测 `ses_d5884d462ffeLGSKPUFWU0HH1V`：最终 tokens input=10,029/output=523/reasoning=70/cache.read=30,464/write=0，手动压缩检查点 tokens input=756/output=417/reasoning=26/cache.read=9,728/write=0。
- 成本结构观察：主会话 prompt/cache 读取量占绝对多数；Reviewer 的 `gpt-6-luna` cache.write 单价高（0.125/1M），应减少重复审查/重复写入缓存；Prompt cache 复用（同模型、稳定前缀、background compaction）是关键优化；未取得实际货币成本，不做节省百分比声明。

## D. 最终 Agent 架构

| Agent | Model | Mode | 职责 | 权限/提示词 |
|---|---|---|---|---|
| `build`（主） | 继承全局 `opencode-go/deepseek-v4.1-flash` | primary | 主任务规划、实施、委派、整合、最终验收 | 全局权限 + 项目安全规则；主 Agent 唯一实施/提交责任人 |
| `plan` | 继承会话/全局模型 | primary | 内置只读规划 | 保留内置权限（edit deny + 计划目录例外），未改 |
| `explore` | 无显式模型，继承父/会话模型（实测 `deepseek-v4.1-flash`） | subagent | 限定范围只读搜索与证据收集 | 项目级默认拒绝；仅 `read`（`.env`/`.env.*` deny）、`glob`、`webfetch`、`websearch`、外部目录仅 `/tmp/opencode/*`；`grep` 未放行（v2.6.7 grep 权限资源是 regex 非路径，无法按路径阻止 `.env`）；提示词禁止修改/shell/构建/测试/委派 |
| `reviewer` | 全局显式 `opencode-go/gpt-6-luna` | subagent | 独立只读综合审查与定向复审 | 项目级默认拒绝；仅 `read`（`.env`/`.env.*` deny）、`glob`、`webfetch`、`/tmp/opencode/*`；`steps:8`；`grep` 未放行（同上）；禁止修改/shell/构建/委派；输出问题分级与总体结论 |
| `compaction` | 继承会话模型（当前 `deepseek-v4.1-flash`）；未设置 `agents.compaction.model` | hidden primary | 内置结构化摘要 | 参数见 E；摘要提示词内置，未定制 |
| `general` | 无显式模型，继承父会话模型 | subagent | 内置通用多步任务 | 保留内置/全局权限，不作为默认委派入口；未改 |
| `mrp-integrator` | 全局 `opencode-go/gpt-6-luna` steps=40 | subagent | 历史 MRP 集成专用角色 | 保留（历史使用 1 次；不属根仓库维护工作）；不新增/不删除 |
| `title` | `opencode/deepseek-v4.1-flash-free`（由旧 `small_model` 迁移为 V2 `agents.title.model`） | hidden primary | 隐藏标题生成 | 迁移保持一致行为，免费模型 |

- 未新增无实际用途的 Agent；未建立专用 Test/Documentation/Architecture Agent；未删除 `mrp-integrator` 以免影响历史 MRP 工作流（其不在根仓库任务范围内）。
- Explore/Reviewer 模型继承/选择理由：Explore 复用主模型避免额外模型调用配置与成本；Reviewer 保留已有跨模型独立审查（`gpt-6-luna`），未凭目录价格贸然替换；Compaction 继承主会话模型以复用 prompt cache 和 1M 窗口，避免小窗口模型强制截短历史导致摘要丢失。

## E. 最终 Compaction 配置

最终项目根 `opencode.json` 显式配置（与实际解析一致）：

```json
"compaction": {
  "auto": true,
  "background": true,
  "keep": { "tokens": 15000 },
  "buffer": "15%"
}
```

- 压缩模型：未配置 `agents.compaction.model`；v2.6.7 源码 `selectModel` 回退当前会话模型；当前主会话/自测均为 `opencode-go/deepseek-v4.1-flash`。不设置较小窗口的独立压缩模型，避免 272k 输入窗口在 850k 主上下文上强制截短并丢失信息；同模型复用 prompt cache。
- 参数依据与候选：
  - **候选 A（采用，等价实现默认）**：`auto=true, background=true, keep.tokens=15000, buffer="15%"`。1M 窗口触发 850k，留 150k 余量（摘要输出/回复空间），15k 近期原文保留约 1.5% 窗口；background 在约 790k 预写并复用缓存前缀，降低触发停顿；与源码默认值和 1M 主模型匹配，未引入未验证的偏离。
  - **候选 B（保守/低成本，未采用）**：`background=false, keep.tokens=24000, buffer="20%"`。触发 800k、保留更多近期原文、避免未使用后台摘要费用；但触发时需等待摘要生成，且 24k 保留增加压缩后上下文；无实测质量收益证据，默认不采用。
  - **候选 C（更低价独立压缩模型/更小 keep，拒绝）**：如用 `gpt-6-luna` 压缩或更小 keep；其输入窗口 272k 小于主会话 850k 触发上下文，源码会在限制内缩短转录，可能丢弃旧线索，且跨模型无法复用主会话 prompt cache；仅凭价格不采用。
- 提示词定制：源码确认无可配置的摘要提示词入口；`agents.compaction.system` 不生效。未编造/写入无效定制字段。
- 验证结果：
  - 配置解析：PASS（`opencode debug config` 规范化显示 compaction 四项；`context/usage` 显示 `limit=1000000, compactionTrigger=850000, reserve=150000`）。
  - 实际手动压缩：PASS（独立会话 `ses_d5884d462ffeLGSKPUFWU0HH1V` → `POST /compact` → status=completed，reason=manual，model=`deepseek-v4.1-flash`，`metadata.keepID` 指向最新用户消息，生成完整结构化摘要，保留目标、授权/禁止项、REJECT-X、NEXT-Y、FACT-A、项目路径/分支/HEAD、阶段与假设区分；压缩后 `estimatedTotal` 约 9.1k）。
  - 压缩后续接：PASS（压缩后同一会话回答正确列出目标、禁止事项、REJECT-X、NEXT-Y、FACT-A、阶段，未调用工具）。
  - 自动 850k 触发、后台预写摘要、真实长会话恢复、keep.tokens 边界截断：**NOT TESTED**（未构造 850k 长会话；不把配置解析/手动压缩冒充这些验证）。

## F. Token 与成本

- 统计能力：`opencode stats`、`/api/session/{id}`、`/api/session/{id}/message`、`/api/experimental/session/{id}/context/usage`；字段含 input/output/reasoning/cache.read/cache.write/cost；Provider/订阅未返回实际账单时 `cost=0`。
- 实际观测见 C；模型目录成本仅用于相对结构分析；无法准确计算实际货币成本、订阅配额消耗或节省百分比。
- 优化措施：只读 Tool 白名单减少工具/权限暴露；Reviewer `steps:8`（此前 3 步会步骤耗尽）；Reviewer/Explore 不加载技能、不执行 shell、不重复读文件（提示词约束+权限）；Compaction 同模型复用缓存、background 默认利用缓存，显式固定已验证默认参数；默认单 Agent，不为形式新增 Agent；保留必要独立审查不因成本取消。
- 模型选择未用“最低价格”替代质量：主模型保留 `deepseek-v4.1-flash`；Reviewer 保留 `gpt-6-luna` 并记录其相对目录成本；无 A/B 质量数据，不宣称换模型收益。

## G. 文件变更

| 文件 | 变更 | 原因 |
|---|---|---|
| `opencode.json`（项目根，已存在未跟踪） | 增加 `explore` 系统提示词/描述/只读权限；更新 `reviewer` 提示词/描述/权限；增加显式 `compaction` 四参数；保留 `reviewer` steps=8、无重复顶层模型；根据审查修复移除 Explore/Reviewer 的 `grep` 放行 | V2 实际生效字段；默认拒绝+只读放行；防止 `grep` 绕过 `.env` 读取限制；Compaction 参数显式化；不复制全局模型配置 |
| `/home/orange/.config/opencode/opencode.json`（全局，仓库外，备份于 `/tmp/opencode/global-opencode-before-20261224.json`） | 删除旧 `small_model` 并迁移为 `agents.title.model`；`reviewer.prompt` 迁移 `system`；删除 `temperature`/`tools`；为 reviewer 增加 V2 只读 `permissions`；保留其余 mcp/plugins/commands/permissions/model/mrp-integrator | 清理确认无用的 V1 字段并保持行为；不触碰无关全局配置、不输出凭据 |
| `AGENTS.md` | §8 补充 Compaction 提示词/参数事实、Reviewer 结论分级、`cost=0` 说明和根配置引用 | 简明全局规则与入口；详细规则留在 policy |
| `docs/operations/AGENT-POLICY.md` | §2 增加 Compaction 角色/配置事实来源；§3.1 明确内置摘要提示词与定制边界；§3.4 补充 Token/cost 数据解释；§9.4 增加默认拒绝权限、Compaction 模型继承与 `request` 非模型参数入口；§9.8 更新 Reviewer 问题分级/总体结论/最终验收；§11.5 补充检查项 | 使治理规范与 v2.6.7 源码/配置/验证一致 |
| `PROJECT-STATE.md` | 追加本次 OpenCode Agent 优化维护完成事实与报告链接；不改变结项/基线/授权边界 | 当前状态入口记录重要维护与证据 |
| `docs/PROJECT-STRUCTURE.md` | 根 `opencode.json` 说明更新为 Compaction 参数与 Explore/Reviewer 只读配置 | 结构说明与配置一致 |
| `docs/INDEX.md` | 更新 AGENT-POLICY 描述、登记本报告 | 文档索引同步 |
| `docs/archive/management/OPENCODE-AGENT-OPTIMIZATION-20261224.md`（新增） | 本报告 | 留下研究/验证/审查证据 |
| 历史 `docs/archive/management/AGENT-GOVERNANCE-20261224.md` | 未改写（历史证据保留） | 治理规则不改写历史报告；本报告作为后续维护记录 |

## H. 验证结果

| 项目 | 结果 | 证据 |
|---|---|---|
| 配置加载（root/global） | PASS | `opencode debug config`：source 列出根 `opencode.json`，规范化含 compaction 与 explore/reviewer；全局旧键清理后 JSON 有效 |
| Agent 识别 | PASS | `opencode debug agents`：build/plan/explore/reviewer/compaction/general/mrp-integrator/title 均存在 |
| 模型解析/实际运行 | PASS | 当前会话 build=deepseek-v4.1-flash；Explore 实际子会话=deepseek-v4.1-flash；Reviewer 此前/新版实际子会话=gpt-6-luna；Compaction 手动事件 model=deepseek-v4.1-flash |
| 权限解析 | PASS | debug agents：explore/reviewer 末尾规则为 `* deny` 后显式只读允许（read/glob/webfetch/websearch，无 grep/edit/shell/execute）；Reviewer 子会话工具目录无 edit/shell/execute（实际历史会话消息未出现写工具）；Explore 修复后实际调用 `ses_d587cdcf9ffeML37oMeOwwBtOt` tool definitions 为 4（移除 grep 后），模型仍为继承的 `deepseek-v4.1-flash`；`grep` 绕过已由审查发现并移除 |
| 实际 Explore 调用 | PASS | `ses_d588389beffe0ac9pGS7V5KzAy` 读取 `opencode.json` 返回带行号证据，模型继承主模型，token input 5,923/output 1,060；修复后复验 `ses_d587cdcf9ffeML37oMeOwwBtOt`：模型 `deepseek-v4.1-flash`，仅允许只读工具（Tool definitions=4，无 grep），token input 5,523/output 670 |
| 实际 Reviewer 验收 | `ACCEPTED WITH NOTES`（最终验收 `PASS WITH ISSUES`） | 见 I；首轮 NEEDS FIXES → 修复 grep → 定向复审 ACCEPTED WITH NOTES |
| Compaction 配置/触发/摘要/续接 | 配置 PASS、手动压缩 PASS、摘要保留 PASS、续接 PASS；自动/后台真实触发 NOT TESTED | `opencode debug config`、`context/usage`、`ses_d5884d462ffeLGSKPUFWU0HH1V` 消息/上下文/后续回答 |
| 文档一致性 | PASS（本轮自检；见 I 审查） | 修改文档相对链接、JSON、diff 检查；治理描述与源码/解析一致 |
| Q10/设备/BAR/远端/子仓库 | NOT TESTED / 未涉及 | 本任务未执行 |

## I. 独立审查结果

- Reviewer：项目级 `reviewer`（subagent，`opencode-go/gpt-6-luna`，steps=8，默认拒绝只读权限；实际子会话工具集无写工具）。
- 审查范围：当前全部未提交变更（项目配置、治理文档、全局配置旧字段迁移、验证结果与本报告）；主 Agent 提供完整 diff 快照与证据路径；Reviewer 独立读取，不参与实施。
- 首轮独立审查会话：`ses_d58809b95ffemWfRlUlp4fluZS`（`opencode-go/gpt-6-luna`）。
  - **MUST_FIX**：Explore/Reviewer 可通过 `grep` 读取 `.env`，因为 `grep` 权限仅检查请求正则而非路径；`read` 的 `.env` 拒绝对其无效。
  - **SHOULD_FIX**：报告仍含审查前占位与“草案”状态。
  - **NOT_VERIFIED**：Reviewer 未独立核验 Compaction 源码/Token 原始 API 输出。
- 主 Agent 修复：从 Explore/Reviewer 权限移除 `grep` 并更新 Explore 提示词（glob 定位后 read）；同步 AGENT-POLICY、报告、索引/状态；保存 grep 源码证据 `/tmp/opencode/opencode-src-v2.6.7/tool__grep.ts` 与解析输出。
- 定向复审（同一 Reviewer 会话 `ses_d58809b95ffemWfRlUlp4fluZS`）：**总体 `ACCEPTED WITH NOTES`**。
  - `MUST_FIX`（grep 绕过 `.env`）**已关闭**：源码 `tool__grep.ts:102–108` 确认权限资源为 `input.pattern` 而非路径；解析结果 Explore/Reviewer 最终规则无 grep 放行，`read` 对 `*.env`/`*.env.*` 拒绝，`glob` 仅列路径；直接访问路径未见新绕过。
  - `SHOULD_FIX`（报告主会话 Token 快照与原始 API 证据不一致）**已采纳并修正**：报告改用 `/tmp/opencode/task2-token-evidence.json` 的查询时点快照并注明非最终累计；§I/§K 占位已替换为最终结果。
  - `NOT_VERIFIED`/备注：Reviewer 未执行写入/设备/构建工具（符合只读）；symlink 别名权限匹配行为未由源码/测试覆盖；自动/后台 Compaction 未真实触发；实际货币账单无可靠数据。
- **最终任务验收：`PASS WITH ISSUES`**（Reviewer `ACCEPTED WITH NOTES`，无未关闭 MUST_FIX；剩余为 NOT TESTED/NOT VERIFIED 与环境限制）。

## J. 未完成事项

- `NOT TESTED`：自动 850k 触发 Compaction、后台预写摘要实际触发与未使用成本、长会话（>790k）真实压缩恢复、`keep.tokens` 边界截断、`buffer` 非默认值行为、Provider Native Compaction、Q10/设备/BAR/子仓库/远端。
- `NOT VERIFIED`：实际订阅/Provider 货币账单（统计 `cost=0`，仅目录价估算）；Reviewer/Explore 的“禁止写入”通过解析权限与实际无写工具验证，未执行真实写入探测（按任务要求不得以写入测试 Review）；未来新增 MCP/扩展工具默认拒绝的实际逐一调用；symlink 别名权限匹配边界；未在长会话实际触发自动/后台 Compaction。
- `BLOCKED`：无。
- `DEFERRED`：无主动延后实现项；未引入额外 Agent/复杂统计系统。

## K. 最终状态

- 配置优化已完成；独立 Reviewer 首轮 `NEEDS FIXES`（grep `.env` 绕过 + 报告占位）→ MUST_FIX 修复 → 定向复审 **`ACCEPTED WITH NOTES`** → 最终验收 **`PASS WITH ISSUES`**。
- 工作区：未提交（含本任务与上一治理任务修改）；修改/新增文件：`AGENTS.md`、`PROJECT-STATE.md`、`docs/INDEX.md`、`docs/PROJECT-STRUCTURE.md`、`docs/operations/AGENT-POLICY.md`、未跟踪 `opencode.json`、`docs/archive/management/AGENT-GOVERNANCE-20261224.md`、`docs/archive/management/OPENCODE-AGENT-OPTIMIZATION-20261224.md`；全局 `/home/orange/.config/opencode/opencode.json` 相关旧字段已清理并本地备份 `/tmp/opencode/global-opencode-before-20261224.json`。
- 未执行 commit/push/tag/远端/设备/BAR/子仓库修改（用户未授权提交；保留现有工作区状态）。
- 遗留风险：自动/后台 Compaction 尚未在长会话实测；无实际货币账单数据；Explore/Reviewer 不提供 grep 内容搜索（安全取舍）；symlink 别名权限匹配未验证；全局 `mcp`/`plugins`/`commands`/`permissions`/`model`/`mrp-integrator` 保持未变（仅相关旧字段迁移）。
