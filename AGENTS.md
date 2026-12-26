# BB10 根管理仓库 — Agent 操作规则

## 1. 必读顺序（强制）

开始任何任务前按顺序阅读：

1. [`PROJECT-STATE.md`](PROJECT-STATE.md) — **唯一权威当前状态**（`PROJECT-CLOSED / MAINTENANCE-ONLY`，M11 `FROZEN / COMPLETED`，不创建 M13）。
2. [`docs/INDEX.md`](docs/INDEX.md) — 文档导航。
3. [`docs/operations/AGENT-POLICY.md`](docs/operations/AGENT-POLICY.md) — **所有开发/调试/评审/维护任务强制必读**的详细规则（模型/成本、证据式调试、修改验证、停止条件、报告）。
4. **涉及 Q10 真机的任何任务**，执行前必须额外阅读：
   - [`docs/operations/Q10-DEVICE-OPERATIONS.md`](docs/operations/Q10-DEVICE-OPERATIONS.md)（强制）
   - [`tools/deploy/README-q10ctl.md`](tools/deploy/README-q10ctl.md)（q10ctl 能力与限制）
5. **在 `projects/*` 独立子仓库工作时**，还要阅读该子仓库的 `AGENTS.md`、专属技术规则与状态。

本 `AGENTS.md` 与 [`docs/operations/AGENT-POLICY.md`](docs/operations/AGENT-POLICY.md) 是 BB10 跨仓库治理规则的**唯一维护来源**；所有主 Agent、子 Agent、独立会话和子仓库任务均适用。子仓库只保留薄规则入口与自身技术规则，不复制整份根规范。

规则优先级：**系统安全要求、用户当前任务明确授权范围及任何 AI/clean-room/许可/安全禁止性约束 > BB10 根统一治理与安全硬规则 > 子仓库专属技术规则与状态 > Agent 通用工作习惯**。子仓库可以更严格，但不能取消根安全约束；**任何子仓库的 AI/clean-room/许可/安全禁止性约束不可由根规则放宽或绕过**（例如子仓库若含 `.noai` 等禁止性标记，Agent 不得在其中自行新增/修改文件或工作，除非用户明确处理该政策）。

历史文档（`docs/archive/**`、`docs/PROJECT-CLOSEOUT.md`、`docs/validation/**`）只作证据/参考，不代表当前状态或当前操作规范。

## 2. 仓库边界

- 根管理仓库负责文档、`projects/repositories.json`、共享 `modules/midi-synth`、`tools/`、`config/`、`artifacts/` 与构建编排。
- `projects/retroarch`、`projects/java`、`projects/mrp` 是**独立 Git 仓库**；根仓库不跟踪其源码、不使用 submodule/gitlink、不固定 commit。
- 不在根文档/构建维护任务中修改子项目源码、分支或历史；需要修改时必须有明确授权并在对应子仓库按其规则执行。
- 本地/忽略路径：`out/`、`toolchain/`、`.venv/`、`.env.local`、`.deployData` 不入 Git；`q10-root/`、`Games/`、`.upstream-git/`、`.opencode/`、受保护 `ra136-adapt` 子树不得修改或迁移。
- 默认项目状态为 `PROJECT-CLOSED / MAINTENANCE-ONLY`；已关闭事项不重新列为待办，不重开历史调查。

## 3. 工作流程

1. **Inspect**：读相关文件/接口/约定，先搜索既有实现，不读无关内容。
2. **Plan**：最小可行修改，明确受影响模块/接口/平台兼容性，避免无关重构。
3. **Implement**：最小改动，复用现有抽象，保持既有行为，避免投机功能和新依赖。
4. **Verify**：定向测试/构建，检查错误与警告，验证集成点；区分编译/链接/构建/设备验证，未执行标 `NOT TESTED`。
5. **Review**：审查最终 diff，执行与风险相称的验证；治理规则或用户要求独立审查时，必须由独立只读 Reviewer 审查，不能以主 Agent 自检替代。报告修改文件、验证结果、未测项与风险。

详细规则（含 `[HARD]` 证据式调试、验证等级、报告模板、模型/成本策略）见 [`docs/operations/AGENT-POLICY.md`](docs/operations/AGENT-POLICY.md)，必须遵守。

核心硬约束摘要：

