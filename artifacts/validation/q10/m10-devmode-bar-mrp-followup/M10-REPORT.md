# M10 — Q10 Developer Mode 确认与测试 BAR/MRP 后续验证报告

日期：2026-12-23（HKT）
Developer Mode：**`CONFIRMED_ENABLED`**
测试 BAR 安装：**`TEST_BAR_INSTALL_PASS`**
测试 BAR 启动：**`PASS`**（首次权限对话框后由用户手动允许/点击启动）
测试 BAR 卸载：**`PASS`**
MRP 同进程多周期：**`FAIL` / `KNOWN_FAILURE`**
`br_mr_exit` 直接动态触发：**`PASS`**
MIDI 可听输出：**`NOT_TESTED`**
用户数据完整性：**`USER_DATA_PRESERVED`**
M9 候选/证据完整性：**`PASS` / `UNCHANGED`**
正式 BAR：**`NOT_RELEASED`**

## 1. 结论摘要

| 项目 | 结果 | 说明 |
|---|---|---|
| Developer Mode 确认 | **`CONFIRMED_ENABLED`** | 官方只读 `blackberry-deploy -listDeviceInfo` 返回 `dev_mode_enabled:b:true`、`dev_mode_expiration::10d`、`dev_mode_waiting:b:true`、`debug_token_installed:b:false`；设备安装服务接受 `Development mode: on`；未修改设备安全设置/证书/Developer Mode/密码。 |
| 测试 BAR 安装 | **`TEST_BAR_INSTALL_PASS`** | 唯一受控单次安装成功：`result::success`；实际应用 `com.RetroArch.m9test.testDev_Arch_m9teste9b1b405` / `testDev_Arch_m9teste9b1b405` / `1.3.6.9`；无重试；固定 M9 测试 BAR 84,093,936 B / `fe07cdde…75a03` 未改动。 |
| 测试 BAR 启动/退出 | **`PASS`** | 自动 launch 触发首次运行权限对话框（`perms-1`/`perms-2`）；按用户要求停止重复自动 launch，由用户手动允许并点击应用图标。用户确认 GUI 显示；navigator/app 日志记录 EGL 1.4、Adreno 225/OpenGL ES 2.0、OpenAL、freetype、配置读取/保存；三个进程 PID `223400180`→`224239860`→`224592116` 正常启动/退出（用户完成两次正常退出/重启动/退出），无残留进程。 |
| 测试 BAR 卸载 | **`PASS`** | BarDeploy `result::success`；`/apps/com.RetroArch.m9test*` 与 appdata `com.RetroArch.m9test*` 均 ABSENT；正式应用/数据未变。 |
| 同进程 MRP 多周期 | **`FAIL` / `KNOWN_FAILURE`** | M9 MIDI 候选 + `wavtest_love.mrp`：cycle 1 成功（`active_backend 0→109d9a28→0`、`cleared=1`、120 帧）；cycle 2 命中既有 `bridge_insert() failed 0x280004 exists.` 并 `M9_RC=1`；未改源码/`bridge.c`。 |
| `br_mr_exit` 直接动态 | **`PASS`** | 在隔离测试根使用仅修补副本 `fixtures/m10_mr_exit_probe_cfunction.ext` 从 `mr_c_function_load` 直接调用 `mr_table[0xD8]` 并在 R0!=MR_SUCCESS 时故意 UDF；debug 核心日志 `ext call mr_exit()`/`mythroad exit.`/`VMRP: game exit requested`/`game ended; frontend shutdown suppressed`/`FRONTEND_DONE`/`M10_RC=0`；正式 M9 MIDI 候选同样 `FRONTEND_DONE`/`M10_RC=0`。 |
| MIDI 可听输出 | **`NOT_TESTED`** | 沿用 M9 PCM/导出证据（非零 PCM、WAV 764,444 B）；本轮未录音或验证扬声器可听输出，不把 PCM 非零写成 audible PASS。 |
| 用户数据完整性 | **`USER_DATA_PRESERVED`** | 仅删除 M10 两个隔离测试根及 `/dev/shmem/m10-slog-1025.txt`；`m9test` 应用/appdata ABSENT；无测试进程；正式应用 ELF cksum `3321294276 1841654` 与设备现有 BAR cksum 不变；M10 post manifest 484 行、378/378 cksum 行与 M9 post 基线一致（diff 仅 DATE 与 `/accounts/1000/shared` 的 `misc` 目录 mtime）；`.deployData` 未变。 |
| M9 候选/证据完整性 | **`PASS` / `UNCHANGED`** | M9 `SHA256SUMS.txt` 120/120 OK（SHA `c4813f72…`）；M8 83/83 OK（SHA `aba05e00…`）；M9 MIDI `d2f97b76…` / no-MIDI `53f72c76…` 与 M7 finalized/历史 BAR 未变；MRP worktree clean `5b091896…`；RetroArch/Java worktree clean；保护路径 newer=0。 |
| 正式 BAR | **`NOT_RELEASED`** | 未制作/签名/发布正式 BAR；测试 BAR 未纳入 Git、未标正式。 |
| 独立 Reviewer | **`PASS_WITH_NOTES`** | 详见 `M10-REVIEWER-RESULT.md`（Reviewer 结论在最终审查后填入）。 |

