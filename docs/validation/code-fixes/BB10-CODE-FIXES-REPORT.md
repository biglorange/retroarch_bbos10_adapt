# BB10 M6 代码修复报告（2026-12-23）

## A. 阶段目标与范围

本轮执行统一 Q10 验收后确认的独立代码修复阶段（M6），目标为：在不改动冻结原始仓库/既有历史证据的前提下，将 RetroArch、MRP、Java 已确认缺陷在独立 feature worktree 中修复，补充 Host/QNX 验证与独立静态审查，并形成供下一次统一 Q10 验收使用的**新候选基线**与机器清单。

- 本轮**未访问 Q10 设备**，未读取/写入/安装/运行设备文件，未执行 BAR 生成、签名、安装或 `release-lfs64` 真实发布构建，未执行任何 Git commit/push/fetch/pull/merge/rebase/tag/ref 修改。
- 本轮完成代码修复、Host 回归测试、QNX 目标构建、独立 Reviewer 静态审查、新候选产物归档与 Q10 测试计划准备。
- 总体状态：**`CODE_FIXES_PASS_WITH_LIMITATIONS`**（所有目标修复已实现并通过相应 Host/QNX 构建或自动测试；Q10 动态验收与部分跨平台动态行为按阶段约束留待下一次统一 Q10）。

## B. 基线、保护与备份恢复

### B.1 冻结基线复核

| 项目 | 状态（M6 开始前复核） |
|---|---|
| 根仓库 | `master` / `738cda076c730873ed54744e4413adf3d53ff90d`，staged=0，既有 unstaged=63 保持 |
| `projects/java` | `bb10` / `9925f37ddbbb558d2aaa61bdb68a979bc6b1cc8e`，dirty=0 |
| `projects/mrp` | `bb10` / `fd7d7949999ef942efcd668c05797536e1a4b8e4`，原有 5 个 D1 文件修改保持 |
| `projects/retroarch` | `bb10-lfs64` / `93adc9c27a333cbacbe120d8de4f9c6a2012e164`，tree `4c1d83dca1d92c4f39b9198f06579d4aab0b8ba3`，dirty=0 |
| `java-bb10-clean` | `bb10-clean` / `16221d753b63a95883bc1190f79a69f948594a97`，dirty=0 |
| `mrp-bb10-clean` | `bb10-clean` / `25dd5762ac8fc41c37d3da5d1531fcccd468f7fe`，dirty=0 |
| MIDI 模块 | `$PROJECT_ROOT/modules/midi-synth` 未修改 |

### B.2 NFS 最小增量备份与恢复演练

- 备份：`$BACKUP_ROOT/BB10-<external-backup>`
- 内容：本轮需修改的既有源码、根脚本、测试/文档、既有基线/证据元数据共 **36 个逻辑文件**；含相对路径、大小、SHA256、权限、类型/symlink 目标 manifest。
- manifest：`metadata/file-manifest.json` SHA256 `d47128a5eeda2b359cce8ea55b81d9903e89f3a837c8638969ae59597889153e`；`metadata/SHA256SUMS.txt`（42 项）SHA256 `28d10adc6b70f5b23b94146a42940fc16dee6a4fce83e22e77675b045aed4efb`；备份自身校验 `sha256sum -c` 通过。
- 实际 `/tmp` 恢复演练目录 `/tmp/bb10-m6-restore-final-20261223-001522`：36/36 文件逐项大小/SHA256/权限/symlink 一致，mismatches=0；状态 **`RESTORE_VERIFIED`**。
- 未覆盖旧备份 `BB10-<external-backup>`、`BB10-<external-backup>`；失败的 M4 备份目录未触碰。

## C. 独立 Feature Branches / Worktrees

全部从冻结基线创建，未修改原仓库分支，修复保持为**未提交 diff + 新增测试文件**：

