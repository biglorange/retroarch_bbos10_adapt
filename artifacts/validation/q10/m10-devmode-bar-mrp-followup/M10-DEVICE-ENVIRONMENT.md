# M10 — Q10 设备与测试环境

日期：2026-12-23（HKT）
设备：BlackBerry Q10 `BLACKBERRY-3959`
系统：QNX 8.0.0（`MSM8960_V3.2.1.1_F_R084_Rev:12 armle`），OS `10.3.3.3216`
访问：SSH root key `q10-root/keys/id_rsa.ppk`，host key `SHA256:OiFtjdurVikFuGGihdplNqdJhjxvKFQSNNigSVB0szU`；地址 `100.74.248.99`（Tailscale；ICMP 可能不可达但 plink/pscp 正常）。

## 1. 设备状态与身份

- 设备时间：2026-12-23 10:11–11:08 HKT；存储最终 `/dev/emmc/user0 13G 5.8G 7.3G 45% /`。
- 已安装正式应用（全程未改）：`/apps/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/native/RetroArch`，1,841,654 B，cksum `3321294276 1841654`。
- 设备现有 BAR（全程未改）：`/accounts/1000/shared/downloads/RetroArch-1_3_6_3-ES2-ra136-20261207.bar`，83,994,399 B，mtime `Dec 07 23:22`，cksum `3095863513 83994399`。
- 正式 appdata：`/accounts/1000/appdata/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas`；其 `shared` 符号链到 `/accounts/1000/shared`。
- 设备原无 `com.RetroArch.m9test` 应用/appdata；测试 BAR 安装后出现，卸载后删除；最终均 ABSENT。

## 2. Developer Mode 诊断

官方只读诊断（`pre/deploy-diag.log`）：

- `[n]@devmode`
- `dev_mode_enabled:b:true`
- `dev_mode_expiration::10d`
- `dev_mode_waiting:b:true`
- `debug_token_installed:b:false`
- `debug_token_validation_error::no debug token found` / `code:n:1`
- `production_device:b:true` / `perimeter::personal`

安装/卸载服务响应：`Info: Development mode: on`，`result::success`。
未创建/重置 debug token；未修改设备安全设置/证书/key/Developer Mode；密码只通过单次环境变量注入 `tools/M10Deploy.java`，使用反射 + memory cookie store，不写入 `~/.deployData`/日志/argv/Git/manifest。

## 3. 测试 BAR 与安装身份

- 测试 BAR：`/home/orange/Work/m9-bar-work/RetroArch-BB10-M9-MRP-TEST-20261223.bar`，84,093,936 B，SHA256 `fe07cdde2708ea365ecc479c08d7bf392a988e12ef113a1b7685516e67a75a03`；固定未改，不纳入 Git。
- 元数据：`Package-Name: com.RetroArch.m9test`；`Package-Id`/`Application-Id: testDev_Arch_m9teste9b1b405`；version `1.3.6.9`；`Application-Development-Mode: true`；`Package-Author: Team Libretro`；`Entry-Point-Name: RetroArch M9 Test`。
- 安装后实际目录：`/apps/com.RetroArch.m9test.testDev_Arch_m9teste9b1b405`；实际 dname `com.RetroArch.m9test.testDev_Arch_m9teste9b1b405`；测试 appdata 路径 `.../logs/log`（卸载删除）。
- 测试应用首次运行权限对话框 `perms-1`/`perms-2`：自动 launch 触发，用户手动允许并点击图标；之后手动完成启动/退出/重启动/退出；未再重复自动 launch。

## 4. 隔离测试根与测试工具

- M10 测试根 1（multicycle + debug `br_mr_exit`）：
  `/accounts/1000/appdata/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/data/m10-followup-20261223-1031`
  含 M9 MIDI/no-MIDI 候选、M9 `m9_mrp_lifecycle`/`m9_mrp_probe`/`m9_sha256`、`gxcb_n.mrp`/`wavtest_love.mrp` 只读副本、共享 `cfunction.ext`/`mythroad/system/gb12.uc2/gb16.uc2`、修复夹具与隔离 `saves/`/`logs/`。
- M10 测试根 2（生产候选 `br_mr_exit`）：
  `.../data/m10-mr-exit-prod-20261223-1110`
  含 M9 MIDI 候选、fixture `cfunction.ext`、`gxcb_n.mrp`（与 `/home/orange/data_new_whonnock/98_download/04_BBOS/gxcb_n.mrp` SHA `0347f9dd…` 一致）、最小 `mythroad/system` 字体、`m9_mrp_probe`。
- 测试均以 QNX `on -u "101921000:10192,1000,1001,10193,411"` 在隔离根执行；root 仅用于文件拷贝/清理；未覆盖安装应用/用户配置/cores/saves/states/content。
- 测试后两个测试根均删除；`/dev/shmem/m10-slog-1025.txt` 临时诊断文件删除；无残留进程。

## 5. 内容/夹具/核心哈希

| 文件 | 大小 | SHA256 |
|---|---:|---|
| M9 MIDI 候选 `vmrp_libretro_qnx.so` | 306,731 B | `d2f97b76dfeb9579dfff5af9f2e888b07c4c5b99c19c2125b77f8bf788b61987` |
| M9 no-MIDI 候选 `vmrp_libretro_qnx_nomidi.so` | 274,603 B | `53f72c76a931635637408922f9d3fcd19d4be10c5cf7488a00dd298482e4d555` |
| 共享 runtime `ra136-adapt/runtime/cfunction.ext` | 332,116 B | `8f85e3cf8f0ed4a8e09eb658f9daba566989fbc06c510e4e76cd474dd275cad5` |
| M10 `br_mr_exit` fixture `fixtures/m10_mr_exit_probe_cfunction.ext` | 332,164 B | `a7685e3a2a1776af4ba7b9fdb1c0fc6aa9f3c284f5b12cbaffb89944c3ec3221` |
| `tools/m9_debug_vmrp.so`（M9 源码 `5b091896…` `-DDEBUG` 构建） | 307,335 B | `d1a3ebebbc01ada3085a0c9b8913047ab05de1793a2440585a39e4cf071fb121` |
| `gxcb_n.mrp`（host/device 一致） | 394,612 B | `0347f9ddfa564d06f331ee65d638113e873e432235139bdc348585989802ea60` |
| `wavtest_love.mrp`（M10 testroot 1） | 309,344 B | `8b5148bba2f892e341feabdb69dd3bb356347529cd2320fff186bb0fd597a5d8` |

`br_mr_exit` fixture 仅修改隔离测试根的 `cfunction.ext` 副本：在 `mr_c_function_load` 入口（`CODE_ADDRESS+8`）先调用 `mr_table[0xD8]`，校验 R0==MR_SUCCESS（0），否则执行 `udf #0`；不修改生产源码/`bridge.c`/内容/BAR。重建脚本 `tools/build_mr_exit_probe.py` 生成逐字节一致副本（`checks/mr-exit-probe-disasm.txt`）。
