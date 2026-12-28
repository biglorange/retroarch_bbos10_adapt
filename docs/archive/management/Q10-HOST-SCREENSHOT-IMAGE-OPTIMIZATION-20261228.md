# Q10 Host 截图后处理与 Agent 图片优化维护报告（2026-12-28）

> 独立维护任务报告；项目保持 `PROJECT-CLOSED / MAINTENANCE-ONLY`，不创建 M13，不修改 M11 正式基线/历史证据，未 push。当前权威状态见 [`../../../PROJECT-STATE.md`](../../../PROJECT-STATE.md)。本任务不重复 Q10 真机采集/传输，不操作 Q10 设备、不修改其他子仓库或受保护路径。

## 1. 范围、现状核实与文档/源码差异

任务目标：基于实际传输的 raw 数据与元数据完成 Host 校验/stride padding 去除/像素格式转换/无损图片编码，增加与 Provider/模型解耦的 Agent 图片优化与回退，并接入现有 `q10ctl` Host 截图流程；验证 Host 后处理、图片优化与 Agent 实际收图。

**结论：`PASS WITH ISSUES`**。Host 后端处理、Agent 图片优化与最小 Agent 收图路径已实现并通过离线测试；实际优化图片已由当前 OpenCode `read` 工具送入当前模型并正确识别。明确限制：OpenCode 当前接口不会自动拦截/替换 `q10ctl` 输出附件，Agent 必须显式读取 `screenshot.agent_image.path`（最小集成，非自动附件注入）；本任务按边界未重新采集 Q10 真机截图/传输，使用已完成传输的 raw 样本与实际归档样本；未取得 Provider token 用量，故视觉 Token/模型成本下降 `NOT VERIFIED`。

现状核实（基线为根仓库 `main` `9065256`，工作区干净；子仓库未修改）：

- 已讨论/已实现/已接入/已测试（任务开始前已有）：`q10ctl` 1.9 已有设备 raw stride 流式传输与 Host `capture_root_screenshot`→`save_screenshot_artifact`→`bgra_raw_to_rgb`→`encode_png_rgb` 链路；固定 `RGBA8888`/`BGRA` 校验、stride padding 去除、无损 `screenshot.png`、`meta.json`、`SHA256SUMS`、阶段耗时；离线测试 267 项通过；历史 Q10 720×720 真机截图证据在 `out/logs/test-runs/` 与 `Q10-NATIVE-SCREENSHOT-OPTIMIZATION-20261226.md`。
- 任务开始前缺失（文档“Host 后处理已完成”未覆盖的边界）：Host 仍硬编码 `format=RGBA8888`/`pixel_order=BGRA`（不能按元数据区分 RGBA/BGRA/其他四字节通道顺序），未做独立 Agent 图片优化/参数配置/失败回退/`agent_image` 路径字段，未核实 OpenCode 图片附件机制，也没有 Agent 实际收到优化图后的可验证链路。因此“文档记录 Host 后处理完成”仅对固定 BGRA→RGB+PNG 的旧范围成立，不等于本任务要求全部完成。

## 2. Host 截图后处理实现与实际调用路径

实际调用链仍为现有 `q10ctl screenshot` / `q10ctl capture`：`connect` → `capture_root_screenshot(host)` → `save_screenshot_artifact(run_dir, shot, image_optimization_config(args))` → `meta.json`/`SHA256SUMS`；`capture` 另拉日志/状态，`collect-logs` 不走截图。

