# BB10 专项文档治理 v2.2（正式治理报告）

> **状态：FINAL — 阶段 A/B/C/D 已完成；主 Agent 最终验收 `PASS WITH ISSUES`；阶段 D 独立 Reviewer `ACCEPTED WITH NOTES`（无 MUST_FIX/SHOULD_FIX）。**
> 本文件是本次专项唯一正式治理报告（阶段 A 创建草稿，阶段 D 在同一文件最终化，未另建第二份报告）；只记录本次任务目标、差异、验收和证据入口，不承担长期规范职责。
> 独立存在理由：本次治理需要保存阶段 A 审计矩阵、阶段 B 调整映射、修改前后度量、独立审查门禁记录和验收结果，属于一次性任务证据；现有维护报告分别对应其他任务，无法承载本次完整治理记录且改写历史报告会破坏其证据完整性。长期规范写入 `docs/operations/AGENT-POLICY.md`，本报告不复制规范正文。
> 路径选择：沿用既有 `docs/archive/management/` 报告目录与日期命名惯例；该目录已存在，未创建新目录或附件。

## 1. 最终状态和摘要

- 当前阶段：A（只读审计）、B（调整映射与方案审查门禁）、C（实施治理）、D（独立验收）全部完成。
- 最终任务验收：**`PASS WITH ISSUES`**（阶段 D Reviewer `ACCEPTED WITH NOTES`，无 MUST_FIX/SHOULD_FIX；遗留仅 Token 精确值未测、平台自动压缩检测/注入范围未验证、Reviewer 未重跑链接脚本/子 Agent 模拟记录但主 Agent 已原始核验，详见 §8/§9）。
- 任务授权范围：仅六份核心文档 + 本报告；不 commit/push/不执行 Q10 操作/不改源码/设备/系统配置。
- 实施摘要：六份核心文档已完成职责整顿与去重；`AGENT-POLICY.md` 新增显式 L0 入口（锚点 `l0-universal-core`）与长期文档治理/上下文恢复章节 §15；`AGENTS.md`/Q10 规范/README/INDEX/PROJECT-STATE 恢复各自职责并建立 L0/L1/L2 与 Q10 条件加载机制。
- 新增文件：仅本报告 1 个（最终 47,251 B / 325 行；新增证据文件，不适用 10% 增长率公式）；未新增规范文件或其他附件；未删除任何文件。
- 核心六份文档总字节：248,447 → 181,505（-26.94%）；默认启动必读字节（AGENTS+PROJECT-STATE+AGENT-POLICY L0 段）：150,463 → 27,220（-81.91%）。未进行 Token 换算：`EXACT TOKEN REDUCTION: NOT MEASURED`。

## 2. 修改前基线

### 2.1 仓库与工作区（2026-12-27 修改前现场核验）

| 项目 | 结果 |
|---|---|
| 仓库路径 | `/home/orange/Work/00_Code/01_BB10` |
| 分支 | `main` |
| HEAD | `54ca26236eed0e3d625cf6bf2383731450e8da6f`（`docs(q10): record Java present compatibility, soak and production acceptance`） |
| 工作区 / 暂存区 | 干净（`git status --porcelain=v1` 无输出；无 staged/unstaged/untracked） |
| 其他任务残留 / 冲突 | 无；目标六份文档与本报告路径无未提交修改或归属不明内容；报告文件与 `docs/archive/management/` 目录无其他任务冲突 |
| 并行任务确认 | 工作区无与本任务冲突的并行修改；本任务全程未操作其他任务或设备 |

### 2.2 修改前六份核心文档与报告

| 文档 | Before bytes | Before lines | 二/三级标题数 | 主要问题 |
|---|---:|---:|---:|---|
| `AGENTS.md` | 14,035 | 94 | 8 | 含完整 Q10 权限分级/命令矩阵、Reviewer 流程、Token/上下文重复说明，成为第二份政策手册 |
| `PROJECT-STATE.md` | 46,016 | 137 | 7 | §1 累积多个维护任务的详细过程、测试数字、run ID、恢复清单，历史过程挤压当前状态 |
| `docs/INDEX.md` | 26,380 | 116 | 8 | 归档报告条目变成长篇摘要，含历史锁屏配置等易过期细节 |
| `docs/operations/AGENT-POLICY.md` | 64,032 | 721 | 67 | 启动/恢复/优先级/Agent-Reviewer/Token 规则多处重复；缺显式 L0 入口与长期增长门禁 |
| `docs/operations/Q10-DEVICE-OPERATIONS.md` | 38,445 | 193 | 22 | §4.2 混入游戏/核心兼容历史记录；§3.1 与 README 实现细节重复；头部要求全文读取本文件+README+INDEX |
| `tools/deploy/README-q10ctl.md` | 59,539 | 919 | 17 | 混入权限政策、历史研究、Phase 0–3/1.9 验证流水账与历史计时数字 |
| 本报告（新增） | 0（不存在） | 0 | — | 阶段 A 创建草稿，阶段 D 同一文件最终化 |

### 2.3 自动注入与主动读取区分

- 当前会话可见的系统指令中包含与 `AGENTS.md` 内容一致的项目指令；这是对当前会话上下文的直接观察。其他文档及子 Agent 的自动注入范围未独立验证。
- 六份核心文档完整正文由 `read` 工具主动读取；用户任务提示明确要求重新读取六份文件：属于主动读取/任务要求读取。
- OpenCode 是否自动注入其他文档或子 Agent 注入范围：当前会话无直接证据且未查配置/API → `UNVERIFIED`。本次未调用 API、未启动 OpenCode 实例、未修改 OpenCode 配置。
- 历史审计数字仅作线索，未将历史 280,065 B / 91,100 tokens 等当作当前基线；当前实测见 2.2。

### 2.4 阶段 A 文档职责矩阵

