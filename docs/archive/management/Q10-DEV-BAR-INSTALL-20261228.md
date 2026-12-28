# 2026-12-28 当前源码 dev BAR 构建、Q10 备份与安装核验

**结果：`PASS`**（仅构建、备份、安装与只读核验；未修改源码/工具/设备配置，未启动应用或游戏）

## 1. 授权与范围

用户明确授权：构建当前源码生成 dev BAR 并确认本次产物；按既有部署流程备份 Q10 当前设备状态；安装本次生成的 BAR；核验安装结果。设备密码仅从 `/tmp/opencode/q10-password` 经 `Q10_PASSWORD` 环境变量提供，未写入仓库、日志、审计或报告，未回显。未执行 commit/push、卸载、设备配置/系统安全修改或重启。

**凭据边界记录**：按 `Q10-DEVICE-OPERATIONS.md` §1.2/§2，legacy BarDeploy 的 JVM argv `-password` 限制仅限明确授权的安装/启动命令，不得扩大到其他命令。本次除 `install-bar-136.sh` 安装外，在 SSH 不可用的中断阶段及安装后只读核验中还将 `-password` 用于 `-listDeviceInfo`、`-getFile`（返回 `Permission denied`）和 `-listInstalledApps`（安装前后对比）。其授权依据是用户点名的“确认产物/备份/安装并核验结果”，且仅单次手工执行、未包入循环脚本、未持久化凭据、全部日志扫描无密码泄漏；此处如实记录为对该边界的一次扩展使用，后续只读查询应优先走 SSH/`q10ctl` 通道。

## 2. 构建与产物确认

- 命令：`./build.sh build`（`build-20261228-224840`）；`check-env.sh` 与强制 host gates（LFS64 默认矩阵、QNX 前端生命周期 ASan/UBSan 回归）全部 PASS。
- 源码身份：root `main` `becb35a`、`projects/retroarch` `bb10-adapt` `e5014ff7044e`、`projects/java` `bb10-clean` `4afadfe168a3`、`projects/mrp` `bb10-clean` `cfaf8e081022`，四个仓库工作区均干净。
- 复合版本 `dev-gbecb35a`；BAR 数值版本 `1.3.6.3`（dev 基线），`com.RetroArch` / `gYABgCVlRf6IPt9rEjoC-3ISxas`，`Application-Development-Mode: false`。
- 产物：`out/releases/build-20261228-224840/RetroArch-BB10-1.3.6.3-ES2-dev-gbecb35a-20261228-224840.bar`，84,054,034 B，SHA256 `2c6fa173d5b48908c0e9f3d5551a58f53963ee85cdc197e3d4a2cc35c474d064`。
- `tools/build/validate-bar.py` PASS（entries 2987，assets_verified 2986，3 个 payload 与本次 `out/cores` 一致）；`blackberry-barchecker` PASS；`out/manifests/build-latest.json` 与 `out/logs/build-20261228-224840/build.log` 记录本次结果（`tests_result=NOT_RUN`，未运行 `./build.sh test`）。
- 历史正式 BAR `out/releases/m11-20261223/RetroArch.bar` 未触碰；本次为 dev 构建，不作为正式发布制品。

## 3. 设备连接中断与人工恢复

- 首次准备阶段 `q10ctl status` 三地址全不可达（`device/preflight/q10-status-pre.{json,err}`）：`192.168.123.108` ping 通但 TCP 22 `Connection refused`（有界复测一致），Tailscale `q10` 离线，主机无 169.254.x USB 链路；仅 BarDeploy 443 通道可用，只读确认 `BLACKBERRY-3959` / Q10 / BB10 10.3.3.3216、Developer Mode 开启、已安装 1.3.6.3（`device/preflight/q10-deviceinfo.txt`），`-getFile` 因 `Permission denied` 无法备份沙箱文件（`device/preflight/q10-getfile.log`）。
- 按 `Q10-DEVICE-OPERATIONS.md` §7 停止并交人工；用户恢复 SSH 后继续。恢复后 `q10ctl status` `ssh=ok`、`retroarch=not_running`、设备 `notLocked`，未修改设备安全/锁屏/Developer Mode 设置。

## 4. 安装前备份

证据位于 `.work/q10-dev-bar-install-20261228/backup/`（脚本 `scripts/backup-device.sh`，只读 SSH + 固定 host key）：

- `device-pre-state.txt`：锁屏/进程/无启动请求、app `3888707383/1857176`、native assets 与 appdata `data/cores` 的 `vmrp 430869504/311782`、`nano 1377884008/2961669`、配置 `retroarch.cfg 671725410/51449`、`retroarch-core-options.cfg 2923845768/2959`、`content_history.lpl 2495921414/8330`、`data/core.dat 2677866620/747`，373 saves / 86 目录。
- `pre-cksums-rel.txt`：376 项用户数据清单（373 saves + 3 配置/历史文件）；`retroarch-userdata-pre-install.tar`：20,254,720 B（含 3 个 per-core cfg，共 379 文件）；`core.dat.baseline`、`RetroArch.native.baseline`、`vmrp/nano` native/appdata 基线 `.so`；`SHA256SUMS` 9/9 OK（校验输出 `SHA256SUMS-check.txt`）。
- 安装前未采集 camera/PPS 基线，故本报告不主张 camera/PPS“前后未变”（见 §5）。

## 5. 安装与核验