| 项目 | 路径 | 分支 | 基线 HEAD | 当前未提交 diff SHA256 |
|---|---|---|---|---|
| RetroArch | `$WORKTREES_ROOT/retroarch-fixes` | `fix/bb10-retroarch-qnx-hardening` | `93adc9c27a333cbacbe120d8de4f9c6a2012e164` | `9914c5a3ff2aa1cb880c47ddd4c80a763c19fd791079cb4ce1cb88f953b60ca6` |
| MRP | `$WORKTREES_ROOT/mrp-fixes` | `fix/bb10-mrp-qnx-pic` | `25dd5762ac8fc41c37d3da5d1531fcccd468f7fe` | `3d84c074fda0604a386a353d0ae15a670e307fd08c4bcb9800d5b3592cbab133` |
| Java | `$WORKTREES_ROOT/java-fixes` | `fix/bb10-java-libretro-environment` | `16221d753b63a95883bc1190f79a69f948594a97` | `6a40f0bce63a480ceacfc348b4dc59dcabda0a6049e5533fa321d8b1ffbc8a94` |

- RetroArch worktree 新增 20 个 Host 测试/mock 文件（`tests/qnx/**`），已纳入候选清单哈希。
- 根发布脚本 `ra136-adapt/scripts/build-retroarch-136.sh` 为根管理仓库工具脚本（不在任何项目 Git 仓库内），修复以根仓库未提交 diff 保存，diff SHA256 `cb43597885f6d2d992cb25730430ac2baafdd4849304a55c7c973dcdcfe6b644`；未切换/提交根分支。
- 新增根测试脚本 `ra136-adapt/tests/code-fixes/test-build-retroarch-136.sh`。

## D. RetroArch 修复

### D.1 `input/drivers/qnx_input.c`（P0 + P2）

- **Touch release 越界（原 `437-455`）**：释放时先校验 `map` 范围与 `touch_map[map]==i`，随后使用 `j + 1 < pointer_count` 移位并只更新有效 pointer 的 `map`，最后清除 `touch_map[pointer_count-1]`；初始化置 `pointer[i].map=-1`；新增触摸前检查 `pointer_count >= MAX_TOUCH` 防满表溢出。避免原单指释放读取 `touch_map[1]` 并把 `pointer[-1]` 写入，以及满指越界。
- **Trackpad（原 `182-222`）**：改为初始化 `displacement[2]`，按 `displacement[0/1] != 0` 分轴处理，比较 `trackpad_acc[0/1]` 而非数组地址；修复 LEFT/UP 分支永不成立与 RIGHT/DOWN 失真。
- 状态：**`FIXED_AND_TESTED`**（Host ASan/UBSan 覆盖单指、多指、满指、重复释放、四方向/零位移；QNX 构建通过；Q10 触摸回归待下一次授权验收）。

### D.2 `gfx/drivers_context/qnx_ctx.c`（P1）

- 错误路径不再把 `gl_t*` 传给 `gfx_ctx_qnx_destroy`，统一以 `qnx_ctx_data_t*` 清理；`gfx_ctx_qnx_init` 的 `return NULL` 安全处理。
- 在 `qnx_ctx_data_t` 记录 `owns_screen_ctx/owns_screen_win/screen_events/navigator_events`；正常销毁依次 `egl_destroy` → `screen_destroy_window` → `screen_stop_events` → `navigator_stop_events` → `screen_destroy_context`，只清理本实例拥有的资源并清空全局句柄；初始化所有 `screen_*` 返回值检查并覆盖 `screen_create_context`/`screen_request_events`/`navigator_*`/window/surface 失败回滚。
- 状态：**`FIXED_AND_TESTED`**（Host ASan/UBSan 多次成功 init/destroy 与 8 个失败注入分支 + sentinel 防误 free；QNX 构建通过；Q10 不注入故障，正常路径待下一次验收）。

### D.3 `audio/drivers/alsa_qsa.c`（P1）

- `alsa_qsa_init` 失败路径改为调用 `alsa_qsa_free(alsa)` 后返回 `NULL`（不再返回 `(void*)-1`）；成功路径若 `new_rate != NULL` 回填 `DEFAULT_RATE`（48000）。`alsa_qsa_free` 对 `NULL`/部分初始化字段安全（`if (alsa->pcm)`、`free(NULL)`）。
- 状态：**`FIXED_AND_TESTED`**（Host mock QSA 成功及 open/nonblock/info/params/setup/prepare 失败分支 ASan/UBSan 无泄漏；QNX 构建通过；当前正式配置使用 OpenAL，QSA 运行时动态测试未在本轮执行）。

