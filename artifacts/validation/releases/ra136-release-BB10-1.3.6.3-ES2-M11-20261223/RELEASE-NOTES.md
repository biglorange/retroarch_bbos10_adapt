# RetroArch BB10 1.3.6.3-ES2 M11 formal BAR (2026-12-23)

- Artifact: `final/RetroArch.bar`
- Size: 84,046,266 bytes
- SHA256: `9b1063953f5a5c5e0026a8558dc0684bc7b01ee084ad9dcf022da544e2443ddf`
- Package: `com.RetroArch` / `gYABgCVlRf6IPt9rEjoC-3ISxas` / version `1.3.6.3`
- Mode: unsigned release-mode sideload (`Application-Development-Mode: false`), same historical formal flow; no signing keys/certificates/debug token used.
- Payload:
  - `native/RetroArch`: 1,847,285 B, SHA256 `22526f3e148f6678c1ff8be0bcfe34011f19772791ea7881df35d353b44b703f` (M7 commit `244c8a9ced5f22af911df64dbeb5809280172e4a`)
  - `vmrp_libretro_qnx.so`: 307,122 B, SHA256 `b790764ebb38ac40fe3cf62b949955687dd3c3c49250ba3f39e105118cdea4f5` (M11 commit `72124d92d3be2abb53f1d9ff253959f347c0da34`, same-process multi-cycle bridge fix)
  - `nano_j2me_libretro_qnx.so`: 2,957,635 B, SHA256 `d8056bd96303ba73f1cf8eeed61b743f1e463909bead3276dc6b6c448973c4fa` (M7 commit `308dc496ddfda5f1d2504b807ab922289d5aa47a`)
- Q10 result: install/update `result::success`; launch/run/normal user exit PASS; installed MRP core same-process 3-cycle lifecycle PASS; user data preserved; deploy check `result=ok warnings=0`.
- Known limitations: MIDI audible output not recorded (`NOT_TESTED`, not required); `wavtest_mahjong` content-specific native ARM fault remains outside M11 scope; >2GiB file test deferred by user.
- Rollback: device deploy backup `/accounts/1000/shared/misc/retroarch/.ra136-adapt-backup-20261223-115902-1398364`; historical RC BAR `ra136-adapt/dist/RetroArch-1_3_6_3-ES2-ra136-20261207.bar` unchanged on device and host.
