# Independent projects

Each directory under `projects/` is its own Git repository with its own
branches, history and remote. The root repository only registers the
projects in `repositories.json`; it does not track any project source or
`.git` data and does not pin subproject commits.

| Project | Path | Independent Git | Remote / branch | Notes |
|---|---|---|---|---|
| RetroArch (BB10/QNX) | `projects/retroarch` | yes | configured (`origin`); primary branch `bb10-adapt` | Build uses current checkout only (fixed commit/dirty gates removed), `release-lfs64` retained; M11 verified feature branch preserved; thin rules entry `AGENTS.md` |
| nano_j2me Java ME core | `projects/java` | yes | configured (`origin`, `upstream`); primary branch `bb10-clean`; GitHub default `main` | Includes M11 baseline and unified logging; build gates removed; old `origin/bb10` deleted (local `bb10` retained); thin rules entry `AGENTS.md` |
| MRP / VMRP core | `projects/mrp` | yes | configured (`origin`, `upstream`); primary branch `bb10-clean`; GitHub default `main` | Includes M11 baseline, D1 effective changes and unified logging; gates removed; old `origin/bb10` deleted (local `bb10` and D1 branch retained); thin rules entry `AGENTS.md` |
| NanoCoat (SquirrelJME) | `projects/nanocoat` | yes | published `origin` (`git@github.com:biglorange/nanocoat-bb10.git`; repository `https://github.com/biglorange/nanocoat-bb10`) | Reference BB10 adaptation of SquirrelJME `nanocoat/` (not a GitHub fork); provenance in `UPSTREAM.md`; retains upstream `.noai` clean-room constraint (see root `AGENTS.md`) |

Current maintenance branch/status is authoritative in
[`../PROJECT-STATE.md`](../PROJECT-STATE.md); do not use this file as a live
HEAD table. `observed_head` / `verified_head` / `remote_branch_oid` in
`repositories.json` are audit snapshots only, not build or checkout pins.
`tools/recovery/clone-projects.sh` reads the registry and never guesses missing
URLs. Each independent project's thin `AGENTS.md` (if present) points back to
the root BB10 governance rules; NanoCoat keeps its upstream `.noai` constraint
and has no AI-generated `AGENTS.md`.
