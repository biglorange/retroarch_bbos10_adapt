# BAR 打包与真机部署（RetroArch 1.3.6.3-ES2 / BB10）

> **历史技术参考（2026-12-24 文档治理）**：本文件为打包/部署历史技术参考，**不代表当前状态或当前操作规范**。当前状态唯一以根 [`../../PROJECT-STATE.md`](../../PROJECT-STATE.md) 为准（`PROJECT-CLOSED / MAINTENANCE-ONLY`，M11 为最终正式 BAR）；任何重新打包、提升 cores、更新发行目录、安装或设备写入均需单独授权。当前构建/验证流程见 [`../BUILD-AND-VALIDATION.md`](../BUILD-AND-VALIDATION.md)；Q10 真机操作边界见 [`../operations/Q10-DEVICE-OPERATIONS.md`](../operations/Q10-DEVICE-OPERATIONS.md)。文中旧 RC BAR、旧 `ra136-adapt/scripts/` 等路径与 `PAUSED` 状态均为历史记录。

日期：2026-12-06
适用核心：`vmrp_libretro_qnx.so`、`nano_j2me_libretro_qnx.so`

## 1. 设备上实际确认的 BAR 布局

在 Q10（10.3）上直接读取已安装的 1.3.6 app：

```text
/apps/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/native/
  RetroArch                 1,841,654 B
  bar-descriptor.xml
  assets/
    .assets.index
    assets/                 -> 解出到 data/assets
    cores/                  -> 解出到 data/cores
    info/                   -> 解出到 data/info
    overlays/

/accounts/1000/appdata/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/data/
  cores/                    libretro_directory
  info/                     libretro_info_path
  assets/fonts/FZPingXYSJW.TTF
  retroarch.cfg
```

已安装的 `bar-descriptor.xml` 中相关条目：

```xml
<asset path="../../../dist/info">assets/info</asset>
<asset path="cores">assets/cores</asset>
```

## 2. .so / .info 在 BAR 中的准确路径

把本目录的构建产物放进 BAR 的以下位置：

```text
native/assets/cores/vmrp_libretro_qnx.so
native/assets/cores/nano_j2me_libretro_qnx.so
native/assets/info/vmrp_libretro.info
native/assets/info/nano_j2me_libretro.info
```

重新打包：

```sh
cd /path/to/ra136-adapt
./scripts/repack-bar-136.py \
    /path/to/RetroArch-1_3_6_3-ES2.bar \
    /path/to/RetroArch-1_3_6_3-ES2-mrp-j2me.bar
```

脚本行为（早期描述；现存脚本实际行为以 `tools/build/`、`tools/deploy/` 脚本与 [`../BUILD-AND-VALIDATION.md`](../BUILD-AND-VALIDATION.md) 为准；历史工作流见 [`../archive/management/BB10-DEVELOPMENT-WORKFLOW-HISTORICAL.md`](../archive/management/BB10-DEVELOPMENT-WORKFLOW-HISTORICAL.md)）：

- 只替换/新增上述 4 个文件（现存脚本还处理额外 info 与字体，见 workflow）；
- 删除 `META-INF/AUTHOR.EC`、`AUTHOR.SF`、`RDK.EC`、`RDK.SF`；
- 早期脚本曾设置 `Application-Development-Mode: true`；现存 `repack-bar-136.py` / `repack-bar-frontend.py` 强制为 `false`（release mode）；
- 重新生成 `MANIFEST.MF` 的 asset SHA-512。

## 3. bar-descriptor.xml 是否需要改

**不需要。** 1.3.6 的 descriptor 已经把 `cores` 映射为 `assets/cores`、`info`
映射为 `assets/info`。新增核心沿用这两个目录即可。

只有在新增一个全新顶层资产目录（例如 `native/assets/runtime/`）时才需要新增
`<asset>` 条目；本方案不需要，因为：

- `native/lib` 只是 `LD_LIBRARY_PATH`，不是核心目录；
- `cfunction.ext` + `mythroad/` 必须放到设备可写的 **system directory**，
  不能放在只读的 `native/` 下。它们由 `deploy-136.sh` 部署。

## 4. 重要限制：BAR 更新不等于 data 更新

1.3.6 实际从 **appdata 的 `data/cores`、`data/info`** 扫描核心。安装/覆盖 BAR
不会自动刷新已经存在的 `data/cores`（设备上已有 922,716 B 的旧 VMRP）。
因此推荐顺序：

1. 首选：`scripts/deploy-136.sh --apply`（直接更新 appdata，无需重签，风险最低）；
2. 需要整包分发时：先用 `repack-bar-136.py` 生成 BAR，侧载后再执行
   `deploy-136.sh --apply`，或卸载应用后重装以触发 assets 解包。
   - 卸载会删除 appdata 里的设置和存档，先备份。

