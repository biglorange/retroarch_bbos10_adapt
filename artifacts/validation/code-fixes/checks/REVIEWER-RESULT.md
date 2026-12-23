# M6 独立 Reviewer 静态审查记录

审查代理：`reviewer`（只读子 Agent，未修改文件、未运行构建/设备操作）。
会话：`ses_d6161b457ffe5NUTLKDjVtOtbY`（2026-12-23）。

## 首轮结论

| 范围 | 结论 | 说明 |
|---|---|---|
| RetroArch 触摸输入 / trackpad | PASS_WITH_NOTES | `qnx_input.c:417-431,448-468` 新增加满保护、释放 map 校验/移位；trackpad 按轴比较 `displacement[0/1]`/`trackpad_acc[0/1]`。map 上界依赖 `pointer_count <= MAX_TOUCH` 内部不变量。 |
| QNX context 资源清理 | PASS_WITH_NOTES | `qnx_ctx.c:67-102,139-195,308-311` 仅清理本实例拥有的 window/context，事件分别跟踪，错误统一清理，先 `egl_destroy` 再销毁 window；未见漏清分支。 |
| ALSA QSA | PASS_WITH_NOTES | `alsa_qsa.c:161-168` 失败返回 NULL 并调用 `alsa_qsa_free`，成功回填 `DEFAULT_RATE`；`alsa_qsa_free` 处理 NULL/部分指针（主 Agent 复核确认 `free(NULL)` 与 `if (alsa->pcm)` 安全）。 |
| `platform_qnx.c` | PASS_WITH_NOTES | 去除 `system("cp -r ...")`，POSIX 递归复制未见命令注入；提示路径截断、目标符号链接跟随、零长度写入边界（主 Agent 已在最终 diff 中修复并补充回归测试）。 |
| `release-lfs64` 构建脚本 | PASS_WITH_NOTES | tree/HEAD/staged/untracked 校验、规范化 P03 diff、历史输出保护通过；提示 ignored 文件、`--check` 严格只读、输出目录原子创建（主 Agent 已修复并补充 ignored/脚本测试矩阵）。 |
| MRP ARM 汇编 / 类型 | PASS_WITH_NOTES | 核对 `3b+8` 与 `add lr,pc,lr` 计算、`.data` 指针槽及 `stmia` 前仅 clobber `lr`；`text_relocs=0` 构建结果由主 Agent 归档证据复核。 |
| MRP `audio_frame` | PASS | 每次有效 `retro_run()` 仅递增一次。 |
| Java 快进协商 | PASS_WITH_NOTES | 三态缓存拒绝；支持前端保持逐帧查询；回归测试断言拒绝时仅查询一次（主 Agent 已实际运行 Harness 通过）。 |

Reviewer 声明：所有结论为静态判断，不能替代运行/设备验证；首轮未逐行审查新增测试文件，所有测试由主 Agent 实际运行。

## 主 Agent 对 note 的后续处理

- `platform_qnx.c`：检查 `getcwd`/路径构造截断（回退相对路径），复制前拒绝目标目录符号链接/非目录，复制文件前移除目标符号链接并使用 `O_NOFOLLOW`（若可用），处理 `write()==0` 失败并清理部分目标；新增 symlink 目标不越界与截断测试。
- `build-retroarch-136.sh`：`status --porcelain --ignored` 拒绝 ignored 输入；`--check` 不再执行 patch 应用循环，保证只读；输出目录先建父目录再原子 `mkdir`，拒绝复用已存在路径；脚本矩阵新增 ignored 拒绝测试，最终 17/17 PASS。
- 复核 `alsa_qsa_free`：`if (alsa)`、`if (alsa->pcm)`、`free` 对部分初始化状态安全。
- 所有 Host 回归测试均由主 Agent 在 ASan/UBSan 下实际执行；QNX 构建由 QCC 4.6.3 实际执行，结果见报告与日志。
