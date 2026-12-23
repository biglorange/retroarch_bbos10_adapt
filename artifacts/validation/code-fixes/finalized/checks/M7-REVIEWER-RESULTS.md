# M7 独立 Reviewer 最终复核记录

审查日期：2026-12-23。四个审查均由独立 `reviewer` 只读子 Agent 执行，未修改文件、未运行构建或设备操作。主 Agent 另行实际执行了 M7 复验并核对代码/测试/日志/ELF/哈希。

## 1. RetroArch

- 审查会话：`ses_d614f21f7ffeaxABDet9B5LPs0`；最终结论：**可提交**。
- MUST_FIX：无。
- SHOULD_FIX：无。
- NOTE：
  - Host 测试直接 `#include` 真实驱动源码，runner 使用 ASan/UBSan，未定义 NDEBUG，无空断言/绕过。
  - `platform_qnx/test_platform_qnx.c` 临时目录未清理（测试卫生，不影响正确性）。
  - 触摸测试覆盖正常单指、多指上限、超额接触、release 移位/重复 release 与 trackpad 四方向；非法 map 状态不是正常不变量可达路径，按务实标准不要求额外改动。
  - `audio/audio_driver.c:373-387` 对 QSA 返回 NULL 的处理兼容；QNX context caller/错误清理与 platform defaults 接口相符。
  - 两份历史 BAR SHA256 已核对匹配；M6 diff SHA 仍为 `9914c5a3…953b60ca6`；M7 复验日志由主 Agent 实际产生。
- 仍需 Q10 动态验证：真实触摸/多指、trackpad 四方向、QNX context 创建/销毁、QSA 音频打开/失败处理、platform assets 首次复制。上述不阻止提交，不标记为 Q10 PASS。

## 2. MRP

- 审查会话：`ses_d614f212effebD43zc4CpnetUA`；结论：**未发现 MUST_FIX 或 SHOULD_FIX**。
- NOTE：
  - `backend_native_arm.S:20-23,30-38`：`active_backend` 数据槽 PC-relative 地址计算正确；ARM PC 为 `3b+8`；`stmia` 前只改写 `lr`，r0-r12 由 context 保存，host r4-r11/栈恢复正确。
  - `.Lactive_backend_slot` 位于 `.data`；`active_backend` 的数据槽 `R_ARM_ABS32`/`R_ARM_GLOB_DAT` 属于数据重定位，不是 `.rel.text`；主 Agent 本轮 readelf 复验 `text_relocs=0`、无 `DT_TEXTREL`。
  - `backend_native_arm.c` 的 `native_reg_t`（QNX `uint32_t`/非 QNX `unsigned long`）与 ucontext 字段宽度匹配，无 cast 隐藏 warning。
  - `libretro.c:907` 每次有效 `retro_run()` 仍递增一次 `audio_frame`；MIDI 接口与 `br_exit`/`mr_exit` 实现未改。
- 仍需 Q10 动态验证：MIDI load/start/stop/resume/audible、`br_exit`/`mr_exit`；未做设备测试。

## 3. Java

- 审查会话：`ses_d614f212dffee3L9xd9BtbUDlV`；结论：**未发现 MUST_FIX**。
- SHOULD_FIX（非阻塞，已记录，按本轮原则不扩大修改范围）：
  - `tests/test_libretro_frontend.c:3246-3249` 支持路径只断言 `fastforward_calls > 0`，若实现被改为只查询一次测试也会通过；建议后续增加逐帧持续查询/状态切换断言。实现本身 `nj_port_libretro.c:5049-5053` 仍逐次查询。
- NOTE：
  - `65585 = 0x10000|49` 正确对应 `GET_FASTFORWARDING`；拒绝缓存 `-1`，支持保持逐帧查询；支持前端后续返回 false 合理降级关闭；`retro_set_environment:4802-4808` 重置状态。
  - 不影响其他环境命令 unsupported 处理、Java VM 常规运行、D4/HD 既有实现；无新增锁边界问题。
  - 脚本第 17 步与文档描述一致。
- 仍需 Q10 验证：旧前端 unsupported 日志频率与 QNX 运行回归，不标记 PASS。

## 4. 根发布脚本

- 审查会话：`ses_d614f212cffer22v6FwgU1kuZH`；最终结论：**可提交**。
- MUST_FIX：无。
- SHOULD_FIX：无。
- NOTE：`build-retroarch-136.sh:312-335` 若 `work/build` 本身被配置为仓库外 symlink 会跟随该父路径；按当前威胁模型为有意存储重定向，不构成用户输入路径逃逸或提交阻断。
- 已核验：脚本 diff SHA `cb435978…6b644`；正式 tree/同 tree 不同 commit/legacy/P03/staged/untracked/ignored 矩阵 17/17 PASS；`--check` 只读；P03 规范化 diff 匹配；fake qcc 构建保护历史 BAR/创建 timestamp sibling；两个历史 BAR SHA 匹配。
- 仍需后续：真实完整发布构建/设备验证未执行，正式发布门槛仍待后续。

## 主 Agent 复核结论

- 已独立读取各项目 diff、直接调用者与测试源码，并实际重跑 M7 验证（RetroArch Host 4/4、脚本 17/17、真实 `--check`；MRP lowpage 33/33、两变体 QNX 构建无 TEXTREL；Java QNX 构建、Host 目标构建、FF supported/unsupported 与 CTest 5/5）。
- 没有阻塞提交的 `MUST_FIX`；Java 1 项 `SHOULD_FIX` 与各项 `NOTE` 记录留待后续，不冒充缺陷或扩大重构。
