# BB10 根管理仓库 — Agent 操作规则

## 1. 必读顺序（强制）

开始任何任务前按顺序阅读：

1. [`PROJECT-STATE.md`](PROJECT-STATE.md) — **唯一权威当前状态**（`PROJECT-CLOSED / MAINTENANCE-ONLY`，M11 `FROZEN / COMPLETED`，不创建 M13）。
2. [`docs/INDEX.md`](docs/INDEX.md) — 文档导航与权威入口。
3. [`docs/operations/AGENT-POLICY.md`](docs/operations/AGENT-POLICY.md) — 跨任务工作流与治理细则（证据式调试、验证、独立审查、模型/成本、任务生命周期、临时文件）。
4. **涉及 Q10 真机的任何任务**，执行前额外阅读：
   - [`docs/operations/Q10-DEVICE-OPERATIONS.md`](docs/operations/Q10-DEVICE-OPERATIONS.md) — Q10 权限分级、工具能力、操作与安全边界的**唯一权威**；
   - [`tools/deploy/README-q10ctl.md`](tools/deploy/README-q10ctl.md) — `q10ctl` CLI/实现/验证参考。
5. **在 `projects/*` 独立子仓库工作时**，阅读该子仓库的 `AGENTS.md`、专属技术规则与状态。

规则优先级：**系统安全要求、用户当前任务明确授权范围及任何 AI/clean-room/许可/安全禁止性约束 > BB10 根统一治理与安全硬规则 > 子仓库专属技术规则与状态 > Agent 通用工作习惯**。子仓库可以更严格，但不能取消根安全约束；**任何子仓库的 AI/clean-room/许可/安全禁止性约束不可由根规则放宽或绕过**（例如含 `.noai` 等禁止性标记时，Agent 不得自行新增/修改文件或工作，除非用户明确处理该政策）。

历史文档（`docs/archive/**`、`docs/PROJECT-CLOSEOUT.md`、`docs/validation/**`）只作证据/参考，不代表当前状态或当前操作规范。

## 2. 仓库边界

- 根管理仓库负责文档、`projects/repositories.json`、共享 `modules/midi-synth`、`tools/`、`config/`、`artifacts/` 与构建编排。
- `projects/retroarch`、`projects/java`、`projects/mrp` 是**独立 Git 仓库**；根仓库不跟踪其源码、不使用 submodule/gitlink、不固定 commit。
- 不在根文档/构建维护任务中修改子项目源码、分支或历史；需要修改时必须有明确授权并在对应子仓库按其规则执行。
- 本地/忽略路径：`out/`、`toolchain/`、`.venv/`、`.env.local`、`.deployData` 不入 Git；`q10-root/`、`Games/`、`.upstream-git/`、`.opencode/`、受保护 `ra136-adapt` 子树不得修改或迁移。
- 默认项目状态为 `PROJECT-CLOSED / MAINTENANCE-ONLY`；已关闭事项不重新列为待办，不重开历史调查，不创建 M13。

## 3. 工作流程与核心硬约束

1. **Inspect**：读相关文件/接口/约定，先搜索既有实现，不读无关内容。
2. **Plan**：最小可行修改，明确受影响模块/接口/平台兼容性，避免无关重构。
3. **Implement**：最小改动，复用现有抽象，保持既有行为，避免投机功能和新依赖。
4. **Verify**：定向测试/构建，检查错误与警告；区分编译/链接/构建/设备验证，未执行标 `NOT TESTED`。
5. **Review**：审查最终 diff。修改源码、构建/部署/设备工具、发布/验证基线、权限/安全配置或治理规范时，必须由独立只读 Reviewer 审查，不能以主 Agent 自检替代；具体审查门槛、材料准备、完整覆盖和复审要求以 `AGENT-POLICY.md` §9.8 为准。

核心硬约束（详见 [`docs/operations/AGENT-POLICY.md`](docs/operations/AGENT-POLICY.md)）：

- 证据优先于假设；禁止“猜-改-部署-测”循环；生产修复前必须有根因证据。
- 调查收敛与归因：一次实验回答明确问题，能合并的观测必须合并；证据闭环即停止，连续两轮无新证据即停下复盘；游戏扩展自身绘制/逻辑异常按游戏问题归档并不过度处理，不擅自修改 MRP 通用 blitter/API（§7.7）。
- 不隐藏失败、不削弱测试、不静默改变基线；保护历史 BAR、备份、证据与冻结产物。
- 保留 VMRP 退出修复（`br_exit`/`mr_exit` 回调），不得回退为 `exit(0)`/`exit(1)`。
- 修改前检查 Git 状态，不覆盖用户已有修改。
- 独立审查必须有明确的本次变更快照和可访问材料；完整覆盖本次所有变更文件及文本 diff，不能只审查主 Agent 指定的重点片段。审查覆盖不完整时不得标记为通过，具体处理见 `AGENT-POLICY.md` §9.8。

## 4. 文档治理与职责

