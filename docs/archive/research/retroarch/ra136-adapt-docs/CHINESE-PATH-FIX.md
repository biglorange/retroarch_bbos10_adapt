# 1.3.6.3-ES2 中文文件名：全链路分析与补丁

日期：2026-12-06
目标：RetroArch 1.3.6.3-ES2（BB10/QNX ARMv7le）+ VMRP(MRP) + nano_j2me(J2ME)

## 1. 结论先行

1. RetroArch 1.3.6 前端本身不再破坏路径：`game->path` 以原始字节传入核心，
   `need_fullpath=false` 时仍同时提供 `path` 与内存数据（`tasks/task_content.c`）。
   中文路径问题不需要改前端，也不需要重打前端 BAR。
2. 新的中文路径断点不在 fopen，而在 **VMRP 内部**：
   Mythroad 运行时把“应用名/内部路径”一律当作 GB2312/GBK，再自行转成 UTF-8
   （`mythroad/dsm.c::get_filename()`，`FLAG_USE_UTF8_FS`）。
   核心若把 RetroArch 给的 UTF-8 文件名原样传给 `startVmrp()`，会被二次转码，
   文件打不开。1.0.2 前端 `toAscii()` 恰好把文件名变成 ASCII，掩盖了这个问题。
3. nano_j2me 的加载路径 `fopen(info->path)` 是字节透明的，UTF-8/GBK 名都能打开；
   真正的问题是保存目录 stem 把所有非 ASCII 字节折叠成 `_`，最终所有中文 JAR
   共用 `<save>/nano_j2me/game/`，会串档。

## 2. 前端源码证据（RetroArch 1.3.6 / ShiftyAxel 1.3.6.3 同源）

```c
/* tasks/task_content.c: 512-535 */
info[i].path = NULL;
if (!string_is_empty(path))
   info[i].path = path;                 /* 原样字节，无编码转换 */
if (!need_fullpath && !string_is_empty(path)) {
   load_content_into_memory(i, path, (void**)&info[i].data, &len);
   info[i].size = len;                  /* 同时给 data 和 path */
}
core_load_game(&load_info);
```

- 文件列表来自 `libretro-common/lists/dir_list.c` 的 `readdir()->d_name` 原始字节。
- QNX6/QNX7 文件系统按字节保存文件名，UTF-8 名 `fopen()` 直接可用。
- ZIP 内层名同样按原始字节解包；内层 GBK 名在 QNX 上仍是合法字节序列。

因此前端侧无需 `toUtf8()` 之类的补丁。

## 3. VMRP 补丁

文件：`work/src/vmrp-miyooflip/frontends/libretro/libretro.c`

新增 `ascii_id_hash()` / `ascii_name_is_safe()` / `make_app_name()`，并在
`retro_load_game()` 中用它生成 Mythroad 应用名：

- `game->path` 的 basename 是纯 ASCII（且不以 `*`、`%`、`#` 开头、长度合适）：
  完全沿用原名，现有游戏行为不变。
- 含非 ASCII（UTF-8 中文名，或 SD 卡上的 GBK 名）：
  映射为 `game_<FNV1a32>.mrp`（保留原 ASCII 扩展名）。
  - 运行时文件 `<runtime>/<name>`、`<runtime>/mythroad/<name>` 与
    `startVmrp(<name>, ...)` 使用同一个 ASCII 名；
  - Mythroad 的 GBK→UTF-8 转换对纯 ASCII 是恒等变换，不再二次转码；
  - hash 只依赖原始文件名，重启后应用 ID 与存档位置稳定。
- 文件名过长（≥512）同样走 hash，避免截断碰撞。

不引入 iconv/码表，`.so` 依赖保持 `libsocket.so.3`、`libm.so.2`、`libc.so.3`。

## 4. nano_j2me 补丁

文件：`work/src/nano-j2me-src/src/port/libretro/nj_port_libretro.c`

1. `lr_stem_from_path()`：
   - 合法 UTF-8：保留多字节序列，仅对 ASCII 沿用原来的小写/非法字符替换规则；
     中文 JAR 得到可读且唯一的保存目录（如 `<save>/nano_j2me/游戏名/`）。
   - 非法 UTF-8（视为 GBK 遗留名）：使用 `gbk_<FNV1a32>` 稳定 ASCII 名，
     避免全部落到 `game` 目录、互相覆盖存档。
   - 纯 ASCII 名字的输出与旧实现逐字节一致，现有存档目录不变。
