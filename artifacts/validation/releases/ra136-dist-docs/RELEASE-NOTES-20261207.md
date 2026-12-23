# RetroArch 1.3.6.3-ES2 / Q10 RC — 2026-12-07

## Artifact

```text
dist/RetroArch-1_3_6_3-ES2-ra136-20261207.bar
size   83,994,399 bytes
sha256 73a063e79286b79d2c7b430ec2b296126a328afb5a377124a06098221f3730c3
```

Unsigned package, release-mode manifest (`Application-Development-Mode: false`)
so it can overwrite the installed 1.3.6 release app. Sideload with BB10
development mode enabled, or re-sign with your own keys.

## Included changes

- VMRP core: cksum 2524938555, 306639 bytes
  - host-callback exit (no `exit(0)`/`exit(1)`, no SHUTDOWN)
  - letterbox support
  - keyboard E/Q soft-key aliases removed
- nano_j2me core: cksum 2370928065, 2895899 bytes
  - square-screen letterbox enabled by default
  - UTF-8/GBK save stem handling
- `nano_j2me_libretro.info`, `vmrp_libretro.info`
- `fceu_next_libretro.info`, `snes9x_next_libretro.info`
  (stock BAR had cores but no info)
- Chinese `glui/font.ttf` and `assets/fonts/MHeiM.ttf`

## Static audit

- 2986 manifest assets, 0 missing, 0 digest mismatch
- all ELF assets marked `Qnx/Elf`
- no `input_probe`, `rms-diag`, `vmrp_audio.log`, core dump,
  `.bak`, `.tmp`, or backup files
- signature files removed; manifest development mode enabled

## Post-install

The BAR carries application assets only. After install, run:

```sh
ra136-adapt/scripts/deploy-136.sh --apply
```

to install/merge:

- real config directory `/accounts/1000/shared/misc/retroarch`
- per-core configs
- save-directory ownership/permissions
- `system/vmrp` ownership/permissions (VMRP's actual runtime/save dir)
- `nano_j2me_letterbox=enabled`
- hotkeys `G` fast-forward, `B` slow motion

On this BB10 build `GET_SAVE_DIRECTORY` is empty, so VMRP uses
`system/vmrp` rather than `saves/vmrp`.

Connection order is auto-probed: USB → LAN → Tailscale.

## Known issues (non-blocking)

- MRP exit leaves a black screen; left Shift → Close Content works.
- MRP scene switch to a no-BGM scene leaves about 1s of old MIDI BGM.
- `mj_stop()` is a hard kill; the 1s tail attribution is deferred.
- Java `System.currentTimeMillis()` behaves like uptime, not Unix epoch.
- Java `G` fast-forward is not supported (user accepted as ignored).
- Java Backspace maps to SOFTRIGHT (recorded, not changed).

## P2 status

P2 Round A/B passed: saves, audio, VMRP↔nano switching, rapid keys,
pause/resume, device reboot persistence, and log check.
