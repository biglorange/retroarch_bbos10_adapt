# JAVA-FONT-FIX-PLAN — Java 核心字体模糊最小修复方案（审查修订版）

日期：2026-12-20  
前提：根因见 `ra136-adapt/JAVA-FONT-ROOT-CAUSE.md`；实现前源码审查与 host 最小原型见 `ra136-adapt/JAVA-FONT-HD-PREIMPLEMENTATION-AUDIT.md`。  
状态：**方案 A 保留；已完成 host 最小原型验证；尚未修改正式源码、未构建 BAR、未操作 Q10**。正式实施需单独授权。

---

## 1. 根因与修复目标（不变）

1. **主因**：`nano_j2me` 在 240×320 逻辑画布上以抗锯齿覆盖（TTF 8bpp、无 hinting、SMALL/MEDIUM/LARGE em=10/12/16px）栅格化字形，经核心 letterbox 输出 320×320，再由 RetroArch 1.3.6 GLES2 `GL_NEAREST` 放大到 Q10 720×720（2.25×）。源画布 1px 半透明边被放大为 2~3px 物理灰边，文字发虚/对比度低。
2. **次因**：2.25× 非整数最近邻使源像素物理宽度在 2/3px 间交替，笔画粗细随相位变化。
3. 已排除：GL_LINEAR（更差）、FBO/多 pass/多次缩放、UV 半像素偏移、mipmap、字体缓存容量、字符纹理上传（核心为软件混合）。

修复目标：在保持逻辑 MIDP 布局/度量/坐标、240×320 逻辑帧、存档格式不变的前提下，把字形栅格化提升到 2× 物理分辨率（480×640），并以固定 640×640 letterbox 输出；仅影响 `nano_j2me` libretro 核心，不改 MRP/VMRP、RetroArch 前端 GLUI 或其他核心。

---

## 2. 首选最小方案（方案 A）：2× 物理分辨率 HD 镜像呈现

### 2.1 为什么选它（原型已证实）

- 源码已有 `nj_midp_hd_target/nj_midp_hd_present`、`port.display_hd`、`scaled_face(scale)` 框架；libretro 端口目前未启用。
- host 原型（仅改 `src/port/libretro/nj_port_libretro.c`）已通过：
  - FontMatrix/TextDemo/Star600/TransformFontDemo/M3GStillDemo 等逻辑帧与 1× 基线 **逐字节相同（diff_px=0）**；
  - 完整画面路径（2D 图元、Canvas/GameCanvas/LCDUI buffer、文字/翻译/裁剪/下划线、图像、MMAPI 视频 overlay、M3G clear/background/mesh/sprite、Nokia CanvasItem）经源码核对进入同一屏幕物理镜像；M3G+2D 同帧原型验证通过；
  - 字体指标改善与离线模拟预测一致（真实原型输出 Q10 640→720 1.125× 最近邻）：MEDIUM `core_frac_ink 0.0422→0.3187`、`mean 0.4671→0.6211`、`edge_ramp 8.63→3.11px`；SMALL `core 0.003→0.1747`、`ramp 9.29→3.88px`；《星辰变》SMALL 帧 `core 0.000→0.2239`、`mean 0.3841→0.5555`、`ramp 8.94→3.27px`。
  - 状态序列化/恢复、拒绝坏状态、reset 后恢复、内存映射重发布通过 mock frontend 检查（唯一失败为测试硬编码旧 240×320 基准几何；正式实现需更新断言）。
  - pointer 映射公式（k=2 vs 旧 k=1）在 rotation 0/90/180/270 各 1024 个归一化样本上 **0 mismatch**。
  - rotation 0/90/180/270 的 640×640 输出几何/黑边/内容方向正确。

### 2.2 最小修改文件与函数位置（正式版，不含原型调试代码）

**首选仅修改 1 个文件**：`ra136-adapt/work/src/nano-j2me-src/src/port/libretro/nj_port_libretro.c`。不修改 MRP 目录、不修改 `bb10-mrp/dist`、不修改 RetroArch 前端源码。