- **单一权威**：
  - 当前状态只维护在 [`PROJECT-STATE.md`](PROJECT-STATE.md)；
  - `AGENTS.md` 是简明入口和硬规则摘要；
  - 跨任务工作流与详细治理规则只维护在 [`AGENT-POLICY.md`](docs/operations/AGENT-POLICY.md)；
  - Q10 操作/权限/能力只维护在 [`Q10-DEVICE-OPERATIONS.md`](docs/operations/Q10-DEVICE-OPERATIONS.md)；
  - `q10ctl` CLI/实现/验证细节只维护在 [`README-q10ctl.md`](tools/deploy/README-q10ctl.md)。
  - 其他文档只链接或摘要，不复制可变规则。
- 根目录只保留 `README.md`、`AGENTS.md`、`PROJECT-STATE.md` 三个 Markdown 入口；不新增临时任务文件或第二份状态/任务文件；临时交接放 `/tmp/opencode`，大体积工作产物按 `AGENT-POLICY.md` §13 存放。
- 历史报告与交接记录归档在 `docs/archive/`，保持正文与日期，不改写历史结论；新维护报告放入 `docs/archive/management/` 并在 [`docs/INDEX.md`](docs/INDEX.md) 登记。
- 已完成任务的后续缺陷建立新的关联维护任务，不改写原任务完成结论与历史证据；状态/基线变化时才更新 `PROJECT-STATE.md`。
- 不为同步普通文档提交而批量更新活跃文档中的 HEAD/hash；历史证据保留精确 hash。
- 新增/移动/重命名文档时同步更新索引、相关链接与路径脚本依赖。

## 5. Git 与操作授权

- 当前任务未明确授权时，不执行 `git commit`、`git push`、改远端分支、创建/推送 Tag、发布正式制品。
- 不用 force push，不改写已发布历史；只读检查不构成写授权。
- 不在根仓库提交 `out/`、`toolchain/`、`.venv/`、受保护路径或子项目源码。
- 任务分支按现有规范处理；未经授权不合并/变基/挑拣提交。

## 6. Q10 真机操作（摘要；完整唯一来源：[`Q10-DEVICE-OPERATIONS.md`](docs/operations/Q10-DEVICE-OPERATIONS.md)）

- **任务授权与权限分级**：任何 Q10 真机工作都必须在当前任务明确授权范围内，规范本身不构成常设授权。授权后按实际操作的真实风险/权限执行分级（详见 Q10 规范 §1）：
  - **常规只读与有界测试自动化**（`q10ctl status`/`capture`/`collect-logs`/`live`/`finalize`/`screenshot`、`launch`、`keep-awake`（前台/`--background`/`--status`/`--stop` 有界保持唤醒与 Host 主动持续保持）、`session`（有界 Host 测试会话：自动保持唤醒、设备状态、中断清理与归档）、`key`、`click`/`swipe`/`drag`/`multitouch`、SSH 只读检查、测试期启停应用、测试数据备份/恢复/校验、无凭据屏幕锁定的有限上滑解锁尝试（每锁屏事件最多 2 次，仅限无凭据上滑锁屏；密码锁屏自动解锁结论 `BLOCKED — MANUAL INPUT REQUIRED`，详见 Q10 规范 §5））：在已授权 Q10 测试范围内可直接执行，不需要逐条再次请求“开发者权限”或手工确认；`q10ctl` 内部已封装所需的既有 root SSH/libscreen 权限，`launch`/安装所需的 `Q10_PASSWORD` 仅经环境变量提供。
  - **需当前任务明确点名的敏感写操作**：BAR 安装（`install-bar-136.sh` 仅安装，不提供卸载；卸载另行确认）、`deploy-136.sh --apply/--restore`、`migrate-content-136.sh --apply`、设备配置/系统安全/权限修改、重启、测试范围外永久修改用户数据等；按相关工具实际权限要求执行并记录结果。
  - **禁止/必须人工交接**：锁屏密码/凭据/需要密码或未知验证的解锁（默认人工；经当前任务明确授权的受控密码输入研究按 Q10 规范 §5，当前自动输入结论 `BLOCKED — MANUAL INPUT REQUIRED`，不再继续密码注入/虚拟键盘/其他提交方式）、系统凭据、真实系统安全确认、未知界面、可能破坏用户数据的操作、绕过 host key/安全机制、无界重试循环。
- **已验证能力与限制**：`q10ctl` 支持十四个命令（含触摸 `click`/`swipe`/`drag`/`multitouch` 共享有界引擎，有界运行期保持唤醒 `keep-awake`（含 Host `--background`/`--status`/`--stop`），以及自动保持唤醒的有界测试会话 `session`）。root libscreen 截图（`screenshot`/`capture`）已真机验证，**不触发/不需要系统 `screencapture` Allow 弹窗**，是标准截图路径；直接启动（`launch`）已真机验证，是已授权测试的标准启动方式；`key`/触摸手势为已审计的通用输入注入，坐标/路径/键值仅由调用参数提供，**工具实现必须保持游戏无关**，不得硬编码特定游戏路径/坐标/流程。
- **必须保留的安全边界**：测试前备份用户数据、测试后恢复/校验；每次 `key`/触摸手势写本地审计，`launch` 使用白名单一次性应用私有请求并核对消费/进程；同一启动方法每个失败场景最多 2 次（第二次须有新证据/修复）、自动异常恢复最多 2 轮、相同失败无新证据即停止；遇到需要密码/凭据的锁屏、无凭据上滑解锁连续失败 2 次、未知弹窗、真实系统安全确认停止并人工交接；无凭据上滑解锁成功不代表密码锁屏可自动解锁（当前密码锁屏自动输入 `BLOCKED — MANUAL INPUT REQUIRED`；设备当前图片解锁/自动锁定 2 分钟，见 Q10 规范 §5）；禁止无界循环和通用无界 GUI 自动化。

