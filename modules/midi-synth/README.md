# midi-synth

Standalone SMF (Standard MIDI File) player and very small synthesizer, used
to validate MIDI playback on the host before it is wired into the VMRP
libretro core.

## Origin and licence

`src/midi_player.c` is a C port of:

- `vmrp/wasm/dist/midi.js` in this repository (the VMRP WebAssembly build)
- which is based on <https://github.com/chenx/MidiPlayer>
- Copyright (c) 2015, Xin Chen <txchen@gmail.com>
- BSD-3-Clause; see `LICENSE`.

The C port keeps the reference behaviour (SMF format 0/1, multi-track merge,
running status, note on/off, program change, tempo, sine/square + ADSR, loop)
and adds:

- a single merged event array with precomputed sample positions from the
  tempo map
- CC7 channel volume and CC10 pan
- a small GM-family preset table (coarse timbre only)
- bounds-checked parsing
- 16-bit stereo output with soft clipping

This code is intentionally independent of libretro and of the VMRP emulator
core.  It has no global state and no platform dependencies.

## Build

```sh
make           # midi_render
make san       # midi_render_san, ASan + UBSan
```

## Run

```sh
./midi_render input.mid output.wav
./midi_render --tail 0 --exact input.mid output.wav
./midi_render --loop input.mid output.wav      # two passes, seam check
```

Output is 44100 Hz, 16-bit, stereo PCM.  `--rate`, `--gain` (default 0.35),
`--tail` (default 0.50 s) and `--exact` are available.

The tool prints format/track/event counts, the score duration, the rendered
duration, peak/RMS and the maximum adjacent-sample delta.  The last value is
a rough click detector: large jumps usually mean an envelope or voice-stealing
bug, although square-wave timbres naturally have large steps.

## Scope of v1

Correctness first: SMF parsing, multi-track ordering, tempo, note on/off,
pitch, release and mixing.  Timbres are deliberately simple and are not meant
to match a GM sound set.  Pitch bend, aftertouch, RPN/NRPN and sustain pedal
are ignored (the reference ignored most of them too; the 星辰变 files do not
use them).

## Validation targets

- `bg.mid`: 32.903 s score, 6 tracks, division 120
- `bg1.mid`: 57.000 s score, 4 tracks, division 384

Both files are standard SMF format 1 and use only note on/off, program change,
tempo and CC7/CC10.

## Host results (2026-12-05)

Built with `-O2 -std=c99 -Wall -Wextra`; also run under ASan + UBSan.

| file | format | tracks | events | score | rendered | peak | RMS | max Δ |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `bg.mid` | 1 | 6 | 540 | 32.903 s | 33.253 s | 0.5569 (-5.1 dBFS) | 3815 | 2813 |
| `bg1.mid` | 1 | 4 | 848 | 57.000 s | 57.120 s | 0.6524 (-3.7 dBFS) | 4137 | 3022 |

- The extra render time is the release tail (0.35 s / 0.12 s); the score
  duration matches the independent Python tempo-map calculation exactly.
- Event breakdown: `bg.mid` 262 note-on + 262 note-off + 5 program + 10 CC +
  1 tempo; `bg1.mid` 422 + 422 + 3 + 0 + 1.
- Maximum simultaneous notes: 8 (`bg.mid`) and 6 (`bg1.mid`), below the
  32-voice limit, so no voice stealing occurs.
- Longest 50 ms silent run inside the score: 0 s (`bg.mid`) and 0.15 s
  (`bg1.mid`, an intentional rest).  DC offset is negligible.
- The largest sample deltas occur during high-note chords (e.g. `bg.mid`
  around 23.2 s, notes 87/91/94), not at note starts or voice changes; this is
  waveform slope, not a click.

`tests/regress.py` additionally checks:

```
ok: note 69 exact duration 22050/44100s
ok: note 69 pitch 440.0 Hz
ok: note 72 pitch 522.9 Hz (523.3 expected)
ok: sequential note timing
ok: format 1: two tracks merged by tick
ok: running status
ok: note-on velocity 0 acts as note-off
RESULT: PASS
```

ASan/UBSan report no errors and no leaks for both game MIDI files.  A
robustness pass re-ran the parser/renderer on 257 truncated and single-byte
mutated copies of `bg.mid` under ASan/UBSan; no sanitizer failures occurred
(bad inputs simply return a parse error).

Listen to the rendered results with:

```sh
./midi_render /path/to/bg.mid  out/bg.wav
./midi_render /path/to/bg1.mid out/bg1.wav
python3 tests/regress.py
```

## Not in v1

Pitch bend, aftertouch, sustain pedal, RPN/NRPN and a GM sound set are out of
scope.  The 星辰变 files do not use pitch bend, aftertouch or sysex, so this
is sufficient for the first integration step.

## Integration

The module is wired into the VMRP libretro core
(`vmrp-miyooflip/frontends/libretro/libretro.c`) and enabled by default:

- `VMRP_ENABLE_MIDI=1` builds and uses the player; `0` excludes the module.
- `VMRP_AUDIO_DEBUG=1` writes PLAY/STOP/START traces to
  `data/vmrp/vmrp_audio.log`.
- MIDI is mixed with the existing WAV/PCM output; those paths are unchanged.
- See `../docs/MRP_MIDI_AUDIO.md` for the device validation and known issues.
