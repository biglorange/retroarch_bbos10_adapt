# MRP 状态区域疑似旧像素残留：现象补充与只读调查报告（2026-12-25）

> 只读调查报告；不修改任何源码、测试、工具、配置、构建脚本、设备 runtime 或正式基线。当前项目仍为 `PROJECT-CLOSED / MAINTENANCE-ONLY`，不创建 M13；本调查不执行构建、测试、BAR 生成、Q10 设备/SSH 操作，也不执行 Git 写入。当前权威项目状态见 [`../../../PROJECT-STATE.md`](../../../PROJECT-STATE.md)，文档索引入口见 [`../../INDEX.md`](../../INDEX.md)。
>
> 本报告记录用户新增的**主观现象补充**并完成只读源码调查。初版状态为 **`OPEN / ROOT CAUSE UNKNOWN`**；2026-12-26 追加的截图/主机复现/guest 追踪补充调查已完成根因闭环，当前状态为 **`ROOT CAUSE IDENTIFIED / GAME-EXTENSION DEFECT / CLOSED FOR INVESTIGATION`**（见 §10，初版 §1–§9 保持 2026-12-25 当时结论与证据不变）。既有报告原文与结论不变：[`Q10-RUNTIME-PERF-CAPTURE-20261225.md`](Q10-RUNTIME-PERF-CAPTURE-20261225.md)、[`Q10-UNIFIED-LOG-CHAIN-20261225.md`](Q10-UNIFIED-LOG-CHAIN-20261225.md)、[`Q10-CORE-STARTUP-CRASH-20261225.md`](Q10-CORE-STARTUP-CRASH-20261225.md)、[`MAINTENANCE-PROTECTION-20261225.md`](MAINTENANCE-PROTECTION-20261225.md)。

## 1. 任务范围、授权与只读边界

- **任务目标**：记录用户对“MRP 运行游戏后下方状态区域异常”的新现象补充；在“底部局部区域未及时更新、保留旧像素”的工作假设下，只读追踪 guest 屏幕写入、刷新 API、bridge/libretro 拷贝、`video_buffer` 生命周期、RetroArch GL 显示链路及预编译 runtime 边界，给出有证据等级的候选机制和后续最小诊断方案。
- **本任务允许的操作**：读取源码、Makefile、配置、历史报告/日志、已归档证据；只读 Git 查询（`status` / `diff` / `log` 等）；用只读命令或内存内脚本解析本地 MRP 文件；新增调查报告并按治理规范更新必要索引/状态记录。
- **本任务实际禁止且未执行的操作**：修改/新增/删除任何源码、测试、配置、构建脚本、工具、runtime 文件；构建、运行测试或生成 BAR；安装、启动、停止或操作 Q10；SSH/读取设备实时文件；修改设备上的 `cfunction.ext` 或其他 runtime；删除、移动或覆盖备份、历史报告、正式 M11 BAR 或证据；`git commit` / `push` / `fetch` / `merge` / `rebase` / `tag`。
- **本任务文档变更范围**：仅新增本报告，并在 `docs/INDEX.md` 登记本报告、在 `PROJECT-STATE.md` 记录本次只读调查事实；既有报告正文不改写。
- **证据等级约定**（全文使用）：

| 标记 | 含义 |
|---|---|
| `CONFIRMED` | 有直接源码、文件数据或实际归档日志证据；若证据来自参考源码，同时明确“参考源码事实”，不自动等同于预编译 runtime 事实 |
| `SUPPORTED` | 有较强证据支持，但缺少目标运行路径/实际设备的完整验证 |
| `POSSIBLE` | 与源码/现象相容的候选解释，尚无直接因果证据 |
| `UNKNOWN` | 当前材料无法判断，缺少直接证据 |
| `NOT SUPPORTED` | 现有证据不支持该解释或与其不一致 |

> **边界特别说明**：QNX core 的 Makefile 只编译 host/bridge/libretro 源码，不编译 `projects/mrp/mythroad/*.c`。因此第 3–5 节中标注为“参考源码事实”的 guest 行为（包括绘制、透明跳过与 `MRF_DispUp()` 表达式）**不能直接当作设备实际预编译 `cfunction.ext` 的行为**；需要设备 runtime 版本/哈希和实际调用追踪另行确认。

---

## 2. 用户新增现象与不确定性

本节新增内容全部来自用户本轮口述；没有截图、录屏、像素数据或设备现场文件。

| 项目 | 记录 |
|---|---|
| 来源 | 用户在只读调查任务中补充的口述观察 |
| 发生时点 | 进入实际 MRP 游戏画面之后 |
| 主观感受 | 更接近“旧画面残留” |
| 初步倾向 | 用户倾向 B 类表现：底部状态区域有些像素或图块没有及时更新，保留之前的内容 |
| 确定性限定 | 用户明确表示**不确定**；无截图或录屏；未给出精确游戏名、发生时刻、区域像素坐标、错误形态细节或复现条件 |
| 记录标签 | **`Suspected stale pixels / partial region not refreshed (user impression, unconfirmed)`** |

说明：

- 上述标签仅是用户印象的记录分类，**不是已确认的故障机制**；不能据此宣称“旧像素残留”已经由截图或运行时数据证实。
- 此前归档报告 [`Q10-RUNTIME-PERF-CAPTURE-20261225.md`](Q10-RUNTIME-PERF-CAPTURE-20261225.md) §4.3 记录的原始观察仅为“mrp 存在下方显示状态部分存在贴图错误问题，先记录”；该历史原文及其中的不确定性保持不变。本报告只是对该观察的后续背景补充，不改写原报告。
- 现象仍可能属于：guest 屏幕缓冲中的旧像素残留/未更新、guest 刷新调用缺失或参数不一致导致的整帧问题、前端拷贝/显示阶段异常，或用户对缩放后特定区域的视觉印象；当前均不能排除。

---

## 3. 当前渲染架构与数据流

### 3.1 实际构建与预编译 runtime 边界（CONFIRMED）

| 事实 | 直接证据 |
|---|---|
| QNX libretro core **不编译** `mythroad/*.c` / `mr_graphics.c`，只编译 host 侧 `network.c`、`fileLib.c`、`vmrp.c`、`bridge.c`、`memory.c`、`guest_memory.c`、`arm_runtime.c`、后端、`compat_qnx.c`、`frontends/libretro/libretro.c` 等 | `projects/mrp/Makefile.qnx.native:25-28`、`projects/mrp/Makefile.qnx:35-37`、`projects/mrp/Makefile.libretro:27-28` |
| 实际 guest runtime 是部署目录中的预编译 `cfunction.ext`；`startVmrp()` 读取 `cfunction.ext` 并写到 guest `CODE_ADDRESS`，随后运行 `bridge_ext_init()` 与 `bridge_dsm_mr_start_dsm()` | `projects/mrp/vmrp.c:134-166`、`vmrp.c:149-190` |
| `prepare_runtime()` 仅在 runtime 目录中**缺少** `cfunction.ext` 时才从 system 目录复制；`mythroad/` 目录同样只在不存在时复制。已有副本不会自动刷新或校验哈希 | `projects/mrp/frontends/libretro/libretro.c:332-362` |
| runtime 目录优先选择可写的 save 目录，其次 system 目录；`retro_load_game()` 在加载游戏前调用 `choose_runtime_dir()` 与 `prepare_runtime()` | `libretro.c:307-321`、`libretro.c:1099-1116` |
| 本地共享 runtime 产物 `artifacts/runtime/cfunction.ext` 为 332,116 B，SHA256 `8f85e3cf8f0ed4a8e09eb658f9daba566989fbc06c510e4e76cd474dd275cad5`；与 `projects/mrp/tests/runtime/cfunction.ext` 字节一致（同 SHA256） | 只读 `ls` / `sha256sum` |
| 既有 Q10 归档日志中实际 `runtime=` 路径在不同运行中不同：v3 日志为 `/accounts/1000/shared/misc/retroarch/system/vmrp`；最新完整运行日志为 `/accounts/1000/shared/misc/retroarch/saves/vmrp` | `out/logs/test-runs/20261225T055623Z-q10-log-chain-v3-fb1468/logs/log:127`；`out/logs/test-runs/20261225T070716Z-q10-core-startup-v1-c1e4cc/logs/log:142` |
| 既有设备只读清单显示 `system/vmrp/cfunction.ext` 为 332,116 B（mtime Dec 07 00:04）；该清单没有给出 SHA256/内容校验。最新运行实际选择的是 `saves/vmrp`，该目录下 `cfunction.ext` 的内容/版本本次未读取（本任务禁止设备操作） | `.work/q10-runtime-perf/20261225-runtime/run3/device-logs-review.txt` 中 `system game files` 清单；`...070716Z.../logs/log:142` |