**总体判定**：M9 的测试 BAR 安装阻断已由用户开启 Development Mode 后解除；测试 BAR 完成单次受控安装、用户手动启动/正常退出/重启动与卸载，正式应用/用户数据保持。MRP 同进程多周期仍为既有 `bridgeHashTable` 失败（`KNOWN_FAILURE`，非本轮修复范围）；`br_mr_exit` 直接动态子路径已用安全测试夹具在 Q10 上验证 PASS；MIDI 可听输出仍未测。正式 BAR 仍未释放。

## 2. 输入与基线

- Root pre-M10 HEAD：`16c6d08a212a7a4b4c533abd618e6c7347ba155f`（tree `948f3c17412383603bf4b6e97ca9260c36d226de`，branch `master`）；pre-existing dirty 61 modified / 1105 untracked，M10 仅新增 M10 证据与文档更新，未混入用户已有未提交内容。
- MRP feature worktree：`/home/orange/Work/00_Code/01_BB10-worktrees/mrp-fixes`，`fix/bb10-mrp-qnx-pic`，HEAD `5b0918963a262da80d63433f3cbdbd585e79d5c9`（tree `27dca3d2705375800b44229aec31549ee03c25ad`），clean；未修改源码/`bridge.c`。
- M9 候选：MIDI `d2f97b76dfeb9579dfff5af9f2e888b07c4c5b99c19c2125b77f8bf788b61987`（306,731 B）；no-MIDI `53f72c76a931635637408922f9d3fcd19d4be10c5cf7488a00dd298482e4d555`（274,603 B）；源文件与 host hash 一致，设备实测一致。
- 固定 M9 测试 BAR：`/home/orange/Work/m9-bar-work/RetroArch-BB10-M9-MRP-TEST-20261223.bar`，84,093,936 B，SHA256 `fe07cdde2708ea365ecc479c08d7bf392a988e12ef113a1b7685516e67a75a03`；未重新打包/签名/修改；未纳入 Git。
- RetroArch M7 提交 `244c8a9ced5f22af911df64dbeb5809280172e4a`、Java `308dc496ddfda5f1d2504b807ab922289d5aa47a`；M7 finalized 与历史 BAR 保持未变。

## 3. Developer Mode 与测试 BAR

详见 `M10-BAR-INSTALL-RESULT.md`。

### 3.1 Developer Mode

- 官方只读诊断 `pre/deploy-diag.log`：`[n]@devmode`、`dev_mode_enabled:b:true`、`dev_mode_expiration::10d`、`dev_mode_waiting:b:true`、`debug_token_installed:b:false`、`debug_token_validation_error::no debug token found`。
- 安装服务响应 `Info: Development mode: on`；未创建/重置 debug token，未修改设备证书/key/Developer Mode/密码；仅由用户提供并注入单次 `Q10_PASSWORD` 环境变量供 `M10Deploy.java` 使用（memory cookie store、反射，未写 `.deployData`）。
- 状态：**`CONFIRMED_ENABLED`**（官方诊断 + 安装服务实际接受）。

### 3.2 单次受控安装/卸载

- 安装前只读复核 BAR 元数据：`Package-Name: com.RetroArch.m9test`、`Package-Id`/`Application-Id: testDev_Arch_m9teste9b1b405`、version `1.3.6.9`、`Application-Development-Mode: true`，SHA256/大小精确匹配。
- 单次安装日志 `logs/bar-install-attempt.log`：`Info: Development mode: on`、`actual_dname::com.RetroArch.m9test.testDev_Arch_m9teste9b1b405`、`actual_id::testDev_Arch_m9teste9b1b405`、`actual_version::1.3.6.9`、`result::success`；未重试。
- 安装后已安装 payload 校验（`pre/post-install-device.txt`）：测试应用 `RetroArch` 1,847,285 B cksum `1976603840 1847285`；`vmrp_libretro_qnx.so` 306,731 B；`nano_j2me_libretro_qnx.so` 2,957,635 B；正式应用 ELF 仍 cksum `3321294276 1841654`。
- 卸载日志 `logs/bar-uninstall.log`：`Info: Development mode: on`、`result::success`；`logs/bar-uninstall-post-device.txt` 确认 `m9test_app_ABSENT`、`m9test_appdata_ABSENT`、无残留进程、正式应用不变。
- `.deployData` 安装/卸载前后 30 B、mtime `1797953214`、SHA256 `ce673593b59acb5cc0425a5b99bf6bd4cfe6ac238257af4822d32a3716ebacaa` 一致。

