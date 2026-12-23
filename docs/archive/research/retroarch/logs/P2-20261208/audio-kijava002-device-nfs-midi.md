# KI-JAVA-002 device discriminator — NFS MIDI vs Metal Slug

Date: 2026-12-09
Device: Q10, current RC, speaker, media volume 100%
Scope: observation only; no settings except the game's own SOUND toggle.

## Device observations

| Item | Result |
|---|---|
| NFS menu/race BGM | audible |
| NFS engine/collision SFX | not audible |
| Metal Slug OPTIONS SOUND | ON (confirmed) |
| Metal Slug SOUND OFF -> ON | menu BGM still absent |
| Metal Slug stage 1 BGM / SFX | absent / absent |

NFS BGM is MIDI: `n.class` loads `/qemists.mid`, `/rootbeer.mid`,
`/track4.mid`, `/two_fingers.mid`; `z.class` picks the content type from the
first byte (`M` -> `audio/midi`) and calls
`Manager.createPlayer(..., "audio/midi")`. So the QNX build can play at least
one MIDI BGM path, while Metal Slug stays silent with SOUND ON.

## Reading

- "QNX cannot play MIDI at all" is not supported: NFS BGM is MIDI and audible.
- The failure is specific to Metal Slug's MIDI content or its playback call
  sequence, not the generic MIDI decoder.
- NFS SFX being absent is a separate observation; do not use it to explain
  Metal Slug, which has no WAV/AMR resources at all.

## Minimal isolation JAR

Built from `musicStageSelect.mid` with the project's own fixture generator:

- file: `mididemo_ms4.jar` (3,430 B)
- MIDlet: `MidiDemo`, opens `/song.mid` via `Manager.createPlayer(...,
  "audio/midi")`, then `realize`/`prefetch`/`start`
- host check: `media: started Player ... frames=654400`,
  `MIDIDEMO started duration=29678004 state=400`, `pcm_frames=654400`

If this JAR is audible on the Q10, the core's MIDI path handles the exact
Metal Slug MIDI and the problem is in Metal Slug's own start/state logic. If it
is silent on the Q10, the QNX build has a file-specific MIDI playback problem.

Device run needs one small copy into the content directory; pending explicit
authorization. No core, BAR or system setting change is involved.