| 原文档 | 内容/规则 | 当前职责 | 是否重复 | 建议处理 | 目标权威来源 |
|---|---|---|---|---|---|
| AGENTS | L0 必读顺序、规则优先级 | 入口 + 规则 | 与 AGENT-POLICY §9.1/§3.1 重复 | MERGE/REFERENCE | AGENTS L0/L1/L2 导航 + AGENT-POLICY L0/§9.1 |
| AGENTS | 仓库边界、Git 授权、核心硬约束 | 入口硬规则 | 部分与 POLICY 重复但入口必需 | KEEP/SIMPLIFY | AGENTS；细则 AGENT-POLICY |
| AGENTS | Q10 权限分级/命令/锁屏细节 | 专项操作 | 与 Q10 规范重复 | REFERENCE/REMOVE | Q10-DEVICE-OPERATIONS §1/§5/§7 |
| AGENTS | Reviewer 流程、Agent 协作、Token/上下文 | 治理细则 | 与 POLICY §3/§9.4/§9.8 重复 | REMOVE/REFERENCE | AGENT-POLICY §3/§9.4/§9.8/§15 |
| PROJECT-STATE | 当前状态、M11 正式 BAR、遗留分类、保护边界 | 当前状态 | 唯一 | KEEP/SIMPLIFY | PROJECT-STATE |
| PROJECT-STATE | 多任务诊断/测试/run/恢复经过、Q10 工具长描述 | 历史过程/技术 | 与维护报告、Q10 规范/README 重复 | MOVE(到既有报告)/SIMPLIFY/REFERENCE | 对应 `docs/archive/management/*` 报告；Q10 规范/README |
| PROJECT-STATE | 当前源码基线、长期技术事实、Q10 锁屏配置摘要 | 当前状态 | 与报告事实交叉，保留结论 | KEEP/SIMPLIFY | PROJECT-STATE |
| INDEX | 入口/归档报告长摘要 | 导航 | 复制政策/历史细节 | SIMPLIFY/REFERENCE | docs/INDEX |
| INDEX | 类别、路径、用途、加载属性 | 导航 | 缺加载属性 | KEEP + 增加加载属性列 | docs/INDEX |
| AGENT-POLICY | 规则级别、模型使用、工具输出、Token 成本 | 长期治理 | 部分角色说明与 §9.4 重复 | KEEP/SIMPLIFY/MERGE | AGENT-POLICY §1/§2/§3 |
| AGENT-POLICY | 启动必读/上下文压缩恢复/检查点 | 长期治理 | 与 AGENTS、§9.3 重复 | MERGE | AGENT-POLICY §15 + §3.1 |
| AGENT-POLICY | 安全/证据调试/修改验证/停止报告 | 长期治理 | 与 Q10 规范通用/专项交叉 | KEEP/SIMPLIFY | AGENT-POLICY §4–§8 |
| AGENT-POLICY | 任务生命周期、协作、§9.8 独立审查 | 长期治理 | 优先级/启动/角色规则重复 | MERGE/SIMPLIFY | AGENT-POLICY §9.1–§9.8 |
| AGENT-POLICY | 文档更新职责表（§9.5） | 长期治理 | 将被新治理章节吸收 | MERGE | AGENT-POLICY §15 |
| AGENT-POLICY | §10–§14 版本/配置/缺工具/临时文件/性能采集通用规则 | 长期治理 | Q10 专项在 Q10 规范/README 有补充 | KEEP/REFERENCE | AGENT-POLICY §10–§14；Q10 §10 / README |
| Q10 规范 | 头部全文必读要求 | 加载规则 | 与精简启动目标冲突 | SIMPLIFY（条件加载矩阵 §0） | Q10-DEVICE-OPERATIONS §0 |
| Q10 规范 | §1.1/1.2/2/3 权限、连接、安全边界、工具能力 | 安全权威 | §3.1 实现细节与 README 重复 | KEEP/SIMPLIFY/MOVE(details to README existing) | Q10 §1–§3；README |
| Q10 规范 | §4.1/4.2/4.3 规则与历史兼容记录 | 操作安全 | §4.2 历史与 Phase2/3 报告重复 | KEEP/SIMPLIFY/MOVE(既有报告) | Q10 §4；Phase2/3 报告 |
| Q10 规范 | §5 锁屏/弹窗、§6 数据保护、§7 停止交接、§9 报告 | 安全权威 | 唯一 | KEEP/SIMPLIFY | Q10 §5/§6/§7/§9 |
| Q10 规范 | §10 Q10 性能采集专项 | 安全权威 | 与 AGENT-POLICY §14 通用部分重复 | KEEP + 引用通用 | Q10 §10；通用 AGENT-POLICY §14 |
| README | 头部权限/锁屏政策摘要、Safety constraints | 权限政策 | 与 Q10 规范重复 | REMOVE/REFERENCE | Q10-DEVICE-OPERATIONS §1/§5/§7 |
| README | 命令语法/参数/状态机/实现/退出码 | CLI 技术手册 | 唯一 | KEEP/SIMPLIFY | README-q10ctl |
| README | 历史验证流水账、计时、Phase 0–3/1.9 研究记录、PathTrust 研究 | 历史过程 | 已在对应报告保存 | MOVE(既有报告)/SIMPLIFY 摘要+链接 | `docs/archive/management/*` 报告 |
| README | Validation status 当前离线结果 | 技术参考 | 保留当前结论与报告入口 | SIMPLIFY | README “Validation status” |

### 2.5 阶段 A 内容重复矩阵（修改前）

| 主题 | 出现位置 | 处理 |
|---|---|---|
| 规则优先级 | AGENTS §1；AGENT-POLICY §9.1 | 唯一权威 AGENT-POLICY §9.1；AGENTS 简短摘要+锚点链接 |
| 启动必读/恢复 | AGENTS §1；AGENT-POLICY §3.1/§9.3 | 唯一加载导航 AGENTS L0/L1/L2；恢复流程 AGENT-POLICY §15.9；§3/§9.3 引用 |
| 上下文压缩规则 | AGENTS §8；AGENT-POLICY §2/§3.1 | AGENT-POLICY §15.9 唯一权威；其余引用 |
| Agent/Reviewer 协作 | AGENTS §8；AGENT-POLICY §2/§9.4/§9.8 | AGENT-POLICY §9.4/§9.8 唯一权威；AGENTS 仅入口摘要 |
| Token/成本 | AGENTS §8；AGENT-POLICY §2/§3.4/§9.4 | AGENT-POLICY §3.3 唯一权威 |
| Q10 权限/锁屏/限次 | AGENTS §6；PROJECT-STATE §6；Q10 §1/§5/§7；README 头部/Safety | Q10 §1/§5/§7 唯一权威；其余摘要+链接 |
| Q10 性能采集 | AGENTS §7；AGENT-POLICY §14；Q10 §10；README live/finalize | 通用 AGENT-POLICY §14；Q10 专项 Q10 §10；CLI README |
| Q10 工具实现细节 | Q10 §3.1；README 各命令节 | README 唯一；Q10 §3 保留权限/安全摘要 |
| Q10 游戏兼容历史 | Q10 §4.2；Phase2/Phase3 报告 | 报告保存；Q10 §4.2 仅规则+链接 |
| 历史任务过程 | PROJECT-STATE §1/§3；维护报告；INDEX 摘要 | 报告保存；PROJECT-STATE 仅当前结论+索引；INDEX 仅导航 |
| 文档更新职责 | AGENT-POLICY §9.5、§3.1、§9.3；AGENTS §4 | AGENT-POLICY §15 唯一权威；§9.5 改为引用 |

### 2.6 阶段 A 文档依赖矩阵（修改前）

- `AGENTS.md` → `PROJECT-STATE.md`、`docs/INDEX.md`、`AGENT-POLICY.md`、`Q10-DEVICE-OPERATIONS.md`、`README-q10ctl.md`、子仓库 `AGENTS.md`。
- `PROJECT-STATE.md` → 各维护报告、`PROJECT-CLOSEOUT.md`、`docs/validation`、`artifacts`、Q10 规范（摘要）。
- `docs/INDEX.md` → 全部当前文档与归档路径。
- `AGENT-POLICY.md` → AGENTS、PROJECT-STATE、Q10 规范、`opencode.json`、归档目录。
- `Q10-DEVICE-OPERATIONS.md` → AGENTS/AGENT-POLICY（摘要来源）、README、PROJECT-STATE、维护报告。
- `README-q10ctl.md` → Q10 规范（政策）、维护报告（验证）。
- 历史报告不被核心文档反向改写；只作为迁移目的地和证据入口。