### D.4 `frontend/drivers/platform_qnx.c`（P2）

- 删除 `system("cp -r ...")` 及 `sprintf` 命令拼接；使用 POSIX `opendir/lstat/open/read/write/mkdir/symlink/readlink` 递归复制 assets，天然避免 shell 元字符/命令注入。
- 修正 `snprintf` 尺寸与 `getcwd` 返回值；路径构造改用 `qnx_path_join` 检查截断并回退相对路径；复制前拒绝目标目录符号链接/非目录，文件复制前移除目标符号链接并按可用性使用 `O_NOFOLLOW`，处理 `write()==0` 并清理失败目标。
- 状态：**`FIXED_AND_TESTED`**（Host ASan/UBSan 在含空格/`;`/`$` 的 cwd、嵌套目录、可执行位、symlink 源、预置恶意目标 symlink、截断缓冲测试通过；QNX 构建通过；Q10 首拷贝分支待下一次受控路径回归）。

## E. MRP 修复

- `backend_native_arm.S`：`ldr lr,=1f` → `adr lr,1f`；`active_backend` 改为 PC-relative 访问 `.data` 指针槽（`.word .Lactive_backend_slot - (3b + 8)` + `add lr,pc,lr` + 两次解引用），`stmia` 前只改写 `lr`，保留 r0-r12。构建产物 `.text` 重定位数为 **0**，无 `DT_TEXTREL`；`active_backend` 仅存在数据槽 `R_ARM_ABS32` 与 GOT `R_ARM_GLOB_DAT`。
- `backend_native_arm.c`：新增 `native_reg_t`（QNX `uint32_t`，非 QNX `unsigned long`），寄存器指针数组匹配 `_Uint32t gpr[]`，消除 32 条 QNX 指针类型警告。
- `frontends/libretro/libretro.c`：删除重复 `++audio_frame;`，每帧仅递增一次。
- 状态：`TEXTREL 消除` **`FIXED_BUILD_PASS`**；`寄存器指针类型` **`FIXED_BUILD_PASS`**；`audio_frame` **`FIXED_BUILD_PASS`**（QNX 构建/readelf/静态检查通过，运行期动态行为待 Q10）。
- MIDI/退出动态策略：已生成 [`Q10-MIDI-EXIT-TEST-PLAN.md`](../../../artifacts/validation/code-fixes/mrp/Q10-MIDI-EXIT-TEST-PLAN.md)，状态 **`DEFERRED`**（本轮禁止设备操作；未修改 Dynarmic）。

## F. Java 修复（`Environ UNSUPPORTED (#65585)`）

- 根因确认：`65585 = 0x10000 | 49`，即 `RETRO_ENVIRONMENT_GET_FASTFORWARDING`（experimental 位）；旧 RetroArch 1.3.6 不支持并在 verbose 日志中逐帧记录。`nj_port_libretro.c:5044` 原来每个 `retro_run()` 都调用。
- 修复：`nj_lr` 增加 `fastforward_supported` 三态（0 unknown / 1 supported / -1 unsupported），`retro_set_environment` 重置状态；`retro_run` 在未知时探测一次，回调拒绝缓存 `-1` 后不再调用；支持前端保持逐帧实时查询；回调后续失败也降级停止。保留既有快速前进时钟/音频语义。
- 测试/文档：`tests/test_libretro_frontend.c` 增加 `--fastforward-unsupported` 与 `fastforward_calls` 统计/断言；`tools/check_libretro_frontend.sh` 增加第 17 步；`docs/LIBRETRO.md` 同步说明。
- 状态：**`FIXED_AND_TESTED`**（Host 构建/mock 测试通过：支持前端调用 77 次，拒绝前端调用 1 次，`PASS`；QNX libretro 构建通过；Q10 旧前端日志复测待下一次验收）。

## G. Release 构建脚本修复（`ra136-adapt/scripts/build-retroarch-136.sh`）

