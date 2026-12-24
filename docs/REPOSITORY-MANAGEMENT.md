# Repository management

## Model

Root management repo + multiple independent nested Git repositories. No Git
submodule/gitlink commit pinning is used.

- Root repo (`main`; old `master` kept only as local recovery ref): documentation, `projects/repositories.json`,
  `modules/midi-synth`, `config/`, `tools/`, `docs/`, `artifacts/`.
- Independent project repos: `projects/retroarch`, `projects/java`,
  `projects/mrp`, `projects/nanocoat` — each has its own `.git`, branches,
  tags, commits and remote.
- Root `.gitignore` excludes every project directory and `out/`, `toolchain/`,
  `.venv/`, `.env.local` and protected paths. Root index tracks only
  `projects/README.md` and `projects/repositories.json` under `projects/`.
- Cross-repository governance is maintained once in root `AGENTS.md` and
  `docs/operations/AGENT-POLICY.md`; independent project `AGENTS.md` files are
  thin entries that point back to the root rules and preserve their own
  technical rules. `projects/nanocoat` retains its upstream `.noai`
  clean-room constraint and therefore has no AI-generated `AGENTS.md`.

## Branch and baseline ownership

Current maintenance branch/status (with verification date/scope) is authoritative
only in [`../PROJECT-STATE.md`](../PROJECT-STATE.md); agents must still inspect
real `git` state per task (`git -C projects/<name> ...`). This document does not
duplicate live HEADs.

- **RetroArch**: primary/maintenance branch `bb10-adapt`; historical preserved
  branches include `bb10-lfs64` and the M11 verified feature branch
  `fix/bb10-retroarch-qnx-hardening`.
- **Java / nano_j2me**: primary branch `bb10-clean` (GitHub default remains
  `main`); historical preserved refs include local `bb10`, `bb10-adapt` and
  the M11 verified feature branch `fix/bb10-java-libretro-environment`; old
  remote `origin/bb10` was deleted after backup verification.
- **MRP / VMRP**: primary branch `bb10-clean` (GitHub default remains `main`);
  historical preserved refs include local `bb10`, `bb10-adapt`, the M11
  verified feature branch `fix/bb10-mrp-qnx-pic`, and
  `bb10-d1-midi-decoupling`; old remote `origin/bb10` was deleted after
  backup verification.
- **NanoCoat**: `main`; published and verified at
  `https://github.com/biglorange/nanocoat-bb10` (local `origin` uses SSH
  `git@github.com:biglorange/nanocoat-bb10.git`). Upstream provenance
  (SquirrelJME `nanocoat/`, revision `unknown / not established`, reference
  port — not a GitHub fork) is documented in `projects/nanocoat/UPSTREAM.md`.

Exact historical verified/M11 OIDs, tree hashes, backup hashes and branch
evolution evidence are preserved in the archived historical records and
validation evidence (see [`PROJECT-STATE-HISTORY-20261224.md`](archive/management/PROJECT-STATE-HISTORY-20261224.md),
`docs/validation/`, [`PROJECT-CLOSEOUT.md`](PROJECT-CLOSEOUT.md) and
[`RECOVERY.md`](RECOVERY.md)); they are not duplicated here as live requirements.
The M11 verified feature branches are preserved and never overwritten, merged,
rebased or rewritten. Builds always use the current checkout; fixed
commit/ancestor/diff-whitelist/dirty gates were removed (see
[`BUILD-AND-VALIDATION.md`](BUILD-AND-VALIDATION.md)), so current branch tips
may advance through authorized maintenance while the M11 release baseline
remains unchanged.

## Independent remotes and future pushes

- Root repository history was re-initialized as an orphan `main` commit (tree
  hash unchanged) and pushed to `https://github.com/biglorange/retroarch_bbos10_adapt.git`;
  GitHub default branch is `main`. The old root `master` ref remains only as a
  local recovery ref and is not pushed.
- Java and MRP `bb10-clean` branches were created by real `--no-ff` merges of
  `bb10-adapt` and pushed to their maintainer `origin` repositories. Existing
  remotes on RetroArch/Java/MRP are otherwise unchanged; `upstream` was not
  pushed or modified.
- Java/MRP GitHub default branches remain `main` (not switched). Their old
  `origin/bb10` branches were deleted after verifying the target OIDs were
  protected in local Git bundles/backup refs; `upstream` was not pushed or
  modified; local `bb10` branches remain for recovery.
- NanoCoat `main` is published and verified against `origin/main` at
  `https://github.com/biglorange/nanocoat-bb10` (local `origin` uses SSH
  `git@github.com:biglorange/nanocoat-bb10.git`). Top-level
  `README.md`/`UPSTREAM.md`/`LICENSE`/`NOTICE` are present. Upstream provenance
  is documented in `projects/nanocoat/UPSTREAM.md`.
- MRP D1 branch `bb10-d1-midi-decoupling` was not merged into the old `bb10`
  history; its four code-file changes were already present in `bb10-clean` and
  the missing `BB10-ADAPTATION.md` update was restored, preserving the D1
  branch locally.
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
5. Add a thin project `AGENTS.md` pointing to root governance (unless the
   project has a prohibitive AI/clean-room restriction such as `.noai`, in
   which case document the boundary in root instead).

## Backups and history recovery

- 2026-12-23 最终灾备状态（HDD 主备份、HDD Worktree 补充备份、NFS 远端副本）及 2026-12-24 延续记录见
  [`archive/management/FINAL-MAINTENANCE-CLOSEOUT-20261223.md`](archive/management/FINAL-MAINTENANCE-CLOSEOUT-20261223.md)
  与 [`archive/management/PROJECT-STATE-HISTORY-20261224.md`](archive/management/PROJECT-STATE-HISTORY-20261224.md)（历史记录）。
- Git bundles 未加入根仓库；完整 Git 仓库保留在外部备份和本地 `projects/*/.git`。恢复步骤见
  [`RECOVERY.md`](RECOVERY.md)。备份入口与外部路径见 [`INDEX.md`](INDEX.md)。