### 2.7 阶段 A 启动加载矩阵（修改前）

| 任务类型 | 实际要求读取 | 问题 |
|---|---|---|
| 所有任务 | AGENTS、PROJECT-STATE、INDEX、AGENT-POLICY 全文（AGENTS §1）+ 相关报告链接 | INDEX 与 POLICY 全文默认加载，启动负担大 |
| Q10 真机 | 以上 + Q10 规范全文 + README 全文 + INDEX | 强制全文读取，含大量历史/实现细节 |
| 子仓库 | 以上 + 子仓库 AGENTS/规则/状态 | 合理但根文档加载过重 |
| 文档/性能任务 | 与通用相同，无按章节条件加载 | 缺少分层与条件加载 |

### 2.8 阶段 A 重要规则和证据保留清单（含冻结产物）

- 规则优先级与子仓库 `.noai`/许可/安全禁止性约束（`AGENT-POLICY` §9.1、AGENTS 摘要）。
- 仓库边界、保护路径、忽略路径、子仓库独立 Git 事实（AGENTS/PROJECT-STATE）。
- **冻结产物**：历史 BAR、备份、验证证据与冻结产物不覆盖/删除（AGENT-POLICY §4、AGENTS §3）。
- VMRP 退出修复 `br_exit`/`mr_exit` 不可回退（AGENTS/AGENT-POLICY §4）。
- 证据式调试、禁止猜改部署测、调查收敛、游戏自身异常归因边界（AGENT-POLICY §5/§7.7）。
- 验证状态、独立审查门槛/材料包/覆盖/问题分级/复审、报告职责（AGENT-POLICY §6/§7/§9.8）。
- 版本引用、运行时参数与凭据、缺失软件、临时文件、通用性能采集（AGENT-POLICY §10–§14）。
- Q10：权限分级 A/B/C、安全硬边界、连接与 host key、工具边界/限次/审计、启动/输入/截图、锁屏（无凭据上滑最多 2 次/密码锁屏 `BLOCKED — MANUAL INPUT REQUIRED`）、用户数据备份恢复、停止/人工交接、报告、§10 全部技术安全要求、当前锁屏配置（图片解锁+自动锁定 2 分钟）与有界 `keep-awake` 边界（Q10 §1–§10）。
- M11 正式 BAR 身份/校验值/不可覆盖、遗留分类、长期技术事实（LFS64、统一日志、MRP 自动退出、MRP 贴图游戏扩展缺陷结论、q10ctl 能力摘要）、当前维护基线（PROJECT-STATE §1–§7）。
- 历史维护过程/测试数字/run ID/游戏兼容细节/截图研究/PathTrust 研究保留在既有报告中，不删除报告；阶段 C 删除任何具体事实前已逐条核验目标报告含该事实（见 §5.3）。

## 3. 修改文件及前后大小对比

| 文件 | Before bytes | Before lines | After bytes | After lines | 标题变化 | Growth Rate | 说明 |
|---|---:|---:|---:|---:|---|---:|---|
| `AGENTS.md` | 14,035 | 94 | 8,854 | 76 | 8→7 | **-36.91%** | 入口化：L0/L1/L2 导航、边界、流程、权威表、Q10 入口、治理引用 |
| `PROJECT-STATE.md` | 46,016 | 137 | 15,990 | 106 | 7→8 | **-65.25%** | 当前状态化：删除过程细节为报告索引，保留状态/基线/M11/遗留/边界 |
| `docs/INDEX.md` | 26,380 | 116 | 16,532 | 134 | 8→9 | **-37.33%** | 简洁导航：表格化路径/用途/场景/加载属性，补本报告条目 |
| `docs/operations/AGENT-POLICY.md` | 64,032 | 721 | 63,098 | 426 | 67→58 | **-1.46%** | 去重压缩 + 新增 L0 与 §15（净减 934 B） |
| `docs/operations/Q10-DEVICE-OPERATIONS.md` | 38,445 | 193 | 35,184 | 208 | 22→23 | **-8.48%** | 安全规范化：新增 §0 条件加载；§3/§4.2 精简重复；§10 专项要求完整保留 |
| `tools/deploy/README-q10ctl.md` | 59,539 | 919 | 41,847 | 304 | 17→16 | **-29.71%** | CLI 手册化：功能标题重组，历史过程/政策改为链接与当前结论 |
| 本报告（新增） | 0（不存在） | 0 | 47,251 | 325 | — | 不适用（新增文档审查） | 唯一正式报告；阶段 A 创建、D 在同一文件最终化 |
| **六份核心合计** | **248,447** | **2,180** | **181,505** | **1,254** | — | **-26.94%** | 全部为净减少，无文件超过 10% 增长触发线 |

- 行数因表格化/紧凑段落与原文换行差异不完全等同于内容量；字节数用于增长公式。全部已有文件均为负增长，无 >10% 触发案例；新增报告按 §15.3 新增证据文件规则审查，不适用 10% 公式、不计为两次新增。
- 默认启动必读体积：修改前 AGENTS+PROJECT-STATE+INDEX+AGENT-POLICY 全文 = 150,463 B（4 个全文文件）；修改后 AGENTS+PROJECT-STATE+AGENT-POLICY L0 段（2,376 B）= 27,220 B（3 个读取项，其中 POLICY 仅 L0 章节）。按字节计减少 81.91%；不换算 Token。
- 必读启动文件数量：4 个全文 → 2 个全文 + 1 个章节段；条件加载文件和章节：Q10 规范 §0/§1.1/§1.2/§2/§4.1/§4.2/§4.3/§5/§6/§7/§9/§10、README 各功能章节、子仓库 AGENTS/规则、AGENT-POLICY 相关章节、按需报告/技术手册。新增文件 1（本报告）；删除文件 0。

## 4. 文档职责和唯一权威来源变化

