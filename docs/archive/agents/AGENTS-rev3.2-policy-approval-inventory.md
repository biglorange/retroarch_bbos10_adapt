# AGENTS.md rev3.2 — Policy Approval Inventory

Status: evidence inventory only. No policy decisions are made or implied here.
Date: 2026-12-10
Baseline: workspace `AGENTS.md` (525 lines, working tree, pre-existing uncommitted modifications; **not** `HEAD`)
Candidate: `AGENTS-candidate-rev3.2.md` (469 lines)

Read-only basis (no other files inspected):

- `AGENTS.md`
- `AGENTS-candidate-rev3.2.md`
- `AGENTS-coverage-review.md` (round 1)
- `AGENTS-coverage-review-rev2.md` (round 2)
- `AGENTS-coverage-review-rev3.md` (round 3, D-1…D-12 ledger)
- `AGENTS-rev3.1-change-report.md`
- mechanical `diff` between `AGENTS.md`, `AGENTS-candidate-rev3.1.md`, `AGENTS-candidate-rev3.2.md`
- presence check of original model names, numbers, commands, paths, result labels and debugging stages in rev3.2

No file was modified. No build, deploy, device access, commit or push was performed.

---

## 1. Executive summary

1. **rev3.2 is rev3.1 plus exactly one changed line.** `diff -u AGENTS-candidate-rev3.1.md AGENTS-candidate-rev3.2.md` shows a single hunk at line 115, replacing the rev3.1 handoff wording with "…any handoff material applicable under the repository's established convention or explicitly designated by the task." This change is **not documented in any available change report** (the rev3.1 report describes only the earlier, now-superseded wording).
2. **Content coverage of the original is intact.** All original technical constraints, model names, numeric targets, commands, paths, result labels and debugging stages are still present in rev3.2 (spot-check of 35 tokens: all present). No original rule text was deleted outright.
3. **Nine of the ten D-items are still unapproved.** D-3, D-4, D-5 and D-7…D-12 appear in rev3.2 because they were retained, not because they were accepted. The rev3 coverage review states this explicitly ("Retained as proposed"; "its inclusion in a candidate does not itself mean the user has approved the policy change").
4. **Approved items (D-1, D-2, D-6) are implemented**, but two implementation notes need attention:
   - D-6: rev3.2's line 115 reintroduces ambiguity that rev3.1 had specifically removed. It is resolvable against the BB10 exception bullet, but the precedence pointer that line 109 has is missing at line 115.
   - D-6: the approved intent is "must not be automatically **modified** or removed"; the text says "Do not **delete, overwrite, or automatically migrate**". In-place modification is not literally covered.
5. **Two policy-relevant changes are outside the D-3…D-12 ledger** and therefore have no approval ID at all:
   - §3.6 line 150 reframes the 28%/388k/98% figures as historical measurements, not current telemetry.
   - §3.6 line 153 changes "Daily dashboard:" to "Daily dashboard **target**:", which softens a monitoring rule.
6. **D-12 is a genuine strengthening, not a clarification.** Original §5.6 carries no rule level; rev3.2 §6.9 is `[HARD]`. Combined with the new D-1 interpretation clause, this makes the VMRP exit fix and the `bb10-mrp/` / `bb10-nanocoat/` boundary non-overridable by task instructions.
7. **Two referenced review artifacts do not exist in the workspace**: the "rev2 independent review report" and the "rev3 independent review report". The rev3 coverage review also expected a separate targeted audit report, which is also absent. Approval status for D-1 and D-2 rests only on the current task brief, not on a written approval record.

---

## 2. D-3 through D-12 comparison table

Classification vocabulary: PRESERVED / CLARIFIED / REORGANIZED / NEW / STRENGTHENED / WEAKENED / REMOVED.

