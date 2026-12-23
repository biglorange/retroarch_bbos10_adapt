# Audio investigation archive — 2026-12-09

Scope: the KI-JAVA-001 / KI-JAVA-002 audio work requested in the current phase.
Both remain non-blocking observations; no core, BAR or system setting was changed
for release. This file is the hand-off summary; detailed evidence is in the
files listed below.

## KI-JAVA-002 — Metal Slug 4 silent (OBSERVED / OPEN)

- Reproduced on 1.3.6 and 1.0.2: first stage reached, BGM and SFX absent;
  SOUND confirmed ON; device volume 100%, speaker; NFS positive control audible.
- JAR audio: 9 standard MIDI, no WAV/AMR/MP3/AAC; `createPlayer("audio/midi")`.
- Host SDL2: SOUND ON starts the menu BGM Player and produces PCM; SOUND OFF
  creates but does not start it.
- Q10 single-Player isolation: the exact `musicStageSelect.mid` in a minimal
  MidiDemo plays for ~30 s, repeatable.
- Q10 two-Player fixture (BGM+SFX, open/closed stream variants): identical
  results; BGM alone plays, BGM+SFX plays only SFX, stopping SFX resumes BGM.
  This matches the documented single-PCM-device arbitration (Round 94):
  one Player at a time, second takes over, first resumes after handover.
- Remaining difference: Metal Slug's own Player start/stop sequence, or a QNX
  interaction not covered by the fixture. Device per-Player logs are not
  available on RetroArch 1.3.6 (no `log_to_file`; slog has no core `media:`
  lines); obtaining them needs a temporary diagnostic core, which was not done.
- Decision: stop here for this phase. No core/BAR change.

## KI-JAVA-001 — AC BGM disappears (OBSERVED / OPEN, archived)

- Retest: first audio at SOUND ON; BGM lost at about 1.5–2 minutes during a
  loading/progress screen; SFX continue; picture/input continue; no auto
  recovery after 60 s or menu/scene change; SOUND off/on restores BGM for about
  3 s; returning to the menu restores BGM; no residual after exit.
- JAR: 11 MIDI + 5 WAV; one reused Player; `g()` closes the old Player, calls
  `System.gc()`, recreates it, realizes, closes the stream, sets loop count and
  starts.
- Minimal loop fixture (`createPlayer` -> realize -> close stream ->
  `System.gc()` -> `setLoopCount(-1)` -> start, GC every 5 s) ran 3 minutes
  twice on the Q10 with no loss. The core loop/GC path is therefore not
  reproduced; the remaining difference is AC's own track-switch sequence.
- Decision: user asked to record and stop; archived for a future dedicated
  investigation.

## Evidence files

- `audio-kijava002-offline.md`
- `audio-kijava002-device-baseline.md`
- `audio-kijava002-ab-result.md`
- `audio-kijava002-host-sound-gate.md`
- `audio-kijava002-device-nfs-midi.md`
- `audio-kijava002-midi-isolation-result.md`
- `audio-kijava002-two-player-plan.md`
- `audio-kijava001-retest-plan.md`
- `audio-kijava001-retest-result.md`

## Test artifacts left on the device (cleanup pending authorization)

`/accounts/1000/shared/misc/retroarch/content/Java/en/`:

- `mididemo_ms4.jar`
- `two_player_open.jar`
- `two_player_closed.jar`
- `loop_midi.jar`

Local copies remain under `/tmp/opencode/audio-kijava002/`,
`/tmp/opencode/two_player/` and `/tmp/opencode/loop_midi/`.

## Next

The audio phase is closed. The next task is the FAT32 32-bit `readdir` issue
(`KNOWN-ISSUES.md` section 1), with the goal of a rebuilt frontend using
`_FILE_OFFSET_BITS=64` / `readdir64` and full server-side verification before
any device deployment.