**结论边界**：

- 可以确认 host 侧 `libretro.c`、`bridge.c` 的行为，因为这些文件实际参与 QNX core 构建。
- 对 guest 侧的 `MRF_DispUp()`、`MRF_DispUpEx()`、`_DrawBitmap()`、`DrawRect()`、`_DrawText()`、`TileDraw()`、`mr_drawRegion()` 等，本文引用的是 `projects/mrp/mythroad/*.c` 和 `mythroad_mini.c` 的**参考源码事实**。设备上实际使用的是预编译 `cfunction.ext`，其构建配置、函数实现细节和刷屏调度是否与参考源码完全一致目前为 **`UNKNOWN`**；本地 `artifacts/runtime/cfunction.ext` 的存在和哈希只证明本地产物，不证明设备实际选中的副本与它一致。

### 3.2 本地候选游戏包只读解析（SUPPORTED，设备哈希 UNKNOWN）

- 既有 Q10 日志显示加载 `/accounts/1000/removable/sdcard/ROMS/Mrp/角色扮演/神兽传说.mrp`，大小 `426893`，映射应用名 `game_69e6208e.mrp`（`...070716Z.../logs/log:128,131,134,142`）。
- 本地存在同大小候选文件 `Games/Java/角色扮演/神兽传说系列/神兽传说1-前篇.mrp`（426,893 B，SHA256 `1ebc3a246a81c82622dca0425428accc64b71caba68e99758bf473d8a61268d7`）。本地文件与设备文件的大小、名称线索一致，但**未读取设备文件哈希**，故精确同一性为 `SUPPORTED` 而非 `CONFIRMED`。
- 内存内只读解包该候选 MRP（未落盘）可见 239 个资源条目，包含 `stateui.dat`（解压 325 B = 5 B 头 + 40×8）、`ui0.dat`（解压 278 B = 5 B 头 + 21×13）、`menubar.dat`（解压 27,339 B = 5 B 头 + 158×173）、`menu.dat`、`icon.dat`、`equip.dat` 等；包内还有独立的游戏扩展 `cfunction.ext`（压缩 122,126 B，解压 234,388 B，魔数 `MRPGCMAP`）。该扩展的只读字符串可见 `stateui.dat`、`ui0.dat`、`menubar.dat`、`menu.dat`、`TotalRepaintTileCount`、`delete TileImg`、`mrc_...` 等，表明该候选游戏自带原生扩展/UI 数据资源。
- 这只证明存在“状态 UI 相关资源/原生扩展”的静态线索，**不能证明**目标游戏实际调用了哪一个绘制 API、是否调用 `_dispUp` / `_dispUpEx`、是否清除背景或何时刷新；这些仍列为 `UNKNOWN`。

### 3.3 从 guest 屏幕到最终显示的三层数据流

```text
[guest MRP/Lua/原生扩展]
  │ 参考源码绘制 API 写入单一 mr_screenBuf（240×320，RGB565，153,600 B）
  │ （不自动通知 host；实际 refresh 调度见第 4、5 节，预编译 runtime 行为 UNKNOWN）
  ▼
guest 预编译 runtime（cfunction.ext）
  │ 通过 dsm_require_funcs->drawBitmap（偏移 0x68）回调 host
  ▼
[QNX core host: compiled]
  bridge.c br_mr_drawBitmap()  ──bmp,x,y,w,h──▶  libretro.c guiDrawBitmap()
  │ 读 guest R0–R3 与栈上的第 5 参数                    │ 忽略 x/y/w/h，整块复制
  ▼                                                     ▼
  getMrpMemPtr(bmp)                               video_buffer[320×320]
                                                         │ 居中 240×320，左右各 40 px 黑边
                                                         ▼
  retro_run() 每帧 video_cb(video_buffer, 320, 320, 640)
                                                         │
                                                         ▼
[RetroArch 前端，既有只读调查已核对]
  video_driver_frame() → gl_frame() / gl_copy_frame()
  → glTexSubImage2D(整个 320×320 RGB565 帧) → 4 张轮换 GL 纹理 → 720×720 显示
```

关键 host 源码证据：

| 环节 | 直接证据 |
|---|---|
| `guiDrawBitmap()` 忽略 `x/y/w/h`，从 `bmp` 开始按 240 像素行宽、固定 320 行复制到 `video_buffer[row*320 + 40]` | `projects/mrp/frontends/libretro/libretro.c:368-385`；`OUT_WIDTH=320`、`OUT_HEIGHT=320`、`OUT_XOFF=40` 见 `:60-66`；`video_buffer` 定义见 `:75` |
| 在 QNX libretro core 路径中，`guiDrawBitmap()` 只由 `br_mr_drawBitmap()` 调用 | `projects/mrp/bridge.c:241-256`，静态 grep 在 core 源文件中仅见该调用点（`tests/`、SDL `main.c` 不在 QNX libretro core 构建内） |
| `dsm_require_funcs` 偏移 `0x68` 的 `drawBitmap` 绑定 `br_mr_drawBitmap` | `projects/mrp/bridge.c:1338`；参考 guest 侧 `mr_drawBitmap()` 调 `dsmInFuncs->drawBitmap` 见 `projects/mrp/mythroad/dsm.c:516-518` |
| guest 参考源码逻辑屏幕为 240×320、RGB565（16 bpp）；屏幕缓冲字节数 `240*320*2=153,600` | `projects/mrp/mythroad/include/mythroad.h:92-97`（`MR_SCREEN_DEEP=2`）；`mythroad/mythroad.c:3561-3570`；`mythroad/dsm.c:507-514` |
| guest 内存管理初始化后 `mr_screenBuf` 通过 guest heap 分配；屏幕别名为 `mr_bitmap[BITMAPMAX]`（索引 30）的 `.p/.w/.h` | `projects/mrp/mythroad/mythroad.c:3561-3570`；`mythroad/include/mythroad.h:97`（`BITMAPMAX=30`） |
| `retro_run()` 正常帧不重画/不清零 `video_buffer`，只调用 `video_cb(video_buffer, 320, 320, 640)`；退出请求帧才 `memset(video_buffer, 0, ...)` | `projects/mrp/frontends/libretro/libretro.c:966-1005`（清零在 `:996`） |
| `video_buffer` 只在 `retro_load_game()` 开始时清零 | `libretro.c:1206` |
| `retro_run()` 循环顺序：输入轮询 → `pollVmrpEvent()` → 按 60 FPS 累计的 `timer()` → 音频渲染 → `video_cb`；没有 host 自动刷新 guest 屏幕 | `libretro.c:966-1005`；`vmrp.c:113-131`（event/timer/poll 桥接） |
| RetroArch 前端驱动接收帧后，Round-Robin 4 张 GL 纹理；无 EGLImage 直通时 `gl_copy_frame()` 用 `glTexSubImage2D(0,0,320,320,...)` 每次上传**整帧**，无按底部区域拆分的纹理/局部上传 | `projects/retroarch/gfx/drivers/gl.c:698-837`、`gl.c:1099-1189`、`gl.c:1978`、`gl.c:2038`、`gl.c:2097-2098`；QNX context 见 `gfx/drivers_context/qnx_ctx.c:579-581`；`gl.c:645-649` |
| 当前 QNX 设备证据：RGB565、`Video @ 720x720`、EGL 1.4、OpenGL ES 2.0 Adreno 225、4 textures、1 program、stock GLSL；配置 `video_smooth=false`、`video_driver=gl`、`menu_driver=glui`、`video_threaded=false`、`video_shader_enable=false`、`aspect_ratio_index=4`、`video_force_aspect=true` | `out/logs/test-runs/20261225T070716Z-q10-core-startup-v1-c1e4cc/logs/log:2,6,13-18,75-76,132,151,163,220-221`；归档配置备份 `.work/q10-core-startup/device/backup/retroarch.cfg.before:10,14,24,30,41,805` |