| 文档 | 长期唯一职责 | 本次调整 |
|---|---|---|
| `AGENTS.md` | 根入口、基本约束、任务分类、L0/L1/L2 加载导航 | 删除 Q10 权限全文/命令清单/锁屏细节、Reviewer 流程、Token/协作重复说明；新增加载导航表、规则优先级锚点摘要、权威职责表、Q10 条件加载入口、恢复/治理/审查引用 |
| `PROJECT-STATE.md` | 当前状态、基线、M11 正式 BAR、遗留分类、授权/保护摘要、报告索引 | §1 历史过程压缩为最近任务结论 + 1.1 紧凑报告索引表；§3 保留长期技术事实并精简 Q10 能力摘要；保留 M11 身份、遗留表、授权边界、保护路径与证据入口 |
| `docs/INDEX.md` | 文档导航（路径/用途/场景/加载属性） | 全部条目表格化，补加载属性列；删除复制的政策/长历史摘要与过期锁屏细节；登记本次治理报告与既有全部 33 份管理报告 |
| `AGENT-POLICY.md` | 长期治理唯一权威（含 L0、§15 文档治理与上下文恢复） | 新增显式 `L0 — Universal Core` 锚点；合并重复启动/优先级/协作/恢复/文档更新规则；新增 §15（职责/唯一权威/禁止追加/增长 10%/生命周期/新增文档/前后门禁/Reviewer 职责/与普通任务关系/上下文与授权恢复/交接/禁止行为）；总字节净减 |
| `Q10-DEVICE-OPERATIONS.md` | Q10 真机授权/权限/安全/数据保护/停止交接/性能采集专项 | 新增 §0 条件加载矩阵；§3 表格摘要与 README 分权；§3.1 精简实现细节；§4.2 历史兼容性改为规则+既有报告链接；§5/§6/§7/§9/§10 安全与专项要求完整保留 |
| `README-q10ctl.md` | `q10ctl` CLI 技术手册 | 删除重复权限/锁屏政策与历史验证/研究流水账；按功能标题重组；保留命令/参数/状态机/实现/退出码/能力边界/排障与当前验证结论；历史细节链接既有报告 |
| 维护报告（含本报告） | 具体任务过程、证据、测试、审查与结论 | 本报告为唯一新增；其他报告未修改、未删除 |

**唯一权威来源检查结论**（详见 §8 表）：启动加载导航=AGENTS 表（规则正文指向 AGENT-POLICY L0）；规则优先级=AGENT-POLICY §9.1；Reviewer/Agent 协作=§9.8/§9.4；Token/上下文=§3.3/§15.9；Q10 权限/数据保护=Q10 §1/§6；性能采集通用=AGENT-POLICY §14、Q10 专项=Q10 §10、CLI=README；q10ctl 命令=README；当前状态=PROJECT-STATE；文档增长控制/上下文恢复=AGENT-POLICY §15.3/§15.9。合理交叉引用仅存在于入口摘要、状态摘要与政策链接，不保留可变规则副本。

## 5. 内容迁移映射与阶段 B 方案审查

### 5.1 逐文件调整映射（阶段 B 已执行）

| 文件 | 保留 | 精简/合并 | 迁移/引用 | 删除的重复内容 | 唯一权威 |
|---|---|---|---|---|---|
| `AGENTS.md` | 入口、L0/L1/L2 加载表、仓库边界、流程/硬约束、Git 授权、Q10 条件入口、治理/恢复引用 | 压缩为入口摘要 | Q10→Q10 §0/§1/§5/§7；Reviewer/协作/Token→AGENT-POLICY §9.4/§9.8/§3；恢复/治理→§15 | Q10 完整分级/命令列表/锁屏细节、Reviewer/Token 长说明、重复任务生命周期 | 入口与加载指引 |
| `PROJECT-STATE.md` | 当前状态、维护基线、长期事实、M11 正式 BAR、遗留分类、授权边界摘要、证据/报告索引 | §1 压缩为最近任务一句话 + 1.1 紧凑报告索引表；§3 Q10 工具描述压缩 | 详细过程留在既有维护报告；Q10 能力引用 Q10 规范/README | 已完成任务诊断过程/测试数字/run ID/恢复清单/Reviewer 长记录 | 当前状态 |
| `docs/INDEX.md` | 分类、路径、用途、场景、加载属性、全部条目 | 长描述改为一行用途+加载属性 | 链接权威文档/报告；新增本次治理报告条目 | 复制的政策/历史细节、过期锁屏配置叙述 | 导航 |
| `AGENT-POLICY.md` | 通用安全/证据/修改/停止/原则、§9 生命周期/协作/审查、§10–§14 | 合并重复启动/优先级/角色/恢复/文档更新条款；压缩冗长重复叙述（总字节净减） | 新增 L0 入口与 §15；§3/§9 改为引用 §15 | 重复启动清单、重复恢复流程、重复文档职责表、重复角色全文 | 长期治理 + L0 |
| `Q10-DEVICE-OPERATIONS.md` | §1.1/1.2、§2、§3 权限/边界、§4 规则、§5/§6/§7/§9、§10 全部 Q10 专项要求 | §3 矩阵精简；§3.1 保留安全相关能力/限制；§10 保留全部 Q10 特定要求并引用通用 §14 | 详细 CLI/实现→README；Phase2/3 兼容历史→既有报告链接；新增 §0 条件加载矩阵 | §4.2 游戏/核心历史细节、与 README 重复属性/键码细节、头部全文强制阅读 | 操作授权/安全/流程 |
| `README-q10ctl.md` | 命令/参数/前置/状态机/输出/返回码/能力边界/实现/排障/当前验证结论 | 按功能标题重组；验证状态压缩为当前结论+链接 | 权限/锁屏政策→Q10 规范；历史验证/研究→既有报告链接；保留 Historical research / Validation 简短入口 | 重复政策、历史流水账、历史计时/Phase 过程、旧命令叙述 | CLI 技术手册 |

### 5.2 加载机制与 Q10 条件加载方案（已实施）

- **L0**：`AGENTS.md` + `PROJECT-STATE.md` + `AGENT-POLICY.md#l0-universal-core`（显式 `<a id="l0-universal-core"></a>`；该节为规则正文，AGENTS 表仅为加载导航）。
- **L1**：子仓库 `AGENTS.md`/规则/状态；AGENT-POLICY 任务相关章节（含 §15 文档治理/恢复）；Q10 §0 矩阵指定章节；README 对应功能章节；相关技术手册/必要报告。
- **L2**：完整技术实现、历史研究、大型测试报告、原始日志、专项验证数据、旧版本兼容资料；非默认启动内容。
- 禁止默认全文读取 `docs/INDEX.md`、`AGENT-POLICY.md`、`Q10-DEVICE-OPERATIONS.md`、`README-q10ctl.md` 或历史报告；安全前置章节必须操作前加载，多操作合并章节。
- Q10 条件加载矩阵已写入 `Q10-DEVICE-OPERATIONS.md` §0（含 §6 与 §4.1/§4.2 共挂、§5 与启动/输入/截图/锁屏共挂、§10 采集前置）；README 按功能标题定位，不依赖固定行号。

### 5.3 迁移去向与事实级核验（阶段 C 条件执行）

