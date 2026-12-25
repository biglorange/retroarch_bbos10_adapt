# Agent 协作、上下文与 Token 成本治理维护（2026-12-24）

- 状态：**`COMPLETED`**（根仓库本地维护，未提交；Q10 真机/子仓库/构建/发布均未操作）。
- 基线：分支 `main`，起始 HEAD `51323992899b9b86fe42019c45ca0b82e4048145`，起始工作区 clean。
- 项目状态：保持 `PROJECT-CLOSED / MAINTENANCE-ONLY`，M11 `FROZEN / COMPLETED`；不创建 M13。
- 参考研究：OpenCode `v2.6.7` 官方 V2 文档（Agents、Permissions、Compaction、Tools、Config、Instructions）及本机实际配置/解析结果；外部参考 5 项：AGENTS.md 格式、Claude Code subagents、GitHub Copilot repository custom instructions、Linux kernel AI coding assistants、LLVM AI Tool Use Policy。

## 1. 研究发现

- 现有 `AGENT-POLICY.md` §3.2 仍含已废弃的固定上下文阈值和固定规模表；删除并改为任务阶段/信息变化/重复调查等定性触发，不引入替代固定 Token 数字。
- 现有规范缺少独立的 Reviewer 审查流程、结论分级、不可用门槛、持久化检查点字段和总 Token 成本控制；`AGENTS.md` 末尾重复了部分工具输出细节。
- OpenCode 2.6.7 全局配置中 `reviewer` 的旧 V1 字段 `tools`/`temperature` 被 V2 忽略；修复前实际解析结果仍允许 `edit`/`shell`，与“只读 Reviewer”不符。
- 已验证的 OpenCode V2 行为：子 Agent（`subagent`）运行在独立 child session、独立上下文，不自动看到父对话历史；使用自身配置的权限；未配置模型时继承父会话模型；在后台运行并向父会话返回报告；`mode: subagent` 与 `steps` 限制实际生效；Compaction 为有损摘要；可通过 `opencode stats` / 会话 API 读取 Token 用量数据（`cost` 在订阅/Go 口径下为 0，不能当作实际货币账单）。
- 外部实践共同点：指令保持简短分层、避免重复/冲突；子 Agent 隔离上下文并返回精简结论；保留人工/主控最终核验责任；独立审查应聚焦清晰门槛和定向复审，而不是默认多轮流程。
- 不引入：复杂 Token 仪表盘、固定 Agent 数量配额、默认全角色多 Agent、默认多轮/四阶段审查、不可验证的自动上下文控制。

## 2. 本次修改

- `AGENTS.md`：Review 步骤补独立审查要求；§8 精简为 Agent 协作/上下文/成本摘要并指向 `AGENT-POLICY.md` 与根 `opencode.json`，移除重复的工具输出细节。
- `docs/operations/AGENT-POLICY.md`：§2 对齐单 Agent/按需角色；§3.1 增加持久化检查点、压缩有损与恢复重新核对；删除 §3.2 固定阈值；§3.4 增加总 Token 成本控制与数据真实性边界；§9.4 增加 OpenCode 实际能力、委派/报告规则；§9.5 增加 OpenCode 配置维护职责；§9.6 指向 §9.8；新增 §9.8 独立审查门槛与一次综合审查 + 修复后定向复审流程；§11.5 增加 OpenCode 配置字段校验项。
- `opencode.json`（新增根项目配置）：定义项目级只读 `reviewer` subagent（`mode: subagent`、`steps: 8`，继承现有全局 `gpt-6-luna` 模型）；使用 V2 `permissions` 默认拒绝所有动作，仅放行 `read`/`glob`/`grep`/`webfetch`，拒绝 `.env`/`.env.*` 读取，`external_directory` 仅允许 `/tmp/opencode/*`；未放行 `edit`/`shell`/`execute`/`subagent`/`skill`/`question`/MCP。
- `docs/INDEX.md`：更新 `AGENT-POLICY.md` 描述，登记本报告；`docs/PROJECT-STRUCTURE.md`：根目录结构增加 `opencode.json`。
- `PROJECT-STATE.md`：仅增加本次治理维护完成事实与报告链接，不复制治理规则、不改变结项状态/基线/授权边界。

## 3. OpenCode 配置与行为验证