---

## 4. 局部刷新与旧像素保留机制分析

### 4.1 Host 侧：`video_buffer` 没有局部更新，也没有帧间自动清零（参考/编译源码事实）

- `guiDrawBitmap()` 每次被调用都把 `bmp` 当作完整 240×320 屏幕缓冲：320 行全部复制到 `video_buffer` 中央 `row*320+40`，覆盖整个游戏区域。它不读取/不校验 `x/y/w/h`，也没有“只更新底部区域”的分支（`libretro.c:368-385`，`CONFIRMED`）。
- `video_buffer` 的静态大小是 `320*320*2=204,800 B`。左右各 40 px 黑边从未被写入，因此保持零值；游戏区域每次 `guiDrawBitmap()` 都会被完整覆盖，因此一次正常 refresh 后，`video_buffer` **不会因自身拷贝范围不足而保留上一帧的局部游戏区域**；但 guest 源缓冲 `mr_screenBuf` 中原本未被重绘覆盖的旧像素会被原样复制到新帧中（`CONFIRMED`，host源码事实 + 参考源码机制）。
- `video_buffer` 只在 `retro_load_game()`（`:1206`）和 guest 退出请求帧（`:996`）清零；正常帧之间不清零（`:966-1005`）。由于 `retro_run()` 每帧仍无条件提交 `video_cb(video_buffer, 320, 320, 640)`，如果某一帧 guest 根本没有触发 `guiDrawBitmap()`，前端会继续收到与上一帧相同的完整 `video_buffer`。但这表现为**最后一帧被重复提交/整体未刷新**，而不是 host 在一帧内只漏写了底部区域。
- 因此：**`video_buffer` 不清零本身不足以单独造成“只有底部局部区域旧像素残留”**。它必须在以下任一条件下才表现为旧画面：
  1. guest 修改了 `mr_screenBuf`，但没有触发 host `drawBitmap` 回调，`retro_run()` 继续提交旧的 `video_buffer`；
  2. guest 只修改 `mr_screenBuf` 的某部分，未修改的区域仍保留 guest 屏幕中的旧像素；随后 `guiDrawBitmap()` 把这份完整 guest 屏幕（包括未改的旧像素）复制到 `video_buffer`。
- 以上两条在 host 源码层面都是可观察机制；是否发生在本游戏/本故障，需要第 7 节的 guest/前端对照数据。

### 4.2 Guest 侧：单一持久屏幕缓冲与多种“保留目标像素”的绘制语义（参考源码事实）

- **单一屏幕缓冲**：参考源码只有 `mr_screenBuf` 一个 240×320 RGB565 屏幕缓冲；没有独立状态栏缓冲、图层或由 runtime 自动清空的“下方状态区域”（`mythroad/include/mythroad.h:66-97`、`mythroad.c:3561-3570`，参考源码 `CONFIRMED`）。`ClearScreen` 仅调用 `DrawRect(0,0,240,320,...)` 全屏覆盖（`mythroad.c:2358-2364`、`:591-627`，参考源码 `CONFIRMED`）；没有其他自动清屏。换句话说，**参考源码中所有可见像素都在同一块 `mr_screenBuf` 中；如果底部仍出现旧像素，这些像素是从 guest 绘制阶段就未被覆盖，或者根本没有把新屏幕提交到 host**。
- **条件写入/透明跳过**：
  - `_DrawBitmap()` 的 `BM_TRANSPARENT` 分支仅在 `*srcp != transcoler` 时写 `*dstp`；不匹配的透明像素**不清除也不覆盖目标**（`mythroad.c:513-524`；高位 `rop` 路径同理 `:453-464`）。
  - `_DrawBitmap()` 的 `BM_COPY`/位移/裁剪都只写落在屏幕范围内的目标矩形（`:442-446, 465-589`）；`_DrawBitmapEx()` 仅写 `dstbmp` 范围内且源坐标合法的像素，透明模式同样跳过（`mythroad/mr_graphics.c:371-424`）。
  - `_DrawPoint()` 只写落在 240×320 内的点（`mythroad.c:434-438`）。`_DrawText()` / `_DrawTextEx()` 只画字形前景点，不先填充字符背景；字形透明位置和未被新文字覆盖的位置保留旧像素（参考源码 `CONFIRMED`）。`MR_PLAT_DRAWTEXT` 分支（`mythroad.c:750-752, 952-954`；`mythroad/Makefile:3,52` 参考构建选项）通过 `mr_platDrawChar()` → 字形点绘制，不负责清除旧文本；`_DrawTextEx()` 的 `rect` 在参考分支中还存在只参与换行/部分裁剪、而 `mr_platDrawChar()` 本身只做屏幕边界裁剪的实现差异（参考源码事实；实际预编译 binary 是否采用该编译选项 `UNKNOWN`）。
- **Tile/裁剪跳过**：
  - `MRF_TileDraw()` 会跳过 `unTile & MR_SPRITE_INDEX_MASK == MR_SPRITE_INDEX_MASK` 的格子，并只在 tile 的 `x1..x2/y1..y2` 矩形内绘制（`mythroad.c:2167-2219`）；tile 的透明模式同样保留目标旧像素。`MRF_TileSetRect()` 可改变可绘制矩形（`:2145-2164`）。
  - `mr_drawRegion()` 严格按 `mutableValues.clipX/Y/clipXRight/clipYBottom` 裁剪，超出裁剪区不写；trans 模式下透明色位置保留目标（`mythroad/mr_graphics.c:66-250`）。第 88 行起取 `screenWidth = __REAL_SJC_SCREEN_WIDTH__`，但目标行地址 `__SJC_SCREEN_BUFFER__ + MinY * __SJC_SCREEN_WIDTH__ + MinX`（`:141,165,220`）及行步进使用 `__REAL_SJC_SCREEN_WIDTH__`（`:148,170,231,246`）。若调用者的 `__SJC_SCREEN_WIDTH__` 与 `__REAL_SJC_SCREEN_WIDTH__` 不一致，会导致目标行起始偏移与跨行步进不一致；该函数只在 `_mr_c_function_table[148]` 暴露给原生扩展（`mythroad.c:421-423`），实际是否被目标游戏调用为 `UNKNOWN`。
