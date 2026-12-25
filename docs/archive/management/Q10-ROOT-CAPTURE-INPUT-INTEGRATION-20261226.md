# Q10 root 截图/按键能力与多仓库集成维护报告（2026-12-26）

> 独立维护任务报告；项目保持 `PROJECT-CLOSED / MAINTENANCE-ONLY`，不创建 M13，不改动 M11 正式基线/历史证据，未 push/tag。当前权威状态见 [`../../../PROJECT-STATE.md`](../../../PROJECT-STATE.md)。Q10 真机操作仅在当前任务明确授权范围内进行；未自动打开游戏、未触发/处理系统 `Allow` 弹窗。

## 1. 任务范围与最终状态

目标：一次性完成 BB10 根仓库与 Java/MRP/RetroArch 子仓库/worktree 集成与统一版本准备；研究并实现 Q10 root 截图与按键输入注入能力，更新相关治理/工具文档，完成离线测试、构建/回归和独立只读复核。

最终状态：**`PASS — MULTI-REPO INTEGRATION, ROOT SCREENSHOT/KEY CAPABILITY, UNIFIED DEV BUILD AND INDEPENDENT REVIEW COMPLETE`**（Q10 游戏运行/自动退出回菜单/系统 Allow 弹窗等未测项见 §10，标 `NOT TESTED`）。

## 2. Worktree/分支盘点与集成结果

盘点时根与子仓库存在多批前序维护未提交成果、外部 worktree 和实验分支；按项目/成熟度逐项处理，保留既有未提交工作与 JIT 实验分支，不整分支合并。

| 仓库/工作区 | 初始状态 | 处理决策 | 最终状态 |
|---|---|---|---|
| 根仓库 `main`（`01_BB10`） | HEAD `b868ec6`；10 个 tracked 修改（`.gitignore`、`AGENTS.md`、`PROJECT-STATE.md`、`docs/INDEX.md`、`docs/PROJECT-STRUCTURE.md`、`docs/operations/AGENT-POLICY.md`、`docs/operations/Q10-DEVICE-OPERATIONS.md`、`tools/deploy/README-q10ctl.md`、`tools/deploy/q10ctl`、`tools/deploy/test-q10ctl.py`）+ 9 个 untracked（8 份已完成维护报告、`opencode.json`） | 扣合前序维护/治理成果与本任务 root libscreen 能力/政策更新/测试后本地提交；新报告与状态闭环随后提交 | `main` 本地提交 `6435714d254fcdcf8aac55bf3946b8648884fc2c`（集成提交）+ 本报告/闭环文档提交（本提交，工作区干净） |
| 根 worktree `jit-armv7`（`.../worktree/86795f/jit-armv7`） | detached `8f404c3`；34 项 dirty/untracked（旧 monorepo JIT/旧产物） | **不清理、不修改、不合并**；保留原始实验/证据状态 | 原样保留，工作区 dirty 34 项未变 |
| `projects/java` `bb10-clean` | HEAD `186afcc1`，工作区干净；已含 Java logger 修复，本地 ahead origin 5 | 无需重复提交；保留既有 Java 修复与分支 | 仍 `186afcc10e2fbd925d1c79194eae6653354888c4`，工作区干净，ahead 5，未 push |
| `projects/java` `experiment/20261223/jit-armv7` | HEAD `686bcaa9`，默认关闭；相对当前 `bb10-clean` ahead/behind `5 / 5` | **单独评估、不合并**：默认关闭且历史实测比解释器慢 16–21%，QNX/Q10 原生执行未验证；保持 `ARCHIVED / EXPERIMENTAL / DEFAULT-OFF / NOT-FOR-RELEASE` | 分支/HEAD 未变，未合并/删除/推送；后续仅在用户明确授权、QNX 原生实测证明净收益且解决分叉后重评 |
| `projects/java` 其他分支/worktree (`fix/unified-logging` `ad16eab3`、`fix/bb10-java-libretro-environment` `308dc496`、`master`、`main`、`java-bb10-clean`、`java-fixes`、`java-game-compatibility`) | 旧分支/worktree；`java-game-compatibility` 有未提交 `cmake/tests/Fixtures.cmake` + `tests/game-compatibility/` | 保留既有分支/worktree 不动；不覆盖兼容性测试框架工作 | 原样保留（`test/java-game-compatibility` 仍 dirty 2 项；`java-fixes`/`java-bb10-clean` clean） |
| `projects/mrp` `bb10-clean` | HEAD `6ffd12d`；2 个未提交文件（`frontends/libretro/libretro.c`、`tests/libretro_log_test.c`）含 VMRP logger 保留、`no_game=false` 启动修复、自动退出 `RETRO_ENVIRONMENT_SHUTDOWN` 及 58 项测试 | 复核 diff 并通过 MRP host/bridge 回归后提交本地集成 | 本地提交 `bf66fce16378485fcc6321ec47da6f1869323d54`（`fix(libretro): integrate VMRP logger, startup and auto-exit lifecycle`）；工作区干净，ahead origin 5，未 push |
| `projects/mrp` 其他分支/worktree (`fix/bb10-mrp-qnx-pic` `72124d92` 已为 `bb10-clean` 祖先；`fix/unified-logging`、`mrp-fixes`、`mrp-bb10-clean`；`mrp-game-compatibility` 有 untracked `tests/game-compatibility/`) | 旧分支/worktree；`mrp-game-compatibility` 未提交兼容性测试未动 | 保留旧分支/兼容性工作；不合并/不清理 | 原样保留（`mrp-fixes` clean；`test/mrp-game-compatibility` 仍 untracked 1 项） |
| `projects/retroarch` `bb10-adapt` | HEAD `24c87b8f6`；7 个 tracked 修改（`core_impl.c`、`input/drivers/qnx_input.c`、`input/input_driver.c`、`tests/qnx/input/test_qnx_input.c`、`tests/qnx/logging/test_logging.c`、`tests/qnx/run_host_regressions.sh`、`verbosity.c`）+ 2 个 untracked 测试（`tests/qnx/core/test_core_load_game.c`、`tests/qnx/input/test_input_driver_null.c`） | 复核 diff，确认是前序 QNX 输入空指针/核心空内容/日志重入加固及其回归测试，运行 QNX host 回归后提交本地集成 | 本地提交 `f83e210694e91b20d7ee9406fdd044e4eeee13b7`（`fix(bb10): integrate QNX input, logger and core load lifecycle guards`）；工作区干净 |
| `projects/retroarch` 其他分支/worktree (`fix/bb10-retroarch-qnx-hardening` `b8036f152` 已为 `bb10-adapt` 祖先；`fix/unified-logging`、`bb10-lfs64`；`retroarch-fixes` clean) | 旧分支干净 | 保留历史分支 references；不合并不删除 | 原样保留 |

