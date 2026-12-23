# P2 Round A/B 最终回归清单

日期：2026-12-07
基线：Java RMS PASS、MRP 存档 PASS、VMRP/nano 音频 PASS、双向切换 PASS。

## Round A：存档与生命周期

- [ ] A1 MRP `xingchenbian.mrp` 启动正常
- [ ] A2 MRP 主动保存 → 完全退出 RA → 冷启动 → 主动读取，进度一致
- [ ] A3 MRP 主界面/游戏内 MIDI BGM 正常
- [ ] A4 切到无 BGM 场景：旧 BGM 约 1 秒内停止，无持续残留
- [ ] A5 MRP 退出：黑屏后左 Shift → Close Content 可退出，不杀 RA
- [ ] A6 Java《星辰变》启动正常
- [ ] A7 Java 保存 → 完全退出 RA → 冷启动 → 读取，进度一致
- [ ] A8 Java 退出正常回 RA 界面

## Round B：音频与跨运行时稳定性

- [ ] B1 nano 音频正常
- [ ] B2 nano 退出无音频残留
- [ ] B3 nano 再次进入音频恢复
- [ ] B4 VMRP 音频正常
- [ ] B5 VMRP → nano：无残留、无崩溃
- [ ] B6 nano → VMRP：无残留、无崩溃
- [ ] B7 VMRP guest exit 不杀 RA、不唤起语音助手
- [ ] B8 至少连续 3 轮切换，无崩溃/无残留

## 通过标准

- 存档数据跨 RA 重启一致
- 两核心可启动/退出；MRP 允许已知黑屏退出方式
- 音频启动、停止、恢复正常
- 双向切换正常
- 无 RA 进程退出/异常崩溃
- 无新增权限错误/存档损坏

## 失败即停

- 存档损坏或读取失败
- RA 被杀/崩溃/唤起语音助手
- 音频无法恢复或持续残留
- 权限错误重新出现

## 记录

测试完成后填写：

```text
Round A: PASS / FAIL
Round B: PASS / FAIL
MRP-AUDIO-001: 约 ___ 秒
MRP-EXIT-001: 黑屏 + Shift 菜单可退出
JAVA-TIME-001: N/A（独立问题）
```
