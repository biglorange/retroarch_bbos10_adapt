# Independent projects

Each directory under `projects/` is its own Git repository with its own
branches, history and future remote. The root repository only registers the
projects in `repositories.json`; it does not track any project source or
`.git` data and does not pin subproject commits.

| Project | Path | Independent Git | Remote | Notes |
|---|---|---|---|---|
| RetroArch (BB10/QNX) | `projects/retroarch` | yes | configured (`origin`) | M11 verified feature commit preserved; `bb10-adapt` adds BB10 scripts/patches/tests |
| nano_j2me Java ME core | `projects/java` | yes | configured (`origin`, `upstream`) | M11 verified feature commit preserved; `bb10-adapt` adds build script |
| MRP / VMRP core | `projects/mrp` | yes | configured (`origin`, `upstream`) | `bb10` baseline, `bb10-clean`, `fix/bb10-mrp-qnx-pic` (M11) and `bb10-d1-midi-decoupling` (D1) preserved |
| NanoCoat (SquirrelJME) | `projects/nanocoat` | yes | `REMOTE_PENDING` | Standalone import of SquirrelJME NanoCoat BB10 port; no remote configured |

`observed_head` in `repositories.json` is audit information only. It is not a
build or checkout pin. `tools/recovery/clone-projects.sh` reads the registry
and never guesses missing URLs.