| 迁移内容 | 原位置 | 去向/处理 | 事实级核验证据 |
|---|---|---|---|
| Q10 历史游戏/核心输入兼容性细节、fixture 结论、《愤怒的小鸟》ARM fault、密码锁屏尝试/上滑解锁记录 | Q10 §4.2/§3.1/§5 | 既有 `Q10-PHASE2-POLICY-INPUT-COMPATIBILITY-20261226.md`、`Q10-PHASE3-INPUT-STATE-RELIABILITY-20261226.md`（已存在且含细节） | 检索确认 `bad00947c`、植物大战僵尸、贪吃蛇3、Pac-Man、神兽传说、multitouchdemo、MPT events、SOFT_LEFT、minus/equals、愤怒的小鸟、passwordLocked、input_exit_emulator 均在 Phase2/3 报告中 |
| README 历史截图/PathTrust/native `.so`/系统热键/计时研究 | README 研究报告/验证节 | 既有 `Q10-NATIVE-SCREENSHOT-OPTIMIZATION-20261226.md`、`Q10-ROOT-CAPTURE-INPUT-INTEGRATION-20261226.md`、`Q10-PHASE0/1/2/3` 等；README 保留简短结论+链接 | 检索确认 PathTrust、q10shot.so、4.42–10.42 s、2,119,680 B、5,127 ms、volume-up+volume-down、screenPhotoSave 等在对应报告；README 保留的技术结论仍可定位 |
| README Phase 0–3/1.9 真机验证流水与当前测试结果 | README Validation status | 既有各 Phase/keep-awake/remote-automation/性能报告；README 保留当前离线结果与能力报告入口 | 检索确认 267/0、234/0、Phase2 165/0、Phase0 144/0 等在既有报告；README 当前计数 267/0、selfcheck 59/0/1 skip 与基线一致 |
| PROJECT-STATE 已完成任务诊断/测试/run/恢复细节（Java/基准/Phase/keep-awake 等） | PROJECT-STATE §1/§3 | 对应 `docs/archive/management/*` 报告（全部 33 份旧报告 + 本报告在 INDEX 登记）；PROJECT-STATE 仅保留当前结论/基线/锁屏配置与报告索引 | 检索确认 `92.8/53.4`、`16 组`、`117`、`174`、`82.4/40.8`、`e27957c4` 等在 Q10-JAVA-* 报告；各报告文件存在且未改写 |
| 历史状态/交接原文 | 旧根状态文件（已归档） | 既有 `PROJECT-STATE-HISTORY-20261224.md`、`TASK_STATE-HISTORY-20261224.md` | 文件存在且 INDEX/PROJECT-STATE 链接有效 |
| 无明确去向的细节 | — | 未删除；阶段 C 已按 Reviewer 条件逐条核对本次删减事实，必要时保留结论或链接 | 见上表及 §8 验收项 |

### 5.4 阶段 B 方案审查门禁结果

- 触发 Reviewer 独立检查的事项：唯一权威来源调整、Q10 安全/权限摘要迁移、Q10 性能采集通用/专项边界、涉及 Q10 安全/用户数据/操作前置条件迁移、治理规范实质变更。
- Reviewer：独立只读 Reviewer（subagent `reviewer`，会话 `ses_d49310223ffekFHCeyy7fJP8ab`，2026-12-27）；覆盖报告草稿全文 §1–§10 + 六份核心文档全文 + 迁移目的地报告存在性（现场核验 33 份既有管理报告均存在）；未逐条比对内部事实（已纳入阶段 C 门禁并完成 §5.3 核验）。
- 总体结论：**`ACCEPTED WITH NOTES`**；阶段 B 门禁**通过（条件性），无 MUST_FIX/阻断项**。
- 条件落实：A-1（§4.5 缺“冻结产物”）→ 已补入 §2.8；A-2（删除前逐事实核验去向）→ §5.3 已执行且无归属事实不删除；D-1（§6 与 §4.1/§4.2 共挂）→ Q10 §0 已明确；OPTIONAL B-1/B-2/D-2/E-1 → AGENTS 导航与 POLICY L0 正文分工、L0 引用规则优先级、§5 措辞明确、10% 额外审查主体与报告有界性写入 §15，已落实。
- 不新增规范文件，无需用户新增文件批准。

## 6. L0/L1/L2 加载矩阵

### 6.1 根仓库通用加载矩阵

| 层级 | 内容 | 适用/读取时机 | 权威位置 |
|---|---|---|---|
| L0 | `AGENTS.md`、`PROJECT-STATE.md`、`AGENT-POLICY.md` L0 段 | 所有根仓库任务启动必读 | AGENTS §1；AGENT-POLICY L0（锚点 `l0-universal-core`） |
| L1 | 子仓库 `AGENTS.md`/专属规则/状态；AGENT-POLICY 任务章节（§5–§15 相关）；Q10 §0 指定章节；README 功能章节；相关技术手册/必要报告 | 按任务类型/操作类型读取；安全前置在操作前 | AGENTS §1、§4；Q10 §0；README 标题 |
| L2 | 完整实现、历史研究、大型报告、原始日志、专项数据、旧兼容资料 | 深入排障/实现/验证/调查时按需 | AGENTS §1；INDEX 标注 L2 |

### 6.2 Q10 操作类型与规范章节加载映射（唯一来源：Q10 §0）

| Q10 操作类型 | 操作前必读章节 | README 入口 |
|---|---|---|
| Q10 源码任务（不操作真机） | 不默认加载 Q10 规范；L0 + 子项目规范 | 不默认加载 |
| 任何 Q10 真机操作 | §1.1、§1.2、§7 | 对应命令章节 |
| 设备连接/SSH/SCP/身份凭据 | §2 | Requirements and connection policy；Current 1.3.6.3 profile |
| 启动内容 | §4.1 + §5 + §6 | Direct content launch |
| 键盘/触摸/UI 自动化 | §4.2 + §5 + §6 | Root key injection；Root touch injection |
| 截图/界面检查 | §4.3（涉及锁屏/未知界面/弹窗加 §5） | Root screenshot |
| 锁屏/未知界面/系统安全弹窗 | §5 + §7（操作前） | 对应输入/截图章节 |
| 可能改变用户数据或恢复 | §6（操作前） | 对应命令章节 |
| 报告整理/任务关闭 | §9 | — |
| 运行时性能采集 | §10 + AGENT-POLICY §14（操作前） | Two-phase runtime performance collection（`live`/`finalize`） |

多操作合并章节；安全章节不得在操作后补读。

## 7. 长期治理制度和上下文恢复机制

- 长期规范已写入 `AGENT-POLICY.md` **§15 Documentation Governance & Context Recovery**（Scope: all BB10 root-repo tasks），整合旧 §3.1 恢复与 §9.5 文档职责表，并新增：15.1 文档职责与唯一权威来源（含 8 项修改前职责判断）；15.2 禁止无节制追加（12 类禁止行为）；15.3 长度与增长管理（净增长公式、>10% 触发结构/职责/重复审查、新文件/0 字节/改名/拆分/报告规则、修改前后字节行数记录）；15.4 生命周期与新增文档（默认更新现有、新增理由、报告独立存在理由审查、新增规范需 Reviewer + 用户逐项批准、禁止碎片化）；15.5 修改前门禁（8 项）；15.6 修改后门禁（10 项）；15.7 Reviewer 文档治理职责（10 项具体检查，不限于格式/链接）；15.8 与普通开发任务关系；15.9 上下文压缩/会话恢复（触发条件、10 步强制流程、授权恢复 4 类、交接记录结构、8 类禁止行为）。
- **L0 入口**：`AGENT-POLICY.md` `## L0 — Universal Core` + `<a id="l0-universal-core"></a>`，`AGENTS.md` 与报告/INDEX 使用该锚点；L0 8 条通用规则含规则优先级引用、授权/Git、证据/验证、最小修改/保护、文档治理、上下文恢复、独立审查、加载边界；专项规则不并入 L0。
- 文档治理被纳入所有开发任务的长期验收要求；普通开发任务结束按 §15.8 判断是否需要更新文档，非强制所有任务改文档；Reviewer 审核文档职责/重复/权威/增长/恢复能力。

