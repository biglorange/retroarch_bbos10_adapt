# M9 Independent Reviewer Result

Date: 2026-12-23
Reviewer: independent `reviewer` subagent (read-only; did not modify repository, evidence, device, or Git refs)
Final verdict: **`PASS_WITH_NOTES`**

## Scope and progression

- First pass: returned `BLOCKED` for partial review only. Confirmed production change in `backend_native_arm.S` was correct/minimal and proposed statuses cautious, but raised one **MUST_FIX**: `tests/run_arm_trampoline_test.sh` executed `rm -rf "$BUILD"` after only checking a few exact paths, so a caller-supplied path could delete arbitrary user data. Also noted `M9-REVIEWER-RESULT.md` still `PENDING` and that raw logs/hashes/integrity/root docs were not yet independently verified.
- MUST_FIX resolution by main agent: added MRP follow-up commit `5b0918963a262da80d63433f3cbdbd585e79d5c9` (tree `27dca3d2705375800b44229aec31549ee03c25ad`) on top of production fix `3bbc842f92bcf2d98d31d701e295b884296b3804`; test runner now has no `rm -rf`, rejects unsafe/exact/symlink/non-directory/non-empty caller build dirs, and uses `mktemp -d` by default. Old asm rc=139, fixed asm rc=0, non-empty `/tmp/opencode` refused rc=2 and left intact. Rebuilt candidates clean from final HEAD at `/tmp/opencode/m9-mrp-build` and confirmed byte-identical. Updated all docs/root docs/result manifest/matrix and regenerated `SHA256SUMS.txt`.
- Second pass: independently inspected MRP commits/diffs, runner safety, candidate hashes/ELF/build logs, raw Q10 logs and status distinctions, M9/M8 `sha256sum -c`, BAR logs/SafeDeploy/pre-post check, root documentation diffs; returned **`PASS_WITH_NOTES`** with no remaining MUST_FIX.

## Final findings

- **MUST_FIX**: None remaining.
- **SHOULD_FIX (resolved)**: test runner arbitrary `rm -rf` path issue fixed by follow-up commit `5b091896…`; M9 reviewer placeholder intentionally filled only after this verdict, and reviewer verdict field in `M9-RESULT-MANIFEST.json` updated afterward.
- **NOTES**:
  - Production assembly change is only the missing second `ldr lr, [lr]`; final follow-up commit changes only test runner. Worktree clean at `5b091896…`.
  - Runner safety verified: no `rm -rf`, rejects non-empty dirs/symlink/non-directory/unsafe exact paths, defaults to `mktemp`; guard log shows `/tmp/opencode` refused without deletion.
  - Candidate SHA-256 values match recorded MIDI/no-MIDI hashes; ELF evidence shows two loads, `text_relocs=0`, no `DT_TEXTREL`; final logs 68 warnings/0 errors both.
  - Raw Q10 logs support disclosed distinctions: same-process cycle 2 fails with existing `bridge_insert() failed 0x280004 exists.`, separate processes pass; `wavtest_mahjong` faults at content-specific PC; RetroArch smoke was alive 8s then test-SIGKILL (not graceful exit); `br_mr_exit` direct dynamic `NOT_TESTED`; MIDI PCM evidence does not claim audible speaker verification.
  - `M9_MRP_FIXED_Q10_PARTIAL` is justified by disclosed lifecycle failure and untested direct `br_mr_exit`; `TEST_BAR_INSTALL_BLOCKED` is justified by device `Device is not in the Development Mode` response after authenticated INSTALL request; not installed/released; credentials did not appear in reviewed output and `.deployData` unchanged claim recorded.
  - Root docs diffs reflect partial MRP/blocked BAR; root repository was already dirty and unrelated user changes must be preserved.
  - Reviewer did not independently compare all 378 pre/post checksum rows due its extraction pattern, nor perform full-tree credential scan / `.deployData` hash recomputation / updated final JSON inspection; main agent completed/cross-checked these below.

## Main-agent verification of reviewer claims and remaining items

- **Pre/post manifest**: direct comparison of `device/pre/pre-manifest.txt` and `device/post/post-manifest.txt` confirms 484 lines each, 378 checksum lines extracted each, all **378/378 identical**; diff only date, `===CONTENT` shell-path prefix, and storage statistics (`diff_lines=6`); recorded in `checks/manifest-verification.txt`.
- **Credential isolation**: full recursive scan (`grep -RIna`) of M9 evidence tree and root docs for the supplied credential returned no match; logs contain only `M9_DEPLOY_PASSWORD_ENV=supplied` (no password/hash/argv). `bar/install-test.log` inspected raw; no secret.
- **Host credential file**: `/home/orange/.deployData` remains 30 B, mtime `1797953214`, SHA256 `ce673593b59acb5cc0425a5b99bf6bd4cfe6ac238257af4822d32a3716ebacaa` before and after; `SafeDeploy.java` uses `System.getenv("Q10_PASSWORD")`, reflection, and `setUseMemoryCookieStore(true)`.
- **M9/M8 evidence hashes**: `sha256sum -c SHA256SUMS.txt` passes all 120 M9 entries (after final reviewer/document update); M8 evidence `SHA256SUMS.txt` 83/83 OK, SHA256 `aba05e0050f77e463365981c50e945bd5783988d1e1e2319bc60539e91632904` unchanged.
- **JSON/matrix/docs consistency**: validated `M9-RESULT-MANIFEST.json` and `checks/m9-matrix.json`; candidate hashes, statuses, BAR error, integrity counters and reviewer verdict match raw evidence and report. Root docs updated with final MRP HEAD `5b091896…`, Reviewer `PASS_WITH_NOTES`, and M9 statuses.
- **Git/device state**: MRP/RetroArch/Java feature worktrees clean at expected commits; protected paths newer=0; historical BARs and M7 finalized hashes unchanged; M9 testroot deleted, `m9test` app/appdata absent, no residual processes. Reviewer's temporary extraction files were only under `/tmp/opencode`.