- `release-lfs64` 源校验改为：
  - 干净预期 tree `4c1d83dca1d92c4f39b9198f06579d4aab0b8ba3` 可接受（正式 HEAD 及同 tree 不同 commit/DAG 均可）；
  - 旧公共基线 `79bfcb19…` 干净可接受并验证 P03 可应用；`79bfcb19… + 未暂存 P03` 可接受；P03 patch 文件 SHA 与规范化 diff（去除 `git diff` 的 index 行）匹配；
  - 拒绝 staged、untracked、ignored 及其他异常修改；`--check` 全程只读（不应用 patch、不创建输出）。
- 输出保护：绝不删除/覆盖已有输出目录；`release-lfs64`/off32/off64 目录已存在时使用 `-YYYYMMDD-HHMMSS-<pid>` 时间戳 sibling，先建父目录再原子 `mkdir`，拒绝复用已存在路径；历史 `work/build/release-lfs64/RetroArch-1_3_6_3-ES2-LFS64-ra136-20261216.bar` 及旧版本目录不受影响。
- 状态：**`FIXED_AND_TESTED`**（真实根脚本 `release-lfs64 --check` 通过；fake workspace + fake qcc 脚本矩阵 17/17 PASS：正式 HEAD、同 tree 不同 commit、staged/untracked/ignored 拒绝、legacy 干净 check 不改源码、legacy+unstaged P03、staged P03 拒绝、fake build 新输出、历史 BAR 字节保持、legacy build 应用 P03）。未运行真实 `release-lfs64` 构建。

## H. Host 回归测试结果

| 测试 | 结果 |
|---|---|
| RetroArch QNX input/ctx/alsa/platform Host ASan+UBSan | **PASS**：4 个独立程序分别输出 `QNX_INPUT_REGRESSION_PASS` / `QNX_CTX_REGRESSION_PASS` / `ALSA_QSA_REGRESSION_PASS` / `PLATFORM_QNX_REGRESSION_PASS`，汇总 `QNX_HOST_REGRESSIONS_PASS` |
| RetroArch Host 测试脚本 | `tests/qnx/run_host_regressions.sh`，源码直编 + mock QNX/EGL/screen/QSA 头，不再依赖 Q10 |
| MRP lowpage Host | **PASS**：33/33 `ok`，`RESULT: PASS` |
| Java Host 构建（libretro 路径） | **PASS**：`nano_j2me_libretro.so` 5,952,072 B（Host），`test_libretro_frontend` 86,464 B |
| Java Host mock frontend | **PASS**：支持前端 52 checks 0 failed，`GET_FASTFORWARDING` calls=77；拒绝前端 50 checks 0 failed，calls=1 |
| Java CTest 相关子集 | **PASS** 5/5：`test_libretro_frontend`、`test_libretro_bluez`、`check_libretro_submission_bundle`、`check_libretro_bundle_clones`、`check_libretro_option_docs` |
| Java option docs | **PASS**：all 30 core options documented |
| Release 脚本矩阵 | **PASS** 17/17 |
| 说明 | `/tmp` 7.8G tmpfs 剩余空间不足以重建 Java 全量 279 targets（首次全量构建在 `/tmp` 写满磁盘，失败日志保留为限制证据）；既有冻结基线全量 Host CTest 216 PASS/4 SKIP 记录保持有效，本轮只重建并运行与修改相关的目标/测试子集 |

## I. QNX 目标构建与产物检查（QCC 4.6.3，BBNDK 10.3.1/QNX 7.1，`-Vgcc_ntoarmv7le`）

| 项目/产物 | 构建 | 大小 / SHA256 | ELF/符号检查 |
|---|---|---|---|
| RetroArch QNX release-lfs64（M6 源码） | **PASS**，0 warnings / 0 errors（单 TU `griffin.c` + NEON asm，`-D_FILE_OFFSET_BITS=64`，PIE） | 1,847,219 B / `e51ac8c037bccd44d9ea9cdfce6f3f95bd52a3db2539a8a9a5cd1b4f6fced599` | ELF32 ARM DYN PIE，13 NEEDED，无 TEXTREL |
| MRP `vmrp_libretro_qnx.so`（MIDI=1，显式 `MIDI_DIR=.../modules/midi-synth`） | **PASS**，68 warnings / 0 errors（原 116；`backend_native_arm.c` 0 warnings，无 TEXTREL linker 警告） | 306,740 B / `7644141e1214e271d06eb6b664fd87040be20b781118e042b7ad248bf5ae68a8` | `text_relocs=0`，无 `DT_TEXTREL`；25 `retro_*`，14 `mj_*` |
| MRP no-MIDI 变体 | **PASS**，0 errors | 274,612 B / `35340f3182f0725b0c1c3f541723253b7388b8ed8b3d6d29098bfe47e5fcbe12` | 无 `mj_*` 符号 |
| Java `nano_j2me_libretro.so`（QNX libretro） | **PASS**，36 warnings / 0 errors（与基线同类，无新增） | 2,957,635 B / `d8056bd96303ba73f1cf8eeed61b743f1e463909bead3276dc6b6c448973c4fa` | ELF32 ARM DYN，SONAME `nano_j2me_libretro.so`，25 `retro_*`，无 TEXTREL |