- `opencode --version` → `2.6.7`；`opencode debug config` 确认项目根 `opencode.json` 被加载（source 路径 `/home/orange/Work/00_Code/01_BB10/opencode.json`，含 `reviewer`）。
- `opencode debug agents` 实际解析：`reviewer` 为 `subagent`，`steps: 8`，默认拒绝 + 显式只读放行（详见 `/tmp/opencode/reviewer-debug-agents.json` 本地验证输出，不入库）。
- 实际调用 `reviewer` 子 Agent：
  - `ses_d58a71cb8ffe9IAu1Y6PDLv2GZ`：首次调用因全局继承 `steps: 3` 在最后一步工具被禁用，未产出审查结论；据此将项目 Reviewer 配置为 `steps: 8`。
  - `ses_d58a6549effe5oqQfKJbw3AfF9`：实际独立审查，读到 diff/文档；工具目录无 `edit`/`shell`（无法执行写入探测，探测未执行）；主 Agent 以 `opencode debug agents` 验证解析权限。Reviewer 指出 MUST_FIX：未拒绝 `execute`；主 Agent 增加 `execute` 拒绝后定向复审 **ACCEPTED**；随后按 NOT_VERIFIED 风险进一步改为“默认拒绝 + 显式只读放行”，同一 Reviewer 定向复审 **ACCEPTED**。
- 未修改保护路径 `.opencode/`、全局 `~/.config/opencode/opencode.json`（保留其他项目/工作区现状）；未进入或修改 `projects/*` 子仓库。

## 4. 验证结果

- `python3 -m json.tool opencode.json`：JSON 合法。
- `git diff --check`：PASS。
- 修改文档相对链接检查（6 个文档，103 条相对链接）：0 missing。
- 独立审查：**ACCEPTED**（`ses_d58a6549effe5oqQfKJbw3AfF9`，最终结论见上；调用/会话证据保留于本报告与 OpenCode 本地会话库）。
- Q10 真机、BAR 构建/安装、子仓库、远端 Git：`NOT TESTED` / 本任务未涉及。

## 5. Token 用量数据（OpenCode API，`cost=0`，非货币账单）

| 会话 | 角色 | input | output | reasoning | cache read | cache write | outcome |
|---|---|---:|---:|---:|---:|---:|---|
| `ses_d58a71cb8ffe9IAu1Y6PDLv2GZ` | reviewer（未产出结论） | 40 | 496 | 1,128 | 16,644 | 42,511 | succeeded |
| `ses_d58a6549effe5oqQfKJbw3AfF9` | reviewer（含定向复审） | 67 | 1,635 | 5,303 | 423,035 | 233,821 | succeeded |

- 数据为查询时 OpenCode API 会话统计；`cost` 字段均为 0，不能换算实际费用；无对照基线，不宣称节省比例。仅用于说明独立审查/委派存在真实 Token 开销（含缓存读写），需避免重复审查。

## 6. 未验证与限制

- `NOT_VERIFIED`：Reviewer 执行直接写入拒绝探测（因只读权限已使 `edit`/`shell` 工具不出现在子会话工具目录，未实际发起写入尝试；以解析权限 + 工具目录缺席作为现状证据）。
- `NOT_VERIFIED`：其他未来接入的写入型 MCP/扩展工具已由“默认拒绝 + 显式只读放行”在配置层拦截，但未实际逐一调用测试。
- 全局 `~/.config/opencode/opencode.json` 中旧 `reviewer.tools`/`temperature` 字段未清理（范围外，避免影响其他工作区）；根 `opencode.json` 在 BB10 根仓库内覆盖生效。
- 无 Q10/BAR/子仓库/远端验证。

## 7. Git 状态

- 分支：`main`；HEAD：`51323992899b9b86fe42019c45ca0b82e4048145`。
- 未提交修改：`AGENTS.md`、`docs/operations/AGENT-POLICY.md`、`docs/INDEX.md`、`docs/PROJECT-STRUCTURE.md`、`PROJECT-STATE.md`，以及未跟踪 `opencode.json`、`docs/archive/management/AGENT-GOVERNANCE-20261224.md`。
- 未授权提交，保持工作区未提交；未 push/fetch/tag，未触碰其他工作区修改。
