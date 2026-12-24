# BB10 RetroArch 1.3.6.3-ES2

BlackBerry 10 / Q10 RetroArch 1.3.6.3-ES2 适配与维护根仓库，包含项目文档、独立子项目登记、共享 MIDI 模块、构建/部署工具、配置与长期验证证据。

目标 GitHub 仓库：`https://github.com/biglorange/retroarch_bbos10_adapt`

## 当前状态

**项目状态：`PROJECT-CLOSED / MAINTENANCE-ONLY`**（M11 最终验证基线冻结，不创建 M13；仅在明确授权的新维护任务中继续）。

当前基线、2026-12-24 维护事实、正式 BAR 身份、遗留分类与授权边界统一维护在唯一权威状态文件：

- [`PROJECT-STATE.md`](PROJECT-STATE.md)

## 项目组成

- **根管理仓库**：文档、项目登记（`projects/repositories.json`）、共享 `modules/midi-synth`、`tools/`、`config/`、`artifacts/` 与一键构建/发布编排。
- **独立源码仓库**（各自独立 Git、分支、历史与远端；根仓库不跟踪其源码、不使用 submodule/gitlink）：
  - `projects/retroarch` — RetroArch 1.3.6 BB10/QNX 前端与适配（`bb10-adapt`）
  - `projects/java` — `nano_j2me` Java ME / Libretro Core（`bb10-clean`）
  - `projects/mrp` — VMRP / MRP Core 与共享 MIDI（`bb10-clean`）
  - `projects/nanocoat` — NanoCoat BB10 参考移植（`main`）
- **本地/忽略内容**：`out/`（本地构建产物、BAR、日志）、`toolchain/`、`.venv/`；受保护本地路径 `q10-root/`、`Games/`、`.upstream-git/`、`.opencode/` 等不提交、不迁移。

## 快速开始

```sh
./build.sh check     # 环境检查
./build.sh setup     # 初始化/校验锁定工具链环境
./build.sh build     # 构建当前 checkout 并生成本地 BAR/核心到 out/
./build.sh test      # 基础产物/BAR/主机测试
./build.sh all       # setup + build
./build.sh release   # 基于当前 HEAD 的 tag 发布构建（本地）
```

等价的 `make` 目标：`make check-env / setup / build / test / all / release`。构建不执行任何 Q10 设备操作，也不提交 `out/` 产物。详细流程与工具链见 [`docs/BUILD-AND-VALIDATION.md`](docs/BUILD-AND-VALIDATION.md)、[`docs/BUILD-ENVIRONMENT.md`](docs/BUILD-ENVIRONMENT.md)、[`docs/TOOLCHAIN-REFERENCE.md`](docs/TOOLCHAIN-REFERENCE.md)。

## 文档导航

- **项目状态（权威）**：[`PROJECT-STATE.md`](PROJECT-STATE.md)
- **文档总索引**：[`docs/INDEX.md`](docs/INDEX.md)
- **Agent 操作规则**：[`AGENTS.md`](AGENTS.md)；详细策略：[`docs/operations/AGENT-POLICY.md`](docs/operations/AGENT-POLICY.md)
- **Q10 真机操作规范（涉及 Q10 前强制阅读）**：[`docs/operations/Q10-DEVICE-OPERATIONS.md`](docs/operations/Q10-DEVICE-OPERATIONS.md)
- **项目结构 / 仓库管理 / 恢复**：[`docs/PROJECT-STRUCTURE.md`](docs/PROJECT-STRUCTURE.md)、[`docs/REPOSITORY-MANAGEMENT.md`](docs/REPOSITORY-MANAGEMENT.md)、[`docs/RECOVERY.md`](docs/RECOVERY.md)
- **构建与验证**：[`docs/BUILD-AND-VALIDATION.md`](docs/BUILD-AND-VALIDATION.md)
- **最终结项报告（M12，历史）**：[`docs/PROJECT-CLOSEOUT.md`](docs/PROJECT-CLOSEOUT.md)
- **历史归档**：`docs/archive/`（管理/维护报告、状态与任务历史、研究资料、历史发布说明）
- **验证证据**：`artifacts/validation/`；已验证核心：`artifacts/cores/`
