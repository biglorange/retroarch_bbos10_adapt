# Recovery guide

No destructive recovery step touches Q10 or installs BARs. All paths are
relative to `$PROJECT_ROOT` unless noted.

## 1. Clone the root repository

```sh
git clone https://github.com/biglorange/retroarch_bbos10_adapt.git 01_BB10
cd 01_BB10
```

The root repository contains only management files, docs, tools, config,
artifacts and the `modules/midi-synth` source.

## 2. Prepare independent project repositories

```sh
sh tools/recovery/clone-projects.sh
```

- Existing valid repositories are never overwritten.
- Projects with configured remotes are cloned if missing. Current registry
  records configured remotes for the root and all four projects (RetroArch,
  Java, MRP, NanoCoat); see `projects/repositories.json`.
- Projects without a real remote report `REMOTE_PENDING`; clone them manually
  from their real remote or restore from the external backup. URLs are never
  guessed.
- Do not require a specific subproject commit; `observed_head` in
  `projects/repositories.json` is audit-only (later maintenance commits advance
  branches).

## 3. Verify project Git history

For each `projects/<name>`: check `.git`, `git branch -a`, `git log`, remotes.
Preserved historical recovery anchors (M11 verified / preserved branches; these
are rollback/recovery identities, **not** current development HEADs or build
gates — check actual branch tips with `git` and root `PROJECT-STATE.md`):
- RetroArch `fix/bb10-retroarch-qnx-hardening` → `244c8a9ced5f22af911df64dbeb5809280172e4a` (and `bb10-lfs64` → `93adc9c27a333cbacbe120d8de4f9c6a2012e164`); current maintenance branch `bb10-adapt` advances through authorized maintenance.
- Java `fix/bb10-java-libretro-environment` → `308dc496ddfda5f1d2504b807ab922289d5aa47a` (and `bb10` → `9925f37ddbbb558d2aaa61bdb68a979bc6b1cc8e`); current maintenance branch `bb10-clean`.
- MRP `fix/bb10-mrp-qnx-pic` → `72124d92d3be2abb53f1d9ff253959f347c0da34`; `bb10` → `fd7d7949999ef942efcd668c05797536e1a4b8e4`; D1 branch `bb10-d1-midi-decoupling` (preserved on top of original `bb10`); current maintenance branch `bb10-clean`.
- NanoCoat `main` remote `origin` `https://github.com/biglorange/nanocoat-bb10` (local SSH `git@github.com:biglorange/nanocoat-bb10.git`); historical first standalone publish snapshot `faa404f4b0fbd78cccdd746319a58cc7a938d48c` retained in history. Current maintenance branch/status is authoritative in root `PROJECT-STATE.md`; external backup recovery entry points are in `docs/INDEX.md` and the archived maintenance reports.

## 4. Restore local toolchains and runtime assets

These are local-only, git-ignored and come from the external full backup or
original vendor installation:
- `toolchain/bbndk` (BBNDK 10.3.1.12 / target 10.3.1.995) and
  `toolchain/gradle` (optional).
- `out/releases/stock/RetroArch-1_3_6_3-ES2.bar` (required stock base BAR
  for historical repack flow) and the M11 formal BAR:
  `out/releases/m11-20261223/RetroArch.bar` (84,046,266 B, SHA256
  `9b1063953f5a5c5e0026a8558dc0684bc7b01ee084ad9dcf022da544e2443ddf`).
- `out/manifests/bars.json` records all local BAR hashes and original paths.
- `config/` and `artifacts/baselines/`, `artifacts/cores/`, `artifacts/runtime/`
  are tracked in root and cloned with the repository.
- Old directories `bb10-mrp/`, `bb10-nanocoat/`, `SquirrelJME/` and
  unprotected `ra136-adapt/` content are archived locally in
  `out/archive/legacy/` and in the external backup. Protected
  `ra136-adapt/docs/research/java-font-display/stage-d/` and evidence dirs
  remain local/protected and are not part of git.

Set `QNX_SDP_ROOT` if the SDK is not at `toolchain/bbndk`.

## 5. Initialize FreeType venv

```sh
./build.sh setup
# or: sh tools/build/setup-freetype-env.sh
```

Default venv `.venv/freetype`: CPython 3.14.10, Pillow 13.0.0, FreeType
2.14.3. Check with `sh tools/build/check-freetype-env.sh`. Do not use the
system Python/FreeType for pinned font results.

## 6. Prepare the fixed Java JDK

Host JDK profile: Arch Linux OpenJDK `17.0.21.1+2` at
`/usr/lib/jvm/java-17-openjdk` (`JAVA_HOME`). Legacy Java 8
(`1.8.0_514`) is only for `install-bar-136.sh` legacy TLSv1 sideload.
Verify with `sh tools/build/check-java-env.sh`.

## 7. BAR packaging and deploy tools

BBNDK host tools provide `blackberry-nativepackager`,
`blackberry-barchecker`, `blackberry-deploy`. Repack scripts live in
`tools/build/`; deploy scripts in `tools/deploy/` (need `plink`/`pscp`
0.85; default `deploy-136.sh` is read-only `--check`).
Check with `sh tools/build/check-bar-toolchain.sh` and
`sh tools/build/check-deploy-tools.sh`. Official signing is permanently
unavailable; use unsigned release-mode sideload (validated).

## 8. Check native dependencies and build

```sh
./build.sh check
./build.sh all       # builds RetroArch, MRP MIDI/no-MIDI, Java and a local BAR
```

Outputs go to `out/cores/`, `out/releases/build-<timestamp>/`,
`out/manifests/build-latest.json`, `out/logs/build-<timestamp>/`.
Docker GCC 9 is `ABANDONED_UNAVAILABLE`; Clang/LLD 19 is research-only and
not required.

## 9. Inspect local BARs

Manifest: `out/manifests/bars.json`. Run
`blackberry-barchecker out/releases/m11-20261223/RetroArch.bar` and verify
SHA256 above. Built BAR metadata/payload hash validation runs in
`build-all.sh`.

## 10. Recover MRP D1 changes and historical source

- D1 (5 files: `Makefile.libretro`, `Makefile.qnx`, `Makefile.qnx.native`,
  `frontends/libretro/libretro.c`, `BB10-ADAPTATION.md`) is preserved on
  `projects/mrp` branch `bb10-d1-midi-decoupling` (based on original `bb10`;
  see above historical recovery anchor). Inspect:
  `git -C projects/mrp show bb10-d1-midi-decoupling`.
- If an archive of earlier MRP D1 working state is needed, it is in the
  external backup and `out/archive/legacy/bb10-mrp/`.
- Historical upstream Git histories originally in `.upstream-git/` are
  protected and preserved in the external backup; they were not modified.

## 11. Missing remote, license or non-redistributable tool handling

- Missing project remote: `REMOTE_PENDING`; do not invent URLs or commits.
- QNX SDK/license: host-provided BBNDK required; license files are not in git.
  If unavailable, QNX production build reports `FAIL qnx-*` and stops; it
  never falls back to host libraries or another QNX version.
- BAR stock base/formal BAR: local-only artifacts restored from backup.
- External backup report and SHA256 stay outside the repository (external
  backup location only); the backup archive SHA256 is
  `f1023f1114f3996911ffde528a796852e6742737ff36ce8d64774983f886f237`.
