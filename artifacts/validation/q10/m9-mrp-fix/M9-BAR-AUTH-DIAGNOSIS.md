# M9 — BAR 认证诊断与测试 BAR 结果

日期：2026-12-23（HKT）
BAR 状态：**`TEST_BAR_INSTALL_BLOCKED`**
正式 BAR：**`NOT_RELEASED`**

## 1. 测试 BAR 准备（主机）

- 基础：现有测试/安装 BAR 解包 staging（`/home/orange/Work/m9-bar-work`），替换/确认 payload 为 M7 已提交候选 + M9 MRP 修复候选：
  - `native/RetroArch`：1,847,285 B，SHA256 `22526f3e148f6678c1ff8be0bcfe34011f19772791ea7881df35d353b44b703f`（M7 finalized RetroArch）
  - `native/assets/cores/vmrp_libretro_qnx.so`：306,731 B，SHA256 `d2f97b76dfeb9579dfff5af9f2e888b07c4c5b99c19c2125b77f8bf788b61987`（M9 MIDI 候选）
  - `native/assets/cores/nano_j2me_libretro_qnx.so`：2,957,635 B，SHA256 `d8056bd96303ba73f1cf8eeed61b743f1e463909bead3276dc6b6c448973c4fa`（M7 finalized Java）
- 独立开发测试包描述：包名 `com.RetroArch.m9test`，Package-Id/Application-Id `testDev_Arch_m9teste9b1b405`，版本 `1.3.6.9`，buildId `9`，`Application-Development-Mode: true`，名称 `RetroArch M9 Test`，`description=M9 MRP fix test package (not formal release)`。
- 创建命令：BBNDK `blackberry-nativepackager 1.11 -package -devMode -configuration ES2-Release ...`（主机 Java 8 legacy security 环境）。
- 产物：`/home/orange/Work/m9-bar-work/RetroArch-BB10-M9-MRP-TEST-20261223.bar`，84,093,936 B，SHA256 `fe07cdde2708ea365ecc479c08d7bf392a988e12ef113a1b7685516e67a75a03`（体积大，不纳入根 Git；元数据/日志在 `bar/`）。
- `blackberry-barchecker -platformArchitecture armle-v7`：rc=0（`bar/barchecker.log`，version 1.0）。
- 签名状态：`blackberry-signer -verify` 输出 `Error: Bar is not RDK signed`、`Error: Bar is not AUTHOR signed`、`Error: This bar contains unsigned entries which have not been integrity-checked.`（rc=0）；本包为 **unsigned development-mode sideload test BAR**，未声称 signed/formal/released。主机安全路径未找到可用签名密钥/证书/debug token；未使用或生成任何私钥，未请求/修改设备证书。
- 唯一 ID 与检查：设备 appdata 无 `com.RetroArch.m9test`，`/apps/com.RetroArch.m9test` 不存在；不改动既有 `com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas` 应用/appdata。

## 2. 受控凭据注入方式

- 未使用原有 `install-bar-136.sh` 直接传 `-password "$PASSWORD"` CLI 参数（避免密码进入子进程 argv）。
- 使用 `tools/SafeDeploy.java`：继承 `com.qnx.bbt.deploy.Deploy`，覆盖 `parseCommandLineOptions`，仅从环境变量 `Q10_PASSWORD` 读取用户提供的设备密码，在解析后用反射设置私有 `password` 字段；`setUseMemoryCookieStore(true)` 使 BarDeploy 不读写 `~/.deployData` 凭据文件；运行结束清零字段。
- 单次 controlled `Q10_PASSWORD` 环境注入只提供给该 Java 进程；日志仅记录 `M9_DEPLOY_PASSWORD_ENV=supplied`、步骤名、结果/异常类名；密码未出现在 `bar/` 日志、脚本、manifest、JSON、文档或命令行参数中。
- 凭据敏感信息已从最终交付报告完全省略。

## 3. 单次安装尝试与结果

命令序列（同一 Java 进程、单次环境注入）：`-installApp -devMode -device 100.74.248.99 -package <BAR>`；若安装成功计划继续 `-launchApp`（等待调试观察窗口后 `-terminateApp` / `-uninstallApp`）。实际执行在安装步骤返回错误，未继续 launch/cleanup 步骤。

`bar/install-test.log` 关键输出（无凭据）：

```text
M9_DEPLOY_PASSWORD_ENV=supplied
M9_DEPLOY_STEP_BEGIN=install
Info: Failed to obtain QConn connection, sync disabled
Info: Sending request: INSTALL
Error: Device is not in the Development Mode. Switch to Development Mode from Security settings on the device.
M9_DEPLOY_STEP_RC=install:1
M9_DEPLOY_STEP_ERROR=install:DeployException
M9_DEPLOY_DONE=0
```

事实判定：

- **认证成功**：未出现 `Authentication failed`；BarDeploy 通过设备认证并发送了 `INSTALL` 请求，进入安装前置条件检查。据此，当前用户提供的设备凭据在该 BarDeploy/Java 8/TLSv1 路径上有效。
- 既往 M8 记录为 `Authentication failed. There have been 1 of 5 failed attempts`；本轮相同工具链/设备认证路径成功到达安装阶段。历史失败具体密码值不可得，因此可表述为：既往失败发生在认证阶段，当前凭据已确认可用，历史失败与凭据不匹配/过期一致，而非 BarDeploy/TLS 协议路径本身不可用；不把历史具体原因伪称已完全证明。
- **安装被阻断**：设备返回 `Device is not in the Development Mode.`。该 Internet 安装服务只接受处于 Development Mode 的开发包安装；本测试 BAR 为 unsigned dev-mode 包，且无签名密钥/证书/调试令牌可用于构造 signed BAR。注：`PROJECT-STATE.md` 第 1 节历史基线写有 2026-12-09 时 Developer Mode 曾启用，本轮以设备安装服务当前实际返回为准；M9 未修改/重置 Developer Mode，保留历史文档原样。
- **未重试**：仅执行这一轮安装请求；未重复尝试错误密码或绕过安装限制。
- **设备未改变**：`bar/post-install-check.txt` 显示 `m9test_appdata=ABSENT`、`m9test_app=ABSENT`、无相关进程；正式 RetroArch ELF cksum `3321294276 1841654` 未变；设备现有 BAR 未变。
- **主机凭据文件未改变**：`/home/orange/.deployData` 测试前/后均 30 B、mtime `1797953214`、SHA256 `ce673593b59acb5cc0425a5b99bf6bd4cfe6ac238257af4822d32a3716ebacaa`；内存 cookie store 生效。
- **未切换 Developer Mode / 未改设备安全配置**：按任务边界禁止重设 Developer Mode/certs/keys 或修改设备配置，本轮未执行任何设置变更。

## 4. 结论与后续（未执行）

- BAR 状态：**`TEST_BAR_INSTALL_BLOCKED`**；不是认证失败，也不是 signed/formal BAR 安装成功。
- 后续若用户希望完成测试 BAR 安装，需要明确授权以下之一：① 在设备安全设置中由用户开启 Development Mode 后重新进行单次安装尝试；或 ② 提供合法的已签名测试包/调试令牌与明确授权。两者均未在本轮执行；未修改设备设置或证书。
- 历史/正式 BAR 保持未变；未将测试包标为正式/发布版本。