## 8. 验收结果表

> 阶段 D 独立验收已完成并回填下方结果（当前为最终验收记录）。

| # | 验收项 | 状态 | 结论 | 证据位置/备注 |
|---:|---|---|---|---|
| 1 | 任务状态 | PASS WITH ISSUES | 阶段 A/B/C/D 全部完成；最终验收 `PASS WITH ISSUES`（阶段 D Reviewer `ACCEPTED WITH NOTES`，无 MUST_FIX/SHOULD_FIX；遗留见 §9，不影响核心治理） | 本报告 §1/§8.4/§9；Reviewer 会话 `ses_d49310223ffekFHCeyy7fJP8ab` |
| 2 | 修改前仓库/分支/HEAD/工作区 | PASS | `/home/orange/Work/00_Code/01_BB10` `main` `54ca262`，工作区/暂存区干净 | §2.1 现场 `git status --porcelain=v1 --branch` |
| 3 | 目标文档修改前无其他未提交修改 | PASS | 六份文档与本报告路径均无 dirty/untracked/归属不明内容；无冲突 | §2.1；阶段 A `git status` 输出 |
| 4 | 修改文件清单 | PASS | 六份核心文档 + 本报告，无其他文件/目录/附件 | `git status --porcelain=v1`；§3 |
| 5 | 每份文档主要问题与调整 | PASS | 六份均完成职责整顿；见 §2.2/§4/§5.1 | §2.2、§4、§5.1 |
| 6 | 前后字节数与行数 | PASS | 见 §3 表（全部记录） | §3；`wc -c -l` 与脚本统计 |
| 7 | 净增长率与不适用处理 | PASS | 六份均为负增长（-1.46% 至 -65.25%）；本报告新增不适用 10% 公式，按新增文档审查 | §3；Growth Rate 计算 |
| 8 | 删除/合并/迁移/保留内容 | PASS | 重复规则合并/引用；历史过程/兼容/验证/研究迁移既有报告并事实核验；安全与证据保留见 §2.8/§5.3 | §2.8、§5.1、§5.3 |
| 9 | 新文档职责与唯一权威关系 | PASS | 唯一权威表见 §4；合理交叉引用仅为入口摘要与链接 | §4；六份文档互链验证 |
| 10 | 新增长期文档治理制度 | PASS | `AGENT-POLICY` §15（15.1–15.9）覆盖职责、禁止追加、增长、生命周期、门禁、Reviewer、普通任务关系 | `docs/operations/AGENT-POLICY.md` §15；§7 |
| 11 | 上下文压缩/会话恢复机制 | PASS | §15.9 包含触发条件、10 步强制流程、授权恢复、交接与禁止行为；AGENTS 强制引用 | `AGENT-POLICY.md` §15.9；AGENTS §1/§7 |
| 12 | 新 L0/L1/L2 加载矩阵 | PASS | 根仓库通用矩阵见 §6.1；L0 锚点有效；非默认全文读取规则明确 | §6.1；AGENTS §1；AGENT-POLICY L0 |
| 13 | Q10 操作类型与规范章节加载映射 | PASS | Q10 §0 矩阵覆盖源码/连接/启动/输入/截图/锁屏/数据/报告/性能采集，含 §5/§6 共挂与操作前加载要求 | Q10 §0；§6.2 |
| 14 | 文档增长管理规则 | PASS | 净增长公式、10% 触发线、审查主体/记录、新文件/0 字节/改名/拆分/报告规则、前后字节行数记录 | `AGENT-POLICY.md` §15.3；§8 #20 模拟 |
| 15 | Reviewer 文档审查要求 | PASS | §15.7 10 项具体检查；§9.8 独立审查流程强制包含文档治理 | `AGENT-POLICY.md` §15.7/§9.8；AGENTS §7 |
| 16 | 阶段 B 方案审查门禁结果 | PASS | 独立 Reviewer（`reviewer`, `ses_d49310223ffekFHCeyy7fJP8ab`）`ACCEPTED WITH NOTES`，无 MUST_FIX/阻断；3 SHOULD_FIX + 5 OPTIONAL 已落实/记录 | §5.4；Reviewer 报告记录；§2.8/§5.3/§5.4 |
| 17 | 链接及章节引用验证 | PASS | 六份文档全部相对 Markdown 链接（含本报告链接）文件存在；显式锚点 `l0-universal-core`、`rule-priority` 及标题锚点解析有效；无失效固定行号引用 | 脚本检查 0 bad links；`AGENTS.md` 锚点链接；Q10 §0 按标题 |
| 18 | 不同任务类型加载模拟 | PASS | 8 类任务模拟均满足最小安全加载与不默认全文加载；见 §8.1 | §8.1 表 |
| 19 | 上下文恢复模拟 | PASS | 新会话式只读模拟（`general` 子 Agent，会话 `ses_d49297a24ffeRexp6mSQIF9g0Q`，2026-12-27）仅凭简短旧摘要按 §15.9 恢复：确认仓库/Branch/HEAD/工作区、读取 AGENTS/PROJECT-STATE/AGENT-POLICY L0/§9/§15/Q10 §0/README 范围、定位本报告，恢复授权/禁止/范围与已完成修改；未凭摘要补全授权或历史结论，并正确指出当时报告草稿滞后（已在 §8 回填）。仅为新会话恢复测试，不声称验证平台自动压缩检测/通知；Reviewer 未直接访问该子 Agent 原始会话输出，主 Agent 已据原始返回核验并记录边界（§9 #4/§8.4） | 子 Agent 恢复报告；本报告 §8 #19/§8.4/§10；触发条件/流程见 AGENT-POLICY §15.9 |
| 20 | 文档增长触发器模拟 | PASS | 10,000→11,200 = 12.00% 触发；10,000→10,600 = 6.00% 不触发但保留重复检查；新文件/0 字节/改名/拆分/报告不误套公式 | §8.2 模拟表 |
| 21 | 文档冗余检查 | PASS | 职责重复/重复政策已删除或改为引用；安全/证据规则保留唯一权威；AGENT-POLICY 净减；无文件搬到另一文件式冗余 | §4、§5.1；字节表 §3；语义复核 |
| 22 | Git diff 范围检查 | PASS | 最终 `git status --porcelain=v1` 仅六份核心文档 `M` + 本报告 `??`；无源码/设备/系统/暂存/范围外文件修改；无 commit/push/清理；阶段 A 草稿与阶段 D 最终报告为同一文件 | `git status --porcelain=v1`；`git diff --stat`；`/tmp/opencode/doc-gov-v2.2-review/status.txt` |
| 23 | Token 优化是否实际测量 | NOT VERIFIED | `EXACT TOKEN REDUCTION: NOT MEASURED`；仅记录字节/行/文件数，不用字节推算 Token；不统计模型 fallback 重复提示 | §1；§3 字节度量 |
| 24 | 未验证事项、遗留与后续建议 | PASS | 见 §9；遗留均为非阻断事项 | 平台自动注入范围/压缩自动检测未验证；真实 Token 未测；历史报告内部事实仅抽查关键事实；本任务不修改配置/其他任务；见 §9 |

