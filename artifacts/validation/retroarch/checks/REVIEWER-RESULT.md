# RetroArch Independent Validation — Independent Reviewer Result

Date: 2026-12-22
Reviewer: independent read-only subagent (no source edits, builds, release-script execution, or Git writes)
Scope: `projects/retroarch` `bb10-lfs64` / `93adc9c27a333cbacbe120d8de4f9c6a2012e164` (tree `4c1d83dd...`), `/tmp/bb10-retroarch-validation/`, and `artifacts/validation/retroarch/`.

## Final conclusion: `PASS_WITH_LIMITATIONS`

Limited to build and static validation; it does not prove QNX runtime behavior or release readiness. If stage-C acceptance requires runtime reliability/release readiness, the reviewer recommends FAIL/BLOCKED rather than pass.

| Item | Result |
|---|---|
| Build entry and toolchain | PASS (based on recorded evidence; reviewer did not rebuild or re-check every dependency) — `pkg/qnx` Momentics ES2-Release / griffin single-TU; QCC 4.6.3; `-Vgcc_ntoarmv7le`; `-D_FILE_OFFSET_BITS=64`; reads snapshot and approved outputs |
| RetroArch artifact | PASS (based on recorded evidence) — 1,846,769 B; ELF32 ARM EABI5 soft-float PIE; QNX interpreter; 13 NEEDED; NEEDED identical to historical release-lfs64; zero-byte build log; archived SHA manifest present (reviewer did not recompute all checksums) |
| P03 QNX context | PASS (compiled in; static risks remain) — committed single-line diff, griffin include, preprocess and disassembly evidence support compiled binary; init failure path is a high-risk finding |
| Video/input/audio/SDK | Build PASS; static review `PASS_WITH_FINDINGS`; compiled does not mean runtime-correct |
| LFS64 | PASS (baseline retained) — flags/type widths/imports/NEEDED match historical; `fseek`/`ftell` 32-bit `long` is a known boundary, not a regression in this round |
| Java/MRP core ABI | PASS (static compatibility only) — architecture/ABI/25 exports/dependencies match; MRP `DT_TEXTREL` is a known risk; cannot claim core load/run |
| `release-lfs64` script | Review completed; script check logic FAIL and should not be run as-is — formal HEAD differs from hardcoded base, committed P03 still requires dirty diff, staged/unstaged checks insufficient, cleanup deletes historical BAR, may modify source tree |
| Remote DAG/push safety | PASS (based on DAG record) — same tree, divergent history, non-fast-forward; keep remote unchanged; future explicit authorization for new branch or migration |
| Total | **`PASS_WITH_LIMITATIONS`** — build/static validation passed, but Q10 all `NOT_TESTED`; high-risk static findings and release-script defect remain |

## Confirmed static findings

- **Touch release out-of-bounds write — HIGH.** Loop bound accesses `touch_map[pointer_count]`; normal sentinel `-1` can cause `pointer[-1].map` out-of-bounds write; at max touches may exceed the map array.
- **Trackpad direction logic — confirmed defect.** Compares array address rather than accumulated values; LEFT/UP may never trigger and RIGHT/DOWN direction is wrong; `displacement != 0` also tests array address.
- **QSA init failure path — HIGH, conditional.** `alsa_qsa_init` returns `(void *)-1`, caller only checks NULL and may call `use_float` and dereference invalid pointer; failure path also leaks resources. Release config selects OpenAL, so not default path under that config.
- **QNX context init failure path — HIGH.** Passes `gl_t *` into destroy expecting `qnx_ctx_data_t *`; wrong free/invalid access and upper-layer double-free risk; normal destroy also does not clean screen window/context/events; `screen_create_context` return unchecked.
- **`platform_qnx.c` path/command handling — low/medium.** `sprintf` path concatenation and unquoted `system("cp -r ...")` have length/special-character/error-checking issues; `snprintf` size arguments use wrong buffers but sizes equal (no proven overflow).

Reviewer did not rebuild, execute the release script, recompute all archive checksums, or perform device tests. Main agent verified paths, commit/tree IDs, line numbers, build logs, ELF data, and artifact hashes and found no conclusion conflict.
