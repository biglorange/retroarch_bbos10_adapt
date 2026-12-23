# KI-JAVA-002 offline evidence — Metal Slug 4 audio

Date: 2026-12-08
Sample: `Metal_Slug_4_Mobile.jar` (698,298 B)
Device path: `/accounts/1000/shared/misc/retroarch/content/Java/en/Metal_Slug_4_Mobile.jar`
Scope: read-only JAR inspection and local (Linux) nano_j2me run. No device write,
no BAR/package change, no core change.

## Method

1. Pull the JAR with `pscp` (read-only) to `/tmp/opencode/audio-kijava002/`.
2. `unzip -l` / `unzip` the JAR and inspect resource formats and MIDlet manifest.
3. Disassemble the MIDlet classes with `javap -c -constants` to find the audio API calls.
4. Build the host CLI from the same nano_j2me source tree
   (`bb10-mrp/build/linux-nano-j2me`, target `nj2me`) and run the JAR headless with
   `--verbose 3` (its "media decisions" diagnostic level) and `--stats`.

## Findings

- Manifest: `MIDlet-Name: Metal Slug M4`, `MIDlet-Version: 1.1.1`,
  `MIDlet-Vendor: I-play`, MIDP-2.0 / CLDC-1.0.
- Audio resources: **9 standard MIDI files**, all starting with `MThd`:
  `ding.mid`, `musicBossLevel.mid`, `musicStage1..4.mid`,
  `musicStageClear.mid`, `musicStageSelect.mid`, `sfxMenuSelect.mid`.
  Type 0/1, 480 ticks per quarter note. No WAV, AMR, MP3, AAC, M4A or OGG
  entries exist in the archive.
- The MIDlet uses `javax.microedition.media.Manager.createPlayer(...)` with the
  `"audio/midi"` content type and the resource paths above (e.g.
  `/musicStage1.mid`). It also references `audio/x-wav` in the same helper but
  the JAR contains no WAV resource.
- Current RC core `nano_j2me_libretro_qnx.so` (2,895,899 B, cksum `2370928065`,
  0.5.65) is built with the built-in MIDI renderer (`NJ_ENABLE_MIDI=1`,
  confirmed in the QNX CMake cache). The libretro port leaves
  `nj_port.audio_decode` / `midi_open` unset, so WAV/AMR/MIDI/MP3 all go through
  the built-in decoders; that is enough for this JAR's resource set.
- Binary comparison of the 1.0.2 core and the current RC core (read-only):
  both are ARM EABI5 shared objects with the same three `NEEDED` libraries
  (`libsocket.so.3`, `libm.so.2`, `libc.so.3`), the same SONAME and the same
  739 exported symbols (empty `nm -D` diff). Both report 0.5.65. The
  human-readable string sets differ only in newer UI/diagnostic text
  (`Button L2/L3/R2/R3`, the `Fast loading` short-`Thread.sleep()` option);
  no MIDI / audio / Player / PCM string differs. This is evidence that the two
  builds are close, not proof that their audio behavior is identical.
- Local headless run of the same JAR with `--verbose 3`:
  - two MIDI Players were created successfully:
    `media: built-in MIDI renderer, 654400 frames, 2 channels` and
    `media: built-in MIDI renderer, 13665 frames, 2 channels`;
  - no media decode error, no "cannot play" line, no uncaught exception from
    the media path (only two caught `RecordStoreNotFoundException` from a first
    run with no RMS directory).
- Limits of that run, which must not be over-read:
  - only two Player creations were seen and they were not mapped to specific
    files; the other 7 MIDI entries were not exercised;
  - the session never reached the main menu or first stage, never logged
    `media: started Player ...`, and reported `pcm_frames=0`; frame sampling
    showed only the I-play splash and the LANGUAGE screen;
  - `pcm_frames` is the headless port's accepted-frame counter, so it says
    nothing by itself about the libretro port's audio callback or the device
    mixer;
  - therefore this is not a valid "MIDI playback works" test, only a
    "MIDI resources are recognized and Player objects are created" test.
