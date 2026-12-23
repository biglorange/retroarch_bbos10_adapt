# JAVA-FONT-HD-STATIC-REVIEW — 方案 A 正式补丁静态审查报告

日期：2026-12-20
审查对象：`ra136-adapt/experiments/java-font/impl/formal-hd.patch`
（SHA256 `c6e1c7543eaffb626eaadfae8658f5dca3488676efd1da8563b10eec697dea8d`，695 行；仅涉及 `nj_port_libretro.c` 与 `test_libretro_frontend.c`）
审查依据：
- `ra136-adapt/JAVA-FONT-HD-DESIGN-FREEZE.md`
- 独立工作副本 `/tmp/opencode/java-hd-impl/src` 与正式树应用后的 `ra136-adapt/work/src/nano-j2me-src/`
- `ra136-adapt/experiments/java-font/impl/evidence/`

审查方式：独立 Reviewer 子代理做**静态代码审查**；子代理不运行构建/测试、不操作设备。本文档记录两轮审查结论、问题与关闭情况。

---

## 1. 第一轮审查：REQUEST CHANGES

### Blocker / Major

1. **逐像素 `memcpy`/helper 未满足冻结 §5.2 性能实现要求**
   - 位置：原型化实现中 `lr_display_hd()` 的 180/90/270 分支与
     `lr_hd_from_logical_locked()` 旋转路径仍逐像素 `memcpy()`。
   - 要求：移除逐像素 helper/`memcpy`，按行/列直接处理。

2. **旋转几何断言存在假阳性**
   - 位置：`test_libretro_frontend.c` 的 `av_base_geometry_hd` 原来
     `base_ok = portrait || rotated_ok`，即使 rotation=90/270 也接受未旋转尺寸。
   - 要求：90/270 时只有核心调用 `SET_ROTATION` 才允许未旋转尺寸；内部旋转必须报告交换后尺寸。

3. **正式测试未覆盖 bpp=4 与故障降级**
   - 原型测试前端只接受 RGB565 / 按 `width*2` 处理 pitch；无法证明 XRGB8888 bpp=4。
   - 故障降级（HD 分配失败→`display_present`）需要可重复验证。

### Minor

4. 几何覆盖矩阵没有随测试修改自动覆盖；需补充执行记录/证据。

### 第一轮确认的无问题项

- RGB565 截断公式与冻结一致，小端双像素打包静态等价。
- rotation 0/90/180/270 坐标映射与 `lr_blit` 一致。
- stride/对齐/bpp 分支未发现直接越界风险。
- 双缓冲/锁边界：`display_hd` 锁内更新 `hd_front`/`front`/`posted`，`retro_run` 锁内拷贝 `send`，未见明显竞争。
- 状态恢复从逻辑 `back` 重建 HD 帧方向正确。
- 仅涉及两个允许文件；未见新选项或原型 dump。

---

## 2. 修订内容（对应第一轮问题）

1. **移除 HD 路径逐像素 `memcpy`/helper**
   - `lr_565_row_from_argb()` 改为行级直接 typed pointer 读写（`const nj_u4 *` / `nj_u2 *`），保留冻结的小端双像素位运算公式。
   - `lr_display_hd()` 的 rotation 180 直接读写 32-bit/16-bit 数组；rotation 90/270 按源列遍历、目标行连续写入直接 typed pointer；无逐像素 `memcpy` 或 `lr_hd_put565` 调用。
   - `lr_hd_from_logical_locked()` 的 rotation 0 直接按行写 2× 像素，rotation 90/180/270 直接写 `k×k` 块；仅保留整行/整块 `memcpy`（`k` 行复制、rotation 0 bpp4 行复制、`send` 拷贝）。
   - 增加 `frame->pixels` 4 字节对齐、`frame->stride` 4 字节对齐/最小长度校验；`s->back`/`hd_front` 来自 `calloc` 且行步长/偏移满足 typed 访问对齐。

2. **修正旋转几何断言**
   - `plain_allowed = !rot_swaps || g.env.rotation_set;`
   - `base_ok = (portrait && plain_allowed) || rotated_ok;`
   - rotation=90/270 且核心未调用 `SET_ROTATION` 时，返回未旋转尺寸将失败。