- **目标像素依赖**：`_DrawBitmap()` 的拷贝/组合 ROP 只在屏幕矩形与源范围内写；`DrawRect()` 只填指定矩形；`BitmapNew()` 仅在尺寸变化时清除新分配缓冲（`mythroad.c:1932-1957`），不代表每帧或每次刷新都会清屏。所有这些行为共同说明：参考源码并没有“每次刷新自动清除未重绘区域”的机制；应用必须显式清背景或重绘覆盖。

### 4.3 刷新入口与 state 条件（参考源码事实）

参考源码里能够把 `mr_screenBuf` 提交到 host 的活跃路径，除错误屏外均通过 `mr_drawBitmap()`：

- `MRF_DispUpEx()` / `_dispUpEx`：仅当 `mr_state == MR_STATE_RUN` 时解析 `x,y,w,h` 并调用 `_DispUpEx()`；`_DispUpEx()` 内再次检查 `MR_STATE_RUN`，然后 `mr_drawBitmap(mr_screenBuf, x,y,w,h)`（`mythroad.c:1554-1570`、`:3645,3687`）。
- `MRF_DispUp()` / `_dispUp`：直接解析 `x,y,w,h` 与可选 bitmap 索引 `i`（默认 `BITMAPMAX=30`），不检查 `mr_state`，调用 `mr_drawBitmap(mr_bitmap[i].p + y*mr_bitmap[i].h + x, x,y,w,h)`（`mythroad.c:1572-1581`、`:3688`）。详见第 5 节。
- 运行时错误屏 `_mr_showErrorInfo()` 在完整清屏后调用 `mr_drawBitmap(mr_screenBuf, 0,0,240,320)`（`mythroad.c:1115-1131`）。
- `MRF_BitmapShow()`、`MRF_BitmapDraw()`、`MRF_SpriteDraw()`、`MRF_TileDraw()`、`MRF_DrawRect()`、`MRF_DrawText()` 等参考函数只修改 `mr_screenBuf`，**不调用 `mr_drawBitmap()`**（静态 grep：活跃 `mr_drawBitmap` 调用只在上述错误屏/`_DispUpEx`/`_DispUp`；`mythroad.c:2059` 的 SpriteDraw 调用处于注释块，实际为 `_DrawBitmap`）。
- 实际设备使用的是预编译 `cfunction.ext`；上述 state 条件、API 名称注册和 `mr_drawBitmap` 调用时机是否完全一致，**必须由实际 runtime 版本/追踪确认**。当前 host 侧只确认：guest 不触发 `drawBitmap` 回调时，`guiDrawBitmap()` 不会运行，`retro_run()` 仍每帧提交旧 `video_buffer`（`CONFIRMED`，host源码事实）。

### 4.4 按问题的当前回答（1、2、3、5）

| 问题 | 当前回答 | 证据等级 |
|---|---|---|
| **1. 当前源码是否存在可以导致局部区域旧像素残留的路径？** | **存在。** 机制在 guest 侧（持久 `mr_screenBuf` 不自动清空；透明像素/裁剪/裁剪矩形/tile 跳过/文本仅画前景导致未覆盖区域保留旧像素）和 host 侧（正常帧不清 `video_buffer`，guest 未触发 `drawBitmap` 时继续提交旧帧）。不等同于已证明目标游戏正在走这些路径。 | 机制：参考源码 `CONFIRMED`；host 不自动刷新/清零：`CONFIRMED`；目标游戏因果：`UNKNOWN` |
| **2. 哪些路径已经有直接源码证据？** | ① `guiDrawBitmap()` 忽略 `x/y/w/h` 并覆盖复制完整 240×320（`libretro.c:368-385`）；② core 内只有 `br_mr_drawBitmap()` 调用它（`bridge.c:255`）；③ `retro_run()` 正常帧不清零 `video_buffer` 且每帧 `video_cb` 提交（`libretro.c:966-1005`）；④ `video_buffer` 只在加载/退出清零（`:996,1206`）；⑤ 参考源码的透明像素跳过、无自动清屏、各绘制 API 仅写屏幕区域（第 4.2 节行号）；⑥ 参考源码 `_DispUpEx()` 的 `MR_STATE_RUN` guard 与 `_DispUp()` 的 `y*h+x` 指针表达式（第 5 节）。 | `CONFIRMED`（其中参考源码项的部署一致性为 `UNKNOWN`） |
| **3. 哪些路径还需要实际游戏调用证据？** | 目标游戏底部状态区究竟是 `_DrawText/_DrawTextEx`、`_DrawBitmap/_DrawBitmapEx`、`TileDraw`、`mr_drawRegion` 还是游戏自带 `cfunction.ext` 直接写屏；是否在状态更新后调用 `_dispUpEx` / `_dispUp` / 原生 `drawBitmap`；调用坐标、边界和 state；是否先清背景；是否使用透明色/裁剪矩形。所有都需要 guest 侧追踪或像素对照，当前日志没有记录这些调用。 | `UNKNOWN` |
| **5. `video_buffer` 不清零是否本身足以导致旧像素残留？** | **不足以单独导致局部旧像素。** 每次 `guiDrawBitmap()` 会全量覆盖中央 240×320；只有结合“guest 没有调用刷新而 host 继续提交旧帧”或“guest 自己在 `mr_screenBuf` 未覆盖该区域，随后被整帧复制”才出现旧画面；这两种都需要 guest 行为证据。 | Host 拷贝/清零事实：`CONFIRMED`；目标故障因果：`UNKNOWN` |

---

## 5. `MRF_DispUp()` / `MRF_DispUpEx()` 路径分析

### 5.1 两条路径的参考源码对照

| 项目 | `_dispUpEx`（`DispUpEx`） | `_dispUp` |
|---|---|---|
| Lua 注册/包装 | `mrp_register(vm_state, "DispUpEx", MRF_DispUpEx)` 与 `"_dispUpEx"` 均注册 | `mrp_register(vm_state, "_dispUp", MRF_DispUp)` |
| 参考位置 | `mythroad.c:3645`、`:3687`、`:1554-1570` | `mythroad.c:3688`、`:1572-1581` |
| 参数 | `x(int16), y(int16), w(uint16), h(uint16)` | `x, y, w, h`，另有可选 `i(uint16)`，默认 `BITMAPMAX=30` |
| state guard | `MRF_DispUpEx` 与 `_DispUpEx` 均检查 `mr_state == MR_STATE_RUN`；非 RUN 直接不调用 host | 参考源码无 `mr_state` guard |
| 传给 `mr_drawBitmap` 的源指针 | `mr_screenBuf`（完整屏幕起始） | `mr_bitmap[i].p + y * mr_bitmap[i].h + x`（按位图 `h` 偏移） |
| 传给 host 的坐标/矩形 | `(x,y,w,h)` | `(x,y,w,h)` |
| host 实际使用参数 | `guiDrawBitmap()` 忽略全部 `x/y/w/h`，固定按完整 240×320 复制 | 同左 |

### 5.2 `MRF_DispUp()` 的静态契约问题（参考源码事实）

参考源码中，默认 `i=BITMAPMAX=30` 时：

