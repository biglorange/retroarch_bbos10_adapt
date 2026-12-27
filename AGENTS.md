# BB10 根管理仓库 — Agent 操作规则（入口）

> 本文件是入口、加载指引与核心硬约束摘要，不是详细政策手册。长期治理规则唯一权威是 [`docs/operations/AGENT-POLICY.md`](docs/operations/AGENT-POLICY.md)；当前状态唯一权威是 [`PROJECT-STATE.md`](PROJECT-STATE.md)。

## 1. 加载顺序：L0 / L1 / L2

| 层 | 内容 | 何时读取 |
|---|---|---|
| **L0** | 本文件 + [`PROJECT-STATE.md`](PROJECT-STATE.md) + [`AGENT-POLICY.md` — L0 Universal Core](docs/operations/AGENT-POLICY.md#l0-universal-core) | 所有 BB10 根仓库任务必读 |
| **L1** | 子仓库 `AGENTS.md`/专属规则与状态；`AGENT-POLICY.md` 任务相关章节；Q10 条件章节与 README 对应功能章节；相关技术手册、必要历史报告 | 按任务类型按需读取 |
| **L2** | 完整技术实现、历史研究、大型测试报告、原始日志、专项验证数据、旧版本兼容资料 | 仅深入排障/实现/验证/调查时按需读取 |

- 本表是加载**导航**，L0 规则正文在 [`AGENT-POLICY.md` — L0 Universal Core](docs/operations/AGENT-POLICY.md#l0-universal-core)（锚点 `l0-universal-core`），不在本文件复制规则。
- 除当前任务确实要求外，不默认全文读取 `docs/INDEX.md`、`AGENT-POLICY.md`、`Q10-DEVICE-OPERATIONS.md`、`README-q10ctl.md` 或历史维护报告；按标题/章节定位。路径已明确时，`docs/INDEX.md` 不必为形式加载全文。
- 任何延迟加载都必须满足安全前提：操作需要的权限、风险和停止条件必须在操作**之前**加载，不得先执行再补读；一个任务涉及多类操作时合并必读章节。
- **Q10 真机**：按 [`Q10-DEVICE-OPERATIONS.md`](docs/operations/Q10-DEVICE-OPERATIONS.md) §0 的条件加载矩阵读取对应安全章节；工具用法按需读取 [`tools/deploy/README-q10ctl.md`](tools/deploy/README-q10ctl.md) 对应功能章节。
- **`projects/*` 独立子仓库**：读取该子仓库的 `AGENTS.md`、专属技术规则与状态。
- 新会话、任务恢复、上下文压缩/明显上下文丢失、Agent/Reviewer 交接后，必须按 `AGENT-POLICY.md` §15.9 强制恢复流程重新核对 L0 与 Git 实际状态，不得仅凭摘要继续。

## 2. 规则优先级与仓库边界

规则优先级唯一权威见 [AGENT-POLICY §9.1](docs/operations/AGENT-POLICY.md#rule-priority)。摘要：系统安全要求、用户当前任务明确授权及任何子仓库/上游 AI/clean-room/许可/安全禁止性约束 > BB10 根统一治理与安全硬规则 > 子仓库专属技术规则与状态 > Agent 通用工作习惯。子仓库可以更严格但不能取消根安全约束；**任何子仓库的 AI/clean-room/许可/安全禁止性约束不可由根规则放宽或绕过**（如含 `.noai` 等禁止性标记时，Agent 不得自行新增/修改文件或工作，除非用户明确处理该政策）。

- 根仓库负责文档、`projects/repositories.json`、共享 `modules/midi-synth`、`tools/`、`config/`、`artifacts/` 与构建编排。
- `projects/retroarch`、`projects/java`、`projects/mrp` 是独立 Git 仓库；根仓库不跟踪其源码、不使用 submodule/gitlink、不固定 commit；不在根文档/构建任务中代改，需明确授权并按子仓库规则执行。
- 本地/忽略路径：`out/`、`toolchain/`、`.venv/`、`.env.local`、`.deployData` 不入 Git；保护路径：`q10-root/`、`Games/`、`.upstream-git/`、`.opencode/`、受保护 `ra136-adapt` 子树不得修改或迁移。
- 默认项目状态 `PROJECT-CLOSED / MAINTENANCE-ONLY`；已关闭事项不重新列为待办，不重开历史调查，不创建 M13。当前状态与正式基线以 `PROJECT-STATE.md` 为准。

## 3. 工作流程与核心硬约束

1. **Inspect**：读相关文件/接口/约定，先搜索既有实现，不读无关内容。
2. **Plan**：最小可行修改，明确受影响模块/接口/平台兼容性，避免无关重构。
3. **Implement**：最小改动，复用现有抽象，保持既有行为，避免投机功能和新依赖。
4. **Verify**：定向测试/构建，检查错误与警告；区分编译/链接/构建/设备验证；未执行标 `NOT TESTED`；状态使用 `PASS/FAIL/NOT TESTED/NOT VERIFIED/BLOCKED`。
5. **Review**：审查最终 diff。修改源码、构建/部署/设备工具、发布/验证基线、权限/安全配置或治理规范时，必须有独立只读 Reviewer；门槛、材料包、完整覆盖、问题分级、Reviewer 风险路由与复审见 `AGENT-POLICY.md` §9.8/§2.2。

核心硬约束（完整规则见 `AGENT-POLICY.md`）：

- 证据优先于假设；禁止“猜-改-部署-测”循环；生产修复前有根因证据；调查收敛与游戏自身异常归因边界（§7.7）。
- 不隐藏失败、不削弱测试、不静默改变基线；保护历史 BAR、备份、验证证据与冻结产物。
- 保留 VMRP 退出修复（`br_exit`/`mr_exit` 回调），不得回退为 `exit(0)`/`exit(1)`。
- 修改前检查 Git 状态，不覆盖用户已有修改。
- 文档修改前/后门禁、唯一权威、增长管理等见 `AGENT-POLICY.md` §15。

## 4. 文档职责与权威入口

| 文档 | 唯一职责 |
|---|---|
| [`PROJECT-STATE.md`](PROJECT-STATE.md) | 当前状态、基线、M11 正式发布身份、遗留分类、授权/保护边界摘要、报告索引 |
| [`AGENT-POLICY.md`](docs/operations/AGENT-POLICY.md) | L0 通用核心、长期治理、证据/验证/审查流程、文档治理与上下文恢复（§15） |
| [`Q10-DEVICE-OPERATIONS.md`](docs/operations/Q10-DEVICE-OPERATIONS.md) | Q10 真机授权/权限/安全边界、操作前置、锁屏与数据保护、停止交接、性能采集专项 |
| [`README-q10ctl.md`](tools/deploy/README-q10ctl.md) | `q10ctl` CLI 命令、参数、输出/返回码、实现与当前验证结论 |
| [`docs/INDEX.md`](docs/INDEX.md) | 文档导航与分类（路径/用途/场景/必读或条件读取属性） |
| [`docs/archive/management/`](docs/archive/management/) | 维护任务过程、证据、测试结果、审查与结论 |

- 根目录只保留 `README.md`、`AGENTS.md`、`PROJECT-STATE.md` 三个 Markdown 入口；不新增临时任务文件或第二份状态/任务文件；临时交接放 `/tmp/opencode`，大体积产物按 `AGENT-POLICY.md` §13。
- 历史文档（`docs/archive/**`、`docs/PROJECT-CLOSEOUT.md`、`docs/validation/**`）只作证据/参考，不代表当前状态或操作规范。历史报告保持正文与日期，不改写历史结论；新维护报告放 `docs/archive/management/` 并在 `docs/INDEX.md` 登记。
- 已完成任务的后续缺陷建立新的关联维护任务；不为同步普通文档提交而批量更新活跃文档中的 HEAD/hash；新增/移动/重命名文档同步更新索引、相关链接与路径脚本依赖。

## 5. Git 与操作授权

- 当前任务未明确授权时，不执行 `git commit`、`git push`、改远端分支、创建/推送 Tag、发布正式制品、安装 BAR、部署/写设备、改设备权限/删除用户数据/重启服务。
- 不用 force push，不改写已发布历史；只读检查不构成写授权。
- 不在根仓库提交 `out/`、`toolchain/`、`.venv/`、保护路径或子项目源码；未经授权不合并/变基/挑拣提交。

## 6. Q10 真机任务（摘要与条件加载入口）

- 任何 Q10 真机工作必须在当前任务明确授权范围内；本仓库规范不是常设授权。执行前先按 [`Q10-DEVICE-OPERATIONS.md`](docs/operations/Q10-DEVICE-OPERATIONS.md) §0 条件加载矩阵读取所有适用安全章节，再按需读取 README 对应功能章节。
- Q10 权限分级、连接/凭据、工具能力边界、锁屏与系统弹窗、用户数据保护、停止/限次/人工交接与性能采集专项要求只在 Q10 规范维护；`q10ctl` 命令/参数只在 README 维护；本文件不复制第二套。
- 不得把单一核心或单一游戏的测试结论推广到其他内容；工具实现必须保持游戏无关。

## 7. 上下文恢复、文档治理与审查

- **强制恢复**：新会话、任务恢复、上下文压缩/丢失、Agent/Reviewer 交接、无法确认既有约束或工作区出现无法判断归属的新变化时，按 `AGENT-POLICY.md` §15.9 执行恢复流程；压缩摘要、历史对话和记忆不能代替权威文档与实际 Git 状态，授权不得自行扩大。
- **长期文档治理**：文档职责、唯一权威、禁止无节制追加、10% 增长率触发线、新文件/0 字节/改名/拆分规则、修改前后门禁与 Reviewer 文档审查责任见 `AGENT-POLICY.md` §15；本文件与 INDEX 不重复维护这些规则。
- **独立审查**：门槛见 `AGENT-POLICY.md` §9.8；涉及文档变更时 Reviewer 还必须按 `AGENT-POLICY.md` §15.7 检查职责、重复、权威、增长与恢复能力，不能只检查格式/链接。
- **Reviewer 路由与成本**：按 `AGENT-POLICY.md` §2.2 的审查风险 L0–L3 选通道：Reviewer1（`agents.reviewer1`）是常规审查通道，Reviewer（`agents.reviewer`）用于 L2/L3 直接完整审查及 L1 高风险未决问题的定向升级；模型选择不改变风险等级和审查标准。每项任务原则上只进行一次完整独立审查（实质变更后重新评估并重新路由的情况除外）；L1 的 Reviewer 定向升级不构成第二次完整审查；纯格式、无行为变化的微小文档整理及普通只读调查按 `AGENT-POLICY.md` §9.8 由主 Agent 自检（除非用户要求），简单任务不启动不必要的 Reviewer；成本控制细则见 `AGENT-POLICY.md` §3.3。
