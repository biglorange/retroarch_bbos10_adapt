# FAT32 32 位 readdir — 一页总结（2026-12-09）

## 已完成（服务端 PASS → 设备 PASS）

1. **定位到可用前端源码**：`ShiftyAxel/RetroArch@f6ebcebf`（1.3.6.3-ES2 的
   最近公开快照），并用线上二进制 `.GCC.command.line` 段还原了**原始构建命令**
   （单 TU `griffin/griffin.c`、gcc 4.6.3、`-O2 -fPIE -mcpu=cortex-a9 -mfpu=neon`）。
   确切的 1.3.6.3-ES2 树未公开：线上二进制多出 BB10 navigator 硬件键
   （`navigator_event_get_syskey_key`），公开仓库任何分支都没有。
2. **修复 = 一个编译参数**：`-D_FILE_OFFSET_BITS=64`
   （QNX 由它推导 `__OFF_BITS__=64`；`readdir/stat/lseek/open/fopen` 在头文件里
   别名到 `*64`）。不需要手写 `-D__OFF_BITS__=64`。
3. **ABI 验证**：off32 vs off64 前端导入符号只变 5 个
   （`readdir→readdir64`、`stat→stat64`、`lseek→lseek64`、`open→open64`、
   `fopen→fopen64`），导出符号 25 个与 `DT_NEEDED` 13 个完全不变。
   目标侧反汇编同样确认：`off_t` 4→8 字节，标准名全部走 `*64`。
4. **行为复现**：FUSE 目录把 `d_off` 设到 2³³ 以上 —— 32 位 ABI 只返回
   `.`/`..` 并 `EOVERFLOW`（= 设备 “No Items”），
   `-m32 -D_FILE_OFFSET_BITS=64` 与 `-m64` 都能列出全部 8 项。control 组三者一致。
5. **核心评估**：VMRP 与 nano_j2me 都导入 32 位 `readdir`；两者用同一 flag
   重建成功，ABI 差异仅 off_t 家族。**本轮不部署核心**。
6. **未触碰**：`bb10-mrp/`、`bb10-nanocoat/`、发布 BAR、设备、`deploy-136.sh`。

## 未验证

- ~~真实设备 + 真实 FAT32 SD 卡上的浏览行为~~ → **已通过（2026-12-09）**：
  第三版前端（cksum `925758116`）在 Q10 上直接列出
  `ROMS/Mrp` 23 / `J2ME` 13 / `Java` 1，语言/GLUI/字号正常。
  见 `device-verification-20261209.md`。
- `fs-dos.so` 在 FAT32 上 `d_offset` 的具体编码（libc `EOVERFLOW` 机制有 QNX
  官方文档支持，但“这批目录为什么溢出”需设备侧实测 64 位 `d_offset`）。
  用户补充：这三个目录是**通过命令直接写进 SD 卡**的（后写入），与
  “簇落在 2 GiB 之后”一致；证据文档 §5.1 给出 4 个可证伪预测（P1–P4）。
- 64 位 off_t 对视频/输入/音频驱动无副作用（需实机）。
- §7 风险：当前源码缺 BB10 navigator 侧键事件（`libbps` API）的调用点。

## 风险

| 风险 | 影响 | 处置 |
|---|---|---|
| 源码非原始 1.3.6.3-ES2 | 少一条 BB10 系统侧键事件（`libbps` 的 `navigator_event_get_syskey_key`）调用点 | 上设备前确认侧键/音量/暂停，或补回调用点 |
| 未上设备 | 不能宣称“已解决” | 状态保持“服务端 PASS / 设备待验证” |
| `fs-dos.so` 的 `d_offset` 编码未证实 | 失效“为什么”缺最后一环 | 设备侧跑最小探针，实测失败目录的 64 位 `d_offset`/`d_ino` |
| 核心重建未功能回归 | nano RecordStore 枚举等 | 本轮不部署核心 |
| 全局 off_t 变宽 | 与系统库交互面 | 符号表显示只影响 libc 入口；设备回归确认 |

## 部署/回滚

- 部署（需显式授权）：`scripts/build-retroarch-136.sh off64` 产物替换现有
  RC BAR 中的 `native/RetroArch`，重新签名安装。**重建 BAR 本身也是未授权动作。**
- 回滚：重装
  `dist/RetroArch-1_3_6_3-ES2-ra136-20261207.bar`
  （SHA256 `73a063e7…3730c3`）；本轮不改配置，无需回滚 cfg。

## 复现

```sh
cd ra136-adapt
scripts/build-retroarch-136.sh both
scripts/check-offbits-abi.sh work/build/retroarch-136-off32/RetroArch \
                             work/build/retroarch-136-off64/RetroArch
tests/offbits-fuse/probe-offbits-abigen.sh
tests/offbits-fuse/run-offbits-test.sh
scripts/build-cores-off64.sh both
```

详细证据：`logs/P2-20261209/FAT32-READDIR64-EVIDENCE.md`
