# 1.3.6 + 当前核心 上机验证清单

> 当前未部署。以下步骤在 `deploy-136.sh --apply` 之后执行。

## A. 前端与中文名

1. 启动 RetroArch 1.3.6，确认不是 1.0.2 Cascades。
2. 进入文件浏览器，确认中文 ROM 目录/文件名显示正常，不是 `?` 或豆腐块。
3. 选择一个中文名 `.nes`/`.zip`，确认能加载。
4. 检查日志中 ROM 路径是 UTF-8 原文，不是 `????`。
5. 检查中文名目录、中文名 ZIP 外层、中文名 ZIP 内层文件（UTF-8 与 GBK 分别测试）。
6. 检查中文名存档/读档/截图路径。

## B. VMRP / MRP

1. 在 1.3.6 的核心列表中选择 `Mythroad (VMRP)`。
2. 加载一个 `.mrp` 游戏。
3. 确认视频、音频、输入正常。
4. 确认 `k/y/j/rshift/i` 的 MRP 映射：
   - `k -> 5`
   - `y -> SOFTRIGHT`
   - `j -> 7`
   - `rshift -> SEND`
   - `i -> POWER`
5. 如果完全没有输入，检查 `input_driver = "qnx_input"`、`input_joypad_driver = "qnx"`；确认 `input_player1_*_btn` 数值绑定存在。一次只改一个。

## C. nano_j2me / Java ME

1. 在核心列表中选择 `Mobile - J2ME (nano_j2me)`。
2. 加载一个 `.jar`。
3. 确认视频、音频、输入正常。
4. 打开 Quick Menu / Core Options，确认 nano_j2me 选项是否出现：
   - 如果出现 v2 选项，正常；
   - 如果只出现 legacy 选项或没有选项，确认核心仍按默认值运行。
5. 确认中文名 JAR 能启动。

## D. FCEUmm / FC per-core

1. 启动 FCEUmm + 《魂斗罗》。
2. 确认 per-core 是否生效：
   - 如果 `k` 只跳跃、`y` 不射击，说明仍在用全局；
   - 如果 `h/k` 射击、`j/l` 跳跃，说明方案 C 生效。
3. 如果仍是全局 `y/k`，检查 1.3.6 的 per-core 路径：
   - `data/fceumm_libretro_qnx.so.cfg`
   - 或 1.3.6 的 `config/<core>/<core>.cfg`
   - 或 `config/remaps/...`
4. 确认 `j+k`、`k+l` 能同时 A+B。
5. 确认 `P` 只开菜单，`Space` 快进，`F2/F4` 存读档。

## E. 回归

1. 1.3.6 的 `config_save_on_exit=true` 退出后，检查 `data/retroarch.cfg` 是否仍保留：
   - `input_driver`
   - `input_device_p1`
   - `input_player1_*`
   - `libretro_directory` / `libretro_info_path`
   - 中文字体配置
2. 检查 `data/cores` 里当前 vmrp/nano 是否仍存在，旧 vmrp 是否已备份。
3. 检查文件 owner/mode：
   - cores: `101861000:10186 0755`
   - info: `101861000:10186 0644`
   - config/per-core: `101861000:10186 0660`
4. 回滚：
   ```sh
   ./scripts/deploy-136.sh --restore <backup-dir>
   ```
5. 回滚后确认 1.3.6 恢复旧 vmrp/info/config，nano 和 FC per-core 被移除。
