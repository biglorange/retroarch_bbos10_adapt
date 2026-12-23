# KI-JAVA-002 host sound-gate experiment

Date: 2026-12-09
Host: Linux x86_64, nano_j2me 0.5.65 SDL2 client built from the same source
tree (`bb10-mrp/build/linux-nano-j2me-sdl`), Xvfb :78, `SDL_AUDIODRIVER=disk`
Sample: `Metal_Slug_4_Mobile.jar` (same cksum `2163077455`)
Scope: host-only; no device write, no QNX core or BAR change.

## What was observed

1. First launch shows a one-time prompt:

   `PLAY SOUNDS?` / `<SOUND WILL DEFAULT TO OFF IN 8>`

   If it is not answered within 8 seconds, the game continues with sound off.
2. With `SOUND OFF` in the OPTIONS screen:
   - the game still creates the menu BGM Player (654,400 frames) and menu SFX
     Player (13,665 frames);
   - no `media: started Player` line is logged;
   - no PCM is produced (`audio.raw` is not created).
3. Toggling the OPTIONS line `SOUND OFF` -> `SOUND ON` immediately produced:

   `media: started Player kind=1 stream=0 platform=0 rate=22050 frames=654400`

   and `audio.raw` grew to 2,592,768 bytes (peak 21,940, non-zero samples).
   That frame count is `musicStageSelect.mid`, the menu BGM.
4. Entering stage 1 created the stage BGM Player
   (`media: built-in MIDI renderer, 1082398 frames`, `musicStage1.mid`).

## Interpretation

- The game gates playback on its own `SOUND` option. When it is off, the MIDI
  Players are created but `start()` is never reached, so the core has nothing
  to output. This exactly matches the device observations: correct MIDI
  resources, Players created, no `started Player`, no sound.
- The one-time 8-second prompt is a plausible way for the device runs to end
  with SOUND OFF even though the operator believed sound was enabled.
- **Device follow-up (2026-12-09): the device operator confirmed `SOUND` is ON,
  yet the Q10 still produces no BGM or SFX.** So the sound gate is necessary
  but not sufficient; it does not explain the device silence.
- The host run proves the game logic, the MIDI renderer and the SDL audio path
  work with this JAR. The remaining difference is the QNX build/port: a
  QNX-specific MIDI playback or libretro audio-output failure, or a
  Metal Slug-specific interaction on that build.
- A useful discriminator is the NFS positive control: its JAR has 4 MIDI tracks
  and the operator heard "sound", but BGM and SFX were not separated. If NFS
  BGM is audible, the QNX MIDI path works and the issue is Metal Slug-specific;
  if only NFS SFX is audible, the QNX MIDI path is the prime suspect.

## Device follow-up

The operator confirmed on 2026-12-09 that the device options screen has
`SOUND ON`. The Q10 still produced no BGM or SFX in either frontend. This
rules out "the option is off" as the explanation and leaves the QNX build/port
as the remaining difference.

Next discriminators, in order:

1. NFS positive control: is the **background music** audible, separately from
   engine/SFX? NFS has 4 MIDI tracks; audible BGM would prove the QNX MIDI path.
2. Metal Slug with `SOUND ON`: toggle `SOUND OFF` then `ON` while in OPTIONS,
   return to the menu and wait ~10 s. The host starts the menu BGM immediately
   on the ON edge; if the Q10 still does not, the failure is in the QNX
   playback/output path rather than the game gate.
3. If needed, a minimal MIDI-only test JAR on the device to isolate the path
   (requires an explicit device-write approval).

Expected if the QNX MIDI path is broken: NFS SFX is audible but NFS BGM is not,
and Metal Slug stays silent with SOUND ON. Expected if the QNX MIDI path works:
NFS BGM is audible, and the issue is specific to Metal Slug's MIDI/start
interaction.

## Host reproduction

```sh
cmake -S bb10-mrp/third_party/nano-j2me-src -B bb10-mrp/build/linux-nano-j2me-sdl \
  -G Ninja -DCMAKE_BUILD_TYPE=Release -DNJ_BUILD_SDL2=ON -DNJ_BUILD_CLI=ON \
  -DNJ_BUILD_LIBRETRO=OFF -DNJ_BUILD_TESTS=OFF
cmake --build bb10-mrp/build/linux-nano-j2me-sdl --target nj2me --parallel 8

Xvfb :78 -screen 0 800x600x24 &
DISPLAY=:78 XDG_RUNTIME_DIR=/tmp/opencode/xdg SDL_AUDIODRIVER=disk \
  SDL_DISKAUDIOFILE=$PWD/audio.raw \
  bb10-mrp/build/linux-nano-j2me-sdl/nj2me --scale 1 --verbose 3 game.jar
# OPTIONS -> SOUND ON, then check the log for "media: started Player"
```
