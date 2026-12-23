# BB10 RetroArch 1.3.6.3-ES2 / MRP / Java ME / NanoCoat project root

Root management repository for the BB10 / Q10 port project. Future GitHub URL:
`https://github.com/biglorange/retroarch_bbos10_adapt`.

## Current final baseline

- Status: **`PROJECT-CLOSED / MAINTENANCE-ONLY`**; M11 **`FROZEN / COMPLETED`**; project consolidation complete (`ROOT-REPOSITORY-CONSOLIDATED / INDEPENDENT-PROJECTS / TOOLCHAINS-LOCKED / ONE-COMMAND-BUILD / RECOVERABLE`).
- Official BAR (local only, never committed): `out/releases/m11-20261223/RetroArch.bar`, 84,046,266 B, SHA256 `9b1063953f5a5c5e0026a8558dc0684bc7b01ee084ad9dcf022da544e2443ddf` (`com.RetroArch`, version `1.3.6.3`, device app id `gYABgCVlRf6IPt9rEjoC-3ISxas`).
- Release mode: unsigned release-mode sideload validated on Q10. Official BlackBerry signing is permanently unavailable (`OFFICIAL_SIGNING_UNAVAILABLE_PERMANENTLY`); not a project blocker.
- Historical M11 verified sources: RetroArch `244c8a9ced5f22af911df64dbeb5809280172e4a`; Java `308dc496ddfda5f1d2504b807ab922289d5aa47a`; MRP `72124d92d3be2abb53f1d9ff253959f347c0da34`.
- Build/release system finalized (2026-12-23): builds always use the current checkout (fixed commit/ancestor/diff-whitelist/dirty gates removed); tag-based aggregate versioning, manifest, BAR `vX.Y.Z.W` version mapping, `./build.sh check|setup|build|test|all|release`, and basic tests are in place. Subproject build-script commits were pushed: RetroArch `a8b8453106559e2cb7d2a90ec064ac44daf5254c` (`bb10-adapt`), Java `2f79cf3f75c70908856b3962d2b4b541fc50c589` (`bb10-clean`), MRP `9b8c2b7a53888f87f3bb6d36d4e3e7e8c6cfb664` (`bb10-clean`), NanoCoat `cb8f55be75396915e6fe0ef7b685901efba074f9` (`main`).

## Repository publication state (2026-12-23)

- Root repository history was re-initialized with an orphan `main` initial commit (`191faa6`, tree equal to previous `ab30d86` tree) and pushed to `https://github.com/biglorange/retroarch_bbos10_adapt.git`; default branch is `main`.
- Java and MRP independent repositories use `bb10-clean` as their primary development branch and were pushed to their maintainer `origin` repositories. GitHub default branch remains `main`; their old `origin/bb10` branches were deleted after local backup/ref verification, and `upstream` was untouched. Current `bb10-clean` heads after build-system commits: Java `2f79cf3f…`, MRP `9b8c2b7a…` (MRP includes the M11 fix and D1 effective changes).
- RetroArch `bb10-adapt` is pushed to its maintainer `origin` (`a8b845310…`); build-script gates were removed while keeping `release-lfs64` and the M11 verified feature branch intact.
- NanoCoat is published and verified at `https://github.com/biglorange/nanocoat-bb10` on `main` (`cb8f55be…`, local HEAD equals remote `main`; local `origin` uses SSH `git@github.com:biglorange/nanocoat-bb10.git`). Top-level `README.md`, `UPSTREAM.md`, `LICENSE`, `NOTICE` are present; standalone build paths were fixed; upstream provenance is SquirrelJME `nanocoat/` reference adaptation (not a GitHub fork; revision not established).
- Backups and old history bundles are kept only in ignored local storage, never committed or pushed.

## Repository architecture

