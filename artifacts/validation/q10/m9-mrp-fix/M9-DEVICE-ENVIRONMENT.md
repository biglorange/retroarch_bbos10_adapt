# M9 — Q10 设备与测试环境

日期：2026-12-23（HKT）
设备：BlackBerry Q10 `BLACKBERRY-3959`
系统：QNX 8.0.0（`MSM8960_V3.2.1.1_F_R084_Rev:12 armle`），OS `10.3.3.3216`
访问：SSH root key `q10-root/keys/id_rsa.ppk`，host key `SHA256:OiFtjdurVikFuGGihdplNqdJhjxvKFQSNNigSVB0szU`

## 1. 连接与基本状态

- 初始连接地址 LAN `192.168.123.108`；约 08:40 HKT 设备一度离线（ARP/ICMP/SSH 不可达）。
- 用户提供设备当前 Tailscale 地址 `100.74.248.99` 后恢复；同一 hostname/host key/设备身份确认。后续测试、日志抓取、BAR 尝试和清理均通过 `100.74.248.99`。
- 测试前无 RetroArch / Java / MRP / M9 测试进程；屏幕状态为 `screenLocked`，按既有流程向 `/pps/system/navigator/control` 发送 `msg::requestDeviceUnlock` 解锁后测试；测试结束回到正常 `screenLocked`/idle。未持久修改锁屏/系统配置。
- 已安装正式应用保持不变：`/apps/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/native/RetroArch`，1,841,654 B，cksum `3321294276 1841654`。
- 设备现有 BAR 保持不变：`/accounts/1000/shared/downloads/RetroArch-1_3_6_3-ES2-ra136-20261207.bar`，83,994,399 B，cksum `3095863513 83994399`。
- 设备 appdata 原有应用无 `com.RetroArch.m9test`；BAR 安装尝试未创建该应用目录（测试前/后均 `ABSENT`）。

## 2. 隔离测试根与执行方式

- 测试根（唯一 M9 设备写入目录）：
  `/accounts/1000/appdata/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/data/m9-mrp-fix-20261223-083737`
- 测试结束于 09:46 HKT 仅删除该目录，`CLEANED_RC=0`，随后确认 `testroot=ABSENT`；无 M9/RetroArch/vmrp 进程残留。
- `appdata`/tmp 路径下 root 直接执行受限；测试工具通过 QNX `on -u "101921000:10192,1000,1001,10193,411"` 以应用 UID/GID 执行，与 M8 一致。未覆盖已安装应用/核心/用户配置。
- 测试根内包含候选核、测试工具、只读内容副本（`gxcb_n.mrp`、`wavtest_love.mrp`、`wavtest_mixed1.mrp`、`wavtest_mixed2.mrp`、`wavtest_mahjong.mrp`）、合成 MIDI 夹具、隔离 `saves/`/`data/`/`shared/` 及日志；全部在测试结束删除（证据已复制到主机）。
- 屏幕输入：`m9_mrp_probe` 通过 libretro `input_state` 注入脚本（`seq_exit_probe.txt`），不依赖触摸释放路径；未进行触摸/屏幕事件注入，不触碰 M8 已知的 touch release 边界。

## 3. 候选核与设备侧校验

候选 SHA256 从主机上传后在设备上以 `m9_sha256` 实测，与主机文件完全一致（`q10/logs/device-candidate-sha256.txt`）：

| 候选 | 设备实测 SHA256 |
|---|---|
| MIDI | `d2f97b76dfeb9579dfff5af9f2e888b07c4c5b99c19c2125b77f8bf788b61987` |
| no-MIDI | `53f72c76a931635637408922f9d3fcd19d4be10c5cf7488a00dd298482e4d555` |

设备侧 SHA 工具 `m9_sha256` 由主机交叉编译上传，避免设备缺少 `sha256sum`；未修改设备系统工具。

## 4. 合成 MIDI 夹具

- `fixtures/m9_test_midi.mid`：181 B，SHA256 `9b5572963060ec81181031e7709e7e6806e25f8b0ccb3e408b43337085b827f7`。
- `m9_midi_probe.log` 记录 `format=0 tracks=1 division=480 events=34 note_on=16 note_off=16 score_ms=4500.0`；仅作为安全测试输入，未修改任何用户 ROM/内容。

## 5. BAR 尝试环境与凭据处理

- 主机使用 Java 8 + BBNDK `BarDeploy.jar`（TLSv1 legacy security properties）与 `SafeDeploy.java`；后者只从环境变量 `Q10_PASSWORD` 读取一次密码，通过反射注入 `Deploy.password` 并强制内存 cookie store，不写 `~/.deployData`、不把密码放入 argv/文件/日志。
- 仅记录 `M9_DEPLOY_PASSWORD_ENV=supplied`；测试后主机 `/home/orange/.deployData` 大小/mtime/SHA256 与测试前一致（30 B，SHA256 `ce673593b59acb5cc0425a5b99bf6bd4cfe6ac238257af4822d32a3716ebacaa`）。
- BAR 尝试结果详见 `M9-BAR-AUTH-DIAGNOSIS.md`：认证通过，但设备未处于 Development Mode，安装未执行且未重试；设备 app/用户数据无变化。

## 6. 设备完整性摘要

- 预/后 manifest 各 484 行；378 个 cksum 行逐项一致；diff 仅日期、CONTENT 段 shell 错误路径前缀、存储占用统计，以及无用户数据变化（详见 `M9-POST-TEST-INTEGRITY.md` 与 `checks/manifest-verification.txt`）。
- 设备存储测试后 5.8G used / 7.3G avail（测试前 5.7G / 7.4G，接近测量/临时目录变化范围）；测试根已删除。