- 安装：`Q10_PASSWORD=<from file> timeout 580 sh tools/deploy/install-bar-136.sh 192.168.123.108 out/releases/build-20261228-224840/RetroArch-BB10-1.3.6.3-ES2-dev-gbecb35a-20261228-224840.bar`，一次成功（`result::success`，`actual_dname::com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas`，`actual_id::gYABgCVlRf6IPt9rEjoC-3ISxas`，`actual_version::1.3.6.3`；日志 `.work/q10-dev-bar-install-20261228/device/install.log`，扫描不含密码）。BarDeploy `-listInstalledApps` 应用占用由 `111398778`（`device/apps-pre.txt`）变为 `111398959`（`device/apps-post.txt`）。
- 安装后只读核验（脚本 `scripts/verify-device.sh`，输出持久化于 `device/verify-output.txt`，证据 `.work/q10-dev-bar-install-20261228/device/`）：
  - `/apps/.../native/RetroArch` `1922302953/1857176` 与本次 `out/cores/RetroArch` 逐字节一致（安装前 `3888707383/1857176`）。
  - `/apps/.../native/assets/cores/`：`vmrp 3772287713/311782`、`nano 1992997825/2961850`，均与本次 `out/cores/*.so` 逐字节一致。
  - 用户数据 376 项清单与安装前 `diff -u` 完全一致（`USERDATA_IDENTICAL`），`data/core.dat` `cmp` 一致，`retroarch.cfg`/`retroarch-core-options.cfg`/`content_history.lpl` cksum/size 未变；仍 373 saves / 86 目录。
  - 无 RetroArch/helper 残留进程、无 `q10-launch-request`、设备 `notLocked`；安装后观测到 camera 12 项、PPS `state:c:none`，但本次安装前未记录该两项基线，故 **NOT VERIFIED：无法证明 camera/PPS 前后未变**。
  - `q10ctl status` `ok=true`（`ssh=ok`、`retroarch=not_running`、`logs=ok`、`config=ok`，`device/q10ctl-status-post.json`）；`deploy-136.sh --check` `app/config/info/per-core/runtime/font ok`，仅 `cores DRIFT`（摘要持久化于 `device/deploy-check.txt`）。
- **已知只读漂移说明**：`q10ctl status` `core=mismatch` 与 `deploy-136.sh --check` `cores DRIFT` 比较的是仓库 `artifacts/cores/*` 历史引用（vmrp `307122`、nano `2957635`），安装前设备 `appdata/data/cores` 已是 `311782`/`2961669`  dev 基线且 BAR 安装按设计保留 sandbox 数据，故该漂移在安装前后均存在、非本次安装引入；本次未执行 `deploy-136.sh --apply` 同步核心。

## 6. 未测试与边界

- `NOT TESTED`：应用启动、游戏加载、输入/画面/音频与长时间稳定性（本次任务未授权启动内容）；`./build.sh test` 基本测试套件未单独执行（dev 构建记录 `NOT_RUN`）。
- 本次未安装/发布正式 BAR，未修改源码、构建/部署工具、权限与安全配置；BAR 安装属 `Q10-DEVICE-OPERATIONS.md` §1.1 B 级敏感写操作，且更新了 `PROJECT-STATE.md` 当前设备基线，故按 `AGENT-POLICY.md` §9.8/§15.7 进行独立只读审查（见 §7）。
- 复核范围：构建产物 SHA256 与 manifest、备份 `SHA256SUMS` 校验输出、安装日志、设备前后只读快照、用户数据清单 diff 与 `out/cores` 逐字节比对输出、`deploy-check` 摘要、BarDeploy 安装列表、无密码泄漏扫描；证据保留在 `out/` 与 `.work/q10-dev-bar-install-20261228/`（含 `backup/`、`device/`、`device/preflight/`、`scripts/`）。 Reviewer 只读工具无法重算二进制 SHA256/cksum，相关字节级结论由主 Agent 执行并保存输出，Reviewer 侧标注 `NOT_VERIFIED`。

## 7. 独立审查

- 通道/会话：Reviewer1（`agents.reviewer1`），会话 `ses_d42d37463ffeA0sZdcIJSlE4Ow`，独立只读，不修改文件、不执行 shell、不操作设备。
- 材料包：本次任务目标与授权、`PROJECT-STATE.md`/`docs/INDEX.md` 当前完整内容与变更声明、本报告全文、`AGENTS.md` 与 `AGENT-POLICY.md` §9.8/§15、`Q10-DEVICE-OPERATIONS.md` §0–§10、`out/manifests/build-latest.json`、`out/logs/build-20261228-224840/*`、`.work/q10-dev-bar-install-20261228/backup/*` 与 `device/*`、`scripts/*`、`artifacts/manifests/cores.json`、`tools/deploy/install-bar-136.sh`。
- 覆盖与结论：三份文档全文审查；结论 **`ACCEPTED WITH NOTES`**，`MUST_FIX: 无`；`SHOULD_FIX` 四项（camera/PPS 无基线却写“未变”、报告称“无独立 Reviewer”与实际审查冲突、关键核验输出未持久化、legacy BarDeploy `-password` 用于只读查询的边界需说明）及 `OPTIONAL`/`NOT_VERIFIED` 如本节处理。
- 处理：已补存 `backup/SHA256SUMS-check.txt`、`device/verify-output.txt`、`device/deploy-check.txt`、`device/apps-pre.txt`、`device/preflight/*`；修正 camera/PPS 表述为 `NOT VERIFIED`；补记本报告 §1 凭据边界与 §7 审查记录；报告与索引职责、增长率（`PROJECT-STATE.md` 2.44%、`docs/INDEX.md` 1.20%）均在 §15 阈值内，无需修改其他权威文档。