## 7. 其他政策摘要（完整规则见 `AGENT-POLICY.md`）

- **任务生命周期**：确认授权范围、分支/HEAD/工作区、冻结基线与保护路径；按规模决定计划/报告/交接；关闭前检查 diff、验证状态（`PASS/FAIL/NOT TESTED/NOT VERIFIED`）、证据、文档/索引/状态并本地提交。
- **MAINTENANCE-ONLY 边界**：用户明确授权的单项维护可执行，不重新开放项目或改动正式基线/发布。
- **版本引用**：历史证据/发布身份/恢复锚点保留精确 hash；活跃文档不写死开发 HEAD，`PROJECT-STATE.md` 只保留必要基线与核验日期。
- **运行时配置与凭据**：稳定常量可硬编码；环境参数单一来源；安全约束不可通过参数绕过；凭据不入 Git/日志/报告。
- **缺失软件与工具**：不假定已安装、不伪造结果、不擅自安装；按 `AGENT-POLICY.md` §12 向用户提供安装信息。
- **临时文件与工作产物**：长期/大体积日志与采样使用经 `git check-ignore` 验证的仓库内工作目录（如 `.work/<task>/`）；`/tmp` 仅限短期小体积；不自动清理未确认数据或修改 `.gitignore`。
- **设备运行时性能采集**：测试期设备本地记录完整原始数据，实时仅低频状态/过滤事件，用户确认测试结束后一次性校验归档；性能采集流程本身保持被动，不自动启动/输入/截图；完整规则见 `AGENT-POLICY.md` §14 与 `Q10-DEVICE-OPERATIONS.md` §10。

## 8. Agent 协作、上下文与成本（摘要）

- **单 Agent 默认、最小必要委派**：主 Agent 负责目标、授权、状态、整合、最终验证与交付；仅在任务可独立拆分且有明确收益时委派只读 Explore 或独立 Reviewer。子 Agent 使用独立上下文，不得假设其自动看到主 Agent 的历史对话；委派时必须提供必要背景、约束、范围和证据引用。
- **独立审查门槛**：修改源码、构建/部署/设备工具、发布/验证基线、权限/安全配置或治理规范时，必须由独立只读 Reviewer 审查；普通只读调查、无行为变化的微小文档/格式整理可由主 Agent 自检，除非用户另有要求。具体门槛以 `AGENT-POLICY.md` §9.8 为准。
- **审查材料与覆盖范围**：主 Agent 负责准备可访问、对应明确仓库基线和变更快照的审查材料包，包含完整变更清单和完整文本 diff。Reviewer 必须覆盖本次所有变更文件及全部相关 diff hunks，并按需读取必要的未修改上下文和验证证据；关键位置索引不能代替完整变更审查，也不要求无目的通读整个仓库。大型日志和二进制产物按材料包提供的摘要、身份信息和验证证据审查，必要时再核对原件。
- **审查轮次**：常规为一次完整综合审查；只有实质修复改变关键逻辑、接口/状态契约、权限/安全边界或引入新风险时才进行定向复审。首轮审查若覆盖不完整，应补齐并继续审查未覆盖范围，不能将其当作修复后的定向复审，也不能在覆盖不完整时接受。Reviewer 不修改实施内容，不替代构建、测试或主 Agent 最终验收。
- **Reviewer 结论**：问题分级 `MUST_FIX` / `SHOULD_FIX` / `OPTIONAL` / `NOT_VERIFIED`；审查总体结论为 `ACCEPTED` / `ACCEPTED WITH NOTES` / `NEEDS FIXES`。材料覆盖不完整或无法验证时使用 `INCOMPLETE / NOT_VERIFIED`，不得标记为已通过。任务最终验收由主 Agent 负责，使用 `PASS` / `PASS WITH ISSUES` / `FAIL`。
- **上下文与压缩**：按阶段、范围切换、重复调查等信号建立检查点或开新会话；压缩/切换后必须重新核对必读文档、Git 状态、授权与关键原始证据。OpenCode Compaction 是有损摘要，配置以根 `opencode.json` 为准。
- **总 Token 成本**：计入主/子 Agent、缓存、重复读取、报告传递与审查；通过完整索引材料、减少重复上下文传递和按需定向复审控制成本，不编造节省比例、不设无依据的固定阈值。
- 完整规则见 [`docs/operations/AGENT-POLICY.md`](docs/operations/AGENT-POLICY.md) §3、§9.4、§9.8。