- `mr_bitmap[30].p = mr_screenBuf`、`mr_bitmap[30].w = mr_screen_w`、`mr_bitmap[30].h = mr_screen_h`（`mythroad.c:3568-3570`）；
- 逻辑屏幕宽高由 `mr_getScreenInfo()` 给出 240×320（`dsm.c:507-514`），屏幕实际行宽为 **240 个 `uint16`**（`MR_SCREEN_CACHE_POINT(x,y)` 为 `mr_screenBuf + y*MR_SCREEN_MAX_W + x`，`mythroad.h:66-67`，且宏 `MR_SCREEN_MAX_W = MR_SCREEN_W` 即 `mr_screen_w=240`，`mythroad.h:92-94`、`mythroad.c:3771-3778`）。

因此，参考源码的 `MRF_DispUp()` 默认屏幕别名会计算：

```text
指针 = mr_screenBuf + y * 320 + x   （单位：uint16 元素，行宽实际 240）
```

而不是：

```text
按屏幕行宽的偏移 = mr_screenBuf + y * 240 + x
```

`guiDrawBitmap()` 又把传入的 `bmp` 当作完整 240×320 屏幕缓冲，从这个指针开始连续读取 `240*320` 个 `uint16`（`libretro.c:368-385`）。因此当 `x!=0` 或 `y!=0` 时，参考源码静态推导为：

- 起始地址相对 `mr_screenBuf` 偏移了 `2*(y*320+x)` 字节；
- 后续仍读取 153,600 B，超出 `mr_screenBuf` 本身的 153,600 B 范围（若 `x/y` 为正，向缓冲区尾部外读取；若为负，起始地址向前越界）；可能读到 guest heap 中相邻对象；
- 显示结果会是**整帧起点错位/整个画面被移动或污染**，并可能越界读取，而不是只在底部状态区域留下旧像素。

反向/边界情况：

- 如果 `x==0 && y==0`，默认 `i=30` 时指针等于 `mr_screenBuf`，该偏移表达式不产生偏移问题；
- 如果 `i` 不是 30 而是应用自己的 bitmap，`mr_bitmap[i].p`未必是屏幕缓冲，而 host 仍会从该指针复制完整 240×320；只有该 bitmap 实际满足屏幕缓冲布局且起始地址对应全屏时才可能正确；
- 实际预编译 runtime 的 `_dispUp` 表达式是否与参考源码相同、目标游戏是否调用 `_dispUp`（而不是 `_dispUpEx` 或只写屏后由 runtime 其它路径刷新）、实际 `x/y/w/h` 是否为非零，均为 **`UNKNOWN`**。

### 5.3 坐标单位、边界和对底部现象的解释力（问题 4）

- 参考源码中 `x/y` 是 `int16`（屏幕像素坐标，可为负作为裁剪起点），`w/h` 是 `uint16`（像素宽高）；参数从 Lua number 强转为相应整型（`mythroad.c:1563-1566,1573-1576`）。Host `br_mr_drawBitmap()` 读 guest R0–R3 与栈上第 5 参数并传给 `guiDrawBitmap()`，不检查边界或指针范围（`bridge.c:241-256`）。
- 由于参考 `_dispUpEx` 总是传 `mr_screenBuf`，且 host 忽略 `x/y/w/h`，即使调用 `_dispUpEx` 只声明局部矩形，host 仍会完整复制整个屏幕；不会因此只更新底部或丢失底部（前提是 guest 屏幕本身正确）。但 `_dispUpEx` 在非 `RUN` state 会被参考源码跳过刷新；若应用在暂停/恢复时序中更新了状态区域而刷新被跳过，下一帧仍可能提交旧帧——实际是否发生为 `UNKNOWN`，且该情形同样与整个画面刷新时机相关，不仅限底部。
- **问题 4 的结论**：

| 判断项 | 证据强度 / 结论 |
|---|---|
| `MRF_DispUp()` 参考源码使用 `y*h+x`，与屏幕行宽 240 不一致；宿主忽略矩形并固定全帧复制 | 参考源码/host静态事实 **`CONFIRMED`** |
| 实际设备预编译 runtime 与参考源码在该表达式上相同 | **`UNKNOWN`**（未反汇编/哈希核对设备 runtime） |
| 目标游戏实际调用 `_dispUp` 且传入非零坐标/非屏幕 bitmap | **`UNKNOWN`**（无调用日志/追踪；候选游戏资源仅证明有 UI 数据） |
| 若满足上述条件，能否解释用户描述的“仅底部局部旧像素残留” | **`POSSIBLE`，但解释力弱**。机制会改变整帧起始地址并可能越界读，通常表现为全画面错位/污染；与“局部底部旧像素”不一致。若仅 `x=y=0` 调用则无偏移问题。 |
| 是否足以认定为本次根因 | **不足以认定。** 保持 `POSSIBLE / LOW`，不能升级为 `CONFIRMED` 根因。 |

---

## 6. 候选根因与证据等级排序

以下按“与用户假设 B（底部局部旧像素残留）的机制贴合度和现有证据”排序；机制本身、目标游戏实际路径、最终因果分别标注，避免把源码事实当作故障结论。