构建输出均在 `/tmp/bb10-code-fixes/{retroarch,mrp,java}/`；归档副本位于 `artifacts/validation/code-fixes/`（先确认目标不存在后复制）。

## J. 独立审查

- 独立 `reviewer` 子 Agent 只读审查四个范围，结论均为 `PASS_WITH_NOTES`/`PASS`；完整记录 [`artifacts/validation/code-fixes/checks/REVIEWER-RESULT.md`](../../../artifacts/validation/code-fixes/checks/REVIEWER-RESULT.md)。
- Reviewer 指出的加固点已处理：QNX 路径截断回退/目标 symlink 防跟随/零写入处理；脚本 ignored 拒绝、`--check` 严格只读、输出目录原子创建；`alsa_qsa_free` 部分初始化安全复核；其余备注（内部 map 不变量、QNX API 实际失败返回、QNX/设备动态行为）明确列为未动态验证项。
- 主 Agent 已实际复核所有工具日志/哈希/ELF/readelf/测试输出，不以 Reviewer PASS 替代实际运行验证。

## K. 状态分类

| 卫生项/修复 | 模块 | 状态 |
|---|---|---|
| Touch release 越界（P0） | RetroArch | **FIXED_AND_TESTED**（Host ASan/UBSan + QNX build；Q10 pending） |
| Trackpad 数组地址/方向 bug（P2） | RetroArch | **FIXED_AND_TESTED**（Host + QNX build；Q10 pending） |
| QNX context 错误释放/资源生命周期（P1） | RetroArch | **FIXED_AND_TESTED**（Host failure injection + QNX build；Q10 pending） |
| QSA `(void*)-1`/泄漏（P1） | RetroArch | **FIXED_AND_TESTED**（Host mock + QNX build；QSA runtime N/A/pending） |
| `platform_qnx` 路径/system 加固（P2） | RetroArch | **FIXED_AND_TESTED**（Host special-path/symlink + QNX build；Q10 first-copy pending） |
| `release-lfs64` HEAD/历史 BAR 保护（P0 发布工具） | 根脚本 | **FIXED_AND_TESTED**（17/17 script matrix + actual check；历史 BAR 未变） |
| MRP `DT_TEXTREL` 消除（P1） | MRP | **FIXED_BUILD_PASS**（`text_relocs=0`；Q10 load regression pending） |
| MRP QNX ucontext 指针类型（P2） | MRP | **FIXED_BUILD_PASS**（warnings 清除；QNX build） |
| MRP 重复 `++audio_frame`（P3） | MRP | **FIXED_BUILD_PASS**（静态 + QNX build） |
| MIDI / `br_exit` / `mr_exit` Q10 动态验证策略 | MRP | **DEFERRED**（计划已准备，设备操作未授权） |
| Java `#65585` 日志/环境接口（P3） | Java | **FIXED_AND_TESTED**（Host harness + QNX build；Q10 log regression pending） |

- 总体：**`CODE_FIXES_PASS_WITH_LIMITATIONS`**。
- 无 `BLOCKED` 的实现项、无 `NOT_A_BUG` 项；动态 Q10/部分运行环境验证保持 pending，不将 Host/QNX 构建等同于 Q10 PASS。

## L. 产物与证据