- **元数据/数据校验**：`validate_screenshot_metadata` 强制校验 `width`/`height`/`stride`/`format`/`pixel_order`/`raw_bytes` 字段存在、类型为严格整数（拒绝 bool）、尺寸/像素/字节上限、`stride >= width*bpp`、`raw_bytes == stride*height == len(payload)`，并校验可选 `raw_sha256` 与载荷 SHA256 一致；格式/顺序不支持、元数据缺失、长度不匹配、截断/多余字节、校验和不符均抛错并由 `capture_root_screenshot`/`save_screenshot_artifact` 返回 `screenshot.status="failed"`，exit `3`，不写 `screenshot.png`/优化图。`format` 与 `pixel_order` 分别校验、不做名称一致性交叉校验，通道排列唯一以传输的 `pixel_order`（RGBA/RGBX 任意排列，含 `XRGB`/`XBGR`）为准。
- **元数据驱动像素转换**：`raw_pixels_to_rgb`/`raw_screenshot_to_rgb` 支持 `RGBA8888`/`BGRA8888`/`ARGB8888`/`ABGR8888`/`RGBX8888`/`BGRX8888`/`XRGB8888`/`XBGR8888`，按 `pixel_order` 任意重排 R/G/B（兼容 `RGBA`/`BGRA`/`ARGB`/`ABGR`/`RGBX`/`BGRX`/`XRGB`/`XBGR`）；尺寸/stride 完全取元数据，不硬编码 720×720/2944/BGRA。每行仅取 `row_bytes=width*bpp` 并忽略 padding 字节，保留全部有效行列与边缘像素；不裁剪画面，不把黑边/留白当作 stride padding。
- **无损原图**：`encode_png_rgb` 以元数据实际宽高编码全分辨率 RGB PNG；`_atomic_write_bytes` 原子写入 `screenshot.png`，拒绝覆盖已有 `screenshot.png`；`source` 记录真实 format/order/stride/row_bytes/row_padding_bytes/bytes_per_pixel/raw SHA256，`timings.host` 记录 validate/convert/png/write/optimize/total。原图是后续优化的只读输入，永不覆盖。
- **兼容性**：保留 `bgra_raw_to_rgb(data,width,height,stride)` 包装接口用于旧调用；`save_screenshot_artifact` 保留原有字段和默认行为，并新增 `optimization`/`optimized`/`agent_image`。

## 3. Agent 图片优化策略、配置、回退与集成

- **默认策略（Provider/模型无关、保守）**：`enabled=true`、`format=webp`、`mode=lossless`、WebP `method=4`、`max_width=0`/`max_height=0`（默认不缩放、保留原生分辨率与全部文字/UI 细节）、`quality=90`（仅 lossy 时使用）、`crop=off`。Pillow/PIL 为 Host 运行时可选依赖（完整离线图片回归测试需 Pillow）；优化在无损 `screenshot.png` 写入之后运行，结果写独立 `screenshot.optimized.webp`（或配置 `.png`/`.jpg`），不覆盖原图；编码后解码验证尺寸，lossless 模式逐字节校验 RGB 像素一致；默认样本使用无损 WebP 在保持像素完全一致前提下减小体积。
- **参数覆盖**：CLI（`screenshot`/`capture`）`--image-optimize`/`--no-image-optimize`、`--image-format {webp,png,jpeg}`、`--image-mode {lossless,lossy}`、`--image-quality 1..100`、`--image-method 0..6`、`--image-max-width`/`--image-max-height`、`--image-crop X,Y,W,H`；环境变量 `Q10CTL_IMAGE_OPTIMIZE`/`_FORMAT`/`_MODE`/`_QUALITY`/`_METHOD`/`_MAX_WIDTH`/`_MAX_HEIGHT`/`_CROP`（CLI 覆盖 env，env 覆盖默认）。`png` 仅 lossless；`jpeg` 仅 lossy；`max_width/height` 按比例向下缩放但不放大；参数不包含 Provider/模型名。
- **裁剪策略**：黑边/留白裁剪默认关闭，不通过图像内容猜测；仅显式 `--image-crop`/`Q10CTL_IMAGE_CROP` 对优化副本生效，原图保持全尺寸；元数据记录 `crop.requested`、`crop.applied`、有效矩形 `x/y/width/height` 与跳过原因；语法错误/越界/负值均回退为不裁剪并记录原因，不静默裁剪。测试包含默认黑边保留与显式裁剪区域像素校验。
- **失败回退**：Pillow 不可用、格式/模式不支持、编码/解码/像素验证失败、输出已存在、配置非法或异常均返回 `optimization.status="fallback"`、`fallback=true` 和原因，`screenshot.png` 保留并作为 `agent_image`（`source="lossless_original"`）；截图捕获/归档仍成功。Host 原始数据校验或 PNG 编码失败则明确 `screenshot.status="failed"`（exit 3），不生成部分图片。
- **元数据与调用链集成**：`screenshot.optimization` 记录 params、source/output 文件/SHA256/字节/尺寸、crop/resize、`timings_ms`（read/decode/transform/encode/verify/write/total；Host 另有 optimize_ms/total）；`screenshot.optimized` 输出对象；`screenshot.agent_image` 及结果/meta 顶层 `agent_image` 记录 `file`、`path`、`file_uri`、`media_type`、`format`、`width`、`height`、`bytes`、`sha256`、`status`（`optimized`/`fallback_original`/`disabled_original`）、`source`、`fallback`、`recommended_tool="read"`；`SHA256SUMS` 自动包含原图与优化副本。`--json` 与人类输出均展示 Agent 图片路径；优化文件默认保留在 `out/logs/test-runs/<run_id>/`，不覆盖历史 run。
- **OpenCode 实际机制基线（2026-12-28）**：OpenCode v2.6.7；`/api/model/default` 为 `opencode-go/deepseek-v4.1-flash`（DeepSeek V4.1 Flash 1214），`capabilities.input=["text","image"]`；当前项目/全局配置无 `media` 覆盖，按文档默认 `media.image.auto_resize=true`、`max_width=2000`、`max_height=2000`、`max_base64_bytes=5242880`；`read`/附件支持 PNG/JPEG/GIF/WebP、源读取上限 20 MiB；超限时按比例缩放并尝试更小 PNG/JPEG 编码（可能改变 media type）或拒收；无图片分块处理；Provider/模型自身限制仍在其后生效。实际使用 OpenCode `read`（`image/webp` 附件）验证了优化图片可被当前模型接收并识别（见 §5）；因 720×720、347,214 B（base64 约 463 KiB）远低于默认阈值，本次没有二次缩放/转码/裁剪。OpenCode 不自动拦截/替换 `q10ctl` stdout/文件附件，故最小可行集成是 q10ctl 返回明确 `agent_image.path`/`file_uri`，由 Agent 显式调用 `read`；这是需明确记录的显式步骤，不能描述为自动附件注入。

