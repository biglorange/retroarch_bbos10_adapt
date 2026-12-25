# Q10CTL 1.3.6.3 真机只读验收（2026-12-24）

> 状态：**`COMPLETED`**（只读真机验收；项目保持 `PROJECT-CLOSED / MAINTENANCE-ONLY`，不创建 M13）。
> 验收结论：**`PASS WITH ISSUES — DEVICE VALIDATION COMPLETED`**。
> 本任务仅执行设备只读检查，未安装/启动/停止 RetroArch，未修改设备文件、源码、配置或正式基线，未执行 Git 写操作。

## 1. 验收时间与范围

- 验收时间：`2026-12-24T11:03:43Z` — `2026-12-24T11:04:10Z`（主机 UTC）。
- 验收目标：补齐 [`Q10CTL-MAINTENANCE-20261224.md`](Q10CTL-MAINTENANCE-20261224.md) 中标记为 Q10 真机 `NOT TESTED` 的只读验证缺口。
- 验收范围：Q10CTL 设备识别、应用识别、核心文件期望值计算与比较、日志发现、缺失/不匹配处理，以及只读副作用检查。

## 2. 设备身份、系统版本与连接

| 项目 | 结果 |
|---|---|
| 实际连接 IP | `192.168.123.108`（主机 `eno1`，邻居表 MAC `94:eb:cd:52:26:0f`，可达） |
| 设备型号 | BlackBerry Q10，型号 `SQN100-2`（`/pps/services/deviceproperties`: `modelname::Q10`、`modelnumber::SQN100-2`、`modelfullname::BlackBerry Q10`） |
| 系统版本 | `10.3.3.3216`（`/etc/os.version` 与 `deviceproperties` 一致） |
| 设备主机名 | `BLACKBERRY-3959` |
| 内核 | QNX 8.0.0，`armle` |
| 目标应用 | `com.RetroArch` / Package-Id `gYABgCVlRf6IPt9rEjoC-3ISxas` / 完整应用 ID `com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas` |
| 安装版本 | `1.3.6.3`（设备端 `META-INF/MANIFEST.MF` 与 q10ctl profile 一致） |

**设备身份确认：`PASS`**（依据设备型号、系统版本、应用目录及设备端 manifest 核实，非仅凭 IP 判断）。

## 3. SSH 身份验证

- 使用现有 `plink`、既有密钥 `q10-root/keys/id_rsa.ppk`，SSH 用户 `root`，`-batch` 模式。
- 固定 host key：`SHA256:OiFtjdurVikFuGGihdplNqdJhjxvKFQSNNigSVB0szU`，连接成功，未关闭 host key 校验。
- 设备环境无 `id`/`whoami` 命令；通过 SSH 登录用户及对 `/apps`、`/accounts/1000/...` 等路径的只读访问确认具备 root 只读权限。
- 未记录、未回显任何密码或私钥内容。

**结果：`PASS`**

## 4. 验收前后设备状态

| 检查项 | 验收前 | 验收后 |
|---|---|---|
| RetroArch 进程 | 无（`not_running`） | 无（`not_running`） |
| `retroarch.cfg` | `cksum 3916900767 / 51415`，mtime `Dec 24 11:47` | 相同 |
| 设备端 `vmrp_libretro_qnx.so` | `cksum 765329468 / 306823`，mtime `Dec 24 09:19` | 相同 |
| appdata 日志目录 | 仅 `RetroArch.core`、`m8_libretro_probe.core`、`m9_mrp_probe.core`，无 `retroarch-*.log` / `log` | 相同 |
| appdata tmp 目录 | 空 | 空 |
| shared `misc/retroarch/logs` | 空 | 空 |

**设备副作用：`PASS`** — 未发现设备状态变化；未执行任何设备写入、安装、启动、停止或配置修改。

## 5. 实际执行的只读命令

设备端（通过既有 SSH 配置只读执行）：

- `uname -n`、`uname -a`、`cat /etc/os.version`、`cat /pps/services/deviceproperties`
- `ls -l` / `ls -la` / `ls -ldn` 查看应用目录、manifest、配置、core、日志和临时目录
- `cat /apps/.../META-INF/MANIFEST.MF`（仅用于核实安装身份/版本）
- `cksum` 核对 `retroarch.cfg` 与核心文件
- `pidin ar` + `awk` 检查 RetroArch 进程

主机端：

- `tools/deploy/q10ctl status --json`
- `tools/deploy/deploy-136.sh --check`（实际路径为 `tools/deploy/deploy-136.sh`，仓库中不存在 `tools/deploy/q10ctl/deploy-136.sh`）
- `python3 tools/deploy/test-q10ctl.py`（纯离线测试，不访问设备）

未执行 `collect-logs`、`capture`、`--apply`、`--restore` 或任何设备写入命令。

## 6. Q10CTL 每项检查结果