| ID | Subject | Original location | rev3.2 location | Classification | Practical effect vs original | Approval required | Approved? |
|---|---|---|---|---|---|---|---|
| D-3 | L0 free-model-first routing during trial | §1 L5; §4 L0 L83; §5.4 L185-186 | §1.2 L32 (2nd sentence), L34; §4.1 L161 | **CLARIFIED + changed effect** (original conflict resolved in favour of the free model) | Original §4 L0 said "Use the default DeepSeek model"; rev3.2 makes the free model the default first choice while selectable, with paid fallback. L0 execution behaviour changes. | YES — new conditional priority rule | **NO** |
| D-4 | Provider terms can change; verify without weakening | NOT FOUND | §1.2 L41 | **NEW** | Adds an obligation to verify provider terms and an anti-weakening rule. No original counterpart. | YES | **NO** |
| D-5 | Narrow task scope limits workflow, not reporting | NOT FOUND (closest: §2 L24) | §2 L45; §2.5 L81 | **NEW clarification** | A review-only/read-only/no-build/no-device/no-read task performs only applicable workflow steps, but §6.5 verification and §7 stop/report rules still apply. Original §2 imposed the full five-step workflow on "every development task" with no scope-narrowing rule. | YES — new interpretive rule | **NO** |
| D-6 | `PROJECT-STATE.md` authoritative for BB10/RetroArch | §5.1 L142-143, L149-150; §5.2 L163 | §3.3 L109, L115, L116; §3.4 L131 | **REPLACED + REORGANIZED** (material content change) | Generic rule now uses "the applicable authoritative state document"; BB10/RetroArch is carved out to `PROJECT-STATE.md`; `TASK_STATE.md` becomes non-authoritative reference-only and protected from automatic delete/overwrite/migrate; `SESSION-BOOTSTRAP.md` optional. | YES — policy replacement | **YES** (task brief; `AGENTS-rev3.1-change-report.md` §6 records it as "the user-approved D-6 decision") |
| D-7 | Other repositories keep their own `TASK_STATE.md` convention | NOT FOUND | §3.3 L117 | **NEW clarification** | Prevents the BB10 exception from propagating to other repositories. | YES — new rule | **NO** |
| D-8 | Do not reload completed material by default | partial §5.1 L149-150; §3 L61 | §3.3 L119 | **NEW (extends an existing narrower rule)** | Adds reports, source trees, logs and archives to the "do not reload" set; read only when the current task depends on the details. Original only said "Do not re-explore completed phases". | YES — new rule | **NO** |
| D-9 | Context ranges are planning targets, not quotas | NOT FOUND (original table §5.2 L157-163 only) | §3.4 L123; L136 (1st half) | **NEW clarification** | Explicitly forbids reading the ranges as minimum spend or a reason to fill the context window. Original gave no interpretation. | YES — but low risk | **NO** |
| D-10 | Distinguish fresh / cached / tool / output token statistics | NOT FOUND | §3.4 L136 (2nd half) | **NEW** | Adds an accounting distinction when statistics exist. No original counterpart. | YES — but low risk | **NO** |
| D-11 | Respect no-file-request / no-read / supplied-material-only scope | §6.6 L303-305 | §5.6 L280 (added final sentence) | **CLARIFIED + EXTENDED** | `need_files` workflow remains, but an explicit user restriction now overrides it, and any resulting limitation must be stated. Original had no such override. | YES — new override sentence | **NO** |
| D-12 | Promote VMRP exit-fix and directory-boundary rules to `[HARD]` | §5.6 L212-215 (no rule level) | §6.9 L389, L391-392, L394 | **STRENGTHENED** | Both constraints move from unlabelled absolute wording to `[HARD]`; under the D-1 clause they can no longer be overridden or bypassed by ordinary task instructions, and changing them becomes a policy revision. Note: the substantive wording itself is unchanged. | YES — rule-level change | **NO** |

Notes on the table:

- "Practical effect vs original" describes behaviour, not merit.
- For every D-item the original substantive wording is still present somewhere in rev3.2; the changes are additions, reframings and level assignments, not deletions.
- D-12 does not add new technical content. Its effect comes entirely from the `[HARD]` label plus the D-1 interpretation clause.

---

## 3. Exact original / candidate wording for every item

Original text is quoted verbatim from the 525-line workspace `AGENTS.md`. Line numbers are 1-based. Where an item has no original counterpart, this is stated as NOT FOUND rather than paraphrased.

### D-3 — L0 free-model-first routing

