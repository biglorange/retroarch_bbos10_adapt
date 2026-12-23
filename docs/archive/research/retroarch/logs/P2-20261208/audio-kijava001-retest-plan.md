# KI-JAVA-001 retest plan — AC audio disappearing

Date: 2026-12-09
Sample: `Assassins_Creed.jar` (626,894 B, cksum `4052680843`; device copy
matches)
Scope: retest only; no core, BAR, install or setting change.

## What the JAR does (from bytecode)

- `aB()` loads `/19` and builds 16 `InputStream`s `dd[0..15]` from byte arrays
  `m(i)`.
- `V(int)` creates one Player from `dd[i]`: `audio/midi` for `i < 11`,
  `audio/x-wav` for `i >= 11`; it calls `realize()` and then closes the stream.
- `g(int, int)` starts/stops that single Player `cZ`.
- So the title has 11 MIDI and 5 WAV resources and reuses one Player; the
  InputStream is closed right after `realize()`.

This makes the disappearance interesting: it is not a format-support question,
and a stream/reuse or state-transition problem is plausible. The retest should
record what precedes the loss, not only the elapsed time.

## Runbook

1. Start current RC 1.3.6, load `Assassins_Creed.jar`, reach actual gameplay.
2. Confirm audio is present at the start; note the time.
3. Play continuously without changing settings. Stop when audio disappears, or
   after 20 minutes if it does not.
4. At the moment of loss, note the scene/action and whether BGM and SFX both
   stop.
5. Do not exit immediately: wait ~60 s, then try in order
   - return to the menu and re-enter,
   - change scene / trigger a new sound,
   - toggle the game's SOUND off/on if reachable.
6. Record whether audio returns, and whether picture/input kept working.
7. Exit normally; check for residual sound.

## Result table

| Item | Result |
|---|---|
| Start time / first audio | |
| Audio lost after (min:sec) | |
| Scene/action at loss | |
| BGM lost? | yes / no |
| SFX lost? | yes / no |
| Picture still running? | yes / no |
| Input still working? | yes / no |
| Audio returns after 60 s? | yes / no |
| Returns after menu/scene change? | yes / no |
| Returns after SOUND off/on? | yes / no |
| Residual after exit? | yes / no |
| Notes | |

Keep this separate from KI-JAVA-002; do not merge the two issue numbers.
