# BB10 project documentation index

Authoritative future GitHub URL: `https://github.com/biglorange/retroarch_bbos10_adapt`.

## Current project documentation

- [`../README.md`](../README.md) — root overview, architecture, one-command build, local BAR policy.
- [`../PROJECT-STATE.md`](../PROJECT-STATE.md) — authoritative project state and historical records (`PROJECT-CLOSED / MAINTENANCE-ONLY`, M11 frozen).
- [`../TASK_STATE.md`](../TASK_STATE.md) — session handoff and consolidation summary.
- [`PROJECT-CLOSEOUT.md`](PROJECT-CLOSEOUT.md) — M12 closeout report (M11 final baseline, formal BAR, Q10 results, official signing unavailable; historical record with maintenance postscript).
- [`archive/management/FINAL-MAINTENANCE-CLOSEOUT-20261223.md`](archive/management/FINAL-MAINTENANCE-CLOSEOUT-20261223.md) — final maintenance closeout report: five-repository publication baseline, JIT experiment audit, disaster-recovery entry points, change/safety audit.
- [`archive/management/QNX-LIFECYCLE-LFS64-MAINTENANCE-20261224.md`](archive/management/QNX-LIFECYCLE-LFS64-MAINTENANCE-20261224.md) — 2026-12-24 maintenance update: BB10/QNX LFS64 default-on, QNX frontend lifecycle fix and regression gates, Q10 minimal manual validation, mainline integration hashes.
- [`archive/management/UNIFIED-LOGGING-20261224.md`](archive/management/UNIFIED-LOGGING-20261224.md) — 2026-12-24 maintenance patch: RetroArch `log_to_file`/`log_dir` file logging + Java/MRP `GET_LOG_INTERFACE` unified logging, host/QNX verification, reviewer result and local commits (no device/BAR/push).
- [`PROJECT-STRUCTURE.md`](PROJECT-STRUCTURE.md) — root/independent project repository layout and boundaries.
- [`BUILD-AND-VALIDATION.md`](BUILD-AND-VALIDATION.md) — one-command build, order, BAR packaging, validation entry points.
- [`BUILD-ENVIRONMENT.md`](BUILD-ENVIRONMENT.md) — locked toolchains, environment variables, setup/check.
- [`TOOLCHAIN-REFERENCE.md`](TOOLCHAIN-REFERENCE.md) — human-readable view of `tools/build/env/toolchain-manifest.json`.
- [`REPOSITORY-MANAGEMENT.md`](REPOSITORY-MANAGEMENT.md) — root vs independent repos, branches, remotes, backups.
- [`RECOVERY.md`](RECOVERY.md) — executable recovery procedure and missing-remote handling.
- [`BB10-DEVELOPMENT-WORKFLOW.md`](BB10-DEVELOPMENT-WORKFLOW.md) — historical workflow reference (paths may reflect pre-consolidation layout).

## External backup and experiment entry points (outside Git; not tracked files)

- HDD primary backup README: [`/home/orange/old_hdd/BB10-DR-BACKUP-20261223-200951-archlinux-146231ac/README.md`](/home/orange/old_hdd/BB10-DR-BACKUP-20261223-200951-archlinux-146231ac/README.md) — verified main backup report/manifest/restore drill entry.
- HDD Worktree supplement README: [`/home/orange/old_hdd/BB10-WORKTREE-SUPPLEMENT-20261223-204953-archlinux-1e7a6b6e/README.md`](/home/orange/old_hdd/BB10-WORKTREE-SUPPLEMENT-20261223-204953-archlinux-1e7a6b6e/README.md) — raw six-worktree supplement; experiment export is at `experimental-branch-export/` under this directory.
- NFS remote copy README: [`/home/orange/data_new_whonnock/98_download/04_BBOS/BB10-DR-REMOTE-20261223-205420-archlinux-d5d3fb3e/README.md`](/home/orange/data_new_whonnock/98_download/04_BBOS/BB10-DR-REMOTE-20261223-205420-archlinux-d5d3fb3e/README.md) — remote host verified, media/geographic independence not verified.
- JIT experiment branch export README (actual existing file): [`/home/orange/old_hdd/BB10-WORKTREE-SUPPLEMENT-20261223-204953-archlinux-1e7a6b6e/experimental-branch-export/README.md`](/home/orange/old_hdd/BB10-WORKTREE-SUPPLEMENT-20261223-204953-archlinux-1e7a6b6e/experimental-branch-export/README.md) — `ARCHIVED / EXPERIMENTAL / DEFAULT-OFF`; branch `experiment/20261223/jit-armv7` @ `686bcaa9…`; restore guide at supplement `recovery/EXPERIMENT-BRANCH-RESTORE-GUIDE.md`. The in-repo source is the local branch in `projects/java` (not checked out by default).

## Architecture and technical references

- [`architecture/BAR-PACKAGING.md`](architecture/BAR-PACKAGING.md)
- [`architecture/KNOWN-ISSUES.md`](architecture/KNOWN-ISSUES.md)
- [`architecture/source-inventory.md`](architecture/source-inventory.md)
- [`architecture/README.md`](architecture/README.md) — historical ra136-adapt README
- [`architecture/TOOL-OUTPUT.md`](architecture/TOOL-OUTPUT.md)