**Original §1, line 5:**
```text
Use `opencode-go/deepseek-v4.1-flash` as the default model for routine development.
```

**Original §4 L0 — Routine, lines 81-83:**
```text
### L0 — Routine

Use the default DeepSeek model.
```

**Original §5.4 Model routing (7-day trial), lines 183-187:**
```text
### 5.4 Model routing (7-day trial)

- L0 (read code/logs, simple edits, scripts): try
  `opencode/deepseek-v4.1-flash-free` first (200k context, $0, ZDR).
- L1 (multi-file, normal debugging): `opencode-go/deepseek-v4.1-flash`.
```

**rev3.2 §1.2, line 32 (second sentence) and line 34:**
```text
During the trial, try the free model first for L0 while it is selectable and available in the current OpenCode environment. If OpenCode indicates that the trial has ended, or the model is no longer selectable, unavailable, or rate-limited, use the paid fallback in §1.1.
```
```text
- **L0** (read code/logs, simple edits, scripts): try `opencode/deepseek-v4.1-flash-free` first (200k context, $0, ZDR).
```

**rev3.2 §4.1 L0 — Routine, line 161:**
```text
Try `opencode/deepseek-v4.1-flash-free` first when it is available and not rate-limited under the trial policy in §1.2; otherwise use the default paid model in §1.1.
```

**Classification:** CLARIFIED original conflict, but **changed effect**. The original contains a real contradiction: §4 L0 says use the paid default, §5.4 L0 says try the free model first. rev3.2 resolves it in favour of the free model and removes the paid-default L0 instruction.
**Effect:** During the trial, L0 work starts on the free model; paid is a fallback. The original L0 instruction is no longer literally present.
**Approval:** Required. Not approved.
**Ambiguity:** rev3.2 does not say whether `opencode/deepseek-v4.1-flash-free` failing for a *non-critical* reason counts toward the "fails twice on the same critical problem" escalation rule (line 37). Also, line 32 says "during the trial", while line 34 says "try … first"; the interaction between "trial active" and "model selectable" is described only in line 32.

### D-4 — Provider terms may change

**Original:** NOT FOUND. No sentence in `AGENTS.md` addresses provider availability, pricing, ZDR, retention or model-improvement policy change.

**rev3.2 §1.2, line 41:**
```text
Provider names, availability, pricing, ZDR, retention, and model-improvement policies can change. The restrictions above remain the supplied project policy; verify current provider terms/settings before relying on a time-sensitive privacy or availability claim. Do not weaken the restriction merely because a provider's current terms are unknown.
```

**Classification:** NEW.
**Effect:** Adds an affirmative verification duty and an anti-weakening rule. It also converts the original's privacy statements from static facts into "verify before relying".
**Approval:** Required. Not approved.
**Ambiguity:** "verify current provider terms/settings" has no defined evidence standard, no owner and no record location. The last sentence ("Do not weaken the restriction merely because a provider's current terms are unknown") can be read as forbidding even a documented correction if the provider has demonstrably changed.

### D-5 — Narrow task scope limits workflow, not reporting

**Original §2, line 24:**
```text
For every development task, follow this workflow:
```

**rev3.2 §2, lines 45 and 81:**
```text
For every development task, follow this workflow. If a task is explicitly limited to review, analysis, or another narrower activity, perform only the applicable steps within that scope. Such a scope limit does not waive the requirement to report what was and was not verified under §6.5 or the applicable stop conditions and reporting requirements in §7.
```
```text
For tasks explicitly marked read-only, review-only, no-build, no-device, or no-repository-reading, respect that narrower scope. Do not infer permission to implement or execute merely because a workflow step normally includes it.
```

**Classification:** NEW clarification. The original had no scope-narrowing rule; it applied the full workflow unconditionally.
**Effect:** A reviewer/analyst task is no longer expected to Plan/Implement/Verify; the reporting and stop-condition obligations survive. This is consistent with the original §6.5 and §7 but is asserted, not derived, by the original text.
**Approval:** Required. Not approved.
**Ambiguity:** Line 45 says the scope limit does not waive "§6.5" (verification labels) and "§7" (stop conditions/reporting). It does not say whether §5 (evidence-driven debugging) or §6.2/§6.6 still bind a review-only task. Line 81's list ("read-only, review-only, no-build, no-device, no-repository-reading") is not closed, and "no-repository-reading" may conflict in practice with §2.1 "Read the relevant source files before making changes".