- 证据优先于假设；禁止“猜-改-部署-测”循环；生产修复前必须有根因证据。
- 调查收敛与归因：一次实验回答明确问题，能合并的观测必须合并；证据闭环即停止，连续两轮无新证据即停下复盘；游戏扩展自身绘制/逻辑异常按游戏问题归档并不过度处理，不擅自修改 MRP 通用 blitter/API（详见 [`docs/operations/AGENT-POLICY.md`](docs/operations/AGENT-POLICY.md) §7.7）。
- 不隐藏失败、不削弱测试、不静默改变基线；保护历史 BAR、备份、证据与冻结产物。
- 保留 VMRP 退出修复（`br_exit`/`mr_exit` 回调），不得回退为 `exit(0)`/`exit(1)`。
- 修改前检查 Git 状态，不覆盖用户已有修改。

## 4. 文档治理

- **单一权威状态**：当前状态只维护在根 [`PROJECT-STATE.md`](PROJECT-STATE.md)；README/AGENTS/INDEX/历史报告只链接或摘要，不重复维护会变化的状态。
- 根目录只保留 `README.md`、`AGENTS.md`、`PROJECT-STATE.md` 三个 Markdown 入口；不新增临时任务文件或第二份状态/任务文件，临时交接记录放仓库外 `/tmp/opencode`（仅限小体积短期文件；大量临时/工作产物存放见 [`docs/operations/AGENT-POLICY.md`](docs/operations/AGENT-POLICY.md) §13）。
- 历史报告与交接记录归档在 `docs/archive/`，保持正文与日期，不改写历史结论；新维护报告放入 `docs/archive/management/` 并在 [`docs/INDEX.md`](docs/INDEX.md) 登记。
- 已完成任务的后续缺陷建立新的关联维护任务，不改写原任务完成结论与历史证据；状态/基线变化时才更新 `PROJECT-STATE.md`。
- 不为同步普通文档提交而批量更新活跃文档中的 HEAD/hash；活跃文档不重复维护当前版本，历史证据保留精确 hash。
- 新增/移动/重命名文档时同步更新索引、相关链接与路径脚本依赖。

## 5. Git 与操作授权

- 当前任务未明确授权时，不执行 `git commit`、`git push`、改远端分支、创建/推送 Tag、发布正式制品。
- 不用 force push，不改写已发布历史；只读检查不构成写授权。
- 不在根仓库提交 `out/`、`toolchain/`、`.venv/`、受保护路径或子项目源码。
- 任务分支按现有规范处理；未经授权不合并/变基/挑拣提交。

## 6. Q10 真机操作边界（简版；完整规范强制见第 1 节）

> 本规范只定义边界，**不构成任何一次 Q10 真机任务的授权**。每次 SSH 操作、停止/启动 RetroArch、读取/写入配置或列表、安装/部署仍需当前任务明确授权。默认只读。