## 4. 修改文件、测试与性能

修改文件（仅根仓库 Host 工具/测试/文档）：

- `tools/deploy/q10ctl`：版本 1.10；新增元数据校验、多格式/通道顺序转换、原子 PNG 写入、Agent 图片优化/参数解析/裁剪/回退/`agent_image`/`optimization` 集成与 CLI 参数。
- `tools/deploy/test-q10ctl.py`：更新旧固定 BGRA 断言并新增 Host/优化回归（332 passed / 0 failed，启动前基线 267）。
- `tools/deploy/README-q10ctl.md`：1.10 截图后处理/优化/字段/配置/OpenCode 集成限制。
- `docs/operations/Q10-DEVICE-OPERATIONS.md`：截图工具版本/归档/外部覆盖边界摘要更新（不复制 CLI 细节）。
- `docs/INDEX.md`、`PROJECT-STATE.md`：登记本报告与当前工具状态。
- 新增本报告。

测试覆盖与结果：

- `python3 tools/deploy/test-q10ctl.py`：**332 passed, 0 failed**（新增 65 项断言：多尺寸/stride padding/8 种 pixel_order、元数据与载荷错误、Host PNG 与编码失败、连续保存不覆盖、优化默认/环境/CLI 参数、WebP/PNG lossless、WebP/JPEG lossy、格式/模式冲突回退、Pillow 不可用回退、显式裁剪/默认不裁剪/越界与非法语法回退、禁用/优化编码失败/无效配置回退、Provider/模型解耦、CLI 范围校验、截图/归档 `agent_image`（含 disabled/fallback/optimized 状态）/`SHA256SUMS` 与既有回归）。证据 `.work/q10-agent-image-20261228/q10ctl-test-final.log`。
- `sh tools/deploy/selfcheck.sh`：**59 passed, 0 failed, 1 skipped**（既有并发 prune `KNOWN LIMITATION`；日志 `.work/q10-agent-image-20261228/selfcheck-final.log`，不重跑设备）。
- `python3 -m py_compile tools/deploy/q10ctl tools/deploy/test-q10ctl.py`：PASS。
- 真实 Host 样本（不操作 Q10，使用已有传输 raw 与已有归档）：详细性能与像素校验见 §5/§7；Q10 真机重新采集/传输 `NOT TESTED`（任务明确不重复）。

