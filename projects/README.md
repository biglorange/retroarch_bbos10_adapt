# Independent projects

Each directory under `projects/` is its own Git repository with its own
branches, history and future remote. The root repository only registers the
projects in `repositories.json`; it does not track any project source or
`.git` data and does not pin subproject commits.

| Project | Path | Independent Git | Remote | Notes |
|---|---|---|---|---|
| RetroArch (BB10/QNX) | `projects/retroarch` | yes | configured (`origin`), not pushed in branch-publication task | M11 verified feature commit preserved; `bb10-adapt` adds BB10 scripts/patches/tests |
| nano_j2me Java ME core | `projects/java` | yes | configured (`origin`, `upstream`); `bb10-clean` pushed to `origin` | Primary development branch `bb10-clean` (merge of `bb10-adapt`, includes M11 `308dc496`); GitHub default branch stays `main`; old `origin/bb10` deleted; local `bb10` retained |
| MRP / VMRP core | `projects/mrp` | yes | configured (`origin`, `upstream`); `bb10-clean` pushed to `origin` | Primary development branch `bb10-clean` (merge of `bb10-adapt` + D1 effective changes, includes M11 `72124d92`; current HEAD `303aa7d`); GitHub default branch stays `main`; old `origin/bb10` deleted; local `bb10` and D1 branch retained |
| NanoCoat (SquirrelJME) | `projects/nanocoat` | yes | `origin` configured (`https://github.com/biglorange/nanocoat-bb10.git`); first push **BLOCKED 403** | Reference BB10 adaptation of SquirrelJME `nanocoat/`; top-level `README.md`/`UPSTREAM.md`/`LICENSE`/`NOTICE` present; local `main` `faa404f` not yet published (remote empty) |

`observed_head` in `repositories.json` is audit information only. It is not a
build or checkout pin. `tools/recovery/clone-projects.sh` reads the registry
and never guesses missing URLs.

Root repository history was re-initialized as an orphan `main` commit (tree
unchanged) and pushed to the target root GitHub repository. Java and MRP use
`bb10-clean` as their primary development branch; their GitHub default branch
remains `main`, and their old `origin/bb10` branches were deleted after backup
verification. NanoCoat has its specified `origin` configured and top-level
docs/license files committed, but its first push is blocked by GitHub HTTP 403
(credential lacks write permission to `nanocoat-bb10`); the remote remains empty.
