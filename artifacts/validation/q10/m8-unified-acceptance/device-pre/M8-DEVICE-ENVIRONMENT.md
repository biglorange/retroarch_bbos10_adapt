# M8 — 统一 Q10 动态验收设备与环境记录

日期：2026-12-23（HKT，+08:00）
状态：`RECORDED`（测试前预检、测试环境、测试后清理与完整性均已归档）

## 1. 设备基线

| 项目 | 值 |
|---|---|
| 设备主机名 | `BLACKBERRY-3959` |
| 设备地址 | `192.168.123.108`（root SSH，key 认证） |
| 设备 OS | QNX `8.0.0` / OS `10.3.3.3216` |
| 内核 / 架构 | QNX kernel `3.2.41-QNX`；`armle`（ARMv7le） |
| 设备时间（测试前） | `Wed Dec 23 01:27:40 HKT 2026` |
| Host 时间（测试前） | `2026-12-23T01:27:57+08:00` |
| 存储（测试前） | `/dev/emmc/user0` 13G total，5.8G used，7.3G avail |
| 已安装应用 | `com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas` |
| 已安装 RetroArch | `/apps/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/native/RetroArch`，1,841,654 B，cksum `3321294276 1841654` |
| 已安装 BAR | `/accounts/1000/shared/downloads/RetroArch-1_3_6_3-ES2-ra136-20261207.bar`，83,994,399 B，mtime Dec 07 23:22 |
| 设备屏幕/输入 | `/dev/screen/.inject` 存在；`screen`、`io-audio` 服务运行；测试初期设备处于 `screenLocked`，使用既有只读测试流程向 `/pps/system/navigator/control` 发送 `msg::requestDeviceUnlock` 解锁（非持久配置修改） |
| 测试前进程 | 无 RetroArch / Java / MRP / M8 测试进程 |

预检原始记录：`device-pre/pre-manifest.txt`、`device-pre/environment-extra.txt`。

## 2. M8 候选输入（仅 M7 finalized 产物）

| 组件 | 分支/提交 | 文件 | 大小 | SHA256 |
|---|---|---|---:|---|
| RetroArch | `fix/bb10-retroarch-qnx-hardening` / `244c8a9ced5f22af911df64dbeb5809280172e4a` | `artifacts/validation/code-fixes/finalized/retroarch/RetroArch` | 1,847,285 B | `22526f3e148f6678c1ff8be0bcfe34011f19772791ea7881df35d353b44b703f` |
| MRP MIDI | `fix/bb10-mrp-qnx-pic` / `f9a96f1e8e7bfa2b7696d61e9687e519defd7924` | `artifacts/validation/code-fixes/finalized/mrp/vmrp_libretro_qnx.so` | 306,765 B | `220a0749f2e1e6be9aa4663615dfdb9c01f1ac4d9ea7f5a2900fa38fc3fb9c58` |
| MRP no-MIDI | `fix/bb10-mrp-qnx-pic` / `f9a96f1e8e7bfa2b7696d61e9687e519defd7924` | `artifacts/validation/code-fixes/finalized/mrp/vmrp_libretro_qnx_nomidi.so` | 274,637 B | `291162978116fd7e7e2347f9134bbac49667734286104935dc88404310f51e3e` |
| Java | `fix/bb10-java-libretro-environment` / `308dc496ddfda5f1d2504b807ab922289d5aa47a` | `artifacts/validation/code-fixes/finalized/java/nano_j2me_libretro.so` | 2,957,635 B | `d8056bd96303ba73f1cf8eeed61b743f1e463909bead3276dc6b6c448973c4fa` |

说明：M7 报告文字中 MRP 归档大小曾写 306,740/274,612 B；本次以实际 finalized 文件 stat 与 SHA256 为准（306,765/274,637 B），未修改 M7 产物或提交。

## 3. 隔离测试目录与执行方式

