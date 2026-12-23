# 本机环境变更清单（BB10 工具链研究）

日期：2026-12-18  
范围：本机 Docker / 权限 / 缓存变更；不涉及生产源码、RC BAR 或设备写入。

## Docker 与权限

| 变更 | 路径/值 | 备注 |
|---|---|---|
| 启用并启动 Docker 服务 | `systemctl enable --now docker` | Docker 29.10.2；当前 `enabled/active` |
| 国内镜像配置 | `/etc/docker/daemon.json` | `docker.m.daocloud.io`、`docker.1ms.run`、`docker.1panel.live`、`docker.xuanyuan.me` |
| SOCKS5 代理 drop-in | `/etc/systemd/system/docker.service.d/http-proxy.conf` | `HTTP_PROXY`/`HTTPS_PROXY`/`ALL_PROXY=socks5h://192.168.123.6:1080`；`NO_PROXY=localhost,127.0.0.1,::1` |
| 用户组 | `docker:x:964:orange` | **权限警示**：加入 docker 组等价于可获得主机 root 级管理能力（通过 Docker daemon），这是有意识的权限选择，需在长期环境清单中保留记录 |
| 拉取链路说明 | daemon `docker pull` 经 SOCKS5 仍不稳定 | `docker info` 显示代理不等于拉取可靠；实验使用并行 OCI 下载 + sha256 校验 + `ctr import` |

## 镜像与实验缓存（未提交 Git）

| 路径/对象 | 内容 | 状态 |
|---|---|---|
| Docker image `ghcr.io/xiazy/blackberry10-toolchain:latest` | amd64 manifest `sha256:66e1ff0f…`，clang 19.1.7 + binutils 2.45 | 已导入；保留 |
| Docker image `sw7ft/bb10-gcc9:latest` | manifest `sha256:1b58f0b0…`，GCC 9.3.0 归档 + BBNDK | 已导入；保留；**Docker GCC9 已正式放弃，不再使用/恢复**（原“修补暂停”为当时记录） |
| `ra136-adapt/work/toolchain-compare-20261217/docker/` | OCI 原始层、解压 GCC9 工具链、构建日志/产物 | 保留（约 11GB）；未提交 |
| `ra136-adapt/work/toolchain-compare-20261217/linker-exp/` | XIAZY LLD 链接器实验、包装器、map/log/证据 | 保留；未提交 |
| `TOOLCHAIN-COMPARISON-REPORT.md` | 主报告（含 §12–§15 实测更新） | 未提交 |

## 未变更项

- 生产源码、生产构建脚本、`bb10-mrp/dist` 既有状态、RC BAR、设备配置均未由本轮修改。
- 未连接 Q10；未安装 BAR；未签名；未创建 debug token。