### D-6 — `PROJECT-STATE.md` is the authoritative BB10/RetroArch state file

**Original §5.1, lines 142-143 and 149-150:**
```text
- One session = one task or one phase. When a phase is verified, update
  `TASK_STATE.md` and start a new session.
```
```text
- A new session must read `TASK_STATE.md` first. Do not re-explore completed
  phases.
```

**Original §5.2 (context budget table), line 163:**
```text
| ABI / port / hard debugging | as needed; record why in TASK_STATE.md |
```

**rev3.2 §3.3, lines 109, 115, 116:**
```text
- One session = one task or one phase. When a phase is verified, update the applicable authoritative state document and start a new session. In repositories whose established authoritative state convention is `TASK_STATE.md`, record the phase there. The BB10/RetroArch exception below takes precedence over this generic rule.
```
```text
- A new session must read the current project state first, then any handoff material applicable under the repository's established convention or explicitly designated by the task. Do not re-explore completed phases.
```
```text
- **BB10/RetroArch repository exception:** `PROJECT-STATE.md` is the sole authoritative project-state record for this repository. This repository does not use `TASK_STATE.md` as an operational state file, even if a file with that name exists. If `SESSION-BOOTSTRAP.md` exists, use it as a temporary task/session handoff; it may add task-specific context but must not override `PROJECT-STATE.md`. If both `PROJECT-STATE.md` and `TASK_STATE.md` exist, `PROJECT-STATE.md` takes precedence; `TASK_STATE.md` is non-authoritative and may be consulted only as reference when a task specifically depends on its contents. Do not delete, overwrite, or automatically migrate `TASK_STATE.md`; that requires explicit user authorization. Do not require `SESSION-BOOTSTRAP.md` when it is absent, and create/update it only when a concrete handoff needs one.
```

**rev3.2 §3.4, line 131 (table cell):**
```text
| ABI / port / hard debugging | as needed; record why in the applicable state document (`PROJECT-STATE.md` for this BB10/RetroArch repository; otherwise the repository's established state file, such as `TASK_STATE.md`) |
```

**Classification:** REPLACED + REORGANIZED. This is not a mechanical rewrite: the named authoritative file changes for this repository.
**Effect:** For BB10/RetroArch, the operationally authoritative state file is `PROJECT-STATE.md`; `TASK_STATE.md` may only be read as reference when a task depends on it, and must not be automatically deleted/overwritten/migrated.
**Approval:** Required — already given per the task brief and per `AGENTS-rev3.1-change-report.md` §6 ("the user-approved D-6 decision").
**Implementation findings (no reopening, per instructions):**
- The three core requirements are present: `PROJECT-STATE.md` sole authoritative (L116), `TASK_STATE.md` non-authoritative/reference-only (L116), no automatic delete/overwrite/migrate (L116).
- **Gap 1 (wording):** the stated D-6 intent is "must not be automatically **modified** or removed". The text protects against "delete, overwrite, or automatically migrate". In-place modification (e.g. appending to `TASK_STATE.md`) is not literally prohibited. `overwrite` is narrower than `modify`.
- **Gap 2 (rev3.2 regression in clarity):** L115 in rev3.2 is weaker than rev3.1, which required handoff material to be "explicitly designated by the task". The rev3.1 report explicitly argued that this phrasing prevents `TASK_STATE.md` from being read as a default handoff for BB10. rev3.2 adds "applicable under the repository's established convention", reopening that reading. The BB10 exception bullet at L116 still resolves it substantively (`TASK_STATE.md` is not the operational state file), but L115 lacks the "exception takes precedence" pointer that L109 carries.
- No contradiction with the approved decision was found; this is a wording/precedence issue.

### D-7 — Other repositories keep their own convention

**Original:** NOT FOUND. The original never discussed other repositories; it named `TASK_STATE.md` unconditionally.