关键基准结果（Host）：现有实际 Q10 720×720 `raw=2,119,680 B`/`stride=2944`（64 B 行 padding）/BGRA 样本经新 Host 处理：validate 0.02 ms、convert 3.85 ms、PNG encode 92.39 ms、write 0.30 ms、optimize 702.60 ms、Host total 805.36 ms；`screenshot.png` 509,489 B；lossless WebP 347,214 B（68.15%，像素完全一致）；优化细分 decode 35.20/encode 649.21/verify 15.50/write 0.24 ms。现有 6 张真实归档截图的优化体积比为 17.0%–67.5%（详见 `.work/q10-agent-image-20261228/benchmark.json`）；320×180 文本/UI 夹具 PNG 5,053 B → WebP 2,320 B（45.9%，15.42 ms，像素一致）。这仅说明体积变化，不宣称视觉 Token 或模型成本下降（未取得 Provider usage，`NOT VERIFIED`）。

## 5. Agent 实际收图验证与未验证事项

- 实际调用链验证：`q10ctl` 输出 `agent_image.path`（示例 `.work/q10-agent-image-20261228/actual-raw-run/screenshot.optimized.webp` 与 `fixture/screenshot.optimized.webp`）→ 在 OpenCode 会话中显式调用 `read` 读取该 WebP → 工具返回 `Image read successfully ... [image/webp]` 并实际附带到当前模型输入。当前模型/Provider：`opencode-go/deepseek-v4.1-flash`（OpenCode v2.6.7；默认配置无 `media.image` 覆盖）。
- 夹具可辨识性：320×180 优化图被模型识别出标题 `Q10 AGENT IMAGE CHECK`、`STATUS: OK code=42 build=20261228`、代码 `def add(a,b): / return a + b`、红/绿/蓝三色块及右侧 `MENU / 1 Run / 2 Save`；真实 720×720 raw 样本优化图被识别为锁屏界面（时间 `3:17`、日期 `12月26日周六`、电量 `49%`、电池/铃铛/蓝牙/WiFi 状态图标、天空壁纸与右下相机图标）。默认 lossless 无损路径像素与源图完全一致；未放大/裁剪文字和 UI。
- 技术限制：上述 `read` 是当前架构下最小可行集成，需 Agent 按 `screenshot.agent_image.path` 显式发起；OpenCode 不能自动把 q10ctl 生成文件替换为已有用户附件。Provider/模型变更、图片输入格式/尺寸/base64 限制、多模态能力需重新评估；失败时回退无损 `screenshot.png` 并将参数独立于 Provider/模型。
- `NOT TESTED` / `NOT VERIFIED`：本任务未重新操作 Q10 真机采集/传输（按用户边界），Q10 live `q10ctl screenshot` 端到端未重跑；未在实际 Q10 上重新验证新代码（使用已有传输 raw 与历史归档样本）；未测试其他 Provider/模型、OpenCode web/desktop 手工附件拖放、超限二次缩放链路、Provider 侧实际限制与用量/token/Cost 节省（`NOT VERIFIED`）；本任务未构建 BAR/完整 QNX 链接，不涉及设备写入。

## 6. 证据与复现位置

- 实际 raw 样本：`.work/q10-native/native.raw`（2,119,680 B，SHA256 `639c8e7c43dd6114178836be3ee3d0ed415293000da1de0b3540dbf01423bd62`）；历史 Q10 归档：`out/logs/test-runs/20261226T090640Z-p3-final-home-shot-7b0423/meta.json`（720×720, stride 2944, device setup 10.07/read 7.05/copy 8.06/write 430.07/total 456.25 ms, helper session 2540.3 ms, 旧 Host convert 6.3/png 76.88/write 0.15/total 83.41 ms）等既有样本只读。
- 本次离线产物/日志（未入 Git）：`.work/q10-agent-image-20261228/benchmark.json`、`actual-raw-run/{screenshot.png,screenshot.optimized.webp}`、`fixture/{screenshot.png,screenshot.optimized.webp,result.json}`、`opencode_baseline.json`、`agent-receipt.md`、`agent-receipt.json`；Host 测试日志 `.work/q10-agent-image-20261228/q10ctl-test-final.log`、selfcheck 日志 `.work/q10-agent-image-20261228/selfcheck-final.log`。
- 审查材料包位于 `/tmp/opencode/review-q10-host-image-20261228`（短期审查快照，不写入仓库）；审查记录见 §8。

## 7. 验证汇总

