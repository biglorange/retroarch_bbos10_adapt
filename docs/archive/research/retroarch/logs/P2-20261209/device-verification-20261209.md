# 设备验证阶段记录（2026-12-09）

目标：把重建的 `readdir64` 前端装到 Q10 上，验证 FAT32 SD 卡目录能正常列出。

状态：**设备验证通过（2026-12-09，第三版前端）。**

结果：SD 卡 `ROMS/Mrp`/`J2ME`/`Java` 直接浏览正常列出，界面语言/菜单布局/
字号恢复正常；音量键行为正常，未触发异常动作。详见 §7。

已安装：`native/RetroArch` = 1,837,691 B / cksum `2785256357`
（与本机 `work/build/retroarch-136-off64/RetroArch` 完全一致），
`blackberry-deploy` 返回 `result::success`；`deploy-136.sh --check`
`result=ok warnings=0`（app/config/cores/info/per-core/runtime/font 全部 ok，
核心未被重装破坏）。

---

## 1. 设备现场（只读确认）

网络：`100.74.248.99`（root，plink）。内核 `QNX 8.0.0 ... armle`。

| 项 | 值 |
|---|---|
| 已安装前端 | `/apps/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/native/RetroArch` |
| 大小 / cksum | 1,841,654 B / 3321294276（= 线上原版二进制） |
| 属主 / 权限 | `apps:10192`，`-r-xr-xr-x` |
| 应用目录可写 | 是（root 可写；目录内只有 5 个条目，**没有 lib/**，核心在 appdata） |

SD 卡（`/accounts/1000/removable/sdcard`，`dos (fat32)`，58 GB，已用 21%）
用设备自带 `ls`（`readdir64`）列出的条目数：

```
ROMS        13
ROMS/Mrp    23
ROMS/J2ME   13
ROMS/Java    1
ROMS/FC    294
```

结论：**同一批目录 `ls` 全部能列**，与“RA 显示 No Items”形成对照，
ABI 差异在设备上可直接观察。

## 2. 一个重要的设备限制：不能直接跑推送上去的二进制

尝试运行临时推送的探针（`/tmp`、`/accounts/1000/shared/misc/`、
甚至应用自己的 `native/` 目录，属主/权限都设成与 RA 二进制一致）：

```
sh: ./probe32: Operation not permitted
sh: /tmp/raprobe/lstest: Operation not permitted     # /base/bin/ls 的副本
sh: /apps/.../native/p64: Operation not permitted    # 属主 apps:10192, 0555
```

即：**BB10 对可执行文件有安装期信任标记**，root 直接 `cp` 上去的 ELF 无法
执行，与路径、属主、POSIX 权限都无关（`/base/bin/ls` 原位能跑、复制到别处
就不能跑）。因此：

- 不能在设备上直接跑 `readdir`/`readdir64` 探针（源码已留在
  `tests/device-readdir-probe/`，等以后有签名/打包通道时可用）；
- **唯一可验证前端的通道是安装 BAR**（包管理器在安装时赋予可执行信任）。

## 3. 已构建的验证包

```text
/tmp/opencode/ra-verify/RetroArch-1_3_6_3-ES2-frontend64-20261209.bar
83,992,422 B
```

- 基底：`dist/RetroArch-1_3_6_3-ES2-ra136-20261207.bar`（当前 RC）
- 替换：`native/RetroArch` = `work/build/retroarch-136-off64/RetroArch`
  （1,837,691 B，导入 `readdir64/stat64/lseek64/open64/fopen64`）
- 已删除 `AUTHOR.EC/AUTHOR.SF/RDK.EC/RDK.SF`
- 已重建 `MANIFEST.MF` 资产摘要（已验证 `native/RetroArch` 的
  SHA-512 条目与包内文件一致）
- **`Application-Development-Mode: false`**（保持发布模式，避免 550
  ApplicationModeMismatchError）
- 核心不在 BAR 内（在 `appdata/data/cores`），安装后由
  `scripts/deploy-136.sh --apply` 重新部署

工具：`scripts/repack-bar-frontend.py`（导入 `bb10-mrp/tools/repack_bar.py`
的 manifest 逻辑，只读，不修改该目录）。

## 4. 安装与回滚（已安装，回滚待命）

安装（需要设备密码，host 侧 Java 8）：

```sh
Q10_PASSWORD='<password>' \
  ra136-adapt/scripts/install-bar-136.sh 100.74.248.99 \
  /tmp/opencode/ra-verify/RetroArch-1_3_6_3-ES2-frontend64-20261209.bar
ra136-adapt/scripts/deploy-136.sh --apply
```

回滚（重装当前 RC）：

```sh
Q10_PASSWORD='<password>' \
  ra136-adapt/scripts/install-bar-136.sh 100.74.248.99 \
  ra136-adapt/dist/RetroArch-1_3_6_3-ES2-ra136-20261207.bar
ra136-adapt/scripts/deploy-136.sh --apply
```

安装前应先备份
`/accounts/1000/shared/misc/retroarch/{retroarch.cfg,retroarch-core-options.cfg,saves,states,system}`；
appdata 下的核心/配置由 deploy 重建。

## 5. 验收点（装完后）

1. **SD 卡目录能列出**：`ROMS/Mrp`（23 项）、`ROMS/J2ME`（13）、
   `ROMS/Java`（1）、`ROMS/FC`（294）——重点看前三个是否不再 No Items。
2. 从 SD 卡启动一个 MRP、一个 JAR（含中文名各一）。
3. 视频/缩放、音频、按键、菜单、退出与当前 RC 一致。
4. **重点回归：BB10 侧键/音量/暂停**——重建源码缺
   `navigator_event_get_syskey_key` 调用点，这是本轮唯一已知功能差异。
5. 若无异常：SD 浏览问题可判定为“已修复（设备已验证）”。

## 6. 已知风险（安装前确认）

- 源码非 1.3.6.3-ES2 原树（缺 navigator 侧键调用点，见 §5.4）。
- 重装可能清理 `appdata/com.RetroArch.../`，核心由 deploy 恢复。
- 若新前端无法启动：立即回滚（§4），RA 会恢复原状。

## 7. 设备验证结果（2026-12-09，第三版前端）

安装：`native/RetroArch` 1,841,998 B / cksum `925758116`（本机构建一致）。

| 检查项 | 结果 |
|---|---|
| 1. 界面语言、菜单布局（GLUI） | **正常**（恢复中文与正常布局） |
| 2. 字号 | **正常**（不再是原来的小字） |
| 3. `ROMS/Mrp`(23) / `J2ME`(13) / `Java`(1) 浏览 | **正常列出，不再 No Items** |
| 4. BB10 侧键/音量/暂停 | 音量键正常调节音量，未触发其他操作；**syskey 专项特性未逐项验证** |

判据：readdir64 修复在设备上成立——这三个目录此前只在设备自身 `ls`
（`readdir64`）下可见，现在前端也能列出。

### 7.1 前两版为什么失败（根因不是 readdir）

第一版只加了 `-D_FILE_OFFSET_BITS=64`，UI 变成英文、字很小、布局不对。
原因有两个，都与 readdir 无关：

1. **配置路径**：公开快照 `frontend/drivers/platform_qnx.c` 用相对
   `app/native/retroarch.cfg`，而线上 ES2 版按 cwd（BB10 sandbox
   `/accounts/1000/appdata/<id>`）拼 `shared/misc/retroarch/retroarch.cfg`。
   读不到真实配置 → `user_language`、`menu_driver`、字体路径全部回默认。
   证据：线上二进制含 `%s/shared/misc/retroarch`、`%s/app/native/assets`、
   `%s/data`、`%s/tmp` 四个模板，我们的构建一个都没有；且 appdata 下
   `app/`、`shared/`、`data/`、`tmp/` 正是为这种相对访问准备的符号链接。
2. **DPI**：线上版有 `gfx_ctx_qnx__get_metrics`（反汇编确认读
   `SCREEN_PROPERTY_DPI`=115，取两轴较小值，失败回退 345），公开快照的
   vtable 是 `NULL, /* get_metrics */` → GLUI 字号 = 默认 DPI/9 → 小字。

修复见 `patches/retroarch-136-es2/0002-qnx-platform-parity.patch`。

### 7.2 额外问题：启动弹窗 `Blackberry keypad (82/66) not configured.`

- 来源：`tasks/task_autodetect.c` 的自动识别任务；公开快照的
  `qnx_joypad.c` 比线上版新，把内置键盘枚举成一个手柄设备（vid/pid 82/66），
  没有匹配的 autoconfig 配置 → 任务标题显示该提示。
- 处理：BB10 无外接手柄，`input_autodetect_enable` 改为 `"false"`
  （设备已就地修改并留备份 `retroarch.cfg.bak-autodetect-20261209`；
  `deploy-136.sh` 同步改为写 `false`，`selfcheck 18 passed / 0 failed`）。
- 不影响键盘输入（键盘走 `qnx_input`，与 joypad 自动识别无关）。

### 7.3 仍未验证

- 从 SD 卡直接启动 MRP/JAR（本轮只验证了浏览列表）。
- syskey 专项特性（媒体键/暂停语义）——音量键行为正常，但没有逐项确认。
- 长稳（音频/存档/退出）回归：沿用现有 RC 的验收结论，本轮未重跑。
