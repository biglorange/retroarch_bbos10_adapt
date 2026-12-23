# Offline Result Freeze — 2026-12-21

## Frozen status

```text
STAGE B: COMPLETE
A-1 HOST HOTSPOT ATTRIBUTION: COMPLETE
QNX CODEGEN EXPERIMENT: PASS
MEMCPY@PLT ELIMINATION: CONFIRMED
PIXEL CONSISTENCY: PASS
QNX TARGET-ARCH QEMU BENCHMARK: PASS

Q10 PERFORMANCE: NOT YET QUANTIFIED
NEXT: MINIMAL Q10 PROFILING (REQUIRES AUTHORIZATION)
FORMAL SOURCE MERGE: NOT AUTHORIZED
RELEASE: NOT AUTHORIZED
```

No further device access, code changes, builds, or tests are authorized by this freeze.
Await explicit Q10 profiling authorization.

## Technical boundary / correction

- A-1's coverage-glyph fast path is defined in `src/gfx/nj_gfx.c`
  (`nj_gfx_blit_coverage_glyph_fast`) and called from `src/gfx/nj_text.c`
  (`blit_glyph`). It is not located in `src/port/libretro/nj_port_libretro.c`.
- The `may_alias` experiment modifies the same `src/gfx/nj_gfx.c` fast function
  and adds runtime `pixels`/`stride` 4-byte alignment guards with return-0
  fallback to the generic coverage path.
- `nj_port_libretro.c` is the libretro port/time integration in the diagnostic
  profiling builds, not part of the A-1 glyph implementation.
- Formal integration still requires review of call relationship, applicability
  conditions, fallback behavior, and full regression; test equivalence alone is
  not unconditional merge approval.

## Frozen artifact hashes (see evidence/artifacts.sha256)

- Experiment QNX core:
  `exp/build-qnx/libretro/nano_j2me_libretro.so` —
  SHA256 `6e65fdc9cba92fe66e3a193548fa448ac765c85f01967a5e3cb5b1284ad6bcf7`
- Original A-1 rebuild:
  `orig/build-qnx/libretro/nano_j2me_libretro.so` —
  SHA256 `ea1d2450fe2181ce182c025fa1a8baa747f671fc2a8164bb7d370232df21388b`
- Experiment patch `evidence/exp-mayalias.patch` —
  SHA256 `d65ff11aba2a3078a2f1153b4325c6ea3bf5cd56833774004c7148ec673c16ef`
- Frozen fixed-2x baseline core (unchanged):
  SHA256 `3446b6b0aa97b62a2736b6272935e423acaa45297349f249997630d6092170f0`
- Frozen A-1 candidate core (unchanged):
  SHA256 `a38223ff09f9597a527fdc9c80930d8768ea5645f41ce32fdb1371b4e4183ac7`

## Future minimal Q10 profiling gate (when authorized)

- Baseline: frozen fixed-2x original A-1 code.
- Candidate: fixed-2x + `may_alias` experiment change.
- Same toolchain, compile options, device config, and content.
- Independent diagnostic builds with `NJ_LIBRETRO_PROFILE_TIMING=ON`.
- One fresh run each; record `vm/present/video/audio` stage times and process total CPU.
- Verify active core hash/cksum during each run.
- Restore original core/config after test, verify hashes, clean temporary files.
- Performance attribution only; single run is directional. Do not claim proven
  improvement if results are within noise. Not release acceptance.