| 验证项 | 结果 | 证据/说明 |
|---|---|---|
| `tools/deploy/test-q10ctl.py` | **PASS**：332 passed, 0 failed | `.work/q10-agent-image-20261228/q10ctl-test-final.log`；覆盖元数据/格式/通道顺序、padding、错误/编码失败、优化/回退/裁剪/参数解耦、截图归档集成 |
| `python3 -m py_compile` | **PASS** | `q10ctl`、`test-q10ctl.py` |
| `tools/deploy/selfcheck.sh` | **PASS**：59 passed, 0 failed, 1 skipped | `.work/q10-agent-image-20261228/selfcheck-final.log`；1 skipped 为既有 known concurrent-prune limitation |
| 现有 raw 样本 Host 后处理 | **PASS** | `.work/q10-agent-image-20261228/actual-raw-run`：509,489 B PNG，像素一致；validate/convert/PNG/optimize/Host 805.36 ms |
| 现有真实截图样本优化 | **PASS** | 6 张 720×720 归档：17.0%–67.5% 大小比例，全部像素一致；`.work/q10-agent-image-20261228/benchmark.json` |
| Agent 实际收图 | **PASS（最小显式 read 集成）** | OpenCode `read` 返回 `[image/webp]`；模型识别夹具文本/代码/状态/UI 与真实 Q10 锁屏；`.work/q10-agent-image-20261228/agent-receipt.md` |
| Q10 真机重新采集/传输 | `NOT TESTED` | 按任务边界未执行设备操作 |
| Provider/模型视觉 Token/Cost 节省 | `NOT VERIFIED` | 无 Provider usage 证据；仅记录文件体积 |
| QNX 前端完整链接/BAR 构建 | `NOT TESTED` | 本任务是 Host q10ctl 工具与图片处理；未改子仓库 |

## 8. 独立只读审查记录

- **初次完整只读审查（Reviewer1，2026-12-28）**：材料包 `/tmp/opencode/review-q10-host-image-20261228/`（`changes.txt` 完整 tracked diff + 新增报告全文；`material.md`、`q10ctl-test-final.log`、`selfcheck-final.log`、`benchmark.json`、`agent-receipt.md/json`、`opencode_baseline.json`）。覆盖全部变更文件与核心实现/测试/文档及证据核对；结论 **ACCEPTED WITH NOTES**，无 MUST_FIX；提出 SHOULD_FIX S1（文档 `recommended_tool` 字段名/`agent_image.status` 枚举不一致）、S2（`SCREENSHOT_TOOL`/docstring 旧 BGRA 与 `crops padding` 描述）、S3（XRGB/XBGR、JPEG、格式/模式冲突、Pillow 不可用、禁用优化 artifact 等测试覆盖不足），以及 O1–O6 可选事项。审查者未独立重跑测试、未操作 Q10 设备、未验证 Provider token/Cost（已如实标注）。
- **主 Agent 处理与定向复审（2026-12-28，Reviewer1）**：按材料包更新版核验修复。S1 已统一为 `recommended_tool="read"` 并补充 `status` 枚举与断言；S2 已更新 `SCREENSHOT_TOOL["method"]`/`capture_root_screenshot` docstring 为元数据驱动语义；S3 已补 XRGB/XBGR 等测试，测试 332 passed / 0 failed、selfcheck 59 passed / 0 failed / 1 skipped；O2 已在 README 注明完整图片回归测试需 Pillow，O4 已在报告注明 format/pixel_order 不做名称一致性强校验，O5 已补 §6 路径并在本节填实，O6 已为 `encode_png_rgb` 增加总像素上限检查。O1（`_atomic_write_bytes` 极端并发 TOCTOU 理论窗口）与 O3（非法 env 优化配置回退仅写 metadata）按设计/低风险保留记录。定向复审结论 **ACCEPTED WITH NOTES**，无 MUST_FIX/SHOULD_FIX；可选残留为未单独断言 `fallback_original` 字面值、`encode_png_rgb` 越界上限无独立单测、极端并发理论窗口。未引入新功能/安全/回归问题；真机重采 `NOT TESTED`、Provider 视觉 Token/成本 `NOT VERIFIED` 保持如实声明。
- **最终结论**：本任务维持 **`PASS WITH ISSUES`**：核心 Host 后处理、无损原图、Agent 优化/配置/回退/最小 `read` 集成、测试与文档已通过审查；Q10 真机重采/端到端与 Provider token 成本不在本次验证范围，OpenCode 无自动附件替换为已知限制。