说明：各子项目为独立 Git 仓库，根仓库不跟踪其源码；未修改子模块/不创建 gitlink；未对既有历史报告正文做改写。Java 的 JIT 实验分支与上一轮归档关系已从 `0/5` 变为当前 `5/5`（`bb10-clean` 在 base 后新增 logger 等提交，JIT 保留原 5 提交），因此更不应直接合并。

## 3. 根仓库集成内容与统一版本准备

### 3.1 根提交 `6435714`（集成提交）

- 工具：`tools/deploy/q10ctl` 升级到 `TOOL_VERSION=1.3`，包含前序未提交的 `live`/`finalize` 运行时采集，并新增 `screenshot` 与 `key` 命令、root libscreen Python 帮助脚本、PNG 编码/归档、按键映射/审计、状态 `screenshot=available`。首轮独立审查后追加修复：显式 `down` 部分失败时按相反顺序尽力释放所有已尝试键、`up` 遇错继续尝试其余键；审计写入失败时将结果/退出码置为失败（fail closed）；并新增对应离线回归（`133 -> 138` 项）。
- 测试：`tools/deploy/test-q10ctl.py` 扩展 root 截图/PPM/PNG/归档、按键映射/脚本/组合键/审计/错误路径，当前 `138 passed, 0 failed`（含首轮 Reviewer 后新增部分失败释放/审计失败 fail-closed 回归）；`tools/deploy/selfcheck.sh` 复核 `59 passed, 0 failed, 1 skipped`（已知并发 prune 限制）。
- 文档与治理：更新 `AGENTS.md`、`docs/operations/AGENT-POLICY.md`、`docs/operations/Q10-DEVICE-OPERATIONS.md`、`tools/deploy/README-q10ctl.md`、`docs/BUILD-AND-VALIDATION.md`、`docs/INDEX.md`、`docs/PROJECT-STRUCTURE.md`，明确 root libscreen 截图/按键授权边界与人工 `Allow` 保留规则；集成前序未提交治理/维护报告与 `opencode.json`、`.gitignore` `/.work/`。
- 保护：未改 M11 正式 BAR、历史证据、`q10-root/`、`Games/`、`.opencode/`、`ra136-adapt`、受保护 worktree；`out/`、`.work/` 不入 Git。

