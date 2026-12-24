# Log index — RA 1.3.6 adaptation

Purpose: keep the evidence trail navigable without tracking multi-MB raw
device dumps. Raw logs stay on disk; only results, checklists and indexes are
tracked by git (see `.gitignore`: `*slog*.txt`, `*.log`).

## P2-20261207 — bring-up and RC packaging

Path: `P2-20261207/`

- `CHECKLIST.md` — deployment/verification checklist.
- `ROUND-A-B.md` — round A/B comparison (letterbox / scaling).
- `round1-lifecycle-result.txt` … `round7-vmrp-softkey-result.txt` — per-round
  results: lifecycle, Java save, MRP save, VMRP audio/MIDI, audio switch,
  hotkeys, VMRP soft keys.
- `roundB-final-result.txt` — round B conclusion.
- `baseline-state.txt`, `mrp-saves-before.txt`, `packaging-audit.txt` — state
  snapshots taken before/after deployment.

Raw dumps not tracked: `live-slog.txt`, `install-check-slog.txt`,
`baseline-slog.txt`, `roundB-slog*.txt`, `post-clean-*.log`.

## P2-20261208 — RC compatibility sampling

Path: `P2-20261208/`

- `compat-matrix-batch1.md` — batch 1 method: core selection, per-sample 1–7
  checks.
- `compat-batch1-result.md` — batch 1, 4 samples (2 Java, 2 MRP).
  Outcome: PASS; AC audio loss after sustained play → `KI-JAVA-001`
  (OBSERVED/OPEN, non-blocking). Java `B` slow motion NOT VERIFIED.
- `compat-batch2-result.md` — batch 2, 5 samples (2 Java, 3 MRP), 35 checks:
  PASS 30 / FAIL 1 / NOT VERIFIED 4. Single FAIL: `Metal_Slug_4_Mobile` no
  audio (OBSERVED/OPEN, not attributed). No crash, freeze or exit failure.
- `audio-kijava002-offline.md` — KI-JAVA-002 offline evidence (2026-12-08):
  read-only JAR inspection + local nano_j2me run + light core binary comparison;
  audio is 9 standard MIDI files, format incompatibility ruled out, playback
  start/PCM/output not yet verified, device 1.0.2/1.3.6 A/B pending.
- `audio-kijava002-device-baseline.md` — current-RC device baseline
  (2026-12-09): first stage reached, BGM absent at menu and stage, stage SFX
  absent, NFS positive control audible; RMS shows sound/music on. Symptom
  reproduced, attribution still open.
- `audio-kijava002-ab-result.md` — same-JAR 1.3.6 vs 1.0.2 (2026-12-09):
  both silent with sound enabled; 1.3.6-only regression ruled out. All 9 MIDI
  files render non-zero PCM on the host; the failing stage is playback start /
  output, not MIDI decoding.
- `audio-kijava002-host-sound-gate.md` — host SDL2 controlled experiment
  (2026-12-09): the game gates playback on its own `SOUND` option; OFF creates
  Players but never starts them, ON starts the menu BGM and produces PCM.
  Device later confirmed SOUND ON and still silent, so this is not sufficient
  on the QNX build.
- `audio-kijava002-device-nfs-midi.md` — device discriminator (2026-12-09):
  NFS BGM (MIDI) is audible, NFS SFX not; Metal Slug stays silent with SOUND
  ON. Generic QNX MIDI failure is not supported; minimal MIDI JAR built for
  the next isolation run.
- `audio-kijava002-midi-isolation-result.md` — exact Metal Slug MIDI in a
  minimal MIDlet plays on the Q10 (continuous, ~30 s, repeatable). Single
  Player path verified; multi-Player path still open.
- `audio-kijava002-two-player-plan.md` — BGM+SFX fixture (open/closed stream
  variants) built and host-verified; device phases pending.
- `audio-kijava001-retest-plan.md` — AC retest plan (2026-12-09): JAR has 11
  MIDI + 5 WAV, one reused Player, InputStream closed after realize; runbook
  and result table for the audio-loss observation.
- `audio-kijava001-retest-result.md` — AC retest result (2026-12-09): BGM lost
  at ~1.5–2 min during a loading screen, SFX continue, SOUND off/on restores
  ~3 s, menu re-entry restores. BGM-loop/GC lifecycle is the working
  hypothesis.
- `audio-investigation-archive.md` — hand-off summary for KI-JAVA-001/002:
  both OBSERVED/OPEN, audio work closed for this phase, no core/BAR change;
  test JARs left on the device pending cleanup authorization.

## P2-20261209 — FAT32 32-bit readdir / readdir64 rebuild

Path: `P2-20261209/`

- `FAT32-READDIR64-EVIDENCE.md` — full evidence: frontend source provenance
  (`ShiftyAxel/RetroArch@f6ebceb`, original flags recovered from the shipped
  binary's `.GCC.command.line`), the `-D_FILE_OFFSET_BITS=64` mechanism,
  before/after import-symbol tables for frontend + both cores, target-side
  ABI probe, FUSE behavioural reproduction, regression checks and risks.
- `FAT32-READDIR64-SUMMARY.md` — one-page summary: verified / not verified /
  risks / deploy-rollback.
- `device-verification-20261209.md` — device runbook and result: read-only
  recon, the BB10 "executable must be installed" blocker, the verification
  BAR recipe, and why versions 1-2 showed English/tiny font (config path +
  missing DPI metrics) before version 3 passed.
- `docs/archive/research/retroarch/p2-20261209/source-provenance-20261209.md` — frontend source provenance: the release
  was built from PR libretro/RetroArch#4389 (head `a620e1f`, merge
  `79bfcb1`), not from `Lander-Emulation/RetroArch@master`; all three public
  candidates fail to compile with the recovered release flags, so the
  published source is not the release tree. Records the decision to drop the
  frontend rebuild as a release path and keep readdir64 as an unpublished
  experiment, with PR#4389 as the new baseline.
