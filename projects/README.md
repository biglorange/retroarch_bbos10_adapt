# Independent projects

Each directory under `projects/` is its own Git repository with its own
branches, history and future remote. The root repository only registers the
projects in `repositories.json`; it does not track any project source or
`.git` data and does not pin subproject commits.

| Project | Path | Independent Git | Remote | Notes |
|---|---|---|---|---|
| RetroArch (BB10/QNX) | `projects/retroarch` | yes | configured (`origin`); `bb10-adapt` pushed to `origin` (HEAD `a8b8453106559e2cb7d2a90ec064ac44daf5254c`) | Primary development branch `bb10-adapt`; build script now uses current checkout only (fixed commit/dirty gates removed), `release-lfs64` retained; M11 verified feature branch preserved |
| nano_j2me Java ME core | `projects/java` | yes | configured (`origin`, `upstream`); `bb10-clean` pushed to `origin` (HEAD `2f79cf3f75c70908856b3962d2b4b541fc50c589`) | Primary development branch `bb10-clean` (merge of `bb10-adapt`, includes M11 `308dc496`); build gates removed and pushed; GitHub default branch stays `main`; old `origin/bb10` deleted; local `bb10` retained |
| MRP / VMRP core | `projects/mrp` | yes | configured (`origin`, `upstream`); `bb10-clean` pushed to `origin` (HEAD `9b8c2b7a53888f87f3bb6d36d4e3e7e8c6cfb664`) | Primary development branch `bb10-clean` (merge of `bb10-adapt` + D1 effective changes, includes M11 `72124d92`); M11 baseline/dirty gates removed and pushed; GitHub default branch stays `main`; old `origin/bb10` deleted; local `bb10` and D1 branch retained |
| NanoCoat (SquirrelJME) | `projects/nanocoat` | yes | published `origin` (`git@github.com:biglorange/nanocoat-bb10.git`; repository `https://github.com/biglorange/nanocoat-bb10`) | Reference BB10 adaptation of SquirrelJME `nanocoat/` (not a GitHub fork); top-level `README.md`/`UPSTREAM.md`/`LICENSE`/`NOTICE` present; `main` `cb8f55be75396915e6fe0ef7b685901efba074f9` published and verified against `origin/main`; standalone build paths fixed |

`observed_head` in `repositories.json` is audit information only. It is not a
build or checkout pin. `remote_branch_oid` records the verified remote branch
OID, and `build_script_commit`/`build_script_status` record the build-system
commit. `tools/recovery/clone-projects.sh` reads the registry and never guesses
missing URLs.

Root repository history was re-initialized as an orphan `main` commit (tree
unchanged) and pushed to the target root GitHub repository. Java and MRP use
`bb10-clean` as their primary development branch; their GitHub default branch
remains `main`, and their old `origin/bb10` branches were deleted after backup
verification. RetroArch publishes its primary branch `bb10-adapt` to its
maintainer `origin`. NanoCoat is published and verified at
`https://github.com/biglorange/nanocoat-bb10` on `main` (local and remote OIDs
match; local `origin` uses SSH `git@github.com:biglorange/nanocoat-bb10.git`).
Its upstream provenance remains SquirrelJME `nanocoat/` (revision unknown, not a
GitHub fork).