| 位置 | 正式实现要求（基于原型审查修订） |
|---|---|
| `nj_lr` 结构体（约 440-465 行） | 增加 `hd_scale`（固定 2）、`hd_front`（640×640 RGB565 输出中转，与 `front` 同角色）。保持 `back`/`front` 逻辑 240×320 不变。**不保留**原型 `NJ_HD_PROTO_LOGICAL_PPM` 调试 dump |
| `lr_read_config()`（约 1958-2045 行） | 在 `s->letterbox` 之后确定 `s->hd_scale = 2`（必须在 `lr_video_init()` 之前，因为 load 顺序是 read_config → video_init → port_init） |
| `lr_video_init()`（约 2173-2245 行） | 逻辑 `fb_w/fb_h`、`back/front` 保持 240×320 RGB565；按 `k=2` 计算输出：letterbox 时 `out_w=out_h=side*k`（默认 640×640），`game_x=(side-native_w)/2`、`game_y=(side-native_h)/2` 仍存逻辑偏移；非 letterbox `out_w=native_w*k`、`out_h=native_h*k`；分配 `send`（out 大小）与 `hd_front`（out 大小）；分配失败必须清理并拒绝 load。支持 rotation 90/270 时 native 宽高交换及其他 `nano_j2me_screen` 尺寸 |
| `lr_port_init()`（约 3474-3540 行） | 在 `lr_video_init()` 之后的 port 初始化中设置 `s->port.display_hd = lr_display_hd; s->port.render_scale = s->hd_scale;`。**保持 `hd_present_any_surface=0`**，不走 `present_canvas_direct()`；`display_present` 仍保留用于降级/无 HD 路径 |
| 新增 `lr_display_hd(void *ud, const nj_surface *frame)` | 在 `s->lock` 内：清 `hd_front`（黑底 bars）；将 `frame`（ARGB8888，`fb_w*k × fb_h*k`，默认 480×640，stride=`width*4`）按 rotation 0/90/180/270 映射到输出游戏区（1:1 物理像素，无额外缩放）；ARGB→RGB565 按行优化处理（原型逐像素循环仅验证用，正式版避免无谓 `memcpy`/函数调用）；同时调用 `lr_blit(s,0,0,fb_w,fb_h)` 更新逻辑 `front` 以保持 save-state 语义；`posted++`、广播、解锁。`frame` 尺寸/格式不符时返回不呈现（保持上一帧安全） |
| `lr_display_present()`（约 3400-3422 行） | 必须保留为 HD 不可用/动态降级（`hd_prepare_screen()` 设置 scale=1）时的兜底：`hd_scale>1` 时在锁内 `lr_blit()` 更新逻辑 front，再用 `lr_hd_from_logical()` 把 240×320 逻辑帧按 2× nearest + 相同 rotation/letterbox 展开到 640×640 `hd_front`（输出几何不可变）；普通 `hd_scale=1` 路径保持原行为。`posted++` 只增一次 |
| `lr_hd_from_logical()`（内部 helper） | 从逻辑 `s->back`（RGB565/XRGB8888）生成 2× `hd_front`；用于 `display_present` 兜底及状态恢复；支持 rotation 0/90/180/270 |
| `lr_pointer_map()`（约 2343-2392 行） | 映射到输出坐标后：若 letterbox 减 `game_x*k`/`game_y*k`；`dx/=k; dy/=k`；clamp 到 `native_w/native_h`；再走原 rotation 分支。原型验证 k=2 与 k=1 逻辑结果一致 |
| `retro_get_system_av_info()`（4617-4632）与首次 `retro_run()` 的 `SET_SYSTEM_AV_INFO`（4682-4691） | 初始/加载后报告 `out_w/out_h=640×640`、aspect=1.0；保留首次 `retro_run()` 发送 `SET_SYSTEM_AV_INFO`（旧前端/Android 安全点） |
| `rtro_run()` 帧复制（约 4785-4810） | 在 `s->lock` 内：若 `hd_scale>1 && hd_front` 则 `memcpy(send, hd_front, out_w*out_h*bpp)`，否则原 `lr_present_copy()`；`consumed = posted`；`video_cb` 仍使用 `out_w/out_h` |
| `lr_apply_state()`（约 3686-3760） | 逻辑 `back/front` 仍按 `fb_w*fb_h*bpp` 恢复，存档格式不变；HD 模式下额外用恢复后的 `back` 重建 `hd_front` 并按输出大小拷入 `send`（不能再用逻辑 `pixels` 拷入 `send`）；`posted++` 一次；确保 `candidate` VM 无旧 `hd_store`（新 VM 下次绘制从逻辑重建） |
| `lr_release_buffers()`（约 4144-4165） | 释放并置空 `hd_front`；load/reset/unload/cycle 后无旧帧残留 |
| 不需要改动 | `nj_gfx.c`、`nj_text.c`、`nj_font.c`、`nj_font_ttf.c`、`nj_ttf.c`、`nj_hd_surfaces.c`、`nj_lib_lcdui.c`（TTF `scaled_face`、HD mirror 和文字坐标路径已存在且经原型验证）；RetroArch 前端/MRP 核心不改 |