2. `lr_load_font()`：在原有 `<system>/nano_j2me/font.ttf|font.ttc` 之后增加
   `<system>/FZPingXYSJW.TTF`、`<system>/assets/fonts/FZPingXYSJW.TTF` 以及
   `GET_CORE_ASSETS_DIRECTORY` 下的字体搜索。1.3.6 自带的中文字体因此可直接
   被 J2ME 使用；部署脚本同时把它复制为 `<system>/nano_j2me/font.ttf`。

保存目录迁移说明：旧实现下所有中文 JAR 的 RMS/FileConnection 数据都在
`<save>/nano_j2me/game/`。新实现为每个中文 JAR 生成独立目录，首次升级后需要
手动把旧 `game/` 内容移动到新目录（或接受旧存档不再自动命中）。

## 5. 系统目录 / 字体部署

VMRP 需要 `<system>/cfunction.ext` 与 `<system>/mythroad/`；核心会复制到
`<save>/vmrp/` 作为可写运行时。1.3.6 的 `system_directory` 默认按
`config/retroarch-1.3.6.cfg` 为：

```text
/accounts/1000/shared/misc/retroarch/system
```

`scripts/deploy-136.sh --apply` 已扩展为：

- 备份旧 config / 旧 VMRP / 旧 system runtime；
- 安装新核心与 info；
- 上传 `runtime/cfunction.ext`、`runtime/mythroad/` 到 system 目录；
- 把 `data/assets/fonts/FZPingXYSJW.TTF` 复制为 `<system>/nano_j2me/font.ttf`；
- `--restore` 同时恢复 system runtime。

## 6. 真机验证矩阵

| 场景 | 期望 |
|---|---|
| 中文名 `.mrp`（UTF-8） | 加载成功；日志出现 `mapped to ASCII id 'game_xxxxxxxx.mrp'` |
| 中文名 `.mrp`（GBK 名） | 同上；不同游戏得到不同 id |
| ASCII `.mrp` | 行为与旧核心完全一致，文件名不变 |
| 中文名 `.jar`（UTF-8） | 加载成功；`<save>/nano_j2me/<中文名>/` 创建成功 |
| 中文名 `.jar`（GBK 名） | 加载成功；`<save>/nano_j2me/gbk_xxxxxxxx/` |
| 两个不同中文 JAR | 保存目录不同，RMS 不串档 |
| J2ME 中文文本 | 使用 `FZPingXYSJW.TTF`，不是豆腐块 |
| 中文目录 + ZIP 外层/内层 | 1.3.6 文件浏览器可列出、可加载 |
| 中文名存档/读档/截图 | 前端路径正常（1.3.6 原生 UTF-8） |

## 7. 已知限制

- 非 ASCII MRP 的 Mythroad `PackName` 变为 `game_<hash>.mrp`；若某个 MRP 自制
  游戏把 PackName 当显示名，会看到该 ASCII 名。普通商业 MRP 不使用该字段。
- GBK 文件名在 RetroArch 日志/菜单中可能显示为乱码（前端按 UTF-8 解释），
  但不影响打开和运行。
- 1.3.6 前端没有源码改动；本目录只改两个核心。

## 8. 追加根因：FAT32 + 32 位 `readdir`（2026-12-07）

在 Q10 上进一步定位到文件浏览器“目录为空”的独立根因：

- SD 卡挂载为 `dos (fat32)`；内部存储为 `qnx6`。
- `ntoarm-readelf` 显示：
  - `native/RetroArch` 与两个核心都导入 `readdir`（32 位 ABI）；
  - 系统 `/base/bin/ls` 导入 `readdir64`。
- 应用进程内 `opendir("/accounts/1000/removable/sdcard/ROMS/Mrp")` 成功，
  `access(R_OK/X_OK)` 均通过，但 `readdir` 只返回 `.`/`..`；
  `ROMS/FC` 与 `ROMS` 能返回真实条目；qnx6 的
  `/accounts/1000/shared/misc/retroarch` 也能正常返回条目。