**rev3.2 §3.3, line 117:**
```text
- **Other repositories:** If another repository explicitly establishes `TASK_STATE.md` as its authoritative state file, follow that repository's convention. Do not transfer the BB10/RetroArch exception to other repositories.
```

**Classification:** NEW clarification.
**Effect:** Prevents the BB10 exception from becoming a general override; other repositories remain free to use `TASK_STATE.md`.
**Approval:** Required. Not approved.
**Ambiguity:** "explicitly establishes" is undefined. It is unclear whether a repository with a `TASK_STATE.md` but no written convention qualifies, or whether the file's existence is sufficient.

### D-8 — Do not reload completed material by default

**Original §5.1, lines 149-150:**
```text
- A new session must read `TASK_STATE.md` first. Do not re-explore completed
  phases.
```

**Original §3, line 61:**
```text
- Do not repeatedly read unchanged files.
```

**rev3.2 §3.3, line 119:**
```text
- Do not reload completed investigation reports, source trees, logs, or archives by default. Read them only when the current task depends on their details.
```

**Classification:** NEW — extends the narrower original rules ("do not re-explore completed phases", "do not repeatedly read unchanged files") to whole classes of artifacts.
**Effect:** Completed reports/logs/archives are not loaded unless the task depends on them. Original did not restrict loading reports or archives per se.
**Approval:** Required. Not approved.
**Ambiguity:** "by default" and "depends on their details" are judgement calls with no stated tie-breaker. This rule can also collide with D-11-style tasks that require auditing historical reports — the conflict-resolution clause at L7 applies, but no priority is given.

### D-9 — Context ranges are planning targets, not quotas

**Original §5.2, lines 155-157 (table header only; no interpretation given):**
```text
### 5.2 Context budget

| Task type | Target prompt |
|---|---|
```

**rev3.2 §3.4, lines 123 and 136 (first sentence):**
```text
The following are **planning targets**, not minimum prompt sizes, quotas, or a reason to consume tokens. A smaller prompt is preferable when it contains all required constraints and evidence.
```
```text
Do not interpret the target ranges as a requirement to fill the available context window.
```

**Classification:** NEW clarification.
**Effect:** Forbids treating the ranges as a spending floor. Preserves all original numbers.
**Approval:** Required, but low behavioural risk — it only forbids a misreading.
**Ambiguity:** None substantive. Note that the original 120k-150k compaction trigger (L133) is unchanged and still functions as an action threshold, not a target.

### D-10 — Separate token statistics

**Original:** NOT FOUND.

**rev3.2 §3.4, line 136 (second sentence):**
```text
Where input-token statistics are available, distinguish fresh input, cached input, tool output, and output/reasoning rather than treating them as interchangeable.
```

**Classification:** NEW.
**Effect:** Adds a reporting/analysis distinction for cost work. No original counterpart.
**Approval:** Required, but low behavioural risk (applies only when statistics exist).
**Ambiguity:** No output format or location is specified, so compliance is not objectively checkable.

### D-11 — Respect explicit no-file / no-read / supplied-material-only scope

**Original §6.6, lines 303-305:**
```text
Do not pretend to have inspected unavailable files or executed unrun commands.
Follow the project's existing `need_files` workflow when necessary, requesting
only the minimum required files.
```

**rev3.2 §5.6, line 280:**
```text
Do not pretend to have inspected unavailable files or executed unrun commands. Follow the project's existing `need_files` workflow when necessary, requesting only the minimum required files. If the current task explicitly says not to request files, not to read the repository, or to use only supplied material, respect that restriction and state any resulting limitation.
```

**Classification:** CLARIFIED + EXTENDED. The first two sentences are preserved verbatim; the final sentence is new.
**Effect:** An explicit user restriction now overrides the `need_files` workflow, and the resulting limitation must be stated. Original had no override rule.
**Approval:** Required. Not approved.
**Ambiguity:** "state any resulting limitation" does not say where or in what form. Also unclear whether this rule can override §5.5/§6.5 evidence requirements; L7's conflict rule would force a stop, which may be the intended outcome but is not stated.

### D-12 — Promote VMRP exit fix and directory boundary to `[HARD]`