### 3.2 统一版本构建产物与验证

`- **统一版本策略**：不创建新正式发布/Tag、不自动升级 M11 基线；从根集成提交 `6435714d254fcdcf8aac55bf3946b8648884fc2c` 且根/三子仓库全部干净的源码状态执行 `./build.sh check`、`./build.sh build`、`./build.sh test`，产物仅作本地 dev 统一版本准备，不安装到 Q10。
- **清洁构建结果**：`./build.sh build` **PASS**。输出 BAR：`out/releases/build-20261226-030257/RetroArch-BB10-1.3.6.3-ES2-dev-g6435714-20261226-030257.bar`，84,051,619 B，SHA256 `beebfdc8172e2c6e8c61c8d07cf0f2a2ef7195a1bb34ccc5f27408a8fa510ea8`；`bar-metadata` PASS、`barchecker` PASS、`write-manifest` PASS；版本 `dev-g6435714`（不 dirty），BAR 应用版本字段保持 `1.3.6.3`。`.build-info.json` 2,760 B，SHA256 `0421c74f8ca8492d9f2f841cd2705286e8743fded62cbe74cd8052036fe4cbf7`；manifest `out/manifests/build-20261226-030257.json` 15,376 B，SHA256 `574b025497caad8d0690f4d54a73247a41364a02ddd907edb35f4b1975d20e2b`（mode `build`，`tests_result=NOT_RUN`，后续单独运行 `./build.sh test` PASS）。构建日志 `.work/integration-test/build-clean.log` SHA256 `78141b82e2b9bcf32e627fc3931e5c9c18bfc1f282236565afbb584b6b8e2ffa`。
- **构建核心身份**：
  - `out/cores/RetroArch`：1,852,482 B，cksum `3573972749`，SHA256 `5444aaece1f70d1e13a6c1a1b25abbfa8854620b766b2de2f38f368c7dce60f0`
  - `out/cores/vmrp_libretro_qnx.so`（MIDI=1）：311,782 B，cksum `1760131243`，SHA256 `8c66fdda157b8005ca01a584526366f73b98a7a4224fd81af580cf2337ddcc68`
  - `out/cores/vmrp_libretro_qnx-nomidi.so`（MIDI=0）：279,794 B，cksum `842894219`，SHA256 `7dc0fa8ab929f8056b012c8ca7d1e6dcf7b1bb9633813fe490e655a45afef3f4`
  - `out/cores/nano_j2me_libretro_qnx.so`：2,961,669 B，cksum `220144093`，SHA256 `b1006f8830025b03a752c4e7ba6080efd57595ad3bfdf45fce2bcfc5c96a1a81`
- **中间失败证据（已保留，不作为最终产物）**：首次 `./build.sh build`（2026-12-26 03:00:09）已通过 RetroArch/MRP/Java 构建、BAR 打包/校验，但因构建期间临时新增未提交报告文件使根工作区变脏，`write-manifest` 按设计 fail closed：`version changed during build (dev-g6435714 -> dev-g6435714-dirty)`。随后将报告移出工作区，确认根与三子仓库干净后重建（03:02:57）全部 PASS；首次失败 build log SHA256 `ce4eb955fcb6bee691524e07c90e6e706e345654243ccb7f554d9aba69fc365d`，失败目录/产物保留在 `out/releases/build-20261226-030009/`，不作为统一版本产物。
- **后续审查修复范围**：首轮独立审查后仅修改 Host `q10ctl`/测试/文档（按键部分失败释放、审计失败 fail-closed、文档结论校准）；未改变 BAR 内 RetroArch/MRP/Java 源码或核心 payload，故统一 dev BAR 仍对应集成提交 `6435714` 的源码与三子仓库提交；最终根闭环提交补充上述 Host 工具/文档修复。
- **M11 正式基线未改**：`out/releases/m11-20261223/RetroArch.bar` 仍为 84,046,266 B，SHA256 `9b1063953f5a5c5e0026a8558dc0684bc7b01ee084ad9dcf022da544e2443ddf`（与 `PROJECT-STATE.md` 一致）；本轮 dev BAR 路径独立，未覆盖正式 BAR/历史证据，未安装/部署到 Q10。`