### 3.3 测试 BAR 启动与退出

- 自动 launch 尝试触发首次运行权限对话框（dialogservice `perms-1`/`perms-2`）；按用户要求停止重复自动 UI launch，未再重试自动 launch。
- 用户手动允许权限并点击应用图标后：navigator 记录 `app ... has started with pid: 223400180, dev_mode: yes`（10:37:34，background/BPS 初始化），随后前台窗口 PID `224239860`（10:40:20 启动，10:40:22 `window created`/`window posted`，`fullscreen::224239860`）；用户确认 RetroArch GUI 正常显示。应用日志 `logs/bar-app-first-run.log` / `bar-app-last-run.log` 记录 EGL 1.4、Adreno 225、OpenGL ES 2.0、OpenAL 11×1024 buffer、freetype、配置/历史读取、VSync。
- 用户完成两次正常退出/重启动/退出；navigator 日志 `logs/bar-after-two-exits.txt` 记录三次启动/停止：PID `223400180` stopped 10:40:19.406；PID `224239860` started 10:40:20.656 / stopped 10:41:55.689；PID `224592116` started 10:41:57.405 / stopped 10:42:04.553；后续无测试进程。应用日志保存配置（其自身 appdata 路径，卸载后删除）。
- 未在应用内运行内容/加载测试 ROM；GUI 启动/退出确认用户数据/系统设置未变。未用 `screencapture`（D4 manual-Allow 约束），无截图；以用户目视确认 + navigator 窗口创建 + 应用日志为证据。
- 状态：**`PASS`**（启动/运行/退出；手动完成首次权限与启动）。

## 4. MRP 后续动态测试

### 4.1 同进程多周期

详见 `M10-MRP-MULTICYCLE-RESULT.md`。

- 使用 M9 MIDI 候选（设备 SHA `d2f97b76…` 与 host 一致）+ `wavtest_love.mrp`（设备 SHA `8b5148bb…`），M10 隔离测试根 `.../data/m10-followup-20261223-1031`，`m9_mrp_lifecycle --cycles 2`。
- cycle 1：`active_backend` `0`→`109d9a28`（LOADED/RUN 120 帧 video_frames=120 audio_frames=88200）→UNLOAD `0`→DEINIT `active_backend_cleared=1`。
- cycle 2：`bridge_insert() failed 0x280004 exists.`，`M9_RC=1`；与 M9 同进程多周期已知失败一致，根因为 `bridge.c` 的静态 `bridgeHashTable` 在 `freeVmrp()/bridge_init()` 间未清空（既有实现，未授权/未修改 `bridge.c`）。
- 状态：**`FAIL` / `KNOWN_FAILURE`**；未做源码修改；测试根已删除。

### 4.2 `br_mr_exit` 直接动态触发

详见 `M10-BR-MR-EXIT-RESULT.md`。

- 安全测试夹具：`fixtures/m10_mr_exit_probe_cfunction.ext`（332,164 B，SHA256 `a7685e3a…c3221`），由未修改的共享运行库 `ra136-adapt/runtime/cfunction.ext`（332,116 B，SHA256 `8f85e3cf…cad5`）复制后仅在文件尾部追加 stub 并把 `mr_c_function_load` 入口（CODE_ADDRESS+8）改为分支到 stub；stub 从 `[CODE_ADDRESS]` 取 `mr_table`，调用 `mr_table[0xD8]`（`bridge.c` 映射 `br_mr_exit`），若返回值 R0 != MR_SUCCESS(0) 则执行 `udf #0` 故障，否则恢复寄存器并继续原 loader 0x8000c。脚本 `tools/build_mr_exit_probe.py` 重建逐字节一致；未改生产源码/`bridge.c`/内容/BAR。
- debug 核心（M9 源码 worktree `5b091896…` 的 `-DDEBUG` 构建，`tools/m9_debug_vmrp.so` 307,335 B，SHA256 `d1a3ebeb…b121`）运行 `wavtest_love.mrp`：stdout 日志含 `bridge: ext call mr_exit()`、`mythroad exit.`；frontend 日志含 `VMRP: game exit requested`、`VMRP: loaded ...`、`LOADED`、`VIDEO_FIRST 320x320`、`VMRP: game ended; frontend shutdown suppressed`、`RUN_END frames=120 video_frames=120 audio_frames=88200`、`FRONTEND_DONE`、`M10_RC=0`。
- M9 MIDI 生产候选（`d2f97b76…`，设备实测）运行同样夹具 + `gxcb_n.mrp`（`0347f9dd…`）：`VMRP: game exit requested`、`VMRP: loaded ...`、`LOADED`、`VIDEO_FIRST 320x320`、`VMRP: game ended; frontend shutdown suppressed`、`RUN_END frames=120 video_frames=120 audio_frames=88200`、`FRONTEND_DONE`、`M10_RC=0`。因 stub 在 R0!=0 时故意故障，RC=0 同时证明 `br_mr_exit` 返回 `MR_SUCCESS` 且未回退到进程 `exit(0)/exit(1)`。
- 状态：**`PASS`**（直接动态 `mr_table[0xD8]` 入口 + 返回 MR_SUCCESS + 抑制前端 shutdown + 后续正常 load/handoff/unload/deinit `FRONTEND_DONE`；测试根清理后无残留）。

