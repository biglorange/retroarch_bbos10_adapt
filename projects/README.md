# Independent projects

Each directory under `projects/` is its own Git repository with its own
branches, history and future remote. The root repository only registers the
projects in `repositories.json`; it does not track any project source or
`.git` data and does not pin subproject commits.

| Project | Path | Independent Git | Remote | Notes |
|---|---|---|---|---|
| RetroArch (BB10/QNX) | `projects/retroarch` | yes | configured (`origin`), not pushed in branch-publication task | M11 verified feature commit preserved; `bb10-adapt` adds BB10 scripts/patches/tests |
| nano_j2me Java ME core | `projects/java` | yes | configured (`origin`, `upstream`); `bb10-clean` pushed to `origin` | Primary development branch `bb10-clean` (merge of `bb10-adapt`, includes M11 `308dc496`); remote default branch still `main` pending permission; origin/bb10 retained |
| MRP / VMRP core | `projects/mrp` | yes | configured (`origin`, `upstream`); `bb10-clean` pushed to `origin` | Primary development branch `bb10-clean` (merge of `bb10-adapt`, includes M11 `72124d92` and D1 code); D1 branch retained locally; remote default branch still `main` pending permission; origin/bb10 retained |
| NanoCoat (SquirrelJME) | `projects/nanocoat` | yes | `REMOTE_PENDING` | Reference BB10 adaptation of SquirrelJME `nanocoat/`; upstream provenance in `UPSTREAM.md`; local `main` not pushed |

`observed_head` in `repositories.json` is audit information only. It is not a
build or checkout pin. `tools/recovery/clone-projects.sh` reads the registry
and never guesses missing URLs.

Root repository history was re-initialized as an orphan `main` commit (tree
unchanged) and pushed to the target root GitHub repository. Java and MRP use
`bb10-clean` as their primary development branch; their GitHub default branch
could not be switched automatically (API 403 from the available token), so
the old `origin/bb10` branches remain until that setting is changed. NanoCoat
remains local-only with no remote.