**Original §5.6 Safety, lines 208-215 (heading has no rule level):**
```text
### 5.6 Safety

- `deploy-136.sh --apply`, BAR installation, and any device write require explicit
  user approval. Default to `--check`.
- Preserve the VMRP exit fix (`br_exit`/`mr_exit` callback); do not revert to
  `exit(0)`/`exit(1)`.
- Do not modify `bb10-mrp/` or `bb10-nanocoat/` from `ra136-adapt/` work; keep the
  adaptation directory self-contained.
```

**rev3.2 §6.9, lines 389-394:**
```text
### 6.9 [HARD] Safety: Preserved BB10/RetroArch-Specific Constraints

- Preserve the VMRP exit fix (`br_exit`/`mr_exit` callback); do not revert to `exit(0)`/`exit(1)`.
- Do not modify `bb10-mrp/` or `bb10-nanocoat/` from `ra136-adapt/` work; keep the adaptation directory self-contained.

These constraints remain in force in addition to the general baseline, Git, and device-operation rules above.
```

**Classification:** STRENGTHENED. The two bullets are verbatim; the change is the `[HARD]` level, which the original §5.6 did not carry, plus the "remain in force" declaration.
**Effect:** Under the new interpretation clause (L7), these constraints can no longer be overridden, weakened or bypassed by ordinary task instructions, and modifying them is a policy revision requiring explicit user approval. Also, the original's third bullet (`deploy-136.sh --apply` / device-write approval) is moved to §6.7 and is separately `[HARD]`; no level is lost.
**Approval:** Required. Not approved.
**Ambiguity:** The original §5.6 bullets were unlabelled but absolute ("Preserve…", "do not revert…", "Do not modify…"). rev3.2 asserts they were always mandatory; the original §6/§7 hierarchy, however, only labelled some rules. Whether the VMRP/directory rules were intended as `[HARD]` or as unclassified absolute rules is a policy decision, not a textual fact. D-12 cannot be derived from the original document alone.

---

## 4. Unapproved new or strengthened rules

### 4.1 Tracked as D-items (still awaiting approval)

| ID | Nature | Why approval is required |
|---|---|---|
| D-3 | Changed L0 default (free-first) | Changes which model OpenCode uses by default; original §4 L0 said paid default |
| D-4 | NEW verification/anti-weakening duty | Adds an affirmative obligation with no original counterpart |
| D-5 | NEW scope-narrowing rule | Changes which workflow steps bind review-only/read-only tasks |
| D-7 | NEW other-repository clause | Adds a rule that did not exist |
| D-8 | NEW no-reload rule | Adds artifact classes to a previously narrow rule |
| D-9 | NEW interpretation of budget | Low risk, but new normative text |
| D-10 | NEW token-accounting rule | Low risk, but new normative text |
| D-11 | NEW restriction-override sentence | Adds an override path that did not exist |
| D-12 | STRENGTHENED rule level | Converts unlabelled absolute rules into non-overridable `[HARD]` policy |

### 4.2 Not tracked by any D-ID (needs a decision of its own)

| Candidate location | Text / change | Classification | Why it needs a decision |
|---|---|---|---|
| §3.6 L150 | "The following context was recorded on **2026-12-08** … Treat these as historical measurements, not current account telemetry." | NEW clarification | Reclassifies the 28%/388k/p90/max/98% figures from live policy context to historical data. The numbers are preserved, but their normative weight changes. Not listed in the D-3…D-12 ledger. |
| §3.6 L153 | Original "Daily dashboard: monthly allowance <= 2.8%/day" → "Daily dashboard **target**: …" | WEAKENED | Adding "target" turns a monitoring threshold into a goal. Small but real softening; not listed in the ledger and not mentioned in any change report. |

### 4.3 For completeness — approved items verified, not reopened

| ID | Verified implementation | Result |
|---|---|---|
| D-1 | L7 interpretation clause: `[HARD]` cannot be overridden by ordinary task instructions; changing a `[HARD]` rule is a policy revision needing explicit approval; conflicts require stopping | PRESENT, consistent with the approval |
| D-2 | L32: no inferred trial start/end date; observable signals (trial reported ended, model not selectable/unavailable/rate-limited); paid fallback; "do not infer expiry merely because dates are unknown" | PRESENT. Note: L32 also contains the D-3 free-first sentence, which is **not** covered by the D-2 approval |
| D-6 | L116 exception bullet | PRESENT; see Gap 1 and Gap 2 in §3 above |