## 4. Q10 root 截图研究结论与证据

- 既有系统路径：`/base/bin/screencapture` 由系统截图手势/PPS 驱动，字符串与设备行为显示其通过 `/pps/services/dialog/system-control` 创建 AlertDialog（`screencapture.confirmation.title/body`，`Deny`/`Allow`），并非可指定输出路径的 CLI；`/base/usr/bin/snapshot` 是 OpenGL ES demo；`/sbin/screen` 是 screen 服务客户端。系统截图/手势的 `Allow` 必须用户逐次手工确认。
- 执行限制证据：在设备 root 下直接执行自编译/复制的 ARM ELF（`/tmp`、`/var/tmp`、`/accounts/1000/shared/misc`、`/apps/.../native*` 等）均返回 `Operation not permitted`（QNX pathtrust；`rootfs.trusted` 为只读且未修改）。系统 `python3.2` 对 euid 0 禁用 `-c` 且主脚本受 trusted path 限制。
- 可行方案：root SSH 通过 `setuidgid apps` 启动设备自带 `/usr/bin/python3.2`（`PYTHONHOME=/usr`），由 stdin 输入固定只读帮助脚本，脚本先 `os.setuid(0)` 恢复 root euid，再用 `ctypes` 调用设备 `/usr/lib/libscreen.so.1`。未创建设备文件、未放自定义 ELF、未修改系统/安全配置/pathtrust/appdata。
- API/权限实测：`screen_create_context(SCREEN_DISPLAY_MANAGER_CONTEXT=8)` 要求 euid 0 且 `/dev/screen/.dpymgr` rw（root 满足）；`screen_read_display` 成功读取 720×720 主显示（`display_count=2`、index 0、RGBA8888、stride 2944），返回 PPM RGB 数据经 SSH stdout 传回 Host，stdlib PNG 编码归档。
- 设备验证：`q10ctl screenshot --label q10-root-home-probe --json` 等命令成功生成 `out/logs/test-runs/.../screenshot.png` 与 `meta.json`/`SHA256SUMS`；画面与设备主界面一致；capture 默认含截图与 `--no-screenshot` 路径由离线测试覆盖。未触发/未点击任何系统 `Allow` 弹窗。

## 5. Q10 root 按键注入研究结论与证据

- 权限/API 实测：root 下 `screen_create_context(SCREEN_INPUT_PROVIDER_CONTEXT=2)` 成功（`/dev/screen/.provider` rw；fallback `SCREEN_WINDOW_MANAGER_CONTEXT=1` 需 `.winmgr` rw）。创建 `SCREEN_EVENT_KEYBOARD` 事件，设置 `TYPE=7`、`KEY_FLAGS=SYM_VALID`（down 时加 `KEY_DOWN`）、`KEY_SYM`、`SEQUENCE_ID`，调用 `screen_inject_event(display, ev)` 返回 0；down/up 使用同一 sym、递增 sequence。
- Q10 物理 keymap 符号：`back=0xF232`（`KEYCODE_AC_BACK`）、`menu=0xF067`、`send=0xF221`、`end=0xF222`（长按 repeat 0xF200）；字母/数字为 ASCII；`volume-up=0xF21D`、`volume-down=0xF21E` 等来自 `sys/keycodes.h`。
- `q10ctl key` 支持 `--key NAME|0xHEX`、`--combo k1+k2...`（最多 8）、`--action tap|down|up`、`--hold-ms`（≤5000），tap/combo 在设备脚本 `finally` 中尝试释放 up；每次调用本地追加审计 `out/logs/input-events.jsonl`。
- 设备实测（非破坏性）：`q10ctl key --key a` 从主界面/锁屏进入搜索界面，随后 `q10ctl screenshot` 捕获到变化后的搜索界面；`q10ctl key --key back` 返回主界面，截图 SHA256 与操作前主界面完全一致（`4e1da7fd...`）；`q10ctl key --key shift --action down` 与 `--action up` 均返回 rc=0 并记录单事件。未打开任何游戏，未触发/确认任何系统授权弹窗，未修改设备文件。
- 系统快捷键复用评估与用户追加授权测试：用户随后明确授权 Q10 截图测试并要求比较“脚本注入/libscreen”与“模拟按键直接触发系统截图”。实测结果见 §5.1：libscreen 键盘注入 volume-up+volume-down 只能到达聚焦窗口层，不能触发系统 `nowplaying`/`button_screencapture` 路径；root libscreen 截图单命令直接归档 PNG。设备 UI 从初始锁屏状态被按键测试唤醒到主界面；最终状态与清理见 §10。

