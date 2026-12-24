# Repository management

## Model

Root management repo + multiple independent nested Git repositories. No Git
submodule/gitlink commit pinning is used.

- Root repo (`main`; old `master` kept only as local recovery ref): documentation, `projects/repositories.json`,
  `modules/midi-synth`, `config/`, `tools/`, `docs/`, `artifacts/`.
- Independent project repos: `projects/retroarch`, `projects/java`,
  `projects/mrp`, `projects/nanocoat` — each has its own `.git`, branches,
  tags, commits and future remote.
- Root `.gitignore` excludes every project directory and `out/`, `toolchain/`,
  `.venv/`, `.env.local` and protected paths. Root index tracks only
  `projects/README.md` and `projects/repositories.json` under `projects/`.

## Verified baselines and branches

> 2026-12-24 维护后本地核对快照；权威当前状态见根 [`../PROJECT-STATE.md`](../PROJECT-STATE.md)，未重新 fetch，远端服务器实时状态未复查。

| Project | Preserved branches / commits | Current checked-out maintenance branch |
|---|---|---|
| RetroArch | `bb10-lfs64` @ `93adc9c27a333cbacbe120d8de4f9c6a2012e164`; `fix/bb10-retroarch-qnx-hardening` @ `244c8a9ced5f22af911df64dbeb5809280172e4a` (M11 verified) | **`bb10-adapt`** @ `2f00ac3f3ee89b09f2e6ee9b1fb46da9a7295a28`（含 LFS64 默认开启、QNX 生命周期修复及统一日志本地合并；统一日志合并未 push；此前已报告推送基线 `fe9e763e2…`） |
| Java | `bb10` @ `9925f37ddbbb558d2aaa61bdb68a979bc6b1cc8e` (local retained); `fix/bb10-java-libretro-environment` @ `308dc496ddfda5f1d2504b807ab922289d5aa47a` (M11 verified); `bb10-adapt` @ `6283d07ad3d771e9bc54b7449a3436a331baa8cc` | **`bb10-clean`** @ `1a2837c54e87ca4cf028502f5f8719b2b3f158ca`（含统一日志本地合并；相对 `origin/bb10-clean` ahead 2，未 push；此前已报告推送基线 `2f79cf3f…`）；GitHub 默认 `main`；旧 `origin/bb10` 已删除（本地 `bb10` 保留） |
| MRP | `bb10` @ `fd7d7949999ef942efcd668c05797536e1a4b8e4` (original baseline; local retained); `fix/bb10-mrp-qnx-pic` @ `72124d92d3be2abb53f1d9ff253959f347c0da34` (M11 verified); `bb10-d1-midi-decoupling` @ `580588121b3d3624a1b0d8d2c8c4e9b37a56c18d` (D1 branch retained locally) | **`bb10-clean`** @ `a931c91e1f5c5ff4cf06deb377195cca32d8f63a`（含统一日志本地合并；相对 `origin/bb10-clean` ahead 2，未 push；此前已报告推送基线 `9b8c2b7a…`）；GitHub 默认 `main`；旧 `origin/bb10` 已删除（本地 `bb10` 保留） |
| NanoCoat | `main` @ `faa404f4b0fbd78cccdd746319a58cc7a938d48c` (historical published snapshot; retained in history) | **`main`** @ `cb8f55be75396915e6fe0ef7b685901efba074f9`；已发布并验证于 `https://github.com/biglorange/nanocoat-bb10`（本地 `origin` = `git@github.com:biglorange/nanocoat-bb10.git`），本地 HEAD == `origin/main`，工作区 clean |

The M11 verified feature branches are preserved and never overwritten, merged,
rebased or rewritten. Builds always use the current checkout; fixed
commit/ancestor/diff-whitelist/dirty gates were removed (see
[`BUILD-AND-VALIDATION.md`](BUILD-AND-VALIDATION.md)), so current HEADs may
advance through authorized maintenance while the M11 release baseline remains
unchanged.

## Independent remotes and future pushes

- Root repository history was re-initialized as an orphan `main` commit (tree
  hash unchanged) and pushed to `https://github.com/biglorange/retroarch_bbos10_adapt.git`;
  GitHub default branch is `main`. The old root `master` ref remains only as a
  local recovery ref and is not pushed.
- Java and MRP `bb10-clean` branches were created by real `--no-ff` merges of
  `bb10-adapt` and pushed to their maintainer `origin` repositories. Existing
  remotes on RetroArch/Java/MRP are otherwise unchanged; `upstream` was not
  pushed or modified.
- Java/MRP GitHub default branches remain `main` (per this task they were not
  switched). Their old `origin/bb10` branches were deleted after verifying the
  target OIDs were protected in local Git bundles/backup refs; `upstream` was
  not pushed or modified; local `bb10` branches remain for recovery.
- NanoCoat `main` (`cb8f55be75396915e6fe0ef7b685901efba074f9`) is published and
  verified against `origin/main` at `https://github.com/biglorange/nanocoat-bb10`
  (local `origin` uses SSH `git@github.com:biglorange/nanocoat-bb10.git`).
  Top-level `README.md`/`UPSTREAM.md`/`LICENSE`/`NOTICE` are present. Upstream
  provenance (SquirrelJME `nanocoat/`, revision `unknown / not established`,
  reference port — not a GitHub fork) is documented in
  `projects/nanocoat/UPSTREAM.md`.
- MRP D1 branch `bb10-d1-midi-decoupling` has parent old `bb10` `fd7d794`; its
  branch was not merged and old history was not imported. The four code-file
  changes were already byte-identical in `bb10-clean` via `25dd576` and the
  missing D1 `BB10-ADAPTATION.md` update was restored in commit `303aa7d`
  (parent `e8109a0`), preserving the D1 branch locally.
- No fetch, rebase, cherry-pick, squash or tag operation was performed.
- Each project configures its own remote and pushes independently in the
  future. Root repo does not pin subproject commits.
- `tools/recovery/clone-projects.sh` reads `projects/repositories.json`: it
  skips existing valid Git repos, clones only when a real remote URL exists,
  and prints `REMOTE_PENDING` without guessing URLs when missing.

## Adding a project (e.g. future NanoCat)

1. Create `projects/<name>/` with its own `git init` and initial commit.
2. Add `/projects/<name>/` to root `.gitignore`.
3. Register it in `projects/repositories.json` with path, independent_git,
   remote status (`REMOTE_PENDING` until configured), observed branch/head
   (audit only) and status.
4. Do not add submodule/gitlink entries.

## Backups and history recovery

- 2026-12-23 最终灾备状态（HDD 主备份、HDD Worktree 补充备份、NFS 远端副本）及 2026-12-24 延续记录见
  [`archive/management/FINAL-MAINTENANCE-CLOSEOUT-20261223.md`](archive/management/FINAL-MAINTENANCE-CLOSEOUT-20261223.md)
  与 [`archive/management/PROJECT-STATE-HISTORY-20261224.md`](archive/management/PROJECT-STATE-HISTORY-20261224.md)（历史记录）。
- 早期外部备份摘要 SHA256：`f1023f1114f3996911ffde528a796852e6742737ff36ce8d64774983f886f237`（历史记录；完整备份入口见 `docs/INDEX.md`）。
- Git bundles 未加入根仓库；完整 Git 仓库保留在外部备份和本地 `projects/*/.git`。恢复步骤见
  [`RECOVERY.md`](RECOVERY.md)。
