# M10 — Q10 Developer Mode 与测试 BAR 安装/启动/卸载结果

日期：2026-12-23（HKT）
Developer Mode：**`CONFIRMED_ENABLED`**
测试 BAR 安装：**`TEST_BAR_INSTALL_PASS`**
测试 BAR 启动/退出：**`PASS`**
测试 BAR 卸载：**`PASS`**
正式 BAR：**`NOT_RELEASED`**

## 1. Developer Mode 确认

- 官方只读诊断（Java `BarDeploy` `-listDeviceInfo`，`M10Deploy.java`，仅密码环境注入）见 `pre/deploy-diag.log`：
  - `[n]@devmode`
  - `dev_mode_enabled:b:true`
  - `dev_mode_expiration::10d`
  - `dev_mode_waiting:b:true`
  - `debug_token_installed:b:false`
  - `debug_token_validation_error::no debug token found`、`debug_token_validation_error_code:n:1`
- 安装/卸载请求设备端均返回 `Info: Development mode: on`；测试应用实际启动日志 `dev_mode: yes`。
- 未切换/重设 Developer Mode、未生成/导入 debug token、未改设备证书/key/安全设置；密码仅由用户通过单次 `Q10_PASSWORD` 环境变量提供给 `tools/M10Deploy.java`（反射设置 + `setUseMemoryCookieStore(true)`），未写入 argv/文件/日志/`.deployData`/Git/manifest。

## 2. 测试 BAR 身份

- 文件：`/home/orange/Work/m9-bar-work/RetroArch-BB10-M9-MRP-TEST-20261223.bar`（固定 M9 BAR，未重新打包/签名/修改，不纳入 Git）。
- 大小 84,093,936 B；SHA256 `fe07cdde2708ea365ecc479c08d7bf392a988e12ef113a1b7685516e67a75a03`。
- 元数据（`pre/pre-install-verification.txt`、`logs/manifest-compare.txt`）：
  - `Package-Name: com.RetroArch.m9test`
  - `Package-Id: testDev_Arch_m9teste9b1b405`
  - `Application-Id: testDev_Arch_m9teste9b1b405`
  - `Application-Version` / `Package-Version: 1.3.6.9`
  - `Application-Development-Mode: true`
  - `Application-Name: RetroArch M9 Test`
  - `Package-Author: Team Libretro`
  - 未 RDK/AUTHOR 签名，`barchecker` rc=0，`NOT_FOR_RELEASE`。

## 3. 单次受控安装

- 仅一次安装尝试，无重试：`logs/bar-install-attempt.log`：
  - `M10_DEPLOY_PASSWORD_ENV=supplied`（仅状态，无密码）
  - `Info: Development mode: on`
  - `Info: File size: 84093936`
  - 进度 0%→100%
  - `actual_dname::com.RetroArch.m9test.testDev_Arch_m9teste9b1b405`
  - `actual_id::testDev_Arch_m9teste9b1b405`
  - `actual_version::1.3.6.9`
  - `result::success`
  - `M10_DEPLOY_STEP_RC=install:0`、`M10_DEPLOY_DONE=1`
- 安装后检查 `pre/post-install-device.txt`：
  - 安装目录 `/apps/com.RetroArch.m9test.testDev_Arch_m9teste9b1b405`
  - 测试应用 `native/RetroArch` 1,847,285 B，cksum `1976603840 1847285`
  - 测试应用 `native/assets/cores/vmrp_libretro_qnx.so` 306,731 B
  - 测试应用 `native/assets/cores/nano_j2me_libretro_qnx.so` 2,957,635 B
  - 正式应用 `/apps/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/native/RetroArch` 仍 1,841,654 B / cksum `3321294276 1841654`
  - 测试 appdata 创建在 `com.RetroArch.m9test.testDev_Arch_m9teste9b1b405`，未覆盖正式 appdata。

## 4. 启动/运行/正常退出

- 自动 launch 尝试（BarDeploy/navigator）触发首次运行权限对话框（dialogservice `perms-1`/`perms-2`，`logs/bar-launch-first-attempt3.txt`、`bar-launch-dialog-probe.txt`、`bar-launch-diagnostic*.txt`）；按用户要求停止重复自动 UI launch，未继续自动重试。
- 用户手动允许权限并点击应用图标后：
  - navigator 日志：`res:start dat:223400180,dev_mode`、`app ... has started with pid: 223400180, dev_mode: yes`（10:37:34，background 启动后 BPS 初始化）；用户点击后前台窗口 `fullscreen::224239860`、`window created ...(224239860)` / `window posted`（10:40:22）；用户目视确认 RetroArch GUI 正常显示。
  - 应用日志 `logs/bar-app-first-run.log`：RetroArch 1.4.0、EGL 1.4、Adreno 225、OpenGL ES 2.0、OpenAL 11 buffers×1024、freetype、配置读取、历史读取、VSync 开启；`logs/bar-app-last-run.log` 记录后续运行与配置保存。
- 用户完成两次正常退出/重启动/退出；`logs/bar-after-two-exits.txt` 记录：
  - PID `223400180`：started 10:37:34；window closed by user 10:40:18.748；stopped 10:40:19.406。
  - PID `224239860`：started 10:40:20.656；fullscreen/window created 10:40:22；stopped 10:41:55.689。
  - PID `224592116`：started 10:41:57.405；window created 10:41:59.185；stopped 10:42:04.553。
  - 10:42:18 检查无 `RetroArch/m9test` 进程；应用日志保存配置后正常退出。
- 未在测试应用中加载 MRP/Java 内容；仅验证 GUI 启停/退出；未用 `screencapture`（需人工 Allow，按既有约束不触发），无截图；启动状态 `PASS`（手动交互完成首次权限/启动，GUI 由用户确认 + navigator/应用日志佐证）。

## 5. 卸载

- `logs/bar-uninstall.log`：
  - `Info: Development mode: on`
  - `Info: Uninstalling testDev_Arch_m9teste9b1b405...`
  - `actual_dname::com.RetroArch.m9test.testDev_Arch_m9teste9b1b405`
  - `actual_id::testDev_Arch_m9teste9b1b405`
  - `actual_version::1.3.6.9`
  - `result::success`
  - `M10_DEPLOY_STEP_RC=uninstall:0`、`M10_DEPLOY_DONE=1`
- `logs/bar-uninstall-post-device.txt`（10:42:59 HKT）：`m9test_app_ABSENT`、`m9test_appdata_ABSENT`、无进程、正式应用 ELF cksum `3321294276 1841654` 未变、存储 5.8G/7.3G。
- 设备最终 `post/cleanup.txt` 再次确认 app/appdata ABSENT、无残留进程、正式应用/设备 BAR 未变。