| 排名 | 候选机制 | 机制证据等级（源码/数据） | 对本故障的因果等级 | 支持证据 | 反证/缺口 |
|---|---|---|---|---|---|
| **1** | **Guest 局部重绘遗留旧像素于持久 `mr_screenBuf`**：透明文本/图标、`TileDraw` 跳过格子/裁剪矩形、未先清背景、只重绘状态区域的一部分，未覆盖的像素保留上一帧，随后整帧被复制 | 参考源码 **`CONFIRMED`**（透明跳过、无自动清屏、裁剪/tile 跳过、文本只画前景：§4.2） | **`POSSIBLE`（优先验证）**；目标游戏是否如此 `UNKNOWN` | 最贴合“只有底部局部旧像素”；host 会原样复制 `mr_screenBuf`；候选游戏含 `stateui.dat`/`menubar.dat` 及 UI 扩展字符串（只读静态线索） | 无可复现截图/像素；绘制语义本身是正常兼容行为，需要应用错误地不清背景或状态更新只画局部才会发生；实际 runtime 与参考源码差异未知；游戏是否使用透明/裁剪/文本路径 `UNKNOWN` |
| **2** | **刷新调用/覆盖范围时机不匹配**：guest 修改了 `mr_screenBuf` 的状态区域，但未触发 host `drawBitmap`（或如参考 `_dispUpEx` 被 state guard 跳过），`retro_run` 继续把旧 `video_buffer` 提交给前端 | host 侧机制 **`CONFIRMED`**（`libretro.c:368-385,966-1005`）；参考 `_dispUpEx` guard **参考源码 CONFIRMED** | **`POSSIBLE / UNKNOWN`**（若发生通常影响整帧；仅因用户只注意底部而看似局部） | `video_buffer` 正常帧不清零、每帧无条件 `video_cb`；guest 写入不自动到 host；无绘制调用日志 | 若刷新缺失通常整个动态画面停滞而非仅底部；最新日志没有 draw call/帧跟踪；预编译 runtime 是否有自动刷新路径 `UNKNOWN` |
| **3** | **`MRF_DispUp()` 源指针/偏移契约不一致，或其它非屏幕起始指针被传给 `guiDrawBitmap()`**：`y*h+x` 与 240 stride 不一致，host 仍按完整 240×320 复制 | 参考源码 + host **`CONFIRMED`**（静态契约不一致；`mythroad.c:1579`，`libretro.c:368-385`） | **`POSSIBLE / LOW`**（对“仅底部局部旧像素”解释力弱） | 明确代码缺陷风险；host 无指针/坐标校验；候选游戏含 UI 扩展但无法证明调用 `_dispUp` | 通常造成整帧错位/越界污染而非局部残留；需要 `_dispUp` 且 `x/y` 非零/floating bitmap 的实际调用证据；设备 runtime 版本未确认；非 `x=y=0` 时可能是全屏异常或读越界 |
| **4** | **实际运行 runtime 副本/版本不一致**：`prepare_runtime()` 只在不存在时复制 `cfunction.ext`，旧副本可能被沿用；不同 run 的 `runtime=` 路径也曾不同（`system/vmrp` vs `saves/vmrp`） | host 复制逻辑 **`CONFIRMED`**（`libretro.c:332-362,307-321`）；设备实际所选副本哈希 **`UNKNOWN`** | **`POSSIBLE / LOW`**（背景风险，无直接因果证据） | 设备目录存在可复用 runtime；本地 artifact 与参考源码存在两套构建边界；路径可能变化 | 当前本地 artifact 为 332,116 B，与设备旧清单大小相同；未读取设备实际 `saves/vmrp/cfunction.ext` 哈希；即使版本不一致也不能解释具体底部旧像素，须先排除/确认 |
| **5** | **Bitmap/Tile/资源生命周期或索引状态异常**：旧 bitmap/tile map 未更新、索引指向错误、裁剪/变换参数使目标区域跳过，或 `_DrawBitmapEx()` 退化矩阵（`I=A*D-B*C==0` 未保护）等 | 参考源码存在相关状态/代码路径 **`CONFIRMED`**；实际触发 **`UNKNOWN`** | **`UNKNOWN / LOW`** | 存在 `mr_bitmap[]`/`mr_map[]` 复用与裁剪、变换路径；无内存/异常日志 | 未见分配/内存/崩溃日志；这类问题通常表现为错误图块/崩溃而非仅在底部残留旧内容；目标游戏实际 bitmap/tile 调用未知 |
| **6** | **RetroArch GL 上传/纹理轮换/采样/缩放/菜单覆盖层**造成底部视觉异常 | 完整 320×320 帧上传、4 纹理、单 pass、stock GLSL 已静态核对；日志无 GL 错误；当前配置 `video_smooth=false`、`video_shader_enable=false` | **`NOT SUPPORTED`（现有证据不支持作为局部旧像素的主要解释）**；无最终像素读回，仍保留 `UNKNOWN` 的显示层排除项 | 既有只读调查已确认整帧上传和无状态修改；当前日志正常；用户描述为进入游戏后 | GL 链路没有“按底部区域更新/忽略脏矩形”的设计路径；但 4 张轮换纹理存在每 4 帧复用旧纹理的机制，若驱动上传部分失败在理论上可留下旧纹理内容；当前无 GL 错误/读回证据，不能完全排除。320→720 的 2.25× `GL_NEAREST` 也可能放大视觉差异 |
| **7** | **近期日志/启动闪退维护引入回归** | 两次维护只涉及日志生命周期、输入空指针保护、core 空内容列表和 MRP `no_game=false`；当前工作区 diff 无 `gl.c`/`video_driver.c`/菜单/MRP `guiDrawBitmap`/guest 绘制改动 | **`NOT SUPPORTED`** | 维护报告、备份 patch、当前 diff 与源码行号均已核对 | 没有直接修改渲染路径的证据；不能据此排除此前已存在的问题，但无依据归因于近期维护 |

**历史维护影响核对**：统一日志链路修复涉及 `projects/retroarch/verbosity.c` 及测试、MRP `libretro.c` 日志回调生命周期（[`Q10-UNIFIED-LOG-CHAIN-20261225.md`](Q10-UNIFIED-LOG-CHAIN-20261225.md)）；启动核心闪退修复涉及 RetroArch `core_impl.c` 空内容防护、`qnx_input.c`/`input_driver.c` 空指针防护、MRP `no_game=false` 及测试（[`Q10-CORE-STARTUP-CRASH-20261225.md`](Q10-CORE-STARTUP-CRASH-20261225.md)）；成果保护记录确认各子仓未提交文件归属及 M11 基线未变（[`MAINTENANCE-PROTECTION-20261225.md`](MAINTENANCE-PROTECTION-20261225.md)）。这些修改均未触及 `guiDrawBitmap`、`video_buffer`、`retro_run`、`bridge.c` 绘制桥接、`gl.c` 或 guest 参考绘制实现；没有证据表明它们与本次现象存在因果。

### 6.1 最值得优先验证的三个候选机制（问题 6）

1. **候选 1：guest 局部重绘语义在共享 `mr_screenBuf` 中保留旧像素**（透明跳过/无清背景/文本或 tile 局部覆盖）。  
   原因：它最直接解释“仅底部状态区域像旧内容”；需要拿到底部状态区域的实际绘制 API、坐标和背景清除行为。
2. **候选 2：guest 刷新调用/时序覆盖不完整，host 重复提交旧 `video_buffer`**。  
   原因：host 源码明确无自动刷新、无帧间清零；需要确认状态更新后是否每次都有 `drawBitmap` 回调，以及 `_dispUpEx` 是否受 state/调用路径影响。
3. **候选 3：`MRF_DispUp()` 的源指针/偏移契约问题或非屏幕缓冲被传入 host 复制**。  
   原因：这是当前唯一明确可见的静态接口不一致，必须通过实际调用记录证伪或证实；但其全帧错位效应与“底部局部旧像素”贴合度低，不能作为已确认根因。

> 候选 4（runtime 版本）应作为只读环境核验项；候选 6（GL/菜单/缩放）作为排除性对照；它们都不应在没有目标调用/像素证据时升级为主根因。

---

## 7. 三阶段像素采集诊断方案（后续授权后执行，本任务未执行）

当前最小成本的下一步是先让用户补充**具体视觉现象/截图/精确时刻**（无需改代码或设备操作）。若仍无法区分，则采用同一帧的三阶段对照：

| 观察阶段 | 需要采集的数据 | 可区分的问题 |
|---|---|---|
| **① guest `mr_screenBuf`** | 在底部状态区域坐标 `(x0..x1, y0..y1)` 上采集 RGB565 原始字节、CRC/哈希；保留当前帧与前一帧（或最近 N 帧）的小区域副本；在每次 host `drawBitmap` 回调处记录：guest 调用方 PC/LR（若可取得）、`bmp` guest 地址与相对 `mr_screenBuf` 的偏移、`x/y/w/h`、调用计数、是否为屏幕基址；若可追踪，分别统计参考 `_dispUp`/`_dispUpEx`/原生扩展直接 `drawBitmap` 路径 | guest 是否已经留下旧像素；是否调用了刷新；源指针是否等于 `mr_screenBuf`；坐标和刷新时序是否异常；判断候选 1/2/3 |
| **② frontend `video_buffer`** | 在 `guiDrawBitmap()` 拷贝后、`video_cb()` 前，对中央区域底部同一映射行带（对应 `video_buffer` 列 `40+x`、行 `y`）采集 RGB565 CRC/哈希/少量像素样本；标记帧序号与 `video_cb` 调用参数 `(320,320,640)` | 拷贝后是否与 guest 当前缓冲一致；是否出现 `video_buffer` 保留旧帧而 guest 已更新；排除 `guiDrawBitmap` 复制/坐标/行宽错误 |
| **③ 最终显示输出** | 优先级：后续授权诊断构建在 GL 上传后或交换前对目标底部行带做只读像素读回/校验（注意 ES2 默认帧缓冲读回限制，需在授权诊断构建中设计）；或者在获得单独截图授权时由用户手工截图/录屏；当前 `q10ctl capture` 受系统授权限制，旧证据中截图不可作为常规手段 | `video_buffer` 正确但最终屏幕错误 → 指向 GL 纹理上传/采样（2.25× `GL_NEAREST`）/ shader / viewport / 菜单 overlay；反之则排除 GL 显示阶段。可结合 `video_smooth=true/false`、无菜单/返回菜单等 A/B 仅作隔离，不改生产配置 |