- 候选清单：`artifacts/validation/code-fixes/candidate-manifest.json`；归档校验：`artifacts/validation/code-fixes/SHA256SUMS.txt`（33 项，不含 manifest 自身）；新测试文件哈希：`checks/test-files-sha256.txt`。
- 二进制：`artifacts/validation/code-fixes/retroarch/RetroArch`、`mrp/vmrp_libretro_qnx.so`、`mrp/vmrp_libretro_qnx_nomidi.so`、`java/nano_j2me_libretro.so`。
- 补丁：`artifacts/validation/code-fixes/patches/*.patch`（4 个未提交 diff：RetroArch/MRP/Java/根脚本）。
- 日志：`artifacts/validation/code-fixes/logs/`（QNX 构建、Host 回归、CTest 子集、Java FF 日志、脚本测试矩阵等）。
- 检查：`checks/worktree-and-baseline.txt`、`checks/elf-and-symbols.txt`、`checks/protected-integrity.txt`、`checks/REVIEWER-RESULT.md`。
- 构建驱动脚本副本：`artifacts/validation/code-fixes/retroarch/build-qnx-m6.sh`。
- 计划文档：`artifacts/validation/code-fixes/mrp/Q10-MIDI-EXIT-TEST-PLAN.md`。

## M. 新候选基线摘要

详见 [`../CODE-FIX-CANDIDATE-BASELINE.md`](../CODE-FIX-CANDIDATE-BASELINE.md)。要点：

- 候选不是原始冻结基线，也不改变 `projects/retroarch`/`projects/java`/`projects/mrp` 或 clean worktrees；候选源码由三个新 feature worktree 未提交 diff（及根脚本未提交 diff）定义。
- 构建/测试输入与新产物哈希已冻结到 manifest；Q10 状态统一为 `Q10_PENDING`，旧基线/旧 Q10 证据保持原样、不可覆盖。

## N. Q10 待办与策略

下一次统一 Q10 需在获得设备授权后，以新候选基线为输入重点回归：

1. RetroArch touch 单指/多指/满指释放、trackpad 方向；QNX context 正常 init/destroy 与多启动（不注入故障）；platform 首次 assets 复制；Java 日志 `Environ UNSUPPORTED (#65585)` 数量应降至 ≤1（旧前端拒绝时）；Java core/VM 与 MRP core 加载/运行回归。
2. MRP MIDI load/start/stop/resume/loop/audible 或日志证据、无 MIDI 对照；`br_exit`/`mr_exit` 退出探针（按计划准备合成或合法内容）及进程安全/状态保持。
3. 保持 LFS64/用户数据/历史 BAR 保护检查；无设备操作本轮已遵守。

## O. 完整性验证

- 冻结原始仓库与 clean worktrees：HEAD/tree/branch/dirty 状态与 M6 前一致；`projects/mrp` 5 个 D1 修改保持；未 fetch/push/修改 remote；未初始化 submodule/Dynarmic。
- 保护目录完整性：`checks/protected-integrity.txt` 对 M5 时点 10 个保护路径逐项比较，`protected_changed=0`。
- 历史 BAR：`fd222763a8948579f7cbcf71f27987d00331fb4dc85df0b651fcd4df9c9440dd`（release-lfs64 历史）与 `73a063e79286b79d2c7b430ec2b296126a328afb5a377124a06098221f3730c3`（RC 20261207）均未变化。
- 既有 Q10 基线/验收报告与 `artifacts/validation/unified-q10/` 未修改；新输出仅写入 `artifacts/validation/code-fixes/` 与三个 feature worktree，以及根脚本/状态/索引文档预期更新。
- 设备：本轮无任何设备命令/读取/写入/安装/运行；无 BAR 生成/签名。

## P. 限制、未测试与风险