## Validation reports

- [`validation/java/JAVA-INDEPENDENT-VALIDATION.md`](validation/java/JAVA-INDEPENDENT-VALIDATION.md)
- [`validation/mrp/MRP-INDEPENDENT-VALIDATION.md`](validation/mrp/MRP-INDEPENDENT-VALIDATION.md)
- [`validation/retroarch/RETROARCH-INDEPENDENT-VALIDATION.md`](validation/retroarch/RETROARCH-INDEPENDENT-VALIDATION.md)
- [`validation/UNIFIED-Q10-BASELINE.md`](validation/UNIFIED-Q10-BASELINE.md)
- [`validation/UNIFIED-Q10-ACCEPTANCE.md`](validation/UNIFIED-Q10-ACCEPTANCE.md)
- [`validation/code-fixes/BB10-CODE-FIXES-REPORT.md`](validation/code-fixes/BB10-CODE-FIXES-REPORT.md)
- [`validation/CODE-FIX-CANDIDATE-BASELINE.md`](validation/CODE-FIX-CANDIDATE-BASELINE.md)
- M8–M11 evidence: [`../artifacts/validation/q10/m8-unified-acceptance/M8-UNIFIED-Q10-ACCEPTANCE-REPORT.md`](../artifacts/validation/q10/m8-unified-acceptance/M8-UNIFIED-Q10-ACCEPTANCE-REPORT.md),
  [`../artifacts/validation/q10/m9-mrp-fix/M9-REPORT.md`](../artifacts/validation/q10/m9-mrp-fix/M9-REPORT.md),
  [`../artifacts/validation/q10/m10-devmode-bar-mrp-followup/M10-REPORT.md`](../artifacts/validation/q10/m10-devmode-bar-mrp-followup/M10-REPORT.md),
  [`../artifacts/validation/q10/m11-bridge-lifecycle/M11-REPORT.md`](../artifacts/validation/q10/m11-bridge-lifecycle/M11-REPORT.md)
- Java/MRP/RetroArch/unified/code-fix evidence directories: `artifacts/validation/`.
- Validated M11 cores manifest: [`../artifacts/manifests/cores.json`](../artifacts/manifests/cores.json).
- Research archive manifest: [`../artifacts/manifests/research-archive-manifest.json`](../artifacts/manifests/research-archive-manifest.json).
- Integration manifest: [`../artifacts/manifests/integration-manifest.json`](../artifacts/manifests/integration-manifest.json).
- Local BAR manifest (not committed): `out/manifests/bars.json`; local build manifests: `out/manifests/build-*.json`.

## Research and historical archive

- [`archive/research/java/ra136-adapt/INDEX.md`](archive/research/java/ra136-adapt/INDEX.md) — Java font clarity research index.
- [`archive/research/java/ra136-adapt/JAVA-FONT-PROTO-SNAPSHOT-DISPOSITION.md`](archive/research/java/ra136-adapt/JAVA-FONT-PROTO-SNAPSHOT-DISPOSITION.md)
- [`archive/research/mrp/ra136-adapt/JAVA-VS-MRP-FONT-PIPELINE.md`](archive/research/mrp/ra136-adapt/JAVA-VS-MRP-FONT-PIPELINE.md)
- [`archive/research/retroarch/logs/INDEX.md`](archive/research/retroarch/logs/INDEX.md)
- [`archive/research/retroarch/p2-20261209/content-load-hang-20261209.md`](archive/research/retroarch/p2-20261209/content-load-hang-20261209.md)
- [`archive/research/retroarch/p2-20261209/source-provenance-20261209.md`](archive/research/retroarch/p2-20261209/source-provenance-20261209.md)
- [`archive/research/toolchain-comparison/TOOLCHAIN-COMPARISON-REPORT.md`](archive/research/toolchain-comparison/TOOLCHAIN-COMPARISON-REPORT.md)
- [`archive/adaptation/java/BB10-ADAPTATION.md`](archive/adaptation/java/BB10-ADAPTATION.md)
- [`archive/adaptation/mrp/BB10-ADAPTATION.md`](archive/adaptation/mrp/BB10-ADAPTATION.md)
- [`archive/management/`](archive/management/) — historical cost/migration/local-environment docs.
- [`archive/agents/`](archive/agents/) — historical AGENTS versions/reviews.
- Research artifacts: `artifacts/archive/research/`, `artifacts/archive/toolchain-comparison/`.

## Protected / local only (not committed)

- Protected untouched paths: `q10-root/`, `Games/`, `.upstream-git/`, `.opencode/`, `ra136-adapt/docs/research/java-font-display/stage-d/` (and retained evidence directories).
- Local-only: `out/` (BARs/build outputs/archive), `toolchain/`, `.venv/`, `.env.local`, `.deployData`.
- Old unprotected directory content archived locally in `out/archive/legacy/`.