最小化采集要求（后续如获授权再实施）：

- **不修改设备 runtime/cfunction.ext，不覆盖 M11/正式 BAR，不创建新 M13**；诊断只能在明确授权的独立诊断构建/测试周期进行，并遵守项目临时产物/性能采集规则。
- 每次回调日志限频/聚合，避免每帧大量日志影响性能；像素原始数据可保留在设备本地，按约定期限一次性收集并校验归档；当前只读任务不实施任何埋点。
- 先确定底部状态区域像素坐标及游戏名称；若无法从用户获得，先在诊断构建中用窗口/帧数据定位，而不是猜测。
- 记录实际运行路径下的 `cfunction.ext` 大小与 SHA256（并核对 `system/vmrp` 与 `saves/vmrp` 哪一个是实际副本），与本地 `artifacts/runtime/cfunction.ext` 对比；这是只读环境证据，需未来明确授权访问 Q10。
- 若三阶段中 guest 与 `video_buffer` 底部行带一致，而最终显示不一致，再做 GL 读回/设置 A/B；若三阶段均在 guest 端已出现旧像素，则转入实际游戏绘制调用/资源/清屏行为追踪，不应先改 GL 或 host 拷贝。

---

## 8. 尚未解决的问题与后续授权需求

### 8.1 尚未解决

1. **现象本身未定形**：无截图/录屏；不知道错误是颜色错乱、透明错误、错位、缺行、旧帧残影、图块缺失还是字体边缘异常；不知道底部区域的具体像素坐标/尺寸以及发生时刻。
2. **目标游戏身份未做设备哈希确认**：本地候选与设备日志同名且同大小（426,893 B），但未读取设备文件哈希；本地候选包含 `stateui.dat`/`menubar.dat` 等 UI 资源和原生扩展只是静态线索，未证明实际绘制路径。
3. **实际 runtime 未核对**：QNX core 不编译 `mythroad/*.c`；设备实际选中的 `cfunction.ext`（不同归档日志曾出现 `system/vmrp` 和 `saves/vmrp` 两种 `runtime=` 路径）未读取字节/哈希，不能把参考源码的 `_dispUp` 偏移、`MR_STATE_RUN` guard、`MR_PLAT_DRAWTEXT` 行为直接归到设备。
4. **实际刷新行为未知**：目标游戏是否每帧/每次状态更新调用 `drawBitmap`，是否调用 `_dispUp`/`_dispUpEx`，是否经游戏扩展直接调用 bridge，是否有自动清屏；当前日志没有 draw call、帧哈希或像素记录。
5. **底层显示层未取证**：无目标帧的 GL 读回/最终截图，无法完全排除 2.25× 最近邻采样、菜单 overlay/状态恢复等对视觉的影响；现有证据不支持它是主要根因。

### 8.2 后续需要用户明确授权的操作（本次均未执行）

- **无需设备授权的优先项**：请用户补充具体游戏/画面位置/错误形态/发生时刻/是否重复出现/是否在暂停或返回菜单后出现，以及可提供的手工截图/录屏（由用户主动提供）。
- **Q10 只读取证授权**（未来单独任务）：SSH 读取实际 runtime 目录的 `cfunction.ext` 大小/哈希，核对 `system/vmrp` 与 `saves/vmrp`；读取相关日志/配置快照；不得修改内容或自动启动/打开游戏。
- **诊断构建/测试授权**（未来单独任务）：在独立诊断构建中增加最小只读埋点（guest 底部像素 CRC、drawBitmap 调用参数、`video_buffer` 行带、可选的 GL 读回），执行 host 测试和经授权的 Q10 验证；须遵守 Q10 人机交接、禁止自动打开游戏和截图授权规则。
- **若需 Q10 截图/录屏或更换 runtime**：分别需要当前任务的显式授权；截图每次需用户手工确认 `Allow`，不得自动模拟/点击/绕过；不得在未证明修复前修改生产 runtime/正式 BAR。

---

## 9. 最终结论与状态

### 9.1 最终结论

- **问题状态保持：`OPEN / ROOT CAUSE UNKNOWN`**。
- 用户新增现象已准确记录为 **`Suspected stale pixels / partial region not refreshed (user impression, unconfirmed)`**：进入实际游戏后，主观更接近旧画面残留，初步倾向底部状态区域部分像素/图块未及时更新；用户明确不确定，无截图/录屏。不得把它写成已确认事实。
- 源码层可确认的事实：
  1. host 侧只有 `br_mr_drawBitmap() → guiDrawBitmap()` 更新 `video_buffer`，且每次忽略 `x/y/w/h` 完整覆盖中央 240×320；`retro_run()` 每帧提交整帧，正常帧不清零；没有 host 侧的局部状态区刷新。
  2. 若 guest 不触发 `drawBitmap`，前端重复提交旧帧；若 guest 局部重绘未覆盖旧像素，整帧复制会把这些旧像素一起送出。`video_buffer` 不清零本身不足以单独造成局部旧像素。
  3. 参考源码中 `mr_screenBuf` 单一且无自动清屏；透明跳过、文本仅画前景、tile/clip 跳过均会保留目标旧像素；这些路径均需要实际游戏调用证据才能解释本次现象。
  4. `MRF_DispUp()` 参考实现使用 `y*h+x`，与 240 行宽不一致；host 又全帧复制。该静态契约问题为 `CONFIRMED`（参考源码/host），但设备 runtime 同实现、目标游戏调用及非零坐标均为 `UNKNOWN`，且其全帧错位效应与“仅底部局部旧像素”贴合度低，**不能认定为根因**。
  5. 预编译 `cfunction.ext` 与参考源码边界必须保持区分；`prepare_runtime()` 不校验/刷新已有副本，实际设备 runtime 哈希待授权核验。
  6. 近期两次维护和 QNX 生命周期修改没有直接触碰 `gl.c`、`video_driver.c`、菜单渲染、`guiDrawBitmap`、`video_buffer` 或 guest 绘制代码；无回归证据。
- 最值得优先验证的三个机制：**① guest 局部重绘在持久屏幕缓冲保留旧像素；② guest 刷新时序/调用不足导致 host 重复旧 `video_buffer`；③ `_dispUp`/非屏幕源指针契约不一致**。GL/缩放/菜单及 runtime 版本作为对照/边界核验项，尚不足以归因。

### 9.2 只读边界核验与文件清单

- **新增文件**：本报告 `docs/archive/management/MRP-STALE-PIXELS-INVESTIGATION-20261225.md`。
- **更新文件**：`docs/INDEX.md`（登记本报告）、`PROJECT-STATE.md`（追加本次只读调查记录；不改变问题状态、正式基线与项目结项状态）。
- **源码/测试/配置/构建脚本**：0 处修改；`projects/retroarch`、`projects/mrp`、`projects/java` 工作区相对本任务开始时未改变；未新增/修改 `cfunction.ext`、runtime 文件或设备内容。
- **Git**：未 commit/push/fetch/merge/rebase/tag；无 staged 内容；既有工作区未提交修改保留不变。
- **构建/测试/设备**：未 build/test/BAR；未 SSH/操作 Q10；未截图/录屏；未修改设备 runtime。
- **保护资产**：正式 M11 BAR `out/releases/m11-20261223/RetroArch.bar` 保持 84,046,266 B / SHA256 `9b1063953f5a5c5e0026a8558dc0684bc7b01ee084ad9dcf022da544e2443ddf`；既有报告/归档/备份未改写；未创建 M13。
- **问题状态不因报告完成而关闭**：仍为 **`OPEN / ROOT CAUSE UNKNOWN`**，后续需依据第 8 节补充现象/授权取证后再决定是否建立修复任务。