- This root repository owns project documentation, project registry (`projects/repositories.json`), shared `modules/midi-synth`, `tools/`, `docs/`, `config/`, `artifacts/` (long-term validation evidence/cores) and build orchestration.
- Every source project under `projects/` keeps its own `.git`, branches, history and future remote: `projects/retroarch`, `projects/java`, `projects/mrp`, `projects/nanocoat`. The root repository does **not** track project sources, does not use gitlinks/submodules, and does not pin subproject commits.
- All BAR files are local build outputs under `out/` (git-ignored). Nothing under `out/`, `.venv/`, `toolchain/` or protected `q10-root/` is committed.
- Builds always use the current checkout; fixed commits/branches/dirty trees never gate. Composite versions use root Git tags plus aggregate dirty (`root_dirty OR any participating project dirty`: `<tag>` / `<tag>-dirty`) or `dev-g<short>` / `-dirty`; multiple HEAD tags require explicit `--tag` for release and ordinary builds use `dev-g<short>` instead of sorting tags. The participating list drives both version and actual build steps (NanoCoat optional, excluded via `BB10_PARTICIPATING_PROJECTS=retroarch,java,mrp`). Release tags must use the `vX.Y.Z.W` prefix (X/Y/Z 0..999, W 0..65535, no leading zeros) and set BAR numeric `Application-Version` to `X.Y.Z.W` (dirty only in filename/manifest); dev builds keep base `1.3.6.3`. Manifests record `aggregate_source_state`, all `tags_at_head`, root + all four project states and artifact hashes.

## Quick start (one command)

```sh
./build.sh check     # environment checks (Git dirty/missing is informational only)
./build.sh setup     # verify/create locked FreeType venv and Java/QNX profiles
./build.sh build     # build current RetroArch + MRP MIDI/no-MIDI + Java + NanoCoat + BAR into out/
./build.sh test      # fast basic artifact/BAR/host tests for latest build
./build.sh all       # setup + build (normal development build, not a tag release)
./build.sh release   # tag at current HEAD required; dirty allowed and marked -dirty
./build.sh release --tag v1.3.6.4
# equivalent: make check-env / make setup / make build / make test / make all / make release
```

Locked toolchains:
- QNX/BBNDK 10.3.1 (`qcc` 4.6.3 `gcc_ntoarmv7le`, GNU ld 2.24) via `QNX_SDP_ROOT` (local default `toolchain/bbndk`).
- FreeType/font Python venv: `.venv/freetype` (CPython 3.14.10, Pillow 13.0.0, bundled FreeType 2.14.3). Created/checked by `tools/build/setup-freetype-env.sh` / `check-freetype-env.sh`; no manual `activate`.
- Java host profile: OpenJDK 17.0.21.1+2 (`JAVA_HOME=/usr/lib/jvm/java-17-openjdk`) for host fixtures and BBNDK Java tools; legacy Java 8 only for the optional TLSv1 BarDeploy sideload helper.
- BAR packaging: `tools/build/repack-bar-136.py` / `repack-bar-frontend.py` + BBNDK `blackberry-barchecker`.
- Docker GCC 9 = **`ABANDONED_UNAVAILABLE`** (disabled, not checked, never retried). XIAZY Clang 19 / LLD 19 Docker image is `RESEARCH_ONLY` (not in default build).

## Docs, evidence and recovery

- Documentation index: [`docs/INDEX.md`](docs/INDEX.md)
- Project structure: [`docs/PROJECT-STRUCTURE.md`](docs/PROJECT-STRUCTURE.md)
- Build and validation: [`docs/BUILD-AND-VALIDATION.md`](docs/BUILD-AND-VALIDATION.md)
- Build environment / toolchain reference: [`docs/BUILD-ENVIRONMENT.md`](docs/BUILD-ENVIRONMENT.md), [`docs/TOOLCHAIN-REFERENCE.md`](docs/TOOLCHAIN-REFERENCE.md)
- Repository management / recovery: [`docs/REPOSITORY-MANAGEMENT.md`](docs/REPOSITORY-MANAGEMENT.md), [`docs/RECOVERY.md`](docs/RECOVERY.md)
- Final closeout report: [`docs/PROJECT-CLOSEOUT.md`](docs/PROJECT-CLOSEOUT.md); authoritative state: [`PROJECT-STATE.md`](PROJECT-STATE.md); handoff: [`TASK_STATE.md`](TASK_STATE.md)
- Validation evidence: `artifacts/validation/` (M8–M11); validated cores: `artifacts/cores/`.
- Recovery script: `tools/recovery/clone-projects.sh` (never guesses missing remote URLs; marks them `REMOTE_PENDING`).
- Root `origin` points to the target root repository and `main` is pushed. Java/MRP `bb10-clean` were pushed and their old `origin/bb10` branches deleted; RetroArch `bb10-adapt` and NanoCoat `main` are pushed and verified on their remote repositories.

## Historical notes

- Official BAR / historical RC BARs are preserved locally under `out/releases/` with SHA256 manifest in `out/manifests/bars.json`.
- Protected paths `q10-root/`, `Games/`, `.upstream-git/`, `.opencode/` and `ra136-adapt/docs/research/java-font-display/stage-d/` were not modified or migrated.