---

## 5. Rules that are only reorganizations or clarifications (no material change)

These do not change OpenCode behaviour; they change location, formatting, or cross-referencing. They still need a single acceptance decision on the restructuring as a whole, but individually they are not policy changes.

| Change | Original | rev3.2 | Nature |
|---|---|---|---|
| Title | `# Cost Optimization Policy` | `# AGENTS.md — Development, Evidence, and Cost-Control Rules` | Cosmetic; scope now stated as broader |
| Purpose line | L524-525 final objective | L3 blockquote | Verbatim relocation |
| Section mapping note | none | L5 | Navigational aid only |
| §3 split | §3 token efficiency + "For large source files" | §3.1, §3.2 | Split, text verbatim |
| §5.4 relocation | §5.4 | §1.2 | Moved next to §1.1 default model; content handled as D-2/D-3/D-4 |
| §5.6 relocation | §5.6 | §6.7 (device/git safety) + §6.9 (VMRP/dirs) | Split; §6.9 level change is D-12 |
| §6 → §5, §7 → §6, §8 → §7, §9 → §8 | — | — | Renumbering only; all rule text and labels preserved |
| §1 heading / agent-role intro | "Model Usage", "Follow these model allocation rules" | "Model and Agent Selection", "Use the following agent roles" | Terminology clarified; Architect now cross-refs §4.4 |
| §1.1 heading | none | "1.1 Default model" | Structural |
| §2 step headings | numbered list items | `###` subsections | Structural |
| §6.1 cross-reference | none | "The evidence requirements in §5.5 apply." | Cross-ref to identical rule |
| §6.5 result-label intro | "Use:" | "Use these result labels:" | Cosmetic |
| §6.7 safety declaration | "The existing Section 5.6 rules remain in force" | "The following safety rules remain in force (corresponding to the source document's §5.6 Safety rules)" | Cross-ref reworded; content identical |
| §5.4 prohibited loop | plain paragraph | blockquote | Cosmetic |
| Quotation marks / hyphens | straight quotes in places | curly quotes ("save sessions", "use fewer tokens", etc.) | Cosmetic; no semantic effect |
| Internal cross-references | various | §1.1, §1.2, §4.4, §5.5, §5.6, §6.5, §6.7, §6.9, §7 | All targets exist; references resolve |

Verification support: a spot-check of 35 original tokens (model IDs, `200k context`, `ZDR`, `GPT-6 Luna`, `GLM 5.4`, `Big Pickle`, `Seaglass`, `30 days`, all budget ranges, `388k`/`728k`/`850k`/`98%`/`28%`/`2.8%/day`/`3.5%`/`20-30%`/`30-40%`/`45-50%`, `deploy-136.sh` flags, `br_exit`/`mr_exit`/`exit(0)`/`exit(1)`, `need_files`, `NOT VERIFIED`, `REGRESSION VERIFIED`, `build_cycle.sh`) found all of them present in rev3.2. No original rule was removed.

---

## 6. Missing source evidence and unresolved questions

### 6.1 Documents that could not be located (reported as NOT FOUND, not reconstructed)

| Expected artifact | Status |
|---|---|
| rev2 independent review report | **NOT FOUND** in the workspace; only `AGENTS-coverage-review-rev2.md` exists |
| rev3 independent review report | **NOT FOUND** in the workspace; only `AGENTS-coverage-review-rev3.md` exists |
| rev3 targeted audit report expected by `AGENTS-coverage-review-rev3.md` §5 | **NOT FOUND** |
| Written user-approval record for D-1 and D-2 | **NOT FOUND**; approval is asserted only by the current task brief |
| Written user-approval record for D-3…D-5, D-7…D-12 | **None exists**; the rev3 ledger explicitly says inclusion ≠ approval |
| Change report for rev3.2 | **NOT FOUND**; rev3.2 differs from rev3.1 by one line with no accompanying report |