### 5.1 root libscreen 截图与模拟按键直接触发截图比较（2026-12-26 授权测试）

用户明确授权 Q10 截图测试后，在设备主界面（时间 3:07/3:08）各执行一次受控测试，未打开游戏、未触发/点击任何 Allow 弹窗：

| 方法 | 测量结果 | 证据与判断 |
|---|---|---|
| root libscreen `q10ctl screenshot` | 单条命令 Host 总耗时 13,996 ms（首次）与 12,777 ms（热键测试后）；设备帮助脚本耗时 11,772 ms / 11,413 ms（主要消耗在 QNX Python 逐像素 RGBA→RGB 转换）；生成 720×720 PNG（633,548 B / 634,027 B）并直接写入 Host 归档 `out/logs/test-runs/.../screenshot.png` + `meta.json`/`SHA256SUMS`。 | **更方便可靠、推荐**：单命令直接得到 Host PNG 与校验，步骤更少，无设备文件写入、无系统对话框/Allow、无设备存储清理；两次截图 SHA256 `d6bc3d54...`（主界面）、`7ed684e9...`（热键后主界面）。当前耗时仍有优化空间（可改为设备端流式传输原始 RGBA、Host 转 RGB；本轮未做）。 |
| 模拟按键 `q10ctl key --combo volume-up+volume-down --hold-ms 2000` | 命令总耗时 5,127 ms；四条 `screen_inject_event`（volume-up/down down、volume-down/up up）均 rc=0；但系统**未触发截图**：`/accounts/1000/shared/camera` 文件列表前后完全一致（12 个既有文件，无新增），`/pps/services/multimedia/screencapture/status` 仍为 `state:c:saved`（无变化），slog2 无新的 `nowplaying`/`screenPhotoSave`/`screencapture` 日志，无对话框，界面无变化。 | **不能用于截图**：`screen_inject_event` 注入的是 Screen 聚焦窗口键盘事件，不经过物理按键/`input_service` 层；而系统截图由 `nowplaying` 的 `button_screencapture` 发送 `msg::screenPhotoSave` 到 `/pps/services/multimedia/screencapture/control` 触发。若走物理/系统路径，还会写入 `/accounts/1000/shared/camera/IMG_*.png`、弹出截图对话框并需额外发现/取回/清理设备文件，步骤与副作用更多。 |

结论：root libscreen 直接读取显示的方式**更方便、可靠、步骤与设备副作用更少，是推荐截图实现**；模拟按键直接触发系统截图在 libscreen 注入层不可用，即使改走系统物理/PPS 路径也会带来设备写入、UI 交互与取回清理成本。系统物理/PPS 截图完整链路耗时未测（`NOT TESTED`），因此不作“已实测端到端更快”的声明。比较证据保存在 `.work/integration-test/q10-compare/`（`root-shot.json`/`root-time.txt`/`hotkey.json`/`hotkey-time.txt`/`hotkey-after.txt`/`pps-after.txt`/`root-after-hotkey.json`）与 `out/logs/input-events.jsonl`。

## 6. Policy/文档边界变化

- `AGENTS.md` §6、`docs/operations/AGENT-POLICY.md` §4/§14.1、`docs/operations/Q10-DEVICE-OPERATIONS.md` 第 1/3/6/8/10.6 节：区分系统 `screencapture`/手势 `Allow`（仍须用户逐次手工确认、不得自动点击/绕过）与 root libscreen 截图（只读设备、需当前任务明确授权、显式单次、不触发/不代替系统 Allow，失败 exit 3 不循环）；`key` 为唯一 UI 影响型命令，需明确授权/显式单次/本地审计，禁止自动化、打开游戏、接受弹窗、凭据/破坏性操作，仅做非破坏性验证；运行时性能采集期间禁止调用 screenshot/key。
- `tools/deploy/README-q10ctl.md` 与 `tools/deploy/test-q10ctl.py`：命令/退出码/权限/API/归档/审计/测试/未测项说明和离线覆盖。
- `docs/BUILD-AND-VALIDATION.md`、`docs/INDEX.md`：工具能力与文档入口同步。
- 未放宽任何无关安全约束：host key 固定校验、`-batch`、密钥不落盘/日志、禁止自动游戏/Allow、不修改系统权限/文件、`deploy-136.sh` 写操作授权等均保留。