- FAT32 上部分目录（Mrp/J2ME/Java，inode 约 247k–260k）的子项
  inode/offset 超出 32 位 `readdir` ABI，dosfs 返回空/EOD；`readdir64` 正常。

结论：这不是核心补丁或扩展名过滤能解决的，必须在**前端侧**使用
`readdir64`，或把 ROM 放到 qnx6。当前采用的立即修复：

```text
/accounts/1000/shared/misc/retroarch/content/Mrp
/accounts/1000/shared/misc/retroarch/content/J2ME
/accounts/1000/shared/misc/retroarch/content/Java
```

配置：

```ini
menu_navigation_browser_filter_supported_extensions_enable = "false"
rgui_browser_directory = "/accounts/1000/shared/misc/retroarch/content"
savefile_directory = "/accounts/1000/shared/misc/retroarch/saves"
savestate_directory = "/accounts/1000/shared/misc/retroarch/states"
screenshot_directory = "/accounts/1000/shared/misc/retroarch/screenshots"
```

真机验证结果（2026-12-07）：

- `/accounts/1000/shared/misc/retroarch/content/Mrp` 文件正常列出；
- `gxcb_n.mrp` 启动成功；
- `中文测试.mrp` 启动成功，VMRP 日志中的 `retro_load_game` 收到 UTF-8
  中文路径，运行时生成 `game_7b08fe38.mrp`（ASCII 稳定 id）；
- `中文测试.jar` 启动成功，nano 收到 UTF-8 中文路径；
- 保存/状态/截图目录已指向 qnx6 可写目录，避免
  `system/nano_j2me` 不可写导致存档目录创建失败。

FC 等本来就正常的 SD 目录可以继续保留在 SD 卡。彻底修复 SD 浏览需要
用 `_FILE_OFFSET_BITS=64` / `readdir64` 重新编译 RetroArch 1.3.6 前端。

2026-12-09 补充：该重建已在服务端完成并通过验证——只需
`-D_FILE_OFFSET_BITS=64`（QNX 由 `sys/platform.h` 推导 `__OFF_BITS__=64`，
`readdir/stat/lseek/open/fopen` 自动别名到 `*64`）；前端导入符号由 5 个 32 位
入口整体切到 `*64`，导出符号与依赖库不变；FUSE 大 `d_off` 目录上 32 位构建
只返回 `.`/`..` 并 `EOVERFLOW`，64 位构建正常列出。见
`logs/P2-20261209/FAT32-READDIR64-EVIDENCE.md`，脚本
`scripts/build-retroarch-136.sh` / `scripts/check-offbits-abi.sh`，
测试 `tests/offbits-fuse/`。设备验证仍待授权。

## 9. 1.3.6 BB10 的真实 UI 配置路径（2026-12-07 追加）

之前误把 `appdata/data/retroarch.cfg` 当成启动配置。设备实测与二进制字符串
确认，1.3.6 BB10 实际读取：

```text
/accounts/1000/shared/misc/retroarch/retroarch.cfg
/accounts/1000/shared/misc/retroarch/<core>_libretro_qnx.so.cfg
```

注意：

- 配置文件解析是**先出现的键优先**，不是后出现优先。覆盖必须直接替换原键，
  不能在文件末尾追加同名键。
- 原配置属主 `devuser:dev0`、`0660`，RA 以 `apps` 身份运行无法回写，所以
  通过 UI 手动修改语言/输入后重启会丢失。现已改为 `0666`。
- **MaterialUI 字体**不由 `video_font_path` / `xmb_font` 控制，而是固定读取：

```text
<assets_directory>/glui/font.ttf
```

  因此中文方框必须替换 `appdata/data/assets/glui/font.ttf`。已用设备自带的
  `MHeiM.GB18030_200910.ttf`（GB18030，`4e00-9fa5`）替换，原文件备份为
  `font.ttf.orig`。
- `video_font_path` / `xmb_font` 仍然设置为 MHeiM，供 OSD/XMB 使用。
- per-core 配置 `shared/misc/retroarch/<core>.so.cfg` 会覆盖主配置；本次已把
  三个 per-core 改为最小覆盖，删除 `input_overlay = ".../snes.cfg"`，保留
  FC 的 `h/j` 映射。
- 一次性修复脚本：`scripts/apply-ui-fix-136.sh --check|--apply`。