### 6.2 Unresolved questions

1. **rev3.2 L115 vs rev3.1 L115.** rev3.1 required handoff material to be "explicitly designated by the task". rev3.2 allows "applicable under the repository's established convention". Which wording does the user want? rev3.1's own change report argued that only the stricter form prevents `TASK_STATE.md` from becoming a de facto handoff in BB10. The BB10 exception bullet (L116) still governs substantively, so this is a clarity question, not a proven contradiction.
2. **D-6 "modified" vs "delete, overwrite, or automatically migrate".** Does the approved intent include in-place modification of `TASK_STATE.md`? The current text leaves that uncovered.
3. **D-3 approval boundary.** L32 mixes the approved D-2 trigger with the unapproved D-3 free-first rule in one paragraph. Does the D-2 approval extend to the sentence beginning "During the trial, try the free model first…"? Per the ledger it should not, but the paragraph is not separable as approved text.
4. **D-12 factual basis.** The original §5.6 was unlabelled. The claim that these constraints "remain in force" at `[HARD]` level is a policy decision, not an inference from the original. Is the user asserting they were always intended as mandatory?
5. **Unlisted §3.6 changes.** L150 (historical reframing) and L153 ("target") are not in the D-ledger. Are they accepted implicitly as part of the restructuring, or do they need explicit approval?
6. **D-5 coverage.** Does a review-only task remain bound by §5 (evidence-driven debugging) and §6.2/§6.6, or only by §6.5 and §7 as L45 states?
7. **D-4 evidence standard.** What counts as "verify current provider terms/settings"? No artifact, owner or format is specified.
8. **D-9/D-10 enforceability.** Neither rule produces an observable output, so compliance cannot be checked from the document alone.

### 6.3 Constraints observed during this inventory

- Baseline used: workspace `AGENTS.md` (525 lines). `git show HEAD:AGENTS.md` was **not** used and **not** consulted.
- No source code, binary, build output, device log or unrelated document was read.
- No file was modified; the report is the only file created.
- No build, deploy, install, device access, commit or push was performed.

---

## 7. Decisions the user must make

Grouped by decision type. No recommendation to approve anything is made here.

**A. Approve, reject, or modify the nine unapproved D-items**

1. **D-3** — Adopt free-model-first L0 routing during the trial, replacing "Use the default DeepSeek model", with paid fallback.
2. **D-4** — Add the provider-terms verification and anti-weakening paragraph.
3. **D-5** — Add the narrow-task-scope rule at §2 and §2.5.
4. **D-7** — Add the other-repositories `TASK_STATE.md` clause.
5. **D-8** — Add the "do not reload completed reports/source trees/logs/archives" rule.
6. **D-9** — Adopt "planning targets, not quotas" framing.
7. **D-10** — Adopt the fresh/cached/tool/output token distinction.
8. **D-11** — Adopt the explicit no-file-request / no-read / supplied-material-only override sentence.
9. **D-12** — Promote the VMRP exit fix and `bb10-mrp/`/`bb10-nanocoat/` boundary to `[HARD]`.

**B. Decide on changes that have no D-ID**

10. **§3.6 L150** — Accept or reject the "historical measurements, not current account telemetry" reframing.
11. **§3.6 L153** — Accept the softened "Daily dashboard **target**", or restore the original "Daily dashboard:".

**C. Resolve approved-item wording**

12. **L115** — Keep rev3.2 wording, or restore rev3.1's "explicitly designated by the task".
13. **L116** — Confirm whether "delete, overwrite, or automatically migrate" fully covers the approved "must not be automatically modified" intent.

**D. Accept the restructuring as a whole**

14. Accept or reject the section renumbering and relocation listed in §5 (title, purpose, §3 split, §5.4→§1.2, §5.6→§6.7/§6.9, §6→§5 … §9→§8). No rule text is lost, but all external references to old section numbers will change.

**E. No action required unless a contradiction is found**

15. **D-1, D-2, D-6** — implementations verified present. The only findings are the D-6 wording gaps in items 13 and the L115 clarity issue in item 12; neither contradicts the approved decisions.
