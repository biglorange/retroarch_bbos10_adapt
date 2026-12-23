# Compatibility sampling — first batch

Date: 2026-12-08
Release: frozen RC; no code/BAR changes.

Device: Q10 / RetroArch 1.3.6.3-ES2

## Core selection reminder

- Java: `Load Core -> nano_j2me`, then `Load Content -> *.jar`.
- MRP: `Load Core -> VMRP`, then `Load Content -> *.mrp`.
- Do not infer the running core from `libretro_path`; use the menu/core or
  `pidin mem` when needed.

## Batch 1 samples

Java:
1. `/accounts/1000/shared/misc/retroarch/content/Java/en/Assassins_Creed.jar`
2. `/accounts/1000/shared/misc/retroarch/content/Java/en/Prince_of_Persia.jar`

MRP:
1. `/accounts/1000/shared/misc/retroarch/content/Mrp/zhuxian.mrp`
2. `/accounts/1000/shared/misc/retroarch/content/Mrp/gxcb_n.mrp`

## Per-sample checks

- [ ] Loads to the game/menu (no "载入内容失败")
- [ ] Runs for about 1 minute without crash/freeze
- [ ] Audio audible / no obvious glitch
- [ ] `B` slow motion works and releases correctly
- [ ] If the game has save: save, exit, restart, load
- [ ] Exit behavior:
  - Java returns to RA UI
  - MRP may show black screen; left Shift -> Close Content
- [ ] No residual audio after returning

## Record

```text
Assassins_Creed: PASS/FAIL, notes
Prince_of_Persia: PASS/FAIL, notes
zhuxian: PASS/FAIL, notes
gxcb_n: PASS/FAIL, notes
```