| # | 检查项 | 结果 | 说明 |
|---|---|---|---|
| 1 | 识别 RetroArch 1.3.6.3 | `PASS` | profile 为 `retroarch-1.3.6.3`，与设备端 manifest 一致 |
| 2 | 识别完整应用 ID | `PASS` | 输出 `com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas` |
| 3 | 识别当前安装版本 | `PASS` | 输出 `1.3.6.3`，设备端 `Application-Version`/`Package-Version` 均为 `1.3.6.3` |
| 4 | 读取本地核心期望值 | `PASS` | 从 `artifacts/cores/vmrp_libretro_qnx.so` 动态计算：`cksum=2095846700`、`size=307122`，与本地 `cksum` 一致 |
| 5 | 计算并比较核心身份 | `PASS` | 设备端 `765329468 / 306823` 与期望值 `2095846700 / 307122` 不一致，输出 `match=false`、`checks.core=mismatch` |
| 6 | 日志目录发现与缺失处理 | `PASS` | 正确使用 `<appdata>/logs`；目录存在但无候选日志，输出 `candidate_count=0`、`checks.logs=missing`、`path=null` |
| 7 | 区分缺失/不可读/版本不匹配/验证失败 | `NOT TESTED`（部分项） | 设备上实测了“日志缺失”和“core 不匹配”；“不可读”和“版本不匹配”需构造设备状态或写入权限，本次禁止，未在真机验证 |

补充：`deploy-136.sh --check` 退出码 `0`、`result=warn warnings=1`，提示 `cores DRIFT vmrp=306823/307122 nano_j2me=2957607/2957635`；其余 `app`、`config`、`info`、`per-core`、`runtime`、`font` 为 `ok`。退出码 0 表示检查成功执行，`warn` 表示发现设备端 core 与本地期望值存在差异，二者不矛盾。

## 7. Core 差异客观记录与边界

| 文件 | cksum | 大小 |
|---|---|---|
| Q10 设备端 `vmrp_libretro_qnx.so` | `765329468` | `306823` B |
| 本地 `artifacts/cores/vmrp_libretro_qnx.so` | `2095846700` | `307122` B |

两者不是同一份文件。当前证据**不足以认定**设备端 Core 损坏，也**不足以认定**本地 Core 是应安装版本；正式 M11 BAR 的 payload 与 2026-12-24 维护 HEAD 的构建产物并不相同。

处理边界：

- 未安装本地 Core、未重新制作 BAR、未覆盖设备端文件。
- 未将差异直接登记为设备故障。
- 后续如要处理，须先确认设备端 Core 的来源及其对应正式验证基线。

## 8. 日志发现逻辑验证结果

| 场景 | 结果 | 说明 |
|---|---|---|
| 优先发现 `<appdata>/logs/retroarch-*.log` | `NOT TESTED`（真机） | 设备端日志目录仅有 `.core` 文件，无任何 `retroarch-*.log`；禁止创建测试日志 |
| 选择最新运行日志 | `NOT TESTED`（真机） | 无候选时间戳日志；离线 `test-q10ctl.py` 已覆盖排序逻辑并通过 |
| 无新格式日志时 legacy `log` fallback | `NOT TESTED`（真机） | 设备端无 legacy `log` 文件；离线测试通过（62 passed, 0 failed） |
| 无候选日志时的缺失处理 | `PASS` | 正确报告 `dir_exists=true`、`candidate_count=0`、`checks.logs=missing`、`path=null` |
| 未修改设备端日志 | `PASS` | 验收前后日志目录内容完全一致 |

## 9. 未验证项及原因

- 真机时间戳日志文件的发现与最新日志选择：设备无日志文件，且任务禁止创建、修改或重命名设备端日志。
- 真机 legacy `log` fallback：设备无 `log` 文件，同样禁止构造。
- 真机“文件不可读”错误路径：需构造权限或文件状态，超出只读授权。
- 真机“版本不匹配”检测：设备安装版本与期望一致，无第二套应用可测试。
- 上述场景保留为 `NOT TESTED`，不为追求全项 `PASS` 而扩大设备操作授权；离线测试已覆盖部分逻辑。

## 10. 最终结论

**`PASS WITH ISSUES — DEVICE VALIDATION COMPLETED`**

- 目标设备身份确认、SSH host key 校验与只读身份检查通过。
- Q10CTL 的 profile、完整应用 ID、版本、本地 core 期望值动态计算、core 比较、日志目录缺失处理均按预期工作。
- 验收前后设备状态无变化，未发现副作用。
- 存在未验证的真机日志/异常路径场景（`NOT TESTED`），且发现设备端 Core 与当前本地 artifacts 不一致的客观差异（验收前已存在，未授权修改，不直接认定为故障）。

## 11. 后续与状态

- Q10CTL 维护任务由此具备本地离线测试与真机只读验收完整记录。
- 不创建 M13；不修改 M11 正式发布基线；未提交 Git。