---

## 10. 2026-12-26 结案补充：最终根因、归因与闭环记录

> 本节记录后续已授权的只读截图/设备文件提取与主机诊断结果；§1–§9 中 `OPEN / ROOT CAUSE UNKNOWN` 与候选机制排序为 2026-12-25 当时状态，现由本节结论取代。未修改任何正式源码、测试、配置、runtime 或 Q10 设备文件；全部诊断产物位于被 Git 忽略的 `.work/q10-stale-pixels/`。

### 10.1 新增证据（CONFIRMED，除注明外）

| 项目 | 证据 |
|---|---|
| Q10 截图与文件同一性 | 提取 12 张 720×720 Q10 截图（`IMG_20261225_235304.png` 至 `IMG_20261225_235549.png`）；设备 `cfunction.ext` SHA256 `8f85e3cf8f0ed4a8e09eb658f9daba566989fbc06c510e4e76cd474dd275cad5`、游戏 MRP SHA256 `1ebc3a246a81c82622dca0425428accc64b71caba68e99758bf473d8a61268d7`、core cksum `870779460/311809`，均与本地对应文件一致。 |
| 主机确定性复现 | 使用设备相同 `cfunction.ext`、游戏 MRP 与 `gsscs_full` 存档资源，在 host Unicorn/libretro 诊断构建复现同类底部状态栏背景被世界 tile/对象像素覆盖；无需设备即时状态即可复现。 |
| 被覆盖像素来源 | guest 像素写入追踪：状态栏深色背景 `RGB565 0x3186` 由 runtime `DrawRect(2,258,236,60, RGB=51,51,51)` 写入（约 `0x82c70`/写像素 PC `0x82d0c`，复现帧 1125、1150）；随后游戏扩展自带 blitter `0x32fe90` 直接写 `mr_screenBuf`，覆盖 `y=256..271` 等状态栏顶部区域。 |
| 覆盖调用链 | 地图渲染器 `0x31d268`（由 `0x313144` 调用）以 `17×16` tile 网格工作；复现 frame 1205 调用 blitter 参数 `r0=0x2f26a0, r1=-8, r2=256, r3=16`（`lr=0x31d434`，16×16 tile），写入屏幕 `y=256..271`。该 blitter 经 `0x33210c` 调 `mr_getScreenInfo`（table 0x140）取 `240×320` 全屏尺寸，仅按整屏裁剪，不按地图 `240×256` 视口裁剪。 |
| 状态栏背景不恢复原因 | 游戏主循环在 `0x3130b0` 检查 `[r11+0x26] != 0` 时才经 `0x325af4 → 0x339d20 → runtime DrawRect` 重绘状态栏窗框；复现中仅 frame 1125、1150 重绘。HP/MP/DM 条（`(24,265,97,5)`、`(24,272,65,5)`、`(24,279,48,5)`）及图标每帧在上层重绘，因此表现为“底板变世界像素、条与图标仍在”。 |
| dirty tile 触发 | 全局 `0x2b36dc`：tile size `+2=16`、视口 `+0x2c/+0x2e=240/256`、dirty 网格为 `+10=17` 行 × `+11=16` 列（行优先、stride=16，索引=`row*16+col`，循环除数 `+11=16`；`+8=17`、`+9=15` 用于清零长度 255）、dirty 数组指针 `+0x5c=0x2e9860`。对象绘制循环（`0x3098f8` 调用 `0x31ed84`，尾调用 `0x320a94`）按世界矩形标 dirty；复现 frame 1200/1205 的对象矩形如 `(247,487,52,43)`/`(246,487,52,43)` 在相机 `(+0x50=184,+0x54=240)` 下映射到屏幕 `y=247..290`，跨过视口底边，显式写入第 16 行（0 基 `row=16`，对应屏幕 `y=256..271`）的 dirty 索引 `260..263`（`260/16=16` 余 `4`，即 `row=16, col=4..7`）等；另观察到对象 blitter 调用 `src=0x303500, x=63/62, y=247` 同样落入 `y>=256` 区域。 |
| 次要潜在缺陷（非本次主因） | dirty 数组分配为 `17×16=272` 字节，但首清/每次清仅 `17×15=255` 字节，尾部 17 字节未清；本轮覆盖由 `0x320a94` 显式写入第 16 行标志触发，不依赖该残留，故不作为本次主因。 |

### 10.2 最终根因与归因

- **直接根因（CONFIRMED）**：**游戏扩展自身的地图/对象绘制路径缺少地图视口裁剪**。地图逻辑视口为 `240×256`；地图渲染器 `0x31d268` 使用 `17×16` tile 网格（含滚动所需额外行/列），对象包围盒可跨过视口底边；dirty tile 重绘及对象绘制会覆盖 `y>=256` 区域，而游戏扩展自带 blitter `0x32fe90` 仅按 `mr_getScreenInfo()` 的全屏 `240×320` 裁剪，没有执行 `240×256` 地图视口裁剪，直接写入 `mr_screenBuf` 并覆盖状态栏背景。
- **MRP 平台/核心层（UNVERIFIED，无证据支持为通用缺陷）**：目前不能证明原始 Mythroad 平台是否在其它层做过额外裁剪；但在当前架构下，该地图/对象 blitter 与 `240×256` 视口是游戏扩展内部实现，它绕过 runtime 的通用绘制 API 直接写 `mr_screenBuf`，runtime 无通用机制可推断每次绘制的逻辑视口。没有证据表明 VMRP 的 `mr_getScreenInfo`/`mr_screenBuf`/`DrawRect` 契约存在错误。
- **归类结论**：**按游戏自身绘制逻辑缺陷归档，不归类为 MRP 平台通用渲染缺陷。** 通用 blitter/API 不应为个别游戏的内部视口擅自强制裁剪到 `240×256`，否则会误伤菜单/全屏特效等合法全屏绘制；host 全帧拷贝已排除为直接原因，GL/缩放层无需针对本问题修改。

### 10.3 修复位置建议与闭环状态

| 修复位置 | 判断 |
|---|---|
| 游戏扩展地图/对象绘制逻辑（首选） | 在游戏扩展的绘制/脏矩形重绘路径执行 `240×256` 地图视口裁剪，保留状态栏 `y>=256` 区域；属游戏侧修复，本轮未获修复授权且未修改游戏资源/源码。 |
| VMRP 通用 blitter/API | 暂不建议修改；除非另行证明原始平台存在通用裁剪语义及兼容性差异。 |
| RetroArch host 全帧拷贝/GL/缩放 | 已排除或无需针对本问题修改。 |

- **问题状态**：`ROOT CAUSE IDENTIFIED / GAME-EXTENSION DEFECT / CLOSED FOR INVESTIGATION`（2026-12-26）；仅完成调查与文档闭环，未实施修复，未修改 `projects/*`、`artifacts/*`、runtime 或 Q10 设备。
- **Git 闭环**：2026-12-26 经用户明确授权执行本地提交（仅本报告及关联 `docs/INDEX.md`、`PROJECT-STATE.md`、`docs/operations/AGENT-POLICY.md`、`AGENTS.md` 文档/规范变更；不包含其他任务未提交修改，不 push）。
- **后续**：如用户后续单独授权，可按独立游戏侧修复任务处理；本调查不再继续增加 hook/设备尝试。

