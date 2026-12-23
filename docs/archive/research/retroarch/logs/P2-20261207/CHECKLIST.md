# P2 回归清单（Q10 / RetroArch 1.3.6.3-ES2）

日期：2026-12-07
基线状态：`baseline-state.txt`
测试前日志：`baseline-slog.txt`
实时日志：`live-slog.txt`（测试期间持续抓取）

## 0. 已确认前置

- [x] Java《星辰变》540×720 + 左右黑边，不再铺满全屏
- [x] `input_probe` core/info/per-core/内容/历史记录已从设备删除
- [x] 本地探针源码和 CSV 保留：`work/src/input_probe/results-20261207.csv`
- [x] `nano_j2me_letterbox = "enabled"` 只有 1 份，重复 deploy 不追加
- [x] `load_dummy_on_core_shutdown = "true"`
- [x] `NJ_LIBRETRO_NO_SHUTDOWN=OFF`
- [x] `config_save_on_exit = "true"`

## 1. 第一轮：nano 生命周期 / SHUTDOWN

1. 冷启动 RetroArch。
2. 加载 nano 核心 + 一个 Java 游戏，运行至少 3 分钟。
3. 用**游戏自身的退出/结束流程**结束 MIDlet（不要用强制杀进程）。
4. 观察：
   - [ ] RetroArch 前端仍存活，没有回桌面/闪退/语音助手
   - [ ] 没有卡死、黑屏无法操作
   - [ ] 可以再次加载同一个核心和游戏
   - [ ] 第二次运行 1 分钟后再次正常结束
5. 再加载 VMRP 或 FC 核心，确认第一个核心退出没有影响后续核心。

失败即停：RA 退出、崩溃、语音助手、核心无法再次加载、dummy core 接管失败。

## 2. 第二轮：Java RMS / MRP 存档

### Java RMS

1. 启动一个会写 RMS 的 Java 游戏/测试程序。
2. 创建并写入测试数据（例如 `P2-RMS-TEST-001`）。
3. 正常关闭 Java 程序，再退出 RetroArch。
4. 重新启动 RetroArch，重新进入该 Java 程序。
5. 读取数据，确认内容/长度一致；再测试删除。

### MRP 存档

1. 启动一个能存档的 MRP 游戏。
2. 修改并保存游戏内数据。
3. 通过游戏自身退出流程关闭，再退出 RetroArch。
4. 重启 RetroArch，重新进入游戏，确认存档恢复。
5. 再重复一次 RetroArch 退出/重启，确认数据仍在。

失败即停：RMS/MRP 数据丢失、写入失败、重启后读不到存档。

## 3. 第三轮：音频 / MIDI

### 音频

1. 启动有声音的游戏，连续运行 3 分钟。
2. 退出游戏，确认没有残留声音/爆音。
3. 再次加载核心，确认音频恢复。
4. 切换到另一个核心重复一次。

### MIDI

- 如果当前构建/内容没有 MIDI 能力：记录为 `N/A`，不能记为通过。
- 如果有 MIDI 内容：验证初始化、Note On/Off、停止后无挂起音符、核心关闭后资源释放、再次初始化。

## 4. Round A / Round B

- Round A：按上面顺序完整跑一遍，保留日志。
- Round B：不清除 Round A 的存档/RMS/MRP 数据，不重装测试内容，完整重复一遍。
- 两轮都通过才算 P2 通过。

## 5. 判定

PASS：
- 两个核心都能加载、运行、退出、再次加载
- nano SHUTDOWN 不导致前端退出
- RMS/MRP 跨前端重启保留
- 音频退出后无残留、再次加载可恢复
- MIDI 通过或明确 N/A
- 日志无未解释的 crash/assert

FAIL：
- SHUTDOWN 导致前端退出/崩溃/语音助手
- dummy core 接管失败
- 核心无法重复加载
- RMS/MRP 数据丢失
- 音频无法恢复
- 有无法解释的 native crash

## 6. 打包前

- [ ] 最终包配置与实测配置一致
- [ ] 没有 `input_probe` 或调试内容
- [ ] 没有开发机路径/临时配置
- [ ] nano/VMRP 核心 cksum 与实测一致
- [ ] 包内 config/core/info/assets 权限正确
- [ ] 记录安装包 SHA256
- [ ] 归档日志和结果