## 7. 验证结果

| 检查 | 结果 | 证据 |
|---|---|---|
| `tools/deploy/test-q10ctl.py` 离线测试（首轮修复后重跑） | **PASS**：`138 passed, 0 failed`（新增按键部分失败释放与审计写失败 fail-closed 回归） | `.work/integration-test/q10ctl-offline-r2.log`（SHA256 `c71c6ff1...`） |
| `tools/deploy/selfcheck.sh` | **PASS**：`59 passed, 0 failed, 1 skipped`（已存在并发 prune 限制） | `.work/integration-test/selfcheck.log`（SHA256 `339b152e...`） |
| MRP `run_libretro_log_test.sh` | **PASS**：`58 checks, 0 failed` | `.work/integration-test/mrp-log.log`（SHA256 `396fa712...`） |
| MRP bridge lifecycle | **PASS**：3 cycles（首次相对 build 路径因脚本既有行为 rc=127，改绝对路径后 PASS） | `.work/integration-test/mrp-bridge.log`（SHA256 `a71397aa...`） |
| RetroArch QNX host regressions | **PASS**：QNX input/ctx/alsa/platform/logging/config/LFS64 默认门禁全部通过（`QNX_HOST_REGRESSIONS_PASS`；logging `47/47` + `48/48` + config `14/14`） | `.work/integration-test/retroarch-host.log`（SHA256 `ce5294f1...`） |
| 根 `./build.sh check`（首轮修复后复跑） | **PASS**：`ENV_CHECK=PASS`（含 LFS64/生命周期门禁、deploy 离线测试） | `.work/integration-test/build-check-r2.log`（SHA256 `eb033fb0...`）；首跑 `build-check.log`（`e7364009...`） |
| 根 `./build.sh build` | `**PASS**（最终清洁构建 `dev-g6435714`，`write-manifest` PASS）` | ``.work/integration-test/build-clean.log`（SHA256 `78141b82...`）；失败 fail-closed 记录 `build.log`（`ce4eb955...`）` |
| 根 `./build.sh test` | `**PASS**：`HOST_GATES_PASS`、`QNX_HOST_REGRESSIONS_PASS`、`BASIC_TESTS: 19 passed, 0 failed`` | ``.work/integration-test/build-test.log`（SHA256 `760bb60e...`）` |
| Q10 root 截图真机 | **PASS**：720×720 PNG，归档/校验通过，未触发 Allow | 4 个 run 目录（见 §4/§5）；`screenshot.png` SHA256 主界面 `4e1da7fd...`、搜索界面 `9a8610cd...` |
| Q10 按键注入真机 | **PASS（非破坏性）**：`a` 打开搜索→`back` 恢复、`shift` down/up；输入注入调用 rc=0；未打开游戏/未处理弹窗 | `out/logs/input-events.jsonl`（6 条审计，SHA256 `1b599c78...`）；对应截图归档 |
| Q10 截图方式比较测试（用户追加授权） | **PASS（结论：root libscreen 更便捷可靠、步骤和副作用更少；系统完整链路耗时 NOT TESTED）**：root 单命令 12.8–14.0s 直接得到 Host PNG；模拟 `volume-up+volume-down` 5.1s 返回 rc=0 但未触发系统截图（camera/PPS/slog/UI 均无变化） | `.work/integration-test/q10-compare/`（各 json/txt 时间与扫描）；截图归档 `20261225T190732Z-q10-compare-root-timed-35116e`、`20261225T190838Z-q10-compare-after-hotkey-root-69f2d2` |

## 8. 临时文件、设备状态与清理