- `chatgpt-consult-20261209.md` — external review (two rounds) and what was
  verified/corrected locally afterwards: QNX docs confirm the 32-bit
  `readdir` `EOVERFLOW` path, `-D_FILE_OFFSET_BITS=64` is the supported
  switch, `fs-dos.so` `d_offset` encoding still unproven,
  `navigator_event_get_syskey_key` comes from `libbps.so.3`, and the
  `fseeko/ftello` / `telldir` concerns do not apply to this build.
- `BUILD-REPRO-TASK.md` — reproducible-build task log for the 79bfcb19
  baseline: P03-only fix, same-day/same-path two-build PASS, path-induced
  `.strtab` delta explained, weighted evidence table, ELF/ABI + import-symbol
  PASS, and the date-window attribution of the shipped binary
  (2017-01-07 16:10 – 01-08 01:16) with per-function commit attribution.
- `reference-build-claims-20261209.md` — identity and claim wording for the
  public reference build (source revision, P03, toolchain, flags, SHA256),
  the two-object table (shipped vs rebuild), permitted/prohibited claims and
  the mandatory device-report clauses.
- `audit-manifest-20261209.md` — traceability manifest for the uncommitted
  documents: SHA256 of artifact/copies/original/doc/scripts, baseline tree
  state (HEAD + patch diff hash), project git status snapshot, toolchain and
  device baseline.
- `device-preflight-20261209.md` — reference-build device preflight and
  validation record: frozen artifact, ELF→BAR→inner-ELF identity chain,
  three gates all PASS, layers 1–5 (startup/menu, shallow browsing, FAT32 deep
  listing FAIL = known off32 limit, 20 cores enumerated, content run 4/5 with
  `007_James_Bond.mrp` as a content-specific exception, audio/input/save-read,
  2 app restarts + 1 reboot), post-reboot SHA256 re-check PASS, and the RC
  rollback (installed ELF back to `82571bfd…`, app startable) plus the two
  limitations' attribution constraint. Archive locations recorded.

Result: server-side PASS, then **device PASS** (2026-12-09): the rebuilt
frontend lists ROMS/Mrp 23, J2ME 13, Java 1 straight off the FAT32 SD card,
with normal language, GLUI layout and font size. See
`device-verification-20261209.md` for the three install iterations (the first
two failed for unrelated reasons: config path and DPI).
Scripts: `scripts/build-retroarch-136.sh`, `scripts/check-offbits-abi.sh`,
`scripts/build-cores-off64.sh`; tests: `tests/offbits-fuse/`.

## P2-20261210 — LFS64 directory compatibility experiment

Path: `P2-20261210/`

- `LFS64-EXPERIMENT-20261210.md` — EXPERIMENTAL-LFS64-NOT-RELEASE stage:
  isolated worktree (79bfcb19 + P03), `-D_FILE_OFFSET_BITS=64` build identity
  (ELF `6d939023…`, BAR `86fa236e…`), proof that the 64-bit interface is
  effective (compile-time `sizeof(off_t)` probe, exact import delta
  readdir/stat/lseek/fopen/open → *64), frozen-baseline hash check, minimal
  device test plan (target/regression/stability) and the no-baseline rules.
  Not installed; installation requires separate authorization.

- `LFS64-EXPERIMENT-CLOSURE.md` — final closure of the LFS64 stage:
  verdict SCOPED PASS / EXPERIMENTAL-LFS64-NOT-RELEASE, scope limits,
  unattributed observations, rollback acceptance (RC ELF readback
  `82571bfd…`, saves 206/55 and system/vmrp 21/12 unchanged, config cksum
  identical), archive and final disposition.

- `BUILD-INFO-PROVENANCE-FIX-20261210.md` — maintenance fix: BUILD-INFO now
  derives `source_head`/dirty state/diff hash from the actual tree instead of
  the script constant; verification build shows only `__DATE__` and derived
  build-id differ from the frozen ELF; third archive copy recorded.

## Related documents
- `P2-20261210/O1-JAVA-FONT-20261210.md` — O1 investigation log: scaling/filter config
  facts, competing hypotheses (frontend scaling, core scaling, font rendering,
  DPI artifact) and the screenshot-comparison plan. No device writes.

- `../../../releases/RELEASE-NOTES-1.3.6.3-ES2.md` — user-facing release notes for the RC (historical archive)
  package: verified features, known limitations (FAT32 deep listing mechanism,
  one content-specific MRP exit, two Java observations), data locations,
  rollback and explicit non-inclusions.

- `../../../../../PROJECT-STATE.md` — 当前项目权威状态入口（根目录）。
- `../../../management/PROJECT-STATE-HISTORY-20261224.md` — 项目状态历史完整归档（含 2026-12-24 前的暂停点、RC 基线、参考构建、LFS64 结论、三份归档、维护修正、未决问题与恢复步骤）。
- `../../../management/TASK_STATE-HISTORY-20261224.md` — 历史阶段交接记录归档（根目录已不再保留 TASK_STATE.md）。
- `../../../../../ra136-adapt/KNOWN-ISSUES.md` — open issues and non-blocking observations.
- `../ra136-adapt-docs/PHASE2-PLAN.md` — phase 2 verification plan.
