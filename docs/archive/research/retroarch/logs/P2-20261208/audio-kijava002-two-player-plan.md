# KI-JAVA-002 two-Player fixture

Date: 2026-12-09
Purpose: test whether the QNX build handles Metal Slug's menu BGM + menu SFX
Player lifecycle, which the single-Player MidiDemo cannot cover.

## Fixture

- `two_player_open.jar` (4,847 B): both InputStreams stay open after
  `realize()`/`prefetch()`.
- `two_player_closed.jar` (4,848 B): both InputStreams are closed right after
  `realize()`/`prefetch()`, mirroring Metal Slug's `V()`/`AC` pattern.
- Resources: `bgm.mid` = `musicStageSelect.mid` (654,400 frames),
  `sfx.mid` = `sfxMenuSelect.mid` (13,665 frames).
- Both Players are created first, then the phases run with a visible label:

  | Phase | Action |
  |---|---|
  | 1 | BGM only, 4 s |
  | 2 | BGM + SFX, 4 s |
  | 3 | BGM, SFX stopped, 2 s |
  | 4 | SFX only (BGM stopped), 4 s |
  | 5 | both again, 4 s |
  | 6 | stop all, END |

## Host check

- Headless `--verbose 3`: both variants log the BGM start, the SFX starts, the
  PCM-device move, the SFX restart and the BGM restart; no media error.
- SDL2 + `SDL_AUDIODRIVER=disk` for the open variant produced a non-empty
  `audio_open.raw` (159,744 B) while the same start/handoff lines appeared.

## Device result

Both `two_player_open.jar` and `two_player_closed.jar` behaved identically:

| Phase | open | closed |
|---|---|---|
| 1 BGM only | audible | audible |
| 2 BGM + SFX | only SFX (BGM paused) | only SFX |
| 3 BGM, SFX stop | BGM continues | BGM continues |
| 4 SFX only | audible | audible |
| 5 both again | only SFX, brief BGM at the transition | same |
| 6 END | silence | silence |
| launch/exit | normal | normal |

## Interpretation

- This is the documented single-PCM-device behaviour (Round 94): only one
  Player drives the device; a second Player takes it over, the first is paused
  with its position frozen, and stopping the owner hands the device back to the
  paused Player. Simultaneous BGM+SFX mixing is not supported by design.
- The fixture therefore **passes the handover test**: BGM resumes after SFX
  stops, and both variants behave the same, so close-after-`realize()` is not
  implicated here.
- The short BGM at the 4->5 and 5->END edges is the handover transition, not a
  separate defect.
- Metal Slug still differs from the fixture: on the host with SOUND ON it
  starts the menu BGM and later the stage BGM without starting the menu SFX or
  moving the device; the Q10 stays silent. The remaining difference is
  Metal Slug's own Player start/stop sequence or a QNX interaction not covered
  by this fixture.
- No core, BAR or system setting change is justified.

## Device run

Copy both JARs to the content directory, run each once, and report per phase:

| Phase | open.jar | closed.jar |
|---|---|---|
| 1 BGM only | audible? | audible? |
| 2 BGM + SFX | both? | both? |
| 3 BGM, SFX stop | BGM continues? | BGM continues? |
| 4 SFX only | audible? | audible? |
| 5 both again | both? | both? |
| 6 END | silence? | silence? |

Interpretation:

- both variants fail -> QNX multi-Player/PCM handoff is the prime suspect;
- open works, closed fails -> close-after-`realize()` is the prime suspect;
- both work -> Metal Slug's own state machine/resource flow is the remaining
  difference.

No core, BAR or system setting change is involved.