1. Host 验证不等同于 Q10/QNX 运行：所有 QNX 动态行为、触摸/音频/context 恢复、Java 与 MRP core 运行回归仍待下一次 Q10。
2. Java 全量 Host 构建/CTest 未在本轮 `/tmp` 重建：tmpfs 空间限制导致首次全量构建失败；已重建目标与相关 CTest 5/5 PASS。既有 clean baseline 全量记录保留，不将失败日志掩盖为全量 PASS。
3. QSA 当前正式配置使用 OpenAL；A-QSA 失败路径已通过 mock 注入验证，实际 QSA 设备路径未启用/未测。
4. QNX context 实际 API 部分失败返回状态、QNX screen 句柄生命周期未注入真机故障；错误清理代码与 Host mock 已覆盖，真实设备失败路径仍属未验证风险。
5. MRP TEXTREL 消除已静态/构建确认，Q10 加载回归需下一次执行；Dynarmic 仍保持源缺失/未纳入本轮范围。
6. 根脚本仅做 `--check` 与 fake workspace 全链路测试，未执行真实发布构建；正式打包仍须下一次授权并按历史保护/版本规则执行。
7. Release 脚本输出目录 timestamp sibling 仍可能在极端并发同秒同 pid 冲突时因原子 `mkdir` 失败而拒绝（安全失败，不覆盖）；非阻塞。

## Q. 后续步骤

1. 下一次统一 Q10 前评审并接受 `docs/validation/CODE-FIX-CANDIDATE-BASELINE.md` 与 `candidate-manifest.json`；确认是否将三个 feature branch 修复集成为新正式候选基线（集成/提交/合并需另行明确授权，本轮未做）。
2. 获授权后按 [`UNIFIED-Q10-ACCEPTANCE.md`](../UNIFIED-Q10-ACCEPTANCE.md) 与 `Q10-MIDI-EXIT-TEST-PLAN.md` 执行新统一 Q10；重点补齐 touch/输入、Java #65585 日志、MRP MIDI/退出、QNX 正常退出/资源释放与实际设备回归。
3. 只有统一 Q10 免费门槛通过或明确例外获批后，才制作唯一命名的正式 BAR；继续保护历史 BAR、冻结基线与证据，不重开 D4/LFS64/N1/VMRP 已关闭调查。

## R. 最终结论

- **整体：`CODE_FIXES_PASS_WITH_LIMITATIONS`**。
- RetroArch 5 项、MRP 3 项、Java 1 项修复均已实现并完成对应 Host 自动测试/QNX 编译或脚本矩阵验证；MRP `DT_TEXTREL` 已实际消除，旧 `release-lfs64` 危险输出清理已取消。
- 未修改冻结原始仓库、保护目录、旧 Q10 证据与历史 BAR；未访问 Q10、未制作 BAR、未执行 Git commit/push/ref 操作。
- 下一次统一 Q10 验收输入已准备完成，所有动态设备结论保持 `Q10_PENDING` / `NOT_TESTED`。

## S. M7 最终 Git 固化记录（2026-12-23）

- 本轮 M7 对 M6 修改完成最终复核、独立 Reviewer 分级审查与独立目录复验，并在三个项目及根仓库创建正式本地 commit；所有 feature worktree 当前 clean，未 merge/push/tag。
- 原始冻结基线（`projects/java`、`projects/mrp` 含 5 项 D1、`projects/retroarch`、两个 clean worktree、MIDI 模块、Dynarmic）保持未修改；旧 `UNIFIED-Q10-BASELINE.md`/`UNIFIED-Q10-ACCEPTANCE.md` 与历史 BAR 保持原样。

### S.1 Feature branch commits

| 项目 | feature branch | base HEAD | final commit | final tree | 提交文件数 / 状态 |
|---|---|---|---|---|---:|
| RetroArch | `fix/bb10-retroarch-qnx-hardening` | `93adc9c27a333cbacbe120d8de4f9c6a2012e164` | `244c8a9ced5f22af911df64dbeb5809280172e4a` | `66e02ff2051337892780928b37f97e50666afdaf` | 24（4 修复源文件 + 20 `tests/qnx/**`），clean |
| MRP | `fix/bb10-mrp-qnx-pic` | `25dd5762ac8fc41c37d3da5d1531fcccd468f7fe` | `f9a96f1e8e7bfa2b7696d61e9687e519defd7924` | `a7623baf1b18eced04cca84a48a4aeaac30bb6ee` | 3，clean |
| Java | `fix/bb10-java-libretro-environment` | `16221d753b63a95883bc1190f79a69f948594a97` | `308dc496ddfda5f1d2504b807ab922289d5aa47a` | `8a17ee8dde6b7b72a2ad597102bfb7840d969fc9` | 4，clean |