### 4.3 MIDI 可听输出

- 维持 **`NOT_TESTED`**：M9 PCM/导出证据保留（非零 PCM、WAV 764,444 B）；本轮未录音/未验证扬声器可听输出，不将 PCM 非零或测试 BAR GUI 启停写成 audible PASS。

## 5. 清理与完整性

详见 `M10-POST-TEST-INTEGRITY.md`。

- 仅删除 M10 两个隔离测试根：
  `/accounts/1000/appdata/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/data/m10-followup-20261223-1031`
  与 `.../data/m10-mr-exit-prod-20261223-1110`；
  `post/cleanup.txt`：`CLEANED_RC=0` / `CLEANED_ABSENT=1`，两者 `testroot_after=ABSENT`；删除临时 `/dev/shmem/m10-slog-1025.txt`（`shmem_after=ABSENT`）；无 `RetroArch|m9test|vmrp|m9_mrp` 残留进程；`m9test` app/appdata ABSENT。
- M10 post manifest 484 行；378/378 cksum 行与 M9 post 基线逐项一致；diff 仅 DATE 与 `/accounts/1000/shared` 的 `misc` 目录 mtime（10:10，内容 cksum 全部保持）；正式应用 ELF cksum `3321294276 1841654`、设备 BAR cksum `3095863513 83994399` 未变；`.deployData` 未变；`protected_newer_count=0`。
- 主机：根 HEAD/tree/index/config 未变（`master`/`16c6d08a…`/`948f3c17…`，`.git/index` `76154930…`，`.git/config` `bf9c616b…`）；M9 `SHA256SUMS` 120/120 OK（`c4813f72…`）；M8 `SHA256SUMS` 83/83 OK（`aba05e00…`）；M9/M7 候选/历史 BAR 未变；MRP/RetroArch/Java worktrees clean；无 push/fetch/merge/rebase/cherry-pick/tag。
- 根仓库 M10 提交只包含 M10 证据/文档路径，不混入既有 61 modified/1105 untracked 用户内容；提交前扫描确认无凭据字符串。

## 6. 尚未完成/风险

- 同进程多周期仍 `FAIL`（既有 `bridgeHashTable` 清零缺陷，需另获授权修改 `bridge.c` 并重新构建/验证）。
- MIDI 实际可听扬声器输出仍未验证（`NOT_TESTED`）。
- 测试 BAR 启动为手动用户交互完成首次权限允许/点击图标；未进行内容加载/游戏运行测试，未做截图。
- 正式 BAR 需要后续完整验收/批准；本轮未创建、签名或发布正式 BAR，未修改历史/M8/M9 证据。

## 7. 证据索引

- 报告/矩阵/环境/快照/完整性/BAR/MRP/BAR-MR-EXIT/Reviewer/结果清单：本目录 `M10-*.md`、`M10-RESULT-MANIFEST.json`、`checks/m10-matrix.json`。
- `pre/`：Developer Mode 官方诊断、BAR 元数据、pre device 快照、install 前后设备检查。
- `logs/`：BAR 安装/卸载/启动/运行/退出日志、MRP multicycle 日志、`br_mr_exit` debug/生产候选 probe 日志与 stdout。
- `post/`：清理记录、M10 post manifest、与 M9 post 基线 diff、cksum 对比。
- `fixtures/m10_mr_exit_probe_cfunction.ext`：`br_mr_exit` 测试夹具；`tools/build_mr_exit_probe.py` 重建脚本；`tools/m9_debug_vmrp.so` debug 核心。
- `checks/`：`mr-exit-probe.txt`、`mr-exit-probe-disasm.txt`、`host-integrity.txt`、`candidate-integrity.txt`、`manifest-verification.txt`、`m9-sha256-verify.txt`、`m8-sha256-verify.txt`、`m10-matrix.json`。
- 根文档更新：`PROJECT-STATE.md` 第 24 节、`TASK_STATE.md` M10 摘要、`docs/INDEX.md`、`docs/validation/CODE-FIX-CANDIDATE-BASELINE.md` 第 9 节。
- `SHA256SUMS.txt`：本证据目录归档校验（最终文档/Reviewer 后生成）。
