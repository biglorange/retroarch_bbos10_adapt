# KI-JAVA-001 retest result — AC BGM disappears

Date: 2026-12-09
Device: Q10, RetroArch 1.3.6 RC, speaker, media volume 100%
Sample: `Assassins_Creed.jar` (626,894 B, cksum `4052680843`)
Scope: observation only; no core, BAR, install or setting change.

## Observed timeline

| Item | Result |
|---|---|
| First audio | when SOUND is set to ON |
| ~30 s during loading | silent (loading transition; may be normal) |
| BGM lost | about 1.5–2 minutes in, during the second loading/progress screen |
| Last content before loss | BGM |
| BGM after loss | gone |
| SFX after loss | still works; attack/action SFX audible later |
| Picture / input | continue normally |
| Auto recovery after 60 s | no |
| Menu / scene change | no recovery; returning to the menu brings BGM back |
| SOUND off -> on | BGM returns for about 3 s, then stops |
| New SFX after loss | audible |
| Repeat run | not repeated |
| Residual after exit | none |

The user's note "回到菜单界面 BGM 又有声音了" is important: re-entering
the menu recreates the BGM path, so the failure is per-Player/per-track, not a
global audio-device failure.

## Relevant JAR behaviour

From the bytecode:

- `g(int, int)` only switches tracks when the current Player is not STARTED.
- It calls `C()` (stop/deallocate), `close()`s the old Player, sets it to null,
  calls `System.gc()`, then `V(index)` creates a new Player from an
  `InputStream`, calls `realize()`, closes the stream, then
  `setLoopCount(arg)` and `start()`.
- BGM is a looping MIDI Player; SFX are separate short sounds.

This is the same shape as the nano_j2me Round 93 issue: a looping MIDI Player
whose source/restart state is lost after garbage collection goes silent for the
rest of the run, while other audio paths keep working. The ~3 s recovery after
SOUND off/on fits "recreate the Player, play until the next loop/GC, then fail".

## Working hypothesis

The BGM Player loses its looping MIDI source/restart state after a GC or a
track switch; SFX do not use that path, so they continue. Menu re-entry
recreates the BGM Player and restores sound temporarily. This is a core-side
candidate, not yet proven.

## Next minimal experiment

Build a small MIDI fixture that mirrors AC:

1. `createPlayer(InputStream, "audio/midi")`
2. `realize()`, then close the InputStream
3. `System.gc()`
4. `setLoopCount(-1)`
5. `start()`
6. run for at least 2–3 minutes and report whether the loop survives.

If the loop goes silent on the Q10, the core's looping-MIDI/GC path is the
prime suspect; if it survives, AC's own track-switch sequence is the remaining
difference. No core or BAR change is needed for this fixture.
