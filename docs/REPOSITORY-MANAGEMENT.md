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
| RetroArch | `bb10-lfs64` @ `93adc9c27a333cbacbe120d8de4f9c6a2012e164`; `fix/bb10-retroarch-qnx-hardening` @ `244c8a9ced5f22af911df64dbeb5809280172e4a` (M11 verified) | `bb10-adapt` (adds only `bb10-adapt/` scripts/patches/tests on top of M11 commit) |
| Java | `bb10` @ `9925f37ddbbb558d2aaa61bdb68a979bc6b1cc8e`; `bb10-clean`; `fix/bb10-java-libretro-environment` @ `308dc496ddfda5f1d2504b807ab922289d5aa47a` (M11 verified) | `bb10-adapt` (adds only `bb10-adapt/` build script) |
| MRP | `bb10` @ `fd7d7949999ef942efcd668c05797536e1a4b8e4` (original baseline); `bb10-clean`; `fix/bb10-mrp-qnx-pic` @ `72124d92d3be2abb53f1d9ff253959f347c0da34` (M11 verified); `bb10-d1-midi-decoupling` @ D1 commit based on `bb10` | `bb10-adapt` (M11 commit + `tools/`, `docs/`, tests, `.gitignore`) |
| NanoCoat | `main` initial snapshot (SquirrelJME NanoCoat BB10 port) | `main` (`REMOTE_PENDING`) |

The M11 verified feature branches are never overwritten, merged, rebased or
rewritten. Production build scripts verify that the checked-out `bb10-adapt`
production files match the verified M11 commit (only adaptation/tools/docs
paths may differ).

## Independent remotes and future pushes

- Existing remotes on RetroArch/Java/MRP are kept unchanged. Root and NanoCoat
  have no remote: status `REMOTE_PENDING` in `projects/repositories.json`.
- No push, fetch, merge, rebase, cherry-pick, tag or reset was performed.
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