- 每个最终 commit 的 parent 均等于对应 base HEAD；原 M6 pre-commit diff SHA256 已作为历史审查字段保留在 `candidate-manifest.json`。
- 提交信息分别为：
  - `fix(qnx): harden BB10 input, context and platform paths`
  - `fix(qnx): remove ARM text relocations and correct register types`
  - `fix(libretro): cache unsupported fast-forwarding queries`
- 根发布工具提交（独立 commit）：`master` / base `738cda076c730873ed54744e4413adf3d53ff90d` / commit `8220879b253e79abc66f5c045d8dd7372cf5148e` / tree `6fe768e15bfdee5e41249679a63db6e92db97a0a`，仅含 `ra136-adapt/scripts/build-retroarch-136.sh` 与 `ra136-adapt/tests/code-fixes/test-build-retroarch-136.sh`。

### S.2 M7 最终复验与 Reviewer

- M7 独立目录 `$PROJECT_ROOT-m7-finalize/` 复验：
  - RetroArch Host ASan/UBSan 4/4 PASS；release 脚本矩阵 17/17 PASS；真实 `release-lfs64 --check` PASS；QNX 构建 0 warnings/0 errors；ELF32 ARM，无 TEXTREL。
  - MRP lowpage 33/33 PASS；QNX MIDI/no-MIDI 两个变体均 0 errors；无 `DT_TEXTREL`、`text_relocs=0`；25 `retro_*`；MIDI 14 `mj_*`；no-MIDI 0 `mj_*`；`backend_native_arm.c` 相关 pointer 类型 warnings=0。
  - Java QNX libretro 构建 36 warnings/0 errors、25 `retro_*`、无 TEXTREL、产物 SHA256 与 M6 一致；XFS 独立目录 Host 全量 build 371/371 targets 编译链接 PASS；全量 CTest 173 项中 138 PASS / 31 FAIL / 4 SKIP（失败项来自缺失生成 fixtures 与环境差异，非本次 libretro 改动；不伪称全量 CTest PASS）；相关 CTest 5/5 PASS；mock frontend supported/unsupported PASS（calls=77/1）；option docs PASS（30 options）。
- 四个独立 Reviewer 最终结果：RetroArch `可提交`（MUST_FIX 无/SHOULD_FIX 无）；MRP `未发现 MUST_FIX 或 SHOULD_FIX`；Java `未发现 MUST_FIX`（1 项非阻塞 SHOULD_FIX：支持路径测试仅断言调用次数 >0，已记录未扩大修改范围）；根脚本 `可提交`（MUST_FIX/SHOULD_FIX 无）。完整记录：`artifacts/validation/code-fixes/finalized/checks/M7-REVIEWER-RESULTS.md`。
- 历史 BAR 两份 SHA256 复核保持 `fd222763…9c9440dd` 与 `73a063e7…f3730c3`；保护目录 `protected_changed=0`。

### S.3 更新后的最终候选产物（`artifacts/validation/code-fixes/finalized/`）

| 产物 | 大小 | SHA256 |
|---|---:|---|
| `finalized/retroarch/RetroArch` | 1,847,285 B | `22526f3e148f6678c1ff8be0bcfe34011f19772791ea7881df35d353b44b703f` |
| `finalized/mrp/vmrp_libretro_qnx.so` | 306,740 B | `220a0749f2e1e6be9aa4663615dfdb9c01f1ac4d9ea7f5a2900fa38fc3fb9c58` |
| `finalized/mrp/vmrp_libretro_qnx_nomidi.so` | 274,612 B | `291162978116fd7e7e2347f9134bbac49667734286104935dc88404310f51e3e` |
| `finalized/java/nano_j2me_libretro.so` | 2,957,635 B | `d8056bd96303ba73f1cf8eeed61b743f1e463909bead3276dc6b6c448973c4fa` |

- M7 最终候选使用 `finalized/` 产物；M6 原始候选产物保留在原路径作为历史审查证据，未被覆盖。
- `candidate-manifest.json` 已更新为已提交 feature branch + commit/tree + clean worktree 状态；Q10 仍为 `Q10_PENDING`，本轮未访问设备、未制作/签名/安装 BAR。
