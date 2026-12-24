# RetroArch 1.3.6.3-ES2 for BlackBerry 10 / Q10 — Release Notes

> **历史归档说明（2026-12-24 文档治理）**：本文件由原根目录 `RELEASE-NOTES-1.3.6.3-ES2.md`（blob `09c0b277f6b4b2d4d1a80e922fab22385958d365`）迁移，保留 2026-12-07/10 冻结 RC 制品的用户版发布说明原文。它不是当前 M11 正式 BAR 的发布说明；当前状态与正式 BAR 信息见根 [`PROJECT-STATE.md`](../../../PROJECT-STATE.md)。原文中的 `PROJECT-STATE.md` 等路径指迁移前的根文档历史记录。

---


> 注（2026-12-22 审计）：本文件是 2026-12-10 冻结 RC 制品的用户版发布说明，RC BAR 身份与“本次发布不包含 LFS64”的范围保持不变。当前 RetroArch 正式源码/生产基线已集成 LFS64 并由用户确认通过（见根 `PROJECT-STATE.md` 1.1 与第 4 节）；不得据此声称本历史 RC BAR 自动包含 LFS64。

适用：本仓库当前的 RC 制品 `RetroArch-1_3_6_3-ES2-ra136-20261207.bar`
（`73a063e79286b79d2c7b430ec2b296126a328afb5a377124a06098221f3730c3`）。
设备基线：Q10，BB10 OS 10.3.3.3216。

## 1. 这是什么

BB10/Q10 上的 RetroArch 前端（`com.RetroArch…3ISxas`，版本 1.3.6.3）打包，含
VMRP（MRP）与 nano_j2me（J2ME/Java）核心。本版本保持 2017 年发布时的前端二进制
（实装 ELF `82571bfd2157c3d3f09a02b77d8fe139e7dc4894bed3112260c5cf0381ced94c`，
1,841,654 B）。

## 2. 已验证可用

- 启动、菜单（GLUI）、正常退出；
- 核心列表与加载（设备上共 20 个核心）；
- MRP 与 Java 内容运行，音频输出；
- 存档读取（游戏内存档）；
- 应用重启与整机重启后再次启动。

## 3. 已知限制

1. **FAT32 深层目录可能显示为空（No Items）**

   该前端使用 32 位文件偏移。FAT32 目录项在条目很多时 cookie 会超过 2^31，
   `readdir` 以 `EOVERFLOW` 结束，文件浏览器因此可能列出空目录。机制已在本地
   FUSE 复现。此问题属于该前端构建的既有行为；修复版（`readdir64`）仅作为
   未发布实验存在，**不包含在本次发布中**。

2. **个别 MRP 内容会立即退出**

   在参考构建的设备测试中，`007_James_Bond.mrp` 加载后立即退出（手动选核心或
   自动探测均可复现），无崩溃转储、无 EGL 错误，原因尚未定位。其他已测试的 MRP
   与 Java 内容正常。该现象未在 RC 二进制上重新测试，因此不应表述为“原版已确认
   的缺陷”。

3. **Java 内容的两项观察（未归因）**

   - 字体清晰度低于独立 1.0.2 版本；
   - 首次进入时 BGM 无声，静音开关一次后恢复。

   两项均与 `off_t`/`readdir64` 无已证实的因果关系，列为此版本的观察项。

## 4. 用户数据与备份

- 配置与存档位于 `/accounts/1000/shared/misc/retroarch`：
  `retroarch.cfg`、`saves/`、`system/vmrp/`、`states/`、`content/` 等。
- 升级/重装 BAR 不会覆盖该目录；更换前端或做实验前建议备份该目录。
- 本次发布前已做完整备份（`ra-backup-20261210.tar.gz`，820 MB，
  sha256 `78e00fa21e12748008c94cd27f2a0fa72b495ad6d96b06e3355aff39a9c80e75`）。

## 5. 回滚

重装同一 RC BAR 即可回到本版本（`Application-Id` 相同，属应用更新）。
配置与存档不在 BAR 内，不受影响。

## 6. 本次发布不包含

- `readdir64` / LFS64 实验构建（标记 `EXPERIMENTAL-LFS64-NOT-RELEASE`）；
- 任何“复现 2017 原版源码”或“二进制等价”的声称；
- 服务端/核心二进制替换（核心保持已验收的 RC 制品）。

## 7. 支持提示

- 遇到 FAT32 目录为空：先把内容放到设备内部存储，或等待后续实验版本转为正式版本。
- 遇到个别内容闪退：记录内容名、加载方式与是否有声画，便于单独定位。
- 需要更详细的技术证据：见 `PROJECT-STATE.md` 与 `docs/archive/research/retroarch/logs/`。