### 8.1 任务类型加载路径模拟

| # | 任务类型 | L0 | L1 | L2（按需） | 未加载的无关专项 | 安全章节与时机 | 结果 |
|---:|---|---|---|---|---|---|---|
| 1 | 普通源码修改 | AGENTS、PROJECT-STATE、AGENT-POLICY L0 | 对应子仓库 AGENTS/技术规则、AGENT-POLICY §5/§6/§9.8、相关实现/测试文档 | 完整实现/历史报告 | Q10 规范/README 全文、无关归档、INDEX 全文 | 无 Q10 设备安全章节；文档修改后按 §15.6 | 通过：不强制 Q10 全文，能定位子项目规则 |
| 2 | 普通文档修改 | 同上 + AGENT-POLICY §15（15.1/15.3/15.5/15.6） | 目标文档、其唯一权威来源、索引/引用位置 | 历史报告按需 | Q10 规范/README、全部历史报告 | 文档修改前门禁在改动前；无设备操作 | 通过：能定位职责/权威/去重，不新建重复文档 |
| 3 | 历史问题调查 | L0 | PROJECT-STATE 报告索引、INDEX 导航定位、相关报告/验证证据 | 原始日志/归档/旧研究 | 无关报告全文、Q10 操作章节 | 区分历史结论与当前实测；若涉设备再按 Q10 §0 | 通过：能找报告且不把历史当当前实测 |
| 4 | Q10 源码任务（不操作真机） | L0 | 子项目 AGENTS/专属规则、源码/测试文档 | 完整实现/历史报告 | Q10 规范与 README 默认不加载 | 不执行真机操作；不触发 §10 | 通过 |
| 5 | Q10 真机启动和输入验证 | L0 | Q10 §1.1/1.2/7（任何真机操作前）；启动 §4.1+§5+§6；输入 §4.2+§5+§6；README launch/key/touch；AGENT-POLICY §15 若改文档 | 日志/截图/历史报告 | Q10/README/INDEX/AGENT-POLICY 全文、无关报告 | 安全章节全部在操作前加载；多操作合并；§6 数据保护与端到端 §5 共挂 | 通过 |
| 6 | Q10 数据保护与恢复 | L0 | Q10 §1.1/1.2/7 + §6（可能改用户数据操作前）；必要时 §5 + README 对应命令/数据备份说明 | 备份/日志细节 | 其他无关命令章节、历史报告 | §6 在任何可能写数据操作前加载 | 通过 |
| 7 | Q10 运行时性能采集 | L0 | Q10 §1.1/1.2/7 + §10（采集开始前）；AGENT-POLICY §14 通用；README live/finalize | 原始日志/历史验证报告 | 其他命令/研究章节 | §10 与 README 采集章节在采集开始前加载；测试期不完整传输 | 通过 |
| 8 | 文档治理和长期维护 | L0 | AGENT-POLICY §15（全部）、AGENTS 加载表、按需 INDEX 导航、目标权威文档/报告 | 历史报告/大型归档按需 | Q10 规范/README 全文（除非任务涉及）、无关报告 | 修改前 §15.5 门禁、修改后 §15.6、>10% 审查、Reviewer §15.7 | 通过：能识别重复并选择更新/新增路径 |

### 8.2 文档增长触发器模拟（虚拟案例，未膨胀正式文档）

| 案例 | BeforeBytes | AfterBytes | 净增长率 | 是否触发 10% | 应执行审查/处理 | 模拟结论 |
|---|---:|---:|---:|---|---|---|
| 已有文件明显增长 | 10,000 | 11,200 | **12.00%** | 是 | §15.3 结构/职责/重复内容额外审查并记录；若同时改权威/安全/引入新风险按 §9.8 独立审查 | 触发有效 |
| 已有文件小幅增长 | 10,000 | 10,600 | **6.00%** | 否 | 仍执行 §15.6 重复/权威/矛盾/职责检查，不能跳过必要检查 | 不误判为安全豁免 |
| 新文件 | 不存在（0） | 12,000 | 不适用 | 不套公式 | §15.4 新增文档审查：独立理由、检查现有文档/归档、不为拆分规避、报告不成为第二份状态/政策 | 处理正确 |
| 已有 0 字节文件 | 0 | 8,000 | 不适用 | 不套公式 | 按新增内容审查职责/重复/权威 | 处理正确 |
| 文件改名/移动 | 原文件 20,000 | 新路径 20,000 | 按内容连续性审查 | 不因新路径 Before=0 规避 | 追踪原/新路径、内容、迁移关系、引用更新 | 处理正确 |
| 文档拆分 | 原文件 30,000→18,000；新文件 12,000 | 原 -40% | 原文件按净变化；新文件新增审查 | 不因拆分放宽 | 新文件审查独立职责/碎片化；原文件增长与内容去向/引用检查 | 处理正确 |
| 本治理报告 | 阶段 A 不存在→阶段 D 最终化 | 新增证据文件 | 不适用 | 不套公式、不重复计两次新增 | 新增文档独立存在理由审查；同一文件生命周期草稿→最终化；保持有界不生附件体系 | 处理正确 |

### 8.3 长期文档治理场景模拟

| 场景 | 应更新权威 | 过程/证据去向 | 禁止/检查 | 结论 |
|---|---|---|---|---|
| 一轮开发新增功能说明 | 对应技术手册（如 Q10/README 或其他技术文档）与必要时 PROJECT-STATE 当前状态；源码任务本身 | 任务报告放 `docs/archive/management/`，不复制整份到状态 | 不写进长期政策一次性细节；不把开发 HEAD 批量写入多个活跃文档 | 通过 |
| 一轮性能测试产生大量日志/数据 | 报告保存完整证据；PROJECT-STATE 只写当前结论+报告入口；通用规则在 AGENT-POLICY §14/Q10 §10 | 原始日志按 §13 工作目录/归档；报告链接 | 不把原始数据/SHA256 全表复制进状态/规范；不因文件多新增规范附件 | 通过 |
| 阶段性维护任务完成 | PROJECT-STATE 当前状态仅在变化时更新，INDEX 登记报告 | 报告记录 diff/测试/审查/未验证项 | 不把整份报告复制到 PROJECT-STATE；不改写旧报告 | 通过 |
| 新增一条长期安全规则 | 唯一操作规范 `Q10-DEVICE-OPERATIONS.md` | 实现/验证/审查记录在任务报告；AGENTS/其他文档只摘要/链接 | 不复制到 AGENTS/POLICY/README 多处维护；检查旧规则是否被替代/归档 | 通过 |
| Reviewer 要求补充证据 | 不修改规则；主 Agent 补测试/材料包并记录审查问题处理 | 报告记录材料包、Reviewer ID、覆盖、结论、定向复审 | 不把审查过程写入长期政策；不因节省 Token 缩小覆盖 | 通过 |
| 多个 Agent 交接同一任务 | 读取权威文档与实际 Git；更新现有检查点/报告，不新建重复状态文件 | 简短交接记录（目标/授权/已完成/未完成/Git/风险/下一步/必读文件）或用既有报告 | 不复制 PROJECT-STATE/AGENT-POLICY；不凭摘要推测授权/把历史结论当当前实测 | 通过 |
| 文档净增长超过 10% | 检查是否职责所需；删除重复/过时内容或按 §15.3 记录额外结构/职责/重复审查 | 结论写入任务报告/变更报告；触发权威/安全变化时 §9.8 独立审查 | 不以拆分/新建文档规避；不设硬字数上限但控制核心入口/状态 | 通过：§8.2 验证计算与处理 |

