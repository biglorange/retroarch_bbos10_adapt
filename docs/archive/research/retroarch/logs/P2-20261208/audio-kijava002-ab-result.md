# KI-JAVA-002 A/B result — Metal Slug 4, 1.0.2 vs 1.3.6

Date: 2026-12-09
Sample: `Metal_Slug_4_Mobile.jar` (698,298 B, cksum `2163077455`,
SHA256 `b9612c3b828b2de0ca965d3320caac7907662bf02a04f1ba57390ba9e630a2f6`)
Device: Q10, speaker, media volume 100%
Scope: same JAR, both frontends, no installs, no BAR/core changes, no setting
changes.

## Runs

| Item | 1.3.6 RC (00:14) | 1.0.2 (00:41) |
|---|---|---|
| Reached | first stage | first stage |
| BGM, main menu (10 s) | none | none |
| BGM, first stage (10 s) | none | none |
| SFX, menu | NOT VERIFIED | NOT VERIFIED |
| SFX, first stage | none | none |
| In-game MUSIC/SOUND | on (RMS `b.rms`) | ON (options screen) |
| Device media volume | 100% | 100% |
| Output | speaker | speaker |
| NFS positive control | sound | sound |
| Residual after exit | NOT VERIFIED | NOT VERIFIED |

The 1.3.6 run is recorded in `audio-kijava002-device-baseline.md`; this file
adds the 1.0.2 run and the comparison.

## What this rules out

- **1.3.6-only frontend regression**: both frontends are silent under the same
  conditions, so the symptom is not introduced by the 1.3.6 frontend alone.
- **Default-muted game save**: 1.0.2 shows MUSIC/SOUND ON; 1.3.6's `b.rms`
  parses with both booleans set.
- **Unsupported audio format**: the JAR contains 9 standard MIDI files only.
- **MIDI renderer cannot handle these files**: all 9 files render non-zero PCM
  through the same nano_j2me MIDI renderer on the host:

  | File | Frames | Peak | RMS |
  |---|---|---:|---:|
  | ding.mid | 8,554 | 3,554 | 606.6 |
  | musicBossLevel.mid | 1,032,559 | 19,744 | 4,143.0 |
  | musicStage1.mid | 1,082,398 | 20,020 | 3,742.3 |
  | musicStage2.mid | 937,181 | 20,239 | 3,972.8 |
  | musicStage3.mid | 843,678 | 20,192 | 5,026.6 |
  | musicStage4.mid | 1,159,019 | 20,270 | 3,916.9 |
  | musicStageClear.mid | 95,946 | 19,806 | 3,888.7 |
  | musicStageSelect.mid | 654,400 | 20,426 | 4,627.0 |
  | sfxMenuSelect.mid | 13,665 | 13,010 | 2,357.7 |

  The last two frame counts match exactly the two Players the game created in
  the headless run (`654400` and `13665`), so those Players really are the menu
  BGM and menu SFX.

## What is still open

- The game creates the menu BGM and menu SFX Players but playback does not
  reach the speaker on either frontend. The remaining candidates are the
  game-side `start()`/state path and the core's libretro audio output path for
  this title.
- NFS is only a general output control: its JAR has 4 MIDI, 8 WAV and 8 AMR,
  and the check did not separate BGM from SFX, so it does not by itself prove
  the MIDI path audible.
- Menu SFX and residual-audio checks remain NOT VERIFIED.

## Judgement

KI-JAVA-002 stays OBSERVED / OPEN. The failure is reproducible on both
frontends with sound enabled and a working device output path; it is not a
1.3.6 frontend regression, and MIDI decoding is not the failing stage. No
core, mapping or BAR change is justified yet.

## Next options

1. Host SDL2 run under Xvfb with `SDL_AUDIODRIVER=disk`, scripted keyboard and
   a WAV capture: if the title is also silent there, the problem is in the
   game/core playback path rather than the Q10 frontend; if it is audible, the
   Q10-specific audio output path becomes the focus.
2. Device-side log capture with stdout/stderr redirected, looking for
   `media: started Player` and PCM counters; needs a launch/logging change.
3. Static check of the game's `start()` gate and Player state handling.