- 首次尝试在 `/accounts/1000/shared/m8-q10-acceptance-20261223-012739` 创建测试目录并复制候选；QNX 设备安全策略导致 root shell 直接执行 `/accounts/...` 下测试二进制报 `Operation not permitted`（即使 chown 后亦然），因此将整个 M8 测试目录移动到应用专用隔离目录并删除 shared 下目录：
  - 实际测试根：`/accounts/1000/appdata/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/data/m8-q10-acceptance-20261223-012739`
  - 测试结束后该目录已完整删除（`CLEANED_RC=0`，`ls` 确认不存在）。
- 测试二进制通过 QNX `/base/bin/on -u "101921000:10192,1000,1001,10193,411" /bin/sh ...` 以应用沙箱 UID/GID 执行；未修改已安装应用目录、已安装 core、用户配置、存档、状态、content_history 或共享存储。
- 输入注入使用 `screen_send_event(ctx, ev, RetroArchPID)` 定向发送到候选 RetroArch 进程（不依赖 navigator 焦点窗口；直接启动的窗口不注册为 navigator 当前窗口，但可接收定向 screen event）。
- RetroArch 测试使用测试目录内的 `shared/misc/retroarch/retroarch.cfg`（复制并重定向所有路径到隔离目录）；为了让 probe core 的 `RETRO_ENVIRONMENT_SHUTDOWN` 能正常退出进程，隔离配置中仅将 `load_dummy_on_core_shutdown` 设为 `false`（其余保持原配置项）。
- Q10 测试内容使用设备现有内容的只读副本（未修改原件）：
  - `Xcb_49tj.jar`（778,973 B，来自 `/accounts/1000/shared/downloads/LocalSend/Xcb_49tj.jar`）
  - `gxcb_n.mrp`（394,612 B，cksum `2798663399 394612`，来自 `/accounts/1000/shared/downloads/LocalSend/gxcb_n.mrp`）
  - `wavtest_mixed2.mrp`（308,482 B，来自 `/accounts/1000/shared/misc/retroarch/content/Mrp/wavtest_mixed2.mrp`）
- 测试工具（源码归档于 `tools/`）：
  - `m8_probe_core.c` / `m8_probe_libretro_qnx.so`：libretro probe core（指针/键盘回调记录、固定 RGB565 画面、正弦音频、可请求 shutdown）
  - `m8_input_seq.c`：QNX screen 事件序列注入（触摸 down/move/up、trackpad joystick displacement；支持目标 PID）
  - `m8_libretro_probe.c`：独立 libretro 前端（A/V/输入回调、env 回调、state save/restore、fast-forward 支持/拒绝控制、日志）
  - `m8_lfs64_check.c`：LFS64 运行时检查
  - `run_input_case.sh`、`run_ra_timed.sh`：隔离测试运行包装。

## 4. 测试后设备状态

- 测试根目录已删除；无 RetroArch / M8 / lfs64 进程残留。
- 设备时间：`Wed Dec 23 02:11:22 HKT 2026`；存储：13G total，5.7G used，7.4G avail（测试前后差异仅来自临时 M8 测试文件写入/删除与设备常规波动，最终已释放）。
- 预/后 manifest 对比：`device-post/manifest-diff.txt` 仅显示预检/后检时间戳不同，以及 `/accounts/1000/shared` 根目录 mtime 因临时 M8 目录曾在其中创建后被移走/删除而变化；所有用户配置、core、info、saves、states、content_history 的 cksum 完全一致。
- 已安装应用 ELF cksum 保持 `3321294276 1841654`；已安装 BAR 文件大小/mtime 未变。

## 5. 证据文件

- 测试前：`device-pre/pre-manifest.txt`、`device-pre/environment-extra.txt`、`device-pre/testroot-pre-cleanup.txt`
- 测试后：`device-post/post-manifest.txt`、`device-post/environment-post.txt`、`device-post/manifest-diff.txt`
- 功能日志：`retroarch/logs/`、`mrp/logs/`、`java/logs/`、`lfs64/logs/`
- 主机/静态与完整性：`checks/host-integrity.txt`、`checks/release-lfs64-check.log`、`checks/retroarch-lfs64-static.log`