BAR 修改后签名失效，只能开发模式侧载或自行用 BlackBerry 签名工具重签。

## 5. 真机验证步骤（Q10）

前置：关闭 RetroArch；PC 与 Q10 的 SSH 可用；`plink`/`pscp` 已安装。

```sh
cd $PROJECT_ROOT/ra136-adapt
./scripts/deploy-136.sh --check     # 只读，确认路径/权限/旧核心
./scripts/deploy-136.sh --apply     # 需明确授权后执行
```

验证顺序：

1. 启动 1.3.6，确认 `Settings > Directory` 指向 appdata 的 cores/info。
2. 文件浏览器进入中文目录，确认中文文件名不是 `?`/豆腐块。
3. 加载 ASCII 名 `.mrp`：应与旧核心行为一致（回归）。
4. 加载 UTF-8 中文名 `.mrp`：日志应出现
   `content name '...' mapped to ASCII id 'game_xxxxxxxx.mrp'`，游戏可运行。
5. 加载 GBK 中文名 `.mrp`：同上，且不同游戏 hash 不同。
6. 加载 UTF-8 中文名 `.jar`：`<save>/nano_j2me/<中文名>/` 创建成功。
7. 加载两个不同中文 `.jar`：保存目录不同，RMS 不串档。
8. J2ME 中文界面/文本：确认使用 `FZPingXYSJW.TTF`，不是豆腐块。
9. 中文目录下的 ZIP 外层/内层（UTF-8 与 GBK 各一份）：可列出、可加载。
10. 中文名存档/读档/截图：文件实际生成，重新加载可恢复。
11. 退出 RetroArch，确认 `config_save_on_exit=true` 没有覆盖输入/目录配置。
12. 回滚：`./scripts/deploy-136.sh --restore <backup-dir>`。

日志：1.3.6 的 `retroarch.log` 可能在 `data/logs/` 或启动终端；VMRP 的映射
日志级别为 INFO。

## 6. system directory 内容

`system_directory = /accounts/1000/shared/misc/retroarch/system`（设备已存在）：

```text
cfunction.ext       332,116 B（本次部署为 332,116 B 版本）
mythroad/
  system/ plugins/ disk/ gsidbak/
nano_j2me/font.ttf  <- 从 data/assets/fonts/FZPingXYSJW.TTF 复制
```

`cfunction.ext` 与 `mythroad/` 不能放进 BAR 的 `native/lib`，否则 RetroArch
会把它们当核心扫描，且 app 沙盒只读。VMRP 加载时会把它们复制到
`<save>/vmrp/` 作为可写运行时。

## 7. 已确认的前端限制（FAT32 / 32 位 readdir）

RetroArch 1.3.6.3-ES2 前端导入的是 32 位 ABI 的 `readdir`；SD 卡为 FAT32。
`ROMS/Mrp`、`ROMS/J2ME`、`ROMS/Java` 的子项 inode/offset 超出 32 位表示
范围时，浏览器只显示 “No Items”（目录项不可见），与核心、权限、扩展名
过滤都无关。

当前部署把这三类内容放在 qnx6：

```text
/accounts/1000/shared/misc/retroarch/content/{Mrp,J2ME,Java}
```

并配置：

```ini
rgui_browser_directory = "/accounts/1000/shared/misc/retroarch/content"
savefile_directory = "/accounts/1000/shared/misc/retroarch/saves"
savestate_directory = "/accounts/1000/shared/misc/retroarch/states"
screenshot_directory = "/accounts/1000/shared/misc/retroarch/screenshots"
```

迁移脚本：`scripts/migrate-content-136.sh --check|--apply`。

若必须直接浏览 SD 卡上的这些目录，需要在重新编译 1.3.6 前端时启用
`readdir64`（`_FILE_OFFSET_BITS=64` / `__OFF_BITS__=64` 或等效 ABI）。
这属于前端重建，不包含在本次核心迁移内。

2026-12-09 更新：前端/核心的 `readdir64` 重建已在服务端完成并通过 ABI 与
行为验证（`-D_FILE_OFFSET_BITS=64` 一个参数即可，QNX 不需要手写
`__OFF_BITS__=64`）。构建与验证脚本：`scripts/build-retroarch-136.sh`、
`scripts/check-offbits-abi.sh`、`tests/offbits-fuse/`。证据与风险（含源码
非原始 1.3.6.3-ES2、缺 BB10 navigator 侧键代码）见
`logs/P2-20261209/FAT32-READDIR64-EVIDENCE.md`。设备部署仍需显式授权。