3. **bpp=4 测试能力**
   - `test_libretro_frontend.c` 新增 `--pixel-format xrgb8888`：
     - 前端只接受 XRGB8888（拒绝 RGB565，迫使核心回退）；
     - `h_video` 按 4bpp 检查 `pitch=width*4`、统计/哈希；PPM dump 支持 XRGB；
     - 断言 `env_pixel_format_xrgb8888`。
   - 实跑 `--pixel-format xrgb8888 --frames 30`（含 serialize/restore）：
     `[summary] checks=45 failed=0 skipped=0`，日志见
     `evidence/test_libretro_frontend_xrgb.log`。

4. **故障降级验证**
   - 冻结禁止正式代码加入临时环境变量/测试钩子；为不改变正式契约，使用独立
     validation-only 源码副本将 `nj_hd_surfaces.c` 的 `HD_BYTE_LIMIT` 设为 1 字节，
     强制 `HD 2x SSAA=1 -> 1x SSAA=1` 降级；正式补丁不包含此修改。
   - 验证输出保持 640×640，且与 baseline 320×320 的 2× nearest 逐像素一致：
     RGB565/XRGB8888 × rotation 0/90/180/270 全部 8/8 PASS（`fallback_matrix.json`）。

5. **几何矩阵与边界证明**
   - 外部脚本 `tools/run_validation.py` 由 `harness_impl` 实跑：
     4 screen × 4 rotation × letterbox on/off = **32/32 PASS**。
   - 第二轮 Minor 提到的 bbox 容差已修正：几何矩阵改用填满整个 Canvas 的
     `LoopDemo` 夹具，要求非黑 bbox **严格等于**期望游戏区（不再只要求“位于内部”）。
     重新生成 `geometry_matrix.json`：**32/32 PASS，0 个非精确 bbox**。
   - 说明原 `FontMatrix` 在 128×160 下自身画面只有 150 行内容（baseline 1× 同样
     只有 150 行），并非 HD 几何错误；改用 `LoopDemo` 后严格边界证明通过。

6. **显式冻结项**
   - `lr_port_init()` 显式设置 `s->port.hd_present_any_surface = 0;`。

---

## 3. 第二轮审查：APPROVE WITH COMMENTS

Reviewer 复核结论：**前次 Major 已关闭**；结论 **APPROVE WITH COMMENTS**。

### 第二轮确认

- 前次 Major 已关闭：HD 路径按行/列直接访问像素；旋转几何断言不再无条件接受未旋转尺寸；增加 bpp=4 协商测试。
- Typed pointer 对齐：HD 源检查 `pixels`/`stride` 4 字节对齐；逻辑缓冲来自 `calloc`，行步长和输出偏移在固定尺寸下对齐成立；未发现明显越界/越权访问。
- 端序：RGB565 双像素打包仅在 little-endian 编译宏成立时启用，否则回退标量；bpp=4 原始字节复制与测试 PPM 解码依赖 little-endian，BB10/QNX ARM 目标符合该假设（不声称可移植到 big-endian）。
- 冻结契约：`HD_SCALE=2`、显式 `hd_present_any_surface=0`、无新运行时选项/调试 dump、允许文件范围符合要求。
- 旋转方向、pointer 等价性、fallback、bpp=4、逻辑帧不变量有随附证据支持。

### 第二轮唯一 Minor

1. `geometry_matrix.json` 中 128×160 个别 bbox 与 expected_game_box 不同但仍判 PASS，不能单独证明精确游戏区边界。
   - **已关闭**：改用 `LoopDemo` 全画布夹具后严格要求 `bbox == expected_box`，重新生成 32/32 PASS、0 个容差案例（`evidence/geometry_matrix.json`）。

### 审查范围声明

Reviewer 未重新执行构建、测试或设备操作；构建/QNX/回归结果由主控实际执行并记录在 `JAVA-FONT-HD-IMPLEMENTATION-REPORT.md` 与 `impl/evidence/`。Q10 真机行为仍为 UNKNOWN，需单独授权验证。

---

## 4. 最终结论

- **静态审查结论：APPROVE WITH COMMENTS（已无 Blocker/Major；第二轮 Minor 已通过严格几何边界矩阵关闭）。**
- 允许进入后续阶段；Q10 真机验收、BAR 构建/安装、Git commit/push、RC 发布仍需单独授权。
