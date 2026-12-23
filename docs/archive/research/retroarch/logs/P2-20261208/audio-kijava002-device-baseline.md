# KI-JAVA-002 device baseline — Metal Slug 4 on current RC

Date: 2026-12-09 00:14 (device local time)
Combination: RetroArch 1.3.6 RC, nano_j2me 0.5.65, Q10 speaker
Sample: `/accounts/1000/shared/misc/retroarch/content/Java/en/Metal_Slug_4_Mobile.jar`
Size/cksum: 698,298 B / `2163077455` (same as the offline-pulled copy,
SHA256 `b9612c3b828b2de0ca965d3320caac7907662bf02a04f1ba57390ba9e630a2f6`)
Operator: device-side human; no settings, installs, BAR or core changes.

## Result

| Item | Result |
|---|---|
| Reached | first stage (passed splash / LANGUAGE / main menu) |
| BGM, main menu (10 s) | none |
| BGM, first stage (10 s) | none |
| SFX, menu | NOT VERIFIED (no valid source triggered) |
| SFX, first stage | none reported |
| In-game volume | not read from the options screen; RMS shows sound/music on (below) |
| Device media volume | 100% |
| Output | speaker |
| Positive control, NFS Most Wanted | sound present |
| Residual audio after exit | NOT VERIFIED |
| Recording | none |

## Objective corroboration

- Device `cksum` and size match the offline copy, so this is the same JAR that
  was inspected: 9 standard MIDI files, `createPlayer("audio/midi")`.
- The game's RMS store `b.rms` under
  `saves/nano_j2me/metal_slug_4_mobile/` parses as one 12-byte record whose
  first three booleans are `1, 0, 1`: the two settings written through
  `m(boolean)` (music) and `l(boolean)` (sound) are **on**, the middle value is
  off. So the silence is not explained by a default-muted save.
  Caveat: `b.rms` was last written at 00:32, after the 00:14 run, so it is
  strong evidence about the settings but not a real-time reading. The options
  screen should be read once (without changing it) to confirm.
- Positive control NFS is not a pure MIDI control: its JAR contains 4 MIDI,
  8 WAV and 8 AMR resources, and the check did not separate BGM from SFX.
  It proves the device output path works, not specifically the MIDI path.

## Judgement

- The batch-2 symptom is reproduced on the current RC with a valid scene:
  first stage reached, device volume 100%, speaker output, positive control
  audible. BGM is FAIL at both menu and first stage; stage SFX is FAIL as
  reported. Menu SFX and residual audio remain NOT VERIFIED.
- Attribution is still open. Ruled out or weakened: unsupported audio format,
  default-muted game save, device output path. Still possible: game-side
  playback start, frontend audio path, or a Metal Slug-specific media issue.
- KI-JAVA-002 stays OBSERVED / OPEN. No code, core or BAR change.

## Next

1. Read the in-game options screen once (do not change it) to confirm
   MUSIC/SOUND are shown as ON.
2. Same-JAR A/B: 1.0.2 -> 1.3.6 -> 1.0.2, recording BGM and SFX separately.
3. If 1.0.2 is also silent, the remaining difference is not the frontend;
   inspect Metal Slug's own playback conditions before touching the core.