- **允许（在任务明确授权下）**：通过现有 Tailscale SSH 读取状态/文件/日志；命令停止/启动 RetroArch；按测试计划修改允许的配置；更新最近游戏列表（仅记录/准备入口）；通过 `q10ctl launch` 按白名单内容/核心写入应用私有一次性启动请求并经 BarDeploy 启动应用一次；通过 `q10ctl key`/`click` 进行显式按键/触摸验证或在限次内组成有界自动化测试序列（每个输入都写本地审计）；通过 SSH 观察进程与日志。
- **游戏打开与自动化边界**：默认仍由用户手工选择/打开游戏；只有当前任务明确授权自动化验证时，才可用 `q10ctl launch` 直接启动指定白名单内容，不得通过修改 `content_history.lpl`/播放列表/配置间接启动或反复重试。同一启动方法最多 2 次且第二次须基于明确原因/修复；不同方法先分析前次证据；自动异常恢复最多 2 轮；相同失败无新证据/修复/环境变化不得重复。
- **系统授权/弹窗与锁屏**：默认由用户手工确认；只有当前任务明确授权自动化且已通过只读截图确认弹窗内容属于已知可确认界面时，才可用 `q10ctl click`/`key` 做有界显式确认并记录证据。锁屏密码、凭据、未知权限请求或可能破坏用户数据的界面必须停止自动操作、保留现场并人工交接；不得绕过安全机制、无限重试或循环。
- **系统截图授权**：通过系统 `screencapture`/截图手势触发系统授权时，每次截图默认仍由用户单独手工确认 `Allow`；只有当前任务明确授权自动化且已确认弹窗内容时才可按上述有界规则处理。优先用 SSH、日志和 root libscreen 截图完成验证。
- **root 截图与输入注入授权**：`q10ctl screenshot`/`capture` 的 root libscreen 显示读取与 `q10ctl key`/`click` 的 root libscreen 输入注入，仅限当前任务明确授权；`key`/`click` 每次写本地 `out/logs/input-events.jsonl` 审计；允许有界自动化测试/已知界面确认，但禁止盲点未知界面、凭据/锁屏、破坏性操作与无界循环。该路径使用既有 root 权限与 libscreen 接口，不修改设备安全设置/系统文件。
- **人机交接**：需要人类完成的 Q10 操作时，必须暂停在明确交接点，说明：具体动作、为什么需要用户执行、完成后如何告知 Agent。等待授权不是设备失败，不得用重复启动/截图/模拟输入绕过。
- **工具真实能力**：`q10ctl` 支持 `status`、`capture`、`collect-logs`、`live`、`finalize`、`screenshot`、`key`、`click`、`launch` 九个命令；`status`/`capture`/`collect-logs`/`live`/`finalize`/`screenshot` 设备侧只读（归档写 Host）；`key`/`click` 通过 root libscreen 输入上下文注入键盘/触摸事件并写本地审计；`launch` 校验白名单内容/核心、写应用私有一次性 `q10-launch-request`、调用 BarDeploy `-launchApp` 并核对请求消费/进程运行（需 `Q10_PASSWORD`，输出脱敏，不修改配置/列表，不在工具内重试）；不支持 kill/reboot、任意权限修改、core dump 收集或通用无界 UI 自动化。`q10ctl` 工具实现必须保持通用（不得硬编码特定游戏坐标/名称特化）；`launch` 默认 profile `retroarch-1.3.6.3`，内容根/核心路径白名单固定，日志从 `<appdata>/logs` 只读发现；不得据单次 `status` 去“修复设备”或循环启动，当前状态用 `deploy-136.sh --check` 等只读方式核对。
- **写操作授权**：`deploy-136.sh --check` 默认只读；`--apply`、`--restore`、`install-bar-136.sh`、`migrate-content-136.sh --apply`、任何设备写入/安装均须显式用户授权；不使用 `Q10_SKIP_RUNNING_CHECK=1` 绕过保护。
- **密码/密钥**：设备密码由用户按需提供，仅用于当前授权命令；不写入仓库/临时文件/日志/Git，不主动在命令行明文回显；注意 `install-bar-136.sh` 与 `q10ctl launch` 的 legacy BarDeploy 存在 JVM argv `-password` 传参已知限制（见 Q10 规范第 2 节），不得记录密码/循环脚本；不关闭 host key 校验。

完整命令分类、工具矩阵、授权边界与交接模板见 [`docs/operations/Q10-DEVICE-OPERATIONS.md`](docs/operations/Q10-DEVICE-OPERATIONS.md)。

## 7. 任务生命周期、版本引用、运行时配置、缺失工具处理与临时文件（摘要）

详细强制规则见 [`docs/operations/AGENT-POLICY.md`](docs/operations/AGENT-POLICY.md) §9–§14：

