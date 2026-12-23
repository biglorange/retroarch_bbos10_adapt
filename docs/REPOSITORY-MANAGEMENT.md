# Repository management

## Model

Root management repo + multiple independent nested Git repositories. No Git
submodule/gitlink commit pinning is used.

- Root repo (`master`): documentation, `projects/repositories.json`,
  `modules/midi-synth`, `config/`, `tools/`, `docs/`, `artifacts/`.
- Independent project repos: `projects/retroarch`, `projects/java`,
  `projects/mrp`, `projects/nanocoat` — each has its own `.git`, branches,
  tags, commits and future remote.
- Root `.gitignore` excludes every project directory and `out/`, `toolchain/`,
  `.venv/`, `.env.local` and protected paths. Root index tracks only
  `projects/README.md` and `projects/repositories.json` under `projects/`.

## Verified baselines and branches

| Project | Preserved branches / commits | Current checked-out maintenance branch |
|---|---|---|
| RetroArch | `bb10-lfs64` @ `93adc9c27a333cbacbe120d8de4f9c6a2012e164`; `fix/bb10-retroarch-qnx-hardening` @ `244c8a9ced5f22af911df64dbeb5809280172e4a` (M11 verified) | `bb10-adapt` (adds only `bb10-adapt/` scripts/patches/tests on top of M11 commit); not pushed by branch-publication task |
| Java | `bb10` @ `9925f37ddbbb558d2aaa61bdb68a979bc6b1cc8e` (local/remote old branch retained); `fix/bb10-java-libretro-environment` @ `308dc496ddfda5f1d2504b807ab922289d5aa47a` (M11 verified); `bb10-adapt` @ `6283d07ad3d771e9bc54b7449a3436a331baa8cc` | **`bb10-clean`** @ `a4c70694883f3c2a1343e546a5d881aef7db4b1b` (merge of `bb10-adapt`; pushed to `origin`); remote default still `main`, `origin/bb10` retained pending default-branch switch |
| MRP | `bb10` @ `fd7d7949999ef942efcd668c05797536e1a4b8e4` (original baseline; local/remote old branch retained); `fix/bb10-mrp-qnx-pic` @ `72124d92d3be2abb53f1d9ff253959f347c0da34` (M11 verified); `bb10-d1-midi-decoupling` @ `580588121b3d3624a1b0d8c8c4e9b37a56c18d` (D1 branch retained locally) | **`bb10-clean`** @ `e8109a090f4b4df14d54ba6118f21da3e7b65593` (merge of `bb10-adapt`; M11 and D1 code included; pushed to `origin`); remote default still `main`, `origin/bb10` retained pending default-branch switch |
| NanoCoat | `main` @ `4e4e716` (initial snapshot + `UPSTREAM.md`) | `main` (`REMOTE_PENDING`; local only) |

The M11 verified feature branches are never overwritten, merged, rebased or
rewritten. Production build scripts verify that the checked-out `bb10-adapt`
production files match the verified M11 commit (only adaptation/tools/docs
paths may differ).

## Independent remotes and future pushes

- Root repository history was re-initialized as an orphan `main` commit (tree
  hash unchanged) and pushed to `https://github.com/biglorange/retroarch_bbos10_adapt.git`;
  GitHub default branch is `main`. The old root `master` ref remains only as a
  local recovery ref and is not pushed.
- Java and MRP `bb10-clean` branches were created by real `--no-ff` merges of
  `bb10-adapt` and pushed to their maintainer `origin` repositories. Existing
  remotes on RetroArch/Java/MRP are otherwise unchanged; `upstream` was not
  pushed or modified.
- GitHub default branch update for Java/MRP returned HTTP 403 with the available
  token (`Resource not accessible by personal access token`), so their default
  branch remains `main` and their old `origin/bb10` branches were intentionally
  NOT deleted (deletion precondition: default branch switched). No `gh` CLI is
  installed. This requires manual GitHub repository settings follow-up.
- NanoCoat repo is local-only (`REMOTE_PENDING`) and was not pushed; its upstream
  provenance is documented in `projects/nanocoat/UPSTREAM.md`.
- MRP D1 branch `bb10-d1-midi-decoupling` has parent old `bb10` `fd7d794`; merging
  it would import discarded old history. Its four code-file changes are
  byte-identical to `bb10-clean` commit `25dd576` (and preserved through the
  `bb10-adapt` merge), so it was documented as already included and not merged.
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

- External backup (NFS `$NFS_BACKUP_SOURCE`, exact path in external backup
  report only) contains full tar+zstd of root `.git`, root files, all
  independent `.git` directories and working trees, MRP D1 changes, build
  scripts and venv/toolchain configuration. Backup SHA256:
  `f1023f1114f3996911ffde528a796852e6742737ff36ce8d64774983f886f237`.
- Git bundles were not added to root; full Git repositories are preserved in
  the external backup and in local `projects/*/.git`. Recovery steps are in
  `docs/RECOVERY.md`.