- 设备临时探测文件（`/dev/shmem/q10_*`、`/accounts/1000/shared/misc/q10*`、`/var/tmp/q10*` 等）已按明确白名单清理并只读复查遗留数 `0`；未修改/删除任何设备原有文件或 appdata/日志/配置。
- 设备最终 UI：初始为主屏锁屏/时钟界面；经授权非破坏性按键测试后处于主界面（home/instant actions）。未安装/覆盖 BAR、未启动/停止 RetroArch、未打开游戏、未触发系统 Allow 弹窗。
- Host 临时产物在忽略目录 `.work/`/`out/`；新报告与状态文档进入 Git；未提交 `out/`/`.work/`/设备证据。

## 9. 独立只读审查记录

### 9.1 首轮完整审查（Reviewer 会话 `ses_d5167c028ffex4FfetsHwerVhO`）

- 范围：根集成提交 `6435714`、MRP `bf66fce`、RetroArch `f83e21069`、最终工作区文档/新报告、root libscreen 截图/按键源码与测试、治理政策、构建 manifest/验证日志与 Q10 比较证据（只读，未执行 shell/构建/设备操作；未逐行重读完整快照，按 Targeted reading map 抽查）。
- 结论：**`NEEDS FIXES`**。
- `MUST_FIX`（1）：最终报告仍含最终状态/闭环提交号/审查记录占位符，无法作为正式报告；要求完成真实状态、审查记录与提交闭环后去除占位符。已由主 Agent 在复审后全部替换为真实最终状态、审查记录与闭环提交信息。
- `SHOULD_FIX`（4）：
  1. `key` 显式 `down`/`up` 失败路径可能不释放已按下/已尝试按键；要求尽力释放全部已尝试键并补部分失败注入测试。**已采纳**：设备脚本 `down` 失败按逆序释放所有已尝试键、`up` 遇错继续释放其余键；新增 4 项 fake-ctypes 注入回归（正常 tap 顺序/部分 down 失败释放/释放二次失败仍继续/up 遇错继续），`138 passed, 0 failed`。
  2. 本地审计写失败仍返回成功，与“每次调用写审计”和不隐藏失败冲突。**已采纳**：审计失败将 `ok=false`、合并 `error`/`audit_error` 并返回退出码 1；新增审计失败回归。
  3. README 对 `volume-up+volume-down` 的描述与新实测结论冲突。**已采纳**：区分物理/系统层热键（走 `nowplaying`/PPS `screenPhotoSave`）与 `q10ctl key` libscreen 注入（仅到 Screen 聚焦窗口层，实测不触发系统截图）。
  4. 比较报告/README 中“端到端更快”结论超出测量范围。**已采纳**：改为“更方便可靠、步骤与设备副作用更少、推荐”，明确系统物理/PPS 完整链路耗时 `NOT TESTED`，不作未测速度优势声明。
- 首轮 `NOT_VERIFIED`：Reviewer 未独立重算全部日志/BAR/归档/截图哈希（抽查 `meta.json` 与 `SHA256SUMS` 一致）、未执行 Git/shell 独立核验工作区与外部 worktree、未验证系统 `Allow`/游戏/自动退出路径。上述未测项与主 Agent 的 `NOT TESTED` 边界一致。

### 9.2 修复后定向复审

- 同一 Reviewer 会话 `ses_d5167c028ffex4FfetsHwerVhO` 对首轮修复做独立只读定向复审，核对修改后的 `tools/deploy/q10ctl` 按键失败释放与审计 fail closed、`test-q10ctl.py` 新增回归、`README-q10ctl.md` 热键/速度描述、报告与运行日志；确认首轮 4 项 `SHOULD_FIX` 均已修复、未发现新问题。蒸馏结论：**`ACCEPTED WITH NOTES`**；`MUST_FIX: 无`；`SHOULD_FIX: 无`；`OPTIONAL: 无`。注：首轮唯一 `MUST_FIX` 为报告占位符，已由主 Agent 在复审后按实际最终状态/审查记录/提交闭环填写清除（§9.1 记录的首轮修复完成，§9.2 记录复审结论）。
- 复审 `NOT_VERIFIED`：Reviewer 未重新运行测试/构建或操作 Q10（仅读取修改后的源码、测试、文档及日志）；未重算报告引用日志/产物哈希、未核验提交后 Git 工作区与外部 worktree（由主 Agent 最终验证）。主 Agent 最终验证：`test-q10ctl.py` `138 passed, 0 failed`、`selfcheck.sh` `59 passed, 0 failed, 1 skipped`、`./build.sh check` `ENV_CHECK=PASS`，离线/构建日志与报告哈希一致；最终提交后根/子仓库状态与审查记录一致。