- **任务生命周期**：启动前确认授权范围、仓库/分支/HEAD/工作区、冻结基线与保护路径；按任务规模决定计划/报告/交接，简单任务不造冗余状态文件。关闭前检查 diff、验证状态（`PASS/FAIL/NOT TESTED/NOT VERIFIED`）、证据、文档/索引/状态更新，并按授权本地提交。
- **MAINTENANCE-ONLY 边界**：用户明确授权的单项维护可执行，不等于项目重新开放；不自动创建 M13，不自动改动正式基线/发布；恢复持续开发须用户明确决定。
- **版本引用**：历史证据/发布身份/恢复锚点/发布锁定保留精确 hash；README、AGENTS、通用规范和活跃技术文档不写死开发 HEAD；`PROJECT-STATE.md` 只保留必要正式/维护基线并注明核验日期，不是实时 Git 接口；任务执行时读取真实 Git 状态，不凭历史 hash 推断当前版本。
- **运行时配置**：稳定常量可硬编码；环境参数优先配置化/动态识别且单一来源；安全约束不得通过参数绕过；安全敏感身份无法验证时 fail closed；凭据不入 Git/日志/报告；不通过重试掩盖配置错误。本轮规则不立即重构既有脚本或 `q10ctl`。
- **缺失软件与工具**：不得假定已安装、不得伪造工具结果或擅自安装软件；缺失影响任务准确性时暂停受影响步骤，按已知操作系统/架构查询官方软件包，向用户提供软件包名、仓库、手动安装命令与安装后检查方式；用户手动安装并告知后，只做必要可用性检查再恢复工作。完整规则见 §12。
- **临时文件与工作产物**：长期任务、性能采样、大体积日志/测试产物默认使用仓库内经 `git check-ignore` 验证的专用工作目录（建议 `.work/` 子目录布局，优先沿用已有等效忽略目录）；`/tmp` 仅用于短期小体积可重新生成文件；不得自动清理未确认数据或擅自修改 `.gitignore`。完整规则见 §13。
- **设备运行时性能采集**：性能测试期间设备本地记录完整原始数据，实时传输仅限低频状态与过滤后的少量关键事件；完整数据在用户确认测试结束后一次性采集、压缩、校验归档；采集失败不得影响设备本地记录；所有传输通道遵守统一策略，性能影响声明必须有实测或明确证据；不得未经授权自动启动/停止被测应用。完整规则见 [`docs/operations/AGENT-POLICY.md`](docs/operations/AGENT-POLICY.md) §14 与 Q10 专项 [`docs/operations/Q10-DEVICE-OPERATIONS.md`](docs/operations/Q10-DEVICE-OPERATIONS.md) §10。
- **文档更新职责**：按影响更新对应文档（完整职责表见 §9.5）；`PROJECT-STATE.md` 仍是唯一权威当前状态，不恢复根目录 `TASK_STATE.md`。

## 8. Agent 协作、上下文与成本（摘要）

- **单 Agent 默认、最小必要委派**：主 Agent 负责目标、授权、状态、整合、最终验证与交付；只有在任务可独立拆分且有明确收益时才委派子 Agent（如只读 Explore 调查、独立只读 Reviewer）。不为形式上的职责分离增加 Agent。
- **独立审查**：修改源码、构建/部署/设备工具、发布/验证基线、权限/安全/治理规范，或用户明确要求时，必须使用独立只读 Reviewer；主 Agent 自检不能替代，Reviewer 不可用时不得声称已完成或绕过门槛。常规为一次完整综合审查，修复后仅按影响定向复审，不默认多轮。
- **上下文与压缩**：不设固定 Token 数字阈值；按阶段完成、任务/范围切换、重复阅读或调查、信息质量下降等信号决定写检查点、压缩或开新会话。OpenCode Compaction 是有损摘要，摘要提示词为内置（当前 v2.6.7 不通过 `agents.compaction.system` 定制），参数以根 [`opencode.json`](opencode.json) 为准；压缩或切换会话后执行重要操作前，必须重新核对必读治理文档、Git 分支/HEAD/工作区、用户授权/禁止事项与关键原始证据。
- **Reviewer 结论**：问题分级 `MUST_FIX` / `SHOULD_FIX` / `OPTIONAL`，总体结论 `ACCEPTED` / `ACCEPTED WITH NOTES` / `NEEDS FIXES`；无法验证项标 `NOT_VERIFIED`。Reviewer 的 `ACCEPTED` 不替代主 Agent 最终验证；任务最终验收使用 `PASS` / `PASS WITH ISSUES` / `FAIL`。
- **Token 成本**：以总 Token 为准（主/子 Agent 输入输出、缓存、重复读取、报告传递与重复审查），不能假设主上下文减少就等于总成本降低；不重复调查/审查，不编造节省比例，不建无明确需求的复杂统计系统。`cost=0` 不等于无成本。
- 完整规则见 [`docs/operations/AGENT-POLICY.md`](docs/operations/AGENT-POLICY.md) §3、§9.4、§9.8；工具输出与读取控制见 §3.3。不使用 OpenCode 已废弃的 Agent 配置字段；项目级 Agent/Compaction 配置见根 [`opencode.json`](opencode.json)。
