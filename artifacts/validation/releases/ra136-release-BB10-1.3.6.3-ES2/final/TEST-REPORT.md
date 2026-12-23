# Final test report — 2026-12-08

Device: BlackBerry Q10 / BB10 10.3
Frontend: RetroArch 1.3.6.3-ES2

Result: P2 PASS, RC ACCEPTED, release frozen.

Clean install:
- Final BAR installed after clean uninstall.
- First launch created appdata; deploy-136.sh applied.
- Dynamic app GID detected (10192 on this install); saves/* and system/vmrp were corrected.

Final smoke:
- Java 星辰变: launch, save/load, audio, B slow motion: PASS.
- MRP 星辰变: launch, save/load, exit and re-entry: PASS.
- VMRP core: 2524938555 / 306639.
- nano core: 2370928065 / 2895899.
- system/vmrp is VMRP's actual runtime/save directory; GET_SAVE_DIRECTORY is empty on this build.

Known issues:
See KNOWN-ISSUES.md. Five non-blocking items are frozen with this release.
