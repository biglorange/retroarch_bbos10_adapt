# M11 — 测试矩阵

日期：2026-12-23（HKT）
总体：MRP `PASS`；正式 BAR `RELEASED`；MIDI 可听 `NOT_TESTED`；>2GiB `DEFERRED_BY_USER`。

| ID | 项目 | 结果 | 摘要 | 证据 |
|---|---|---|---|---|
| M11-BASE-01 | Git/基线 | **PASS** | 根 HEAD `b3eacd36100bf7f0c5d79852d59563cfea4dd4bb`；M7 RetroArch `244c8a9c…`、Java `308dc496…` 候选与历史 BAR 未变；MRP 基线 `5b091896…` clean | `checks/core-promotion.txt`; 报告第 2 节 |
| M11-B-01 | 根因定位与补丁 | **PASS** | 根因：`freeVmrp()` 销毁 arena 后 `bridgeHashTable` 与旧 guest 指针未清；`bridge_init()` 统一复位 + spinlock 生命周期 | `host/*`; 报告第 2 节 |
| M11-B-02 | Host 回归 | **PASS** | 修复前 cycle 2 `bridge_insert() failed 0x280004 exists.` rc=1；修复后 3 轮普通 + ASan/UBSan PASS | `host/bridge-lifecycle-pre-fix-fail.log`; `host/bridge-lifecycle-pass.log`; `host/bridge-lifecycle-asan-ubsan-pass.log` |
| M11-C-01 | QNX 构建/ELF | **PASS** | MIDI `b790764e…` 307,122 B；no-MIDI `87f0581e…` 274,994 B；68 warnings/0 errors；text_relocs=0；25 retro / 14,0 mj；双 ldr lr,[lr]；已提交树同路径重建字节一致 | `checks/qnx-*-build-committed.log`; `checks/elf-checks.txt`; `checks/build-summary.txt` |
| M11-C-02 | Q10 修复前复现 | **PASS** | M9 候选 `--cycles 2` cycle 2 既有 `bridge_insert() failed 0x280004 exists.` / rc=1 | `q10/m11-pre-fix-multicycle.log`; `.stdout` |
| M11-C-03 | Q10 修复后多周期 | **PASS** | 新 MIDI/no-MIDI 同进程 `--cycles 3` 全 `LIFECYCLE_DONE`/rc=0；设备 cksum 与 host 一致 | `q10/m11-post-midi-cycles3.*`; `q10/m11-post-nomidi-cycles3.*`; `q10/m11-device-cksum.txt` |
| M11-C-04 | Q10 `br_mr_exit` 探针 | **PASS** | M10 fixture + 新 MIDI 核心 + `gxcb_n`：`game exit requested`/`frontend shutdown suppressed`/`FRONTEND_DONE`/rc=0 | `q10/m11-post-exit-probe.log`; `.stdout` |
| M11-D-01 | 发布门槛 | **PASS** | MRP 多周期已修复；RetroArch/Java 候选未变；无剩余阻断；构建/部署/Q10 条件具备 | 报告第 3 节 |
| M11-E-01 | 正式 BAR 构建/校验 | **PASS** | 84,046,266 B / `9b106395…443ddf`；barchecker rc=0；unsigned release-mode；manifest 资产校验 PASS；payload = M7 RetroArch + M11 MRP + M7 Java | `bar/M11-FORMAL-BAR-METADATA.txt`; `bar/barchecker.log`; `bar/signer-verify.log` |
| M11-E-02 | Q10 Developer Mode/安装 | **PASS** | `dev_mode_enabled:b:true`；`-installApp` 单次 `result::success`；版本/包 ID 正确 | `bar/diag.log`; `bar/install.log` |
| M11-E-03 | 部署与最终 check | **PASS** | 核心提升到 `ra136-adapt/cores/`；`deploy-136.sh --apply` 成功并保留 backup；最终 `--check result=ok warnings=0` | `checks/deploy-apply.log`; `checks/deploy-check-post.stdout` |
| M11-E-04 | Q10 启动/退出 | **PASS** | launch PID 49352908；用户确认 GUI 正常并正常退出；无残留进程 | `bar/launch.log`; `device/post/cleanup.txt` |
| M11-E-05 | 已安装核心多周期 | **PASS** | appdata 新 MRP 核心 `--cycles 3` PASS，rc=0 | `q10/formal-installed-core-cycles3.log`; `.stdout` |
| M11-E-06 | 用户数据完整性 | **PASS** | SAVES 219/219、STATES 1/1、SAVEDIRS 71/71、INFO 132/132 与 pre/M10 基线一致；content/saves/states 无近期修改（预 manifest CONTENT 段超时截断说明见 checks/manifest-verification.txt）；config 仅预期合并/退出保存，备份保留 | `checks/manifest-verification.txt`; `checks/content-saves-check.txt`; `device/post/post-manifest.txt` |
| M11-E-07 | 清理/边界 | **PASS** | 测试根删除；无进程；`.deployData` 未变；历史 BAR/M7 候选/M8-M10 证据未变；临时密码文件删除 | `device/post/cleanup.txt`; 报告第 3 节 |
| M11-F-01 | 正式产物归档 | **PASS** | 新 release 目录 + dist 唯一命名副本，SHA256 一致；旧 BAR 未改 | `ra136-adapt/release/RetroArch-BB10-1.3.6.3-ES2-M11-20261223/final/SHA256SUMS` |
| M11-F-02 | 独立 Reviewer | **PASS_WITH_NOTES** | 见 `M11-REVIEWER-RESULT.md` | `M11-REVIEWER-RESULT.md` |