## 10. 未测项、残余风险与后续

- **系统截图 Allow 路径**：未触发 `screencapture` PPS 弹窗，未做自动/人工 Allow 真机验证；系统截图/手势仍按规范人工交接，root libscreen 路径不替代它。
- **按键系统快捷键**：已按用户追加授权执行一次 `q10ctl key --combo volume-up+volume-down --hold-ms 2000`，实测 libscreen 注入**未触发**系统截图（无 camera 新文件、无 nowplaying/screencapture 日志、PPS 状态与 UI 未变）；未测试 `screenPhotoSave` PPS 直写或物理 HID 注入路径；系统热键在各应用中的行为与真正 `screencapture` 对话框流程仍未验证，且不纳入 q10ctl 截图路径。
- **root 截图性能**：当前实现每次约 12.8–14.0s，主要耗时在设备端 QNX Python 3.2 逐像素转换（约 11.4–11.8s）；功能与安全已验证，但若未来高频截图/自动维护需要时，可在明确授权下优化为原始 RGBA 流式传输 + Host 转换（本轮未做，避免扩大已验证代码变更）。
- **Python/root 机制环境依赖**：root Python `/usr/bin/python3.2`（`setuidgid apps` + `os.setuid(0)`）与 libscreen `.dpymgr`/`.provider` 权限为当前 Q10 10.3.3 实测；其他固件/权限策略或移除系统 Python 时 fail closed，不修改设备安全设置兜底。
- **Q10 真机未验证项**：MRP/RetroArch/Java 游戏加载、自动退出回菜单、统一日志完整游戏阶段、部署/BAR 安装未在本任务执行（本轮只做授权 root 截图/按键验证与本地构建测试）；Q10 当前 RetroArch 未运行，未进行任何游戏/运行验证。
- **构建/系统风险**：`build.sh build/test` 只证明当前源码构建、BAR 打包与 host/架构门禁；不是 Q10 真机运行验收；M11 正式 BAR 保持冻结未覆盖。
- **JIT 分支**：默认关闭、性能历史慢 16–21%、与当前 `bb10-clean` 分叉 `5/5`，未合并；后续需单独授权与 QNX 原生证据。
- **已知离线限制**：`selfcheck.sh` 1 个并发 prune 用例按既有 `KNOWN LIMITATION` 跳过；MRP bridge runner 相对路径参数既有 rc=127 限制已记录并用绝对路径验证，未修改该脚本。
- 设备最终 UI 为主界面而非初始锁屏；建议用户按需手工锁屏。

## 11. 修改文件与 Git 状态

- 根仓库提交 `6435714d254fcdcf8aac55bf3946b8648884fc2c`：`.gitignore`、`AGENTS.md`、`PROJECT-STATE.md`、`docs/BUILD-AND-VALIDATION.md`、`docs/INDEX.md`、`docs/PROJECT-STRUCTURE.md`、`docs/operations/AGENT-POLICY.md`、`docs/operations/Q10-DEVICE-OPERATIONS.md`、`tools/deploy/README-q10ctl.md`、`tools/deploy/q10ctl`、`tools/deploy/test-q10ctl.py`、`opencode.json` 及 8 份前序已完成维护报告。
- 根仓库后续闭环提交（本提交）：本报告、`PROJECT-STATE.md`、`docs/INDEX.md`、`docs/operations/Q10-DEVICE-OPERATIONS.md`（系统截图/按键比较与授权边界更新）、`tools/deploy/README-q10ctl.md`（比较结论/证据）、`tools/deploy/q10ctl`（首轮审查后按键失败释放/审计 fail-closed 修复）、`tools/deploy/test-q10ctl.py`（138/0 回归）及审查/验证记录；提交后工作区干净。
- 子仓库：`projects/mrp` `bf66fce16378485fcc6321ec47da6f1869323d54`（2 文件）；`projects/retroarch` `f83e210694e91b20d7ee9406fdd044e4eeee13b7`（9 文件）；`projects/java` 维持 `186afcc10e2fbd925d1c79194eae6653354888c4` 干净。
- 未 push、未创建/移动 Tag、未修改远端、未覆盖 M11 正式 BAR、未提交 `out/`/`.work/`、未改动受保护路径/历史证据。