- 1.0.2 package is still installed, and its BAR ships a different 0.5.65 build
  of the same core (2,891,629 B, cksum `3546246322`), so the requested same-JAR
  A/B is still meaningful.

## Conclusion

- "The JAR uses a completely unsupported audio format" is ruled out for this
  sample: it is plain MIDI, and the current core recognizes the resources and
  creates built-in MIDI Players without error.
- This does **not** prove that playback works on the device: `Player.start()`,
  PCM generation, the libretro audio callback and the BB10 audio output were
  not observed. The correct claim is "recognized and instantiated", not
  "plays correctly".
- Remaining hypotheses, ordered by verification value (not by proven
  probability):
  1. game-side audio initialization or sound state (playback never started, or
     started at zero volume);
  2. 1.0.2 vs 1.3.6 frontend/audio-path difference (the two full combinations
     also use different core builds, so A/B alone cannot separate them);
  3. nano_j2me 0.5.65 build-to-build difference. The light binary comparison
     found no audio/MIDI-related symbol or string difference, so this is now
     the least supported hypothesis.
- KI-JAVA-002 remains OBSERVED / OPEN; no core or mapping change is justified by
  this evidence. RC stays ACCEPTED, no BAR rebuild.

## Next

- Main line: device A/B with the same JAR, 1.0.2 -> 1.3.6 -> 1.0.2 (cross-check
  to reduce one-off audio/volume effects). Enter language select, main menu and
  first stage; record BGM and SFX separately.

  | Item | 1.0.2 | 1.3.6 |
  |---|---|---|
  | JAR SHA256 | same file | same file |
  | Launch OK | | |
  | Language screen reached | | |
  | Main menu reached | | |
  | First stage reached | | |
  | BGM (menu / stage) | | |
  | SFX (menu / stage) | | |
  | In-game volume setting | | |
  | System media volume | | |
  | Exit OK | | |

  Use PASS / FAIL / NOT VERIFIED per stage. A stage not reached is NOT VERIFIED,
  not FAIL. Prefer video plus an external recording of the speaker over memory.

  | 1.0.2 | 1.3.6 | Reading |
  |---|---|---|
  | sound | silent | difference between the two full combinations; narrow to frontend vs core build |
  | silent | silent | no support for a 1.3.6-only regression; keep looking at game/shared path |
  | sound | sound | cannot reproduce; re-check the original batch-2 conditions |
  | silent | sound | original result tied to the 1.0.2 combination; repeat before concluding |

- KI-JAVA-001 (AC audio disappearing over time) is a separate item and must not
  be merged with this one. For its retest record: time to first audio, time when
  audio is lost, BGM vs SFX, whether rendering/input continue, whether audio
  returns by itself or after a scene change, and whether anything remains after
  exit.

## Reproduction

```sh
# read-only pull (host)
pscp -batch -hostkey "$HOSTKEY" -i q10-root/keys/id_rsa.ppk \
  root@$HOST:/accounts/1000/shared/misc/retroarch/content/Java/en/Metal_Slug_4_Mobile.jar \
  /tmp/opencode/audio-kijava002/
# SHA256: b9612c3b828b2de0ca965d3320caac7907662bf02a04f1ba57390ba9e630a2f6

# local diagnosis (host build of the same source tree)
cmake --build bb10-mrp/build/linux-nano-j2me --target nj2me --parallel 8
bb10-mrp/build/linux-nano-j2me/nj2me --port headless --verbose 3 \
  --stats --run-frames 3000 Metal_Slug_4_Mobile.jar

# read-only core comparison (1.0.2 core extracted from its BAR)
nm -D --defined-only old.so | awk '{print $3}' | sort -u > old.syms
nm -D --defined-only new.so | awk '{print $3}' | sort -u > new.syms
diff old.syms new.syms
strings -a -n 10 old.so | sort -u > old.str
strings -a -n 10 new.so | sort -u > new.str
comm -13 old.str new.str | grep -iE 'midi|audio|player|pcm'
```

The JAR itself is not committed. Raw run logs stay in `/tmp` (`*.log` is
gitignored); this file keeps only the results.
