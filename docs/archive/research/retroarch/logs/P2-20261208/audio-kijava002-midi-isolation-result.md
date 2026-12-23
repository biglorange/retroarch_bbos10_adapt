# KI-JAVA-002 MIDI isolation result — exact Metal Slug MIDI on Q10

Date: 2026-12-09
Device: Q10, RetroArch 1.3.6 RC, speaker, media volume 100%
Test file: `mididemo_ms4.jar` (3,430 B), built from
`musicStageSelect.mid` (654,400 frames at 22,050 Hz = 29.68 s)
Device path: `/accounts/1000/shared/misc/retroarch/content/Java/en/mididemo_ms4.jar`
Scope: one test JAR; no core, BAR or system setting change.

## Result

| Item | Result |
|---|---|
| MidiDemo launch | success |
| Sound | present, continuous music |
| Stop | after about 30 s, as expected for the 29.68 s file |
| Repeat | same result; a short hitch around 30 s, then the sound ends |
| Exit | normal |

The MIDlet is the project's minimal fixture: it opens `/song.mid` through
`Manager.createPlayer(..., "audio/midi")`, then `realize`/`prefetch`/`start`.
The embedded file is the exact `musicStageSelect.mid` from
`Metal_Slug_4_Mobile.jar`.

## Conclusion

- Verified: the QNX build can decode and play the exact Metal Slug menu MIDI
  through the same JAR-resource path and `createPlayer` API; the device speaker
  and single-Player libretro output work.
- Verified on the host: with SOUND ON the game starts the menu BGM Player and
  produces PCM; with SOUND OFF it creates but does not start it.
- **Not verified: Metal Slug's multi-Player path.** The game creates a menu BGM
  Player (654,400 frames) and a menu SFX Player (13,665 frames); a single-Player
  fixture cannot prove that creating/starting/stopping both behaves correctly
  on the QNX build.
- Therefore the correct statement is: generic MIDI decoding, the basic
  single-Player path and the speaker output are ruled out; the remaining
  candidates are Metal Slug's Player lifecycle / multi-Player interaction /
  audio state machine, and a possible nano_j2me multi-Player or PCM-handoff
  defect. KI-JAVA-002 stays OBSERVED / OPEN; no core or BAR change.
- NFS is a useful positive control only for its MIDI BGM. Its silent engine/
  collision SFX is a separate observation and must not be used as evidence
  about the MIDI path.
- The short hitch near 30 s is at the natural end of the 29.68 s file; it is
  recorded but not evidence of a decoder fault.

## Next

1. Build and run a two-Player fixture on the Q10 that mirrors Metal Slug's
   BGM + SFX create/start/stop order.
2. Host SDL2 + disk capture per Player, to see the exact create/realize/start/
   stop order and PCM from each Player.
3. Only if the two-Player fixture fails on the Q10, investigate the QNX
   multi-Player/PCM handoff code.
