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
| NanoCoat (SquirrelJME) | `projects/nanocoat` | yes | published `origin` (`git@github.com:biglorange/nanocoat-bb10.git`; repository `https://github.com/biglorange/nanocoat-bb10`) | Reference BB10 adaptation of SquirrelJME `nanocoat/` (not a GitHub fork); top-level `README.md`/`UPSTREAM.md`/`LICENSE`/`NOTICE` present; `main` `faa404f4…` published and verified against `origin/main` |

`observed_head` in `repositories.json` is audit information only. It is not a
build or checkout pin. `tools/recovery/clone-projects.sh` reads the registry
and never guesses missing URLs.

Root repository history was re-initialized as an orphan `main` commit (tree
unchanged) and pushed to the target root GitHub repository. Java and MRP use
`bb10-clean` as their primary development branch; their GitHub default branch
remains `main`, and their old `origin/bb10` branches were deleted after backup
verification. NanoCoat is published and verified at
`https://github.com/biglorange/nanocoat-bb10` on `main` (local and remote OIDs
match; local `origin` uses SSH `git@github.com:biglorange/nanocoat-bb10.git`).
Its upstream provenance remains SquirrelJME `nanocoat/` (revision unknown, not a
GitHub fork).
