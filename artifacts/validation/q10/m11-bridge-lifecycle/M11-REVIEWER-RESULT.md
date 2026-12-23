# M11 — 独立 Reviewer 结果

日期：2026-12-23（HKT）
Reviewer：独立只读 `reviewer` subagent（配置模型 `opencode-go/gpt-6-luna`，只读工具）
最终结论：**`PASS`**（无 MUST_FIX）

## 复核内容

- MRP 生产补丁（`bridge.c` + Host 生命周期测试）：根因对应旧 guest arena 销毁后静态 `bridgeHashTable`/guest 指针未复位；`bridge_init()` 统一复位并处理 spinlock 生命周期；保留 `exit_callback`；无掩盖重复注册错误。
- Host/QNX/Q10 日志：修复前 cycle 2 失败、修复后 MIDI/no-MIDI 3 轮与已安装核心 3 轮 PASS、`br_mr_exit` 探针 PASS；`barchecker`/signer/install/launch/deploy apply/check/cleanup 证据支持报告声明。
- 用户数据与凭据：SAVES/STATES/SAVEDIRS/INFO 数量与内容未变；content/saves/states 无近期修改；密码日志仅记录 `M11_DEPLOY_PASSWORD_ENV=supplied`，无密码值。
- 状态标注：MIDI 可听 `NOT_TESTED`、`>2GiB` `DEFERRED_BY_USER`、unsigned release-mode 标注准确；GUI 正常退出依据用户确认 + post cleanup 无残留进程。

## NOTES（非阻断）

1. 预 M11 manifest 的 CONTENT 段因 60s 超时被截断，导致 pre/post 对比显示 190 条“新增”content 行；已在 `checks/manifest-verification.txt` 说明这些是旧文件漏采，且 `checks/content-saves-check.txt` 证明 content/saves/states 近 90 分钟无修改。
2. `barchecker.log` 本身无显式 rc 行；`rc=0` 由主 Agent 执行记录在元数据/矩阵中。
3. Reviewer 无 shell/hash 工具，未独立对 BAR 二进制重算 SHA256；主 Agent 已用 `sha256sum`/`ls` 核对 BAR 大小与哈希，并记录在 `bar/M11-FORMAL-BAR-METADATA.txt`、`ra136-adapt/release/.../final/SHA256SUMS` 与 `ra136-adapt/dist/SHA256SUMS-20261223.txt`。