**技术差异概括**：

- 修复前：240×320 逻辑字形（em10/12/16 AA）→ 320×320 letterbox → 前端 2.25× nearest（1px 灰边 → 2~3px）。
- 修复后：同一逻辑 240×320 绘制同时维护 480×640 ARGB 物理镜像（TTF em20/24/32）；核心输出 640×640（游戏区 480×640 居中，左右 80px 黑边）；RetroArch 1.3.6 将 640×640 映射到 720×720（1.125× nearest）。逻辑字形度量/advance/行高/坐标不变；`hd_output` 由 640→720 仅最后一步采样；若 HD 分配失败降级，仍输出相同 640 几何（逻辑 2×）避免几何跳变。
- 动态降级/无 HD 时 `display_present` 仍产生 640×640 帧；不会回到 320×320 造成前端几何不匹配。

### 2.3 影响范围

- 仅 `nano_j2me` libretro 核心内部呈现；不改 RetroArch 前端、GLUI 字体、MRP/VMRP/其他核心。
- Java API 语义、字体度量/布局、240×320 逻辑帧、存档格式不变（原型已核对逻辑帧逐字节一致）。
- builtin 字体模式也会运行 2× 物理镜像；scale=2 下内置 2bpp 覆盖级数不变（不引入 scale=3 的 `glyph_filter_weight` 混合缺陷），但清晰度提升主要来自 TTF 物理栅格化；若需同时改善 builtin，应另立任务修正 `nj_text.c` 的位图 HD 过滤，不与本最小修复捆绑。
- 选项 `nano_j2me_font`/`core_options_path` 的配置问题不在本修复范围；`auto` 默认加载 TTF 即可。
- **不得包含**原型中的逻辑帧 dump 调试代码。

---

## 3. 预计效果与验收标准

### 3.1 离线量化指标（原型实际输出 Q10 模拟，640→720 1.125× nearest）

基线（当前 TTF 1×→2.25×）与方案 A（原型实际 2× 输出）：

| 指标（FontMatrix MEDIUM） | 当前 | 原型实测 | 目标 |
|---|---:|---:|---:|
| `core_frac_ink` | 0.0422 | **0.3187** | ≥0.25 |
| `mean_cover_ink` | 0.4671 | **0.6211** | ≥0.58 |
| `edge_ramp_px_mean` | 8.63 | **3.11** | ≤4.0 |
| `grad_rms` | 0.2572 | **0.4099** | ≥0.35 |
| `mid_frac_ink` | 0.8183 | 0.5798 | 下降且无断笔 |

SMALL（《星辰变》实际使用档位）：