### 8.4 阶段 D 独立验收记录（已回填）

**已回填（2026-12-27）**：
- Reviewer：独立只读 Reviewer（`reviewer`，会话 `ses_d49310223ffekFHCeyy7fJP8ab`）；阶段 D 审查材料包 `/tmp/opencode/doc-gov-v2.2-review/`（INDEX.md、status.txt、full.diff 409 KB / 2,836 行）。
- 实际覆盖：阶段 D 完整 diff 全部 2,836 行（六份核心文档全部 hunks + 新增报告完整内容 318 行）、报告全文、status.txt、关键锚点/链接抽查；阶段 B 条件回填逐项核对。
- 版本差异说明：Reviewer 实际审查时，新增报告内容为 318 行。阶段 D 最终化、验收信息回填及随后报告记录/格式修正后，报告达到 324 行，净增 6 行。主 Agent 已核对审查版本（阶段 D 材料包 `full.diff` 中的报告内容）与最终报告的差异：§1 增加 1 行“最终任务验收”记录，§8.4 将 1 行 `PENDING` 记录扩充为 6 行已回填验收记录（+5 行），合计 +6 行；差异均属于报告层面的最终化记录、验收回填和格式说明，不改变六份核心文档、已审查的规范正文、内容迁移映射及安全结论。本轮最终一致性修正后的文件大小和行数以 §1、§3 的最终复测值为准（本轮最终为 47,251 B / 325 行）。
- 总体结论：**`ACCEPTED WITH NOTES`**；阶段 D 门禁**通过**；MUST_FIX = 0，SHOULD_FIX = 0。
- 问题与处理：OPTIONAL O1（L0 8 条摘要与详章有界重叠）记录为合理有界摘要，不修改；OPTIONAL O2（§4 Token 章节引用精度）已在最终化中改为 §3.3；NOT_VERIFIED NV1（Reviewer 未访问子 Agent 模拟原始输出）/NV2（Reviewer 未重跑链接检查脚本）已由主 Agent 原始记录/脚本核验并在 §8/§9 标注边界，不构成本次文档变更实质风险。
- 主 Agent 最终验收：**`PASS WITH ISSUES`**（交付完整、独立审查通过、无阻断；遗留为 §9 列出的未验证/非阻断事项）；本报告与六份核心文档最终状态见 §3/§10。

## 9. 未验证事项、遗留问题和风险

1. **平台自动压缩检测/通知**：未验证，也不声称可自动检测；恢复机制基于可执行触发条件（新会话/恢复/压缩丢失/交接/无法确认约束/工作区变化），已通过新会话式恢复模拟验证流程（见 §8 #19）。
2. **OpenCode 其他文档自动注入范围**：当前会话仅直接观察到 `AGENTS.md` 内容自动注入；其他文档/子 Agent 注入范围未查配置/API → `UNVERIFIED`。本任务按要求未调用 API/启动实例/改配置。
3. **精确 Token 节省**：`EXACT TOKEN REDUCTION: NOT MEASURED`；仅提供修改前后字节/行/文件数/加载清单，不换算 Token，不将缓存累计或 fallback 重复提示纳入统计。
4. **历史报告内部事实**：阶段 C 已对删减的主要具体事实（兼容性细节、PathTrust/截图研究、验证结果、Java 性能数字等）检索确认目标报告含对应内容；未逐字审计全部 33 份既有历史报告的内部全文（历史报告未被修改/删除，原始内容仍在）。
5. **阶段 D 独立审查**：已完成（`ACCEPTED WITH NOTES`，无 MUST_FIX/SHOULD_FIX）；Reviewer 未能独立访问的 NV1/NV2（上下文恢复模拟子 Agent 原始输出、完整链接检查脚本输出）已由主 Agent 原始工具结果核验，Reviewer 仅抽查锚点；此边界已在 §8/§8.4 如实记录，不影响最终变更。
6. **后续维护建议**：后续任务保持 L0 最小加载；修改核心文档前执行 §15.5、修改后执行 §15.6；新增规范文件必须遵守 Reviewer + 用户逐项批准；定期检查 INDEX/报告链接与文档增长；不在普通文档提交中批量更新 HEAD/hash。

## 10. 证据及相关报告路径

- 修改前基线：阶段 A 现场 Git 状态（§2.1）、六份文档基线字节/行数（§2.2）。
- 本次修改范围：`AGENTS.md`、`PROJECT-STATE.md`、`docs/INDEX.md`、`docs/operations/AGENT-POLICY.md`、`docs/operations/Q10-DEVICE-OPERATIONS.md`、`tools/deploy/README-q10ctl.md`、本报告。
- 完整差异：工作区 `git diff`（六份修改）+ 本报告未跟踪文件；本任务不 commit/push。
- 阶段 B Reviewer：独立只读 Reviewer（`reviewer`，会话 `ses_d49310223ffekFHCeyy7fJP8ab`）方案审查 `ACCEPTED WITH NOTES`（§5.4）。
- 阶段 D Reviewer 与最终验收：独立只读 Reviewer（`reviewer`，会话 `ses_d49310223ffekFHCeyy7fJP8ab`）覆盖完整 diff 2,836 行，`ACCEPTED WITH NOTES`（无 MUST_FIX/SHOULD_FIX）；主 Agent 最终验收 `PASS WITH ISSUES`（§8.4）。
- 上下文恢复模拟：新会话式只读模拟子 Agent（`general`，会话 `ses_d49297a24ffeRexp6mSQIF9g0Q`）恢复报告；验证时点为阶段 C 报告回填前，正确识别当时草稿滞后，已按 §8 回填；不声称验证平台自动压缩检测。链接/锚点检查由主 Agent 脚本执行（0 bad links；阶段 D Reviewer 仅抽查锚点，未重跑脚本）。
- 迁移历史证据与相关报告：`docs/archive/management/`（全部 33 份旧报告未修改，含 `Q10-PHASE2-POLICY-INPUT-COMPATIBILITY-20261226.md`、`Q10-PHASE3-INPUT-STATE-RELIABILITY-20261226.md`、`Q10-NATIVE-SCREENSHOT-OPTIMIZATION-20261226.md`、`Q10-ROOT-CAPTURE-INPUT-INTEGRATION-20261226.md`、`Q10-*`/`MRP-*`/`QNX-*`/`PROJECT-STATE-HISTORY-20261224.md` 等）。
