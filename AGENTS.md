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
5. **Review**：审查最终 diff，报告修改文件、验证结果、未测项与风险。

详细规则（含 `[HARD]` 证据式调试、验证等级、报告模板、模型/成本策略）见 [`docs/operations/AGENT-POLICY.md`](docs/operations/AGENT-POLICY.md)，必须遵守。

核心硬约束摘要：

- 证据优先于假设；禁止“猜-改-部署-测”循环；生产修复前必须有根因证据。
- 调查收敛与归因：一次实验回答明确问题，能合并的观测必须合并；证据闭环即停止，连续两轮无新证据即停下复盘；游戏扩展自身绘制/逻辑异常按游戏问题归档并不过度处理，不擅自修改 MRP 通用 blitter/API（详见 [`docs/operations/AGENT-POLICY.md`](docs/operations/AGENT-POLICY.md) §7.7）。
- 不隐藏失败、不削弱测试、不静默改变基线；保护历史 BAR、备份、证据与冻结产物。
- 保留 VMRP 退出修复（`br_exit`/`mr_exit` 回调），不得回退为 `exit(0)`/`exit(1)`。
- 修改前检查 Git 状态，不覆盖用户已有修改。

## 4. 文档治理

- **单一权威状态**：当前状态只维护在根 [`PROJECT-STATE.md`](PROJECT-STATE.md)；README/AGENTS/INDEX/历史报告只链接或摘要，不重复维护会变化的状态。
- 根目录只保留 `README.md`、`AGENTS.md`、`PROJECT-STATE.md` 三个 Markdown 入口；不新增临时任务文件或第二份状态/任务文件，临时交接记录放仓库外 `/tmp/opencode`。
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

- **允许（在任务明确授权下）**：通过现有 Tailscale SSH 读取状态/文件/日志；命令停止/启动 RetroArch；按测试计划修改允许的配置；更新最近游戏列表（仅记录/准备入口）；通过 SSH 观察进程与日志。
- **禁止自动打开游戏**：Q10 游戏选择与打开只能由用户手工完成；不得通过命令、脚本、宏、模拟按键、UI 自动化，或通过修改 `content_history.lpl`/播放列表/配置间接自动触发加载。游戏未自动打开不得反复改列表、重拉 RetroArch 或尝试其他自动化。
- **系统授权**：更新 RetroArch 后首次启动可能出现系统授权请求；在任务明确授权下 Agent 最多执行一次计划内启动。出现授权请求立即停止自动操作，告知用户手工确认 `Allow`；不得自动点击/模拟/绕过，不得因进程未出现无限重复启动；必须等待用户确认 `Allow` 后才能继续，等待期间仅可只读检查日志/进程，不得继续启动或执行后续设备操作。
- **截图授权**：Q10 截图触发系统授权，每次截图都需用户单独手工确认 `Allow`，一次授权只对应那一次截图；不得自动点击、批量请求、在未获当前授权前请求下一张、或循环/绕过。优先用 SSH、日志和文件检查完成验证；截图不是必需步骤。
- **人机交接**：需要人类完成的 Q10 操作时，必须暂停在明确交接点，说明：具体动作、为什么需要用户执行、完成后如何告知 Agent。等待授权不是设备失败，不得用重复启动/截图/模拟输入绕过。
- **工具真实能力**：`q10ctl` 仅支持 `status`、`capture`、`collect-logs` 三个只读命令，不支持 launch、输入注入、权限处理或可靠截图；`capture` 截图 blocked/exit 3 是预期结果，不得循环重试。当前默认 profile 为 `retroarch-1.3.6.3`，core 期望由本地 `artifacts/cores/vmrp_libretro_qnx.so` 动态计算（缺失时 `unverified`），日志从 `<appdata>/logs` 只读发现；不得据单次 `status` 去“修复设备”或循环启动，当前状态用 `deploy-136.sh --check` 等只读方式核对。
- **写操作授权**：`deploy-136.sh --check` 默认只读；`--apply`、`--restore`、`install-bar-136.sh`、`migrate-content-136.sh --apply`、任何设备写入/安装均须显式用户授权；不使用 `Q10_SKIP_RUNNING_CHECK=1` 绕过保护。
- **密码/密钥**：设备密码由用户按需提供，仅用于当前授权命令；不写入仓库/临时文件/日志/Git，不主动在命令行明文回显；注意 `install-bar-136.sh` 的 legacy BarDeploy 存在 JVM argv 传参已知限制（见 Q10 规范第 2 节）；不关闭 host key 校验。

完整命令分类、工具矩阵、授权边界与交接模板见 [`docs/operations/Q10-DEVICE-OPERATIONS.md`](docs/operations/Q10-DEVICE-OPERATIONS.md)。

## 7. 任务生命周期、版本引用与运行时配置（摘要）

详细强制规则见 [`docs/operations/AGENT-POLICY.md`](docs/operations/AGENT-POLICY.md) §9–§11：

- **任务生命周期**：启动前确认授权范围、仓库/分支/HEAD/工作区、冻结基线与保护路径；按任务规模决定计划/报告/交接，简单任务不造冗余状态文件。关闭前检查 diff、验证状态（`PASS/FAIL/NOT TESTED/NOT VERIFIED`）、证据、文档/索引/状态更新，并按授权本地提交。
- **MAINTENANCE-ONLY 边界**：用户明确授权的单项维护可执行，不等于项目重新开放；不自动创建 M13，不自动改动正式基线/发布；恢复持续开发须用户明确决定。
- **版本引用**：历史证据/发布身份/恢复锚点/发布锁定保留精确 hash；README、AGENTS、通用规范和活跃技术文档不写死开发 HEAD；`PROJECT-STATE.md` 只保留必要正式/维护基线并注明核验日期，不是实时 Git 接口；任务执行时读取真实 Git 状态，不凭历史 hash 推断当前版本。
- **运行时配置**：稳定常量可硬编码；环境参数优先配置化/动态识别且单一来源；安全约束不得通过参数绕过；安全敏感身份无法验证时 fail closed；凭据不入 Git/日志/报告；不通过重试掩盖配置错误。本轮规则不立即重构既有脚本或 `q10ctl`。
- **文档更新职责**：按影响更新对应文档（完整职责表见 §9.5）；`PROJECT-STATE.md` 仍是唯一权威当前状态，不恢复根目录 `TASK_STATE.md`。

## 8. 上下文与成本

- 只读取与当前任务相关的文件；优先使用定向搜索，不扫描或输出无关目录；不重复读取未变化的文件。
- 阅读大文件时，先定位相关符号和代码位置，再检查最小必要范围；只有现有证据不足时才扩大检查范围。
- 控制命令输出规模；超过 80 行的输出先过滤，不将完整大段输出直接带入上下文。
- 构建和测试日志写入 `/tmp`；优先提取错误、警告及必要的末尾片段，不直接读取完整日志。
- 合并可以一次完成的重复查询和操作；失败命令只有在调整排查方向或获得新证据时才重新执行。
- 优先采用增量修改，避免不必要的整文件重写、重复生成和无关重构。

详见 [`docs/operations/AGENT-POLICY.md`](docs/operations/AGENT-POLICY.md)。