| 指标 | 当前 | 方案 A 原型 | 目标 |
|---|---:|---:|---:|
| `core_frac_ink` | 0.003 | **0.1747** | ≥0.12 |
| `mean_cover_ink` | 0.422 | **0.5639** | ≥0.52 |
| `edge_ramp_px_mean` | 9.29 | **3.88** | ≤5.0 |
| `grad_rms` | 0.220 | **0.3667** | ≥0.30 |

《星辰变》600 帧：`core_frac_ink 0.000→0.2239`、`mean 0.3841→0.5555`、`edge_ramp 8.94→3.27px`、`grad 0.2126→0.3618`。

离线验收同时要求：
- 所有受控样例（中文/英文/数字/标点/大小写/全角标点）无断笔、缺字、重影；
- 同一 `FontMatrix`/`TextDemo`/《星辰变》/`TransformFontDemo`/`M3GStillDemo` 的**逻辑 240×320 帧与基线逐字节一致**（原型已实测 diff_px=0；滚动/动态游戏因异步帧相位不能直接按同帧比较）；
- HD 输出完整画面：2D 图元/Canvas/GameCanvas/文字/翻译/裁剪/下划线/图片、MMAPI 视频、M3G mesh/sprite、Nokia item 等均与逻辑帧几何对应，无背景/前景缺失；
- rotation 0/90/180/270、`nano_j2me_screen` 各尺寸输出几何/黑边/pointer 正确。

### 3.2 必须执行的回归测试

1. **构建与单测**：主机 `NJ_BUILD_TESTS=ON` 全量核心测试与 `check_libretro_fonts.sh`、`check_libretro_option_matrix.py`、`check_libretro_determinism.sh`、`test_libretro_frontend`、state/cheat/input 检查。**更新 mock frontend 中 `av_base_geometry` 断言**（旧 240×320 期望不再适用；应断言新输出几何 640×640 或按配置分支）。
2. **HD 降级故障注入**：强制 `hd_prepare_screen()` 分配失败使 scale→1，验证 `display_present` 兜底输出 640×640、无黑屏/几何跳变/旧帧，pointer 映射仍一致。
3. **状态兼容**：HD 模式中途保存/读取、拒绝坏状态、reset 后读取、读档后连续多帧绘制；确认 `hd_front` 重建正确；旧逻辑状态兼容；`hd_store` 生命周期无泄漏/悬空指针。
4. **显示/输入**：240×320、176×208、128×160、320×240；rotation 0/90/180/270；letterbox on/off；pointer 四角/中心/旋转；`nano_j2me_screen` 动态变化；MMAPI 直接视频、透明图片/mask/XOR/旋转图片、Nokia CanvasItem/TextEditor、Mascot、M3G Skin/Morph/Sprite。
5. **字体回退**：`auto`（system `font.ttf`）、`system`、`builtin`、缺失/损坏 TTF；TTF 缺字回退内置 CJK。
6. **性能/内存**：在 host 对照基线测 2D/3D 场景；正式实现应优化 `lr_display_hd()` 的逐像素 RGB 转换（原型 host CPU 已为基线 3.2–3.6×，含未优化转换；不能据此推断 Q10）；记录核心缓冲、物理镜像、TTF scaled face、前端 1024 纹理/空缓冲内存（见 §3.3）。
7. **Q10 真机（单独授权后）**：安装测试包/核心（本轮禁止），同一文本画面 720×720 截屏对比；测 2D/3D 帧率、RSS/显存、触摸 pointer、存档/读档、旋转、builtin 回退、退出/重载、MRP/GLUI 无回归；只读确认 `GL_MAX_TEXTURE_SIZE`/1024 纹理与 `SET_SYSTEM_AV_INFO` 全驱动 reinit 正常。

### 3.3 风险与缓解（审查修订）

