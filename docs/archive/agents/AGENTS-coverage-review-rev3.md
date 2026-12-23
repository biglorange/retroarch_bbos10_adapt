# AGENTS rev3 — Targeted Revision and Approval Ledger

## 1. Basis and scope

- Base: `AGENTS-candidate-rev2.md` (469 lines).
- rev3 is a narrow wording revision; it does not restructure sections or perform another full rewrite.
- The workspace original `AGENTS.md` remains untouched.
- The second-round audit result for rev2 was `PASS WITH ISSUES`; this document records how rev3 addresses the remaining findings.

## 2. Targeted changes from rev2

| Finding | rev2 issue | rev3 change | Classification |
|---|---|---|---|
| D-1 | “must not silently weaken” left open whether an explicit task instruction could override `[HARD]` | States that ordinary task instructions cannot override/weakly bypass `[HARD]`; changing a `[HARD]` rule requires explicit user-approved policy revision; conflicts require stopping and explaining | NEW clarification; policy boundary made explicit |
| D-2 / F2 | “Once trial expiry is known” was imprecise and not separately identified as a new rule | Removes that phrase; uses observable OpenCode signals (trial reported ended, model no longer selectable/unavailable/rate-limited); does not invent start/end dates | REPHRASED; expiry ambiguity removed |
| F1 residual | Generic `TASK_STATE.md` sentence could appear to apply to BB10 repository despite the later exception | Generic rule now applies only where `TASK_STATE.md` is the repository’s established authoritative convention; BB10 exception explicitly says this repository does not use it operationally; other repositories remain governed by their own convention | REPHRASED; authority distinction clarified |

## 3. Decisions carried forward — not silently treated as approved

The following rev2 changes remain in rev3. Their inclusion in a candidate does not itself mean the user has approved the policy change.

| ID | Proposed policy | Status in rev3 |
|---|---|---|
| D-3 | L0 free-model-first routing during the trial, with paid fallback; reconcile §1.1 long-term default and §1.2 temporary trial | Retained as proposed |
| D-4 | Provider availability, pricing, ZDR, retention, and model-improvement terms may change; verify current terms without weakening supplied privacy restrictions | Retained as proposed NEW rule |
| D-5 | Explicit narrow-scope tasks affect applicable workflow steps but do not waive truthful verification status, stop conditions, or reporting | Retained as proposed clarification |
| D-6 | `PROJECT-STATE.md` authoritative for BB10/RetroArch; `TASK_STATE.md` non-authoritative/reference-only and never automatically deleted/overwritten/migrated; `SESSION-BOOTSTRAP.md` optional | Retained as proposed REPLACEMENT policy |
| D-7 | Other repositories may continue using their established `TASK_STATE.md` convention | Retained as proposed NEW clarification |
| D-8 | Do not reload completed reports/source trees/logs/archives by default unless task details require them | Retained as proposed NEW rule |
| D-9 | Context ranges are planning targets, not minimum prompt sizes or quotas | Retained as proposed clarification |
| D-10 | Distinguish fresh input, cached input, tool output, and output/reasoning when statistics are available | Retained as proposed NEW clarification |
| D-11 | Respect explicit no-file-request/no-repository-reading/supplied-material-only scope while stating resulting limitations | Retained as proposed clarification to `need_files` workflow |
| D-12 | Promote VMRP exit-fix and BB10 directory-boundary constraints to `[HARD]` | Retained as proposed STRENGTHENING |

## 4. No further changes intended

- No section renumbering or heading restructuring.
- No removal of original rules, values, model names, commands, paths, result labels, or debugging stages is intended.
- No change to deployment/device authorization, build policy, test policy, or technical baselines is intended beyond the explicitly listed candidate policy changes.
- rev3 is not a verified replacement for the workspace original until the targeted audit and user approval are complete.

## 5. Targeted OpenCode audit checklist

Compare `AGENTS-candidate-rev3.md` with `AGENTS-candidate-rev2.md` and this ledger. Do not repeat the full 525-line original audit unless a targeted difference indicates broader impact.

1. Confirm only the three intended wording regions changed: opening interpretation, §1.2 trial paragraph, and §3.3 state-file lifecycle bullets.
2. Confirm D-1 now clearly distinguishes ordinary task instructions from an explicit, user-approved policy revision; no wording implies that a task request alone can override `[HARD]`.
3. Confirm D-2 has no inferred trial dates and no ambiguous “expiry is known” trigger; free-first, rate-limit, unavailable-model, and paid-fallback behavior remains coherent.
4. Confirm F1: the generic `TASK_STATE.md` rule cannot be read as applying to BB10/RetroArch; `PROJECT-STATE.md` authority, optional `SESSION-BOOTSTRAP.md`, non-authoritative existing `TASK_STATE.md`, and other-repository convention are unambiguous.
5. Check Markdown syntax, line endings, and that no unrelated text changed.
6. Report any semantic issue. Do not edit either candidate or the original. Do not generate rev4, replace files, commit, build, deploy, or access devices.

Expected result: a short targeted audit report with `PASS / PASS WITH ISSUES / FAIL`, exact line references, and a diff summary.
