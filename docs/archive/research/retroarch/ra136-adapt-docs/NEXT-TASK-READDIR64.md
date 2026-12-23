# 新任务初始提示词 — FAT32 32 位 readdir

把下面整段作为新会话的第一条消息：

---

先读仓库根目录的 `TASK_STATE.md`，不要重新探索已完成阶段。当前音频专项已归档
（`ra136-adapt/logs/P2-20261208/audio-investigation-archive.md`），不要再继续
KI-JAVA-001/002。

## 任务

解决 BB10/Q10 上 FAT32 SD 卡的 **32 位 `readdir`** 问题：RetroArch 1.3.6.3-ES2
前端（以及必要时 VMRP / nano_j2me 核心）导入 32 位 ABI 的 `readdir`，SD 卡上
`ROMS/Mrp`、`ROMS/J2ME`、`ROMS/Java` 的子项 inode/offset 超出 32 位表示范围时，
文件浏览器只显示 “No Items”。当前只是把内容迁到 qnx6
`/accounts/1000/shared/misc/retroarch/content/` 规避，长期方案是用
`_FILE_OFFSET_BITS=64` / `readdir64` 重新编译前端（必要时核心）。

目标：**先在服务器上完成可复现的修复与验证，闭环后再提醒用户**；不要在未验证时
汇报“已解决”。不能解决时询问 ChatGPT，可多轮对话；把每轮结论和失败原因记录到
`ra136-adapt/logs/`。

## 先读

- `TASK_STATE.md`
- `ra136-adapt/KNOWN-ISSUES.md` 第 1 节（readdir）
- `ra136-adapt/BAR-PACKAGING.md` 第 7 节（FAT32 / 32 位 readdir）
- `CHINESE-PATH-FIX.md` 第 2、8 节（前端源码证据、readdir64）
- `PHASE2-PLAN.md` 第 3 节（FAT32 暂缓）
- `ra136-adapt/source-inventory.md`（源码边界）
- `ra136-adapt/scripts/deploy-136.sh`、`bb10-mrp/tools/build_cycle.sh`、`selfcheck.sh`

## 第一步：确认前端源码

仓库里目前只有 1.3.6.3-ES2 的二进制/BAR 和源码片段，**没有完整前端源码树**。
先确认服务器上是否已有：

1. 在仓库、`$HOME`、下载缓存、git 目录中搜索 RetroArch 1.3.6 /
   ShiftyAxel 1.3.6.3-ES2 源码；
2. 找到后记录版本、commit、来源和构建方式；
3. 若确实没有，先不要盲目下载大源码：向用户说明需要哪个仓库/版本，或询问
   ChatGPT 获取可靠来源；得到明确来源后再取。

不要修改 `bb10-mrp/` 或 `bb10-nanocoat/`；需要改前端时复制到
`ra136-adapt/work/src/` 或独立构建目录。

## 实现要求

- 在隔离构建目录启用 64 位文件偏移：
  `-D_FILE_OFFSET_BITS=64`，按 QNX 需要补 `-D__OFF_BITS__=64`；
- 目标：前端目录遍历使用 `readdir64`，相关 `stat`/`lseek`/`fopen` 使用 64 位
  ABI；核心若也导入 32 位 `readdir`，按同样方式评估/重建；
- 保留 libretro API / ABI 兼容性，不随意改其他编译参数；
- 不重建发布 BAR、不安装、不写设备，除非用户明确授权；默认只做服务端构建与
  验证，准备部署/回滚方案。

## 验证要求（必须在服务端闭环）

至少完成：

1. **静态 ABI 检查**：对构建产物用 `readelf -s` / `nm -D` / `objdump` 确认
   `readdir64`、`stat64`、`lseek64` 等符号替代了 32 位版本；记录前后对比。
2. **行为复现**：设计一个可重复的 FAT32/大 offset 目录测试（合成 FAT32 镜像、
   大 inode/offset，或等价 host 测试），证明 32 位构建会漏项、64 位构建能列出。
3. **回归检查**：前端/核心构建通过；libretro API 版本、依赖库、关键配置不变；
   如有输出层脚本改动，跑 `bb10-mrp/tools/selfcheck.sh`，`fail=0`。
4. **设备验证**：若必须上设备，先给出最小安装/回滚步骤并等待用户显式授权；
   未获授权前只能写“待设备验证”，不能写“已解决”。

## 交付物

- 源码补丁/构建参数 diff；
- 构建产物与验证日志（写 `/tmp`，只回错误行和尾部）；
- ABI 前后对比、行为复现结果、回归结果；
- 更新 `KNOWN-ISSUES.md`、`TASK_STATE.md`、`logs/INDEX.md` 和新增证据文件；
- git commit（不要提交 `bb10-mrp/dist/` 陈旧二进制）；
- 最终一页总结：已验证什么、未验证什么、风险、部署/回滚步骤。

## 授权与边界

- 当前项目目录和 `/tmp` 下的文件操作默认授权；
- 设备写入、`deploy-136.sh --apply`、BAR 安装、核心替换仍需用户显式授权；
- 不修改 `bb10-mrp/` / `bb10-nanocoat/` 原目录；不改 VMRP 退出修复；
- 上下文预算：普通 50–100k，模块级 ≤ 150k；超限先写状态再新开。

如果卡住：先用最小证据问 ChatGPT（源码来源、QNX 64 位 ABI、FAT32 复现方法），
可多轮；把每轮问题和结论记录到证据文件，不要重复无效尝试。