| 风险 | 影响 | 缓解/验证 |
|---|---|---|
| 2× 物理镜像使所有绘制像素量增加（原型 host CPU 3.2–3.6×），Q10 Krait 1.5GHz 可能掉帧 | 性能 | 正式版优化 RGB 转换（按行/避免重复拷贝）；先 host 测 2D/3D；Q10 授权后测代表 2D RPG + 3D/M3G；不达标则增加核心选项关闭/降档，默认值以真机数据决定 |
| 输出 640×640 使 RetroArch 1.3.6 `SET_SYSTEM_AV_INFO`→`CMD_EVENT_REINIT`→全驱动 reinit，tex 1024×1024；前端增量 12.0 MiB、核心增量 2.54–3.44 MiB，总计约 14.5–15.4 MiB；1024 纹理/Adreno200 上限未确认 | 内存/兼容 | 精确拆分见 `proto/memory_breakdown.json`；设备日志仅确认 Adreno200 EGL，`GL_MAX_TEXTURE_SIZE` 为 UNKNOWN；真机验证；若 1024 不可用需重新评估输出几何/方案 |
| `display_present` 兜底与 `display_hd` 输出几何不一致 | 黑屏/拉伸/几何跳变 | 原型已固定 `hd_scale>1` 时两个回调都输出 640×640；`display_present` 用逻辑 2× 重建；补故障注入测试 |
| pointer 坐标错位 | 输入退化 | 原型公式 k 缩放 + letterbox 偏移；0/90/180/270 样本对比 0 mismatch；真机四角/中心/旋转验证 |
| 存档/读档时物理镜像与逻辑帧不同步 | 读档花屏/旧帧 | 逻辑 `back/front` 存档格式不变；`lr_apply_state()` 用恢复的 `back` 重建 `hd_front` 再拷入 `send`；mock state 检查/多帧测试 |
| 内置字体 scale=3 `glyph_filter_weight` 混合缺陷 | 内置模式清晰度/潜在回归 | 最小方案只用 scale=2（内置 2bpp 覆盖级数不变）；内置清晰化另立任务 |
| 静态逻辑帧一致但动态异步游戏帧相位差异 | 误判回归 | 以静态/可控夹具验证逻辑帧逐字节一致；动态游戏用真机视觉/功能回归，不要求跨速度逐帧一致 |
| 改动污染正式基线 | 交付风险 | 只在独立授权后改正式源树/独立构建；不改冻结 RC/BAR；提交与设备操作另行授权 |

---

## 4. 实施顺序（审查建议采纳）

1. **源码审计/边界确认**：已完成（见 `JAVA-FONT-HD-PREIMPLEMENTATION-AUDIT.md`，已核对 HD 生命周期/完整画面/坐标/状态/几何/内存）。
2. **host 最小原型**：已完成（只改 `nj_port_libretro.c` 的独立实验原型；逻辑帧 diff=0、M3G+2D 完整、旋转/状态/pointer 检查通过）。
3. **正式实现前的剩余离线验证**：补动态降级故障注入与上述未覆盖画面回归，优化 `lr_display_hd()` 逐像素转换，补齐 mock frontend 新几何断言。
4. **独立 host 性能评估**：按静态文字/滚动文字/2D RPG/3D/M3G 分类测帧率/CPU/RSS/内存；与基线对比。
5. **Q10 真机验收（仅获得单独授权后）**：生成测试 BAR、安装、视觉/性能/输入/状态/回归验证；任何设备写入另行授权。
6. **正式 RC 发布**：仅在真机验收通过且获得明确授权后讨论。

## 5. 备选方案（不优先）

- **B. 仅改 TTF 小字号栅格化质量（hinting/覆盖曲线）**：不增加输出分辨率，2.25× 放大后仍低分辨率栅格，需额外实现/实验；仅作为 Q10 性能不足以启用 2× 时的后续研究，不作为当前首选。
- **C. 默认 builtin/1bpp**：会改变字宽/字高/布局/覆盖范围，不满足不破坏原布局与字符覆盖要求。
- **D. 前端过滤/整数缩放/更高输出分辨率**：线性更差；整数 2x 只略减绝对边宽不改善源字形；提高前端分辨率只放大已有软边；均不解决根因。
