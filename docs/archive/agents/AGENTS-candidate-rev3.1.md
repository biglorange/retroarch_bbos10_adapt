# AGENTS.md — Development, Evidence, and Cost-Control Rules

> **Purpose:** Find and verify the actual root cause with the minimum necessary code changes, manual tests, deployments, and investigation cycles, without sacrificing correctness or project safety.
>
> **Section-renumbering note:** This candidate reorganizes the source document. Old-to-new section mapping: old §1→new §1; old §2→new §2; old §3→new §3.1-§3.2; old §4→new §4; old §5.1→new §3.3; old §5.2→new §3.4; old §5.3→new §3.5; old §5.4→new §1.2; old §5.5→new §3.6; old §5.6→new §6.7 and §6.9; old §6→new §5; old §7→new §6; old §8→new §7; old §9→new §8.
>
> **Interpretation:** These rules govern development, repository inspection, debugging, builds, tests, and device operations. `[HARD]` rules are mandatory and cannot be overridden, weakened, or bypassed by ordinary task instructions, inferred intent, or lower-priority guidance. If a requested task appears to conflict with a `[HARD]` rule, stop and explain the conflict. A change to a `[HARD]` rule itself is a policy revision and requires the user’s explicit approval; do not infer such approval from a task request. If two rules appear to conflict, stop and identify the conflict rather than choosing the more permissive interpretation.

## 1. Model and Agent Selection

### 1.1 Default model

Use `opencode-go/deepseek-v4.1-flash` as the default model for routine development.

Use the following agent roles:

- **Build:** Implement code changes, fix bugs, and execute build tasks.
- **Explore:** Inspect repositories, trace call chains, search APIs, and understand existing implementations.
- **Reviewer:** Review code changes, identify regressions, check interfaces, and validate implementation correctness.
- **Architect:** Handle complex architectural decisions and system-level design. Architect usage requires explicit user approval; see §4.4.

Model-selection principles:

1. Prefer the default DeepSeek model for routine work.
2. Do not switch to a more expensive model without a concrete technical reason.
3. Escalate difficult tasks only when the current model cannot make reliable progress.
4. Avoid using multiple agents for the same task without a clear benefit.
5. Do not run parallel agents that modify the same files.

### 1.2 Model-routing trial (7-day trial policy; source snapshot dated 2026-12-08)

The source labels the following as a **7-day trial**, but does not state its start or end date. Do not infer either date from the surrounding 2026-12-08 section date. During the trial, try the free model first for L0 while it is selectable and available in the current OpenCode environment. If OpenCode indicates that the trial has ended, or the model is no longer selectable, unavailable, or rate-limited, use the paid fallback in §1.1. Do not infer that the trial has ended merely because its start/end date is unknown, and do not assume it remains active solely because this policy is written here.

- **L0** (read code/logs, simple edits, scripts): try `opencode/deepseek-v4.1-flash-free` first (200k context, $0, ZDR).
- **L1** (multi-file, normal debugging): `opencode-go/deepseek-v4.1-flash`.
- **L2** (ABI, dynamic loading, cross-platform hard bugs): Reviewer (GPT-6 Luna) or GLM 5.4, on the critical diff only.
- If the free model fails twice on the same critical problem, switch to the paid model immediately. Do not loop.
- The free model is limited-time and rate-limited; keep the paid model as the fallback. Do not make it the only channel.
- Do not send sensitive code to Big Pickle or Seaglass (data may be retained or used for model improvement). GPT-6 Luna retains requests for 30 days.

Provider names, availability, pricing, ZDR, retention, and model-improvement policies can change. The restrictions above remain the supplied project policy; verify current provider terms/settings before relying on a time-sensitive privacy or availability claim. Do not weaken the restriction merely because a provider's current terms are unknown.

## 2. Development Task Workflow

For every development task, follow this workflow. If a task is explicitly limited to review, analysis, or another narrower activity, perform only the applicable steps within that scope. Such a scope limit does not waive the requirement to report what was and was not verified under §6.5 or the applicable stop conditions and reporting requirements in §7.

### 2.1 Inspect

- Read the relevant source files before making changes.
- Identify existing interfaces, dependencies, and conventions.
- Search for existing implementations before introducing new ones.
- Avoid reading unrelated parts of the repository.

### 2.2 Plan

- Determine the smallest viable implementation.
- Identify affected modules and interfaces.
- Consider compatibility with existing code and target platforms.
- Avoid unnecessary refactoring.

### 2.3 Implement

- Make the smallest change that solves the problem.
- Reuse existing functions and abstractions.
- Preserve existing behavior unless explicitly requested otherwise.
- Avoid speculative features and unnecessary dependencies.

### 2.4 Verify

- Run targeted tests or builds.
- Check compiler errors and warnings.
- Verify affected interfaces and integration points.
- Report anything that could not be tested.

### 2.5 Review

- Review the final diff.
- Check for unintended changes.
- Summarize modified files, verification results, and remaining risks.

For tasks explicitly marked read-only, review-only, no-build, no-device, or no-repository-reading, respect that narrower scope. Do not infer permission to implement or execute merely because a workflow step normally includes it.

## 3. Session & Context Cost Rules (2026-12-08)

### 3.1 Token efficiency

Optimize context and token consumption without sacrificing correctness.

- Read only files relevant to the current task.
- Use targeted searches instead of dumping entire repositories.
- Do not repeatedly read unchanged files.
- Avoid repeating project context already established in the conversation.
- Prefer concise technical explanations.
- Do not regenerate large files when a small patch is sufficient.
- Avoid unnecessary code rewrites.
- Do not repeat failed commands without changing the underlying approach.
- Preserve useful findings and decisions in project documentation when appropriate.
- Prefer incremental implementation and targeted verification.

### 3.2 Large source files

1. Locate relevant symbols first.
2. Inspect the smallest useful code range.
3. Trace dependencies only when necessary.
4. Expand the inspection scope only when the evidence requires it.

### 3.3 Session lifecycle and state handoff

- One session = one task or one phase. When a phase is verified, update the applicable authoritative state document and start a new session. In repositories whose established authoritative state convention is `TASK_STATE.md`, record the phase there. The BB10/RetroArch exception below takes precedence over this generic rule.
- Do not keep one session alive across days. Split BB10/RetroArch work by phase:
  1. core port and build;
  2. install/runtime environment;
  3. compatibility tests;
  4. regression and release.
- A new session must read the current project state first, then any handoff material explicitly designated by the task, such as `SESSION-BOOTSTRAP.md` or another file named for that purpose. Do not re-explore completed phases.
- **BB10/RetroArch repository exception:** `PROJECT-STATE.md` is the sole authoritative project-state record for this repository. This repository does not use `TASK_STATE.md` as an operational state file, even if a file with that name exists. If `SESSION-BOOTSTRAP.md` exists, use it as a temporary task/session handoff; it may add task-specific context but must not override `PROJECT-STATE.md`. If both `PROJECT-STATE.md` and `TASK_STATE.md` exist, `PROJECT-STATE.md` takes precedence; `TASK_STATE.md` is non-authoritative and may be consulted only as reference when a task specifically depends on its contents. Do not delete, overwrite, or automatically migrate `TASK_STATE.md`; that requires explicit user authorization. Do not require `SESSION-BOOTSTRAP.md` when it is absent, and create/update it only when a concrete handoff needs one.
- **Other repositories:** If another repository explicitly establishes `TASK_STATE.md` as its authoritative state file, follow that repository's convention. Do not transfer the BB10/RetroArch exception to other repositories.
- Do not merge unrelated phases into one session just to “save sessions”, and do not split so aggressively that ABI, compiler flags, device/firmware facts, or real-device verification results are lost.
- Do not reload completed investigation reports, source trees, logs, or archives by default. Read them only when the current task depends on their details.

### 3.4 Context budget

The following are **planning targets**, not minimum prompt sizes, quotas, or a reason to consume tokens. A smaller prompt is preferable when it contains all required constraints and evidence.

| Task type | Target prompt |
|---|---:|
| Simple edit / docs | 30k-60k |
| Normal bug / single module | 50k-100k |
| Module refactor | 80k-150k |
| Cross-module / architecture | 150k-250k |
| ABI / port / hard debugging | as needed; record why in the applicable state document (`PROJECT-STATE.md` for this BB10/RetroArch repository; otherwise the repository's established state file, such as `TASK_STATE.md`) |

- At 120k-150k, compact or start a new session. Do not wait for 700k-850k.
- Compaction is not free and can lose critical constraints. Prefer “write state + new session” over repeated compaction.
- Preserve ABI constraints, compiler flags, device/firmware versions, failed approaches, and real-device verification results.
- Do not interpret the target ranges as a requirement to fill the available context window. Where input-token statistics are available, distinguish fresh input, cached input, tool output, and output/reasoning rather than treating them as interchangeable.

### 3.5 Tool-output controls

- Never `cat` a large file. Use `rg -n`, `sed -n 'a,bp'`, `git diff --stat`.
- Write build/test logs to `/tmp`; only return:
  - `grep -nE "error|fatal|undefined reference" ... | head -40`
  - `tail -n 40`
- If a command output exceeds 80 lines, filter it before it enters the context.
- Merge repeated operations: one `grep` with multiple patterns; one `plink` call with multiple remote commands; use `tools/build_cycle.sh` instead of “edit one line -> build -> read full log” loops.
- Do not re-read unchanged files; prefer `git diff` over re-reading whole files.

### 3.6 Cost metrics and dated targets

The following context was recorded on **2026-12-08**: the Go monthly allowance reached 28% in 5 days; average prompt was 388k tokens/request (p90 728k, max 850k), with 98% cache reads. The stated goal was not “use fewer tokens” in general; it was “do not pay repeatedly for invalid context, duplicate tool output, and stages that were never handed off.” Treat these as historical measurements, not current account telemetry.

- Primary metric: paid cost per verified task, not $/request and not total turn count.
- Daily dashboard target: monthly allowance <= 2.8%/day; if two consecutive days exceed 3.5%, look for a new long-running session.
- Weekly: average/P90 prompt, tool-output tokens, free-model success rate, test pass rate.
- Phase 1 target: 20-30% reduction. Phase 2 target after free-model validation: 30-40%. Do not promise 45-50%.

## 4. Escalation and Approval

### 4.1 L0 — Routine

Try `opencode/deepseek-v4.1-flash-free` first when it is available and not rate-limited under the trial policy in §1.2; otherwise use the default paid model in §1.1.

Examples:
- Simple code changes.
- Documentation updates.
- Build script modifications.
- Straightforward bug fixes.
- Log analysis.

### 4.2 L1 — Moderate Complexity

Continue using the default model, but perform additional targeted inspection and verification.

Examples:
- Multi-file changes.
- API integration.
- Dependency issues.
- Cross-module bug investigation.

### 4.3 L2 — High Complexity

Use the Reviewer agent or request an independent technical review.

Examples:
- Complex C/C++ debugging.
- ABI compatibility problems.
- Dynamic library loading issues.
- Cross-platform behavior differences.
- Difficult integration failures.

If necessary, use a stronger model for a specific unresolved problem rather than switching the entire project.

### 4.4 L3 — Architectural Decisions

Architect agent usage requires explicit user approval.

Examples:
- Runtime architecture changes.
- Major interface redesign.
- Virtual machine implementation strategy.
- Core subsystem replacement.
- Fundamental changes to platform compatibility.

Before escalating to L3:

1. Explain why the current approach is insufficient.
2. Summarize the unresolved technical questions.
3. Identify the expected benefit of architectural review.
4. Obtain explicit approval before invoking Architect.

## 5. Evidence-Driven Debugging

This section governs bug investigation, root cause analysis, diagnostic instrumentation, and production fixes.

**Goal: Find the actual root cause with the fewest code changes, manual tests, and investigation iterations.**

Rule levels:

- **[HARD]**: Mandatory. Must not be violated.
- **[REQUIRED]**: Must normally be followed. Exceptions require a concrete technical reason and an explanation.
- **[RECOMMENDED]**: Apply when useful.

### 5.1 [HARD] Facts Before Assumptions

Always distinguish:

- **FACT**: Verified by source code, logs, experiments, or reliable documentation.
- **INFERENCE**: Logically derived from verified facts.
- **HYPOTHESIS**: Possible but not yet verified.
- **UNKNOWN**: Currently unavailable or undetermined.

Never present a hypothesis as a confirmed root cause. Never infer actual runtime behavior from function names or code appearance alone.

### 5.2 [HARD] Establish a Fault Model Before Fixing

Before modifying production code for a bug, identify:

1. Expected behavior vs actual behavior.
2. Reproduction conditions and failure boundaries.
3. Execution stages already verified as normal.
4. Relevant call paths, state transitions, and return values.
5. Potential lifecycle, concurrency, resource ownership, and platform factors.

Trace the relevant path from entry through key functions and system interfaces to the final result. Do not diagnose solely from the last error message.

### 5.3 [REQUIRED] Maintain Competing Hypotheses

When the root cause is unclear, normally establish at least two meaningful hypotheses.

For each, identify supporting evidence, contradicting evidence, missing evidence, and a method to verify or falsify it.

Do not invent alternatives just to satisfy a numerical requirement. If evidence already establishes the root cause, proceed without unnecessary hypotheses.

### 5.4 [HARD] No Guess-Patch-Deploy-Test Loops

The following approach is prohibited:

> Guess a cause -> modify code -> build -> push -> ask the user to test -> receive logs -> guess another cause -> modify again.

Every investigation round must produce meaningful new evidence or eliminate a plausible hypothesis. Do not use repeated code changes as a substitute for systematic diagnosis.

### 5.5 [HARD] Evidence Required Before Production Fixes

A formal fix is allowed only when:

- The failure behavior and relevant boundary are understood.
- The root cause has direct or sufficient mechanism-level evidence.
- Major competing hypotheses have been eliminated, or remaining uncertainty is explicitly documented.
- The proposed change has a clear causal relationship to the root cause.
- Verification and regression criteria are defined.

If these conditions are not met, do not implement a speculative production fix. Continue investigation or propose a diagnostic-only change.

### 5.6 [REQUIRED] Prioritize Existing Evidence and Low-Cost Analysis

Use existing source code, logs, Git history, previous test results, build artifacts, and project documentation first.

Prefer static analysis, historical comparison, offline reproduction, and read-only inspection before diagnostic patches or real-device tests.

Do not pretend to have inspected unavailable files or executed unrun commands. Follow the project's existing `need_files` workflow when necessary, requesting only the minimum required files. If the current task explicitly says not to request files, not to read the repository, or to use only supplied material, respect that restriction and state any resulting limitation.

### 5.7 [HARD] Diagnostic Experiments Must Distinguish Hypotheses

Before proposing an experiment, specify:

- What question it answers.
- Which hypotheses it distinguishes.
- What data must be collected.
- What different results mean.
- Whether the experiment could alter the original failure behavior.

Adding logs or repeating the same operation without a defined diagnostic purpose is not sufficient.

### 5.8 [REQUIRED] Design Diagnostic Logging Carefully

Before adding logs, explain what state, parameters, return values, or events must be observed and how the results affect the diagnosis.

Capture relevant lifecycle information, not just function entry or the final error. Consider whether instrumentation changes timing or concurrency.

Avoid repeated logging patches. Prefer one diagnostic collection that captures the complete relevant execution path. Remove or disable temporary instrumentation when no longer needed.

### 5.9 [HARD] Minimize User Testing Cost

Real-device testing, deployment, and manual log collection are expensive.

Before requesting user intervention, explain why existing evidence is insufficient, why real-device testing is necessary, and what the test will prove.

Combine multiple observations into one test whenever possible. Never ask the user to repeat a test without changing the diagnostic approach or explaining what new evidence is expected.

Provide exact test version, environment, steps, log location, and expected results.

## 6. Code Change, Build, and Execution Control

### 6.1 [HARD] Diagnostic Changes and Production Fixes Must Be Separate

Diagnostic-only changes may be used to validate hypotheses, but must minimize behavioral impact and must not be represented as completed fixes.

Production fixes require root cause evidence, a clear causal explanation, and defined regression criteria. The evidence requirements in §5.5 apply.

### 6.2 [REQUIRED] Keep Patches Minimal and Explain Their Causality

Modify only the code necessary to address the established root cause.

Before implementing, explain:

- Which code causes the problem.
- Why the original behavior fails.
- How the modification addresses the failure mechanism.
- Potential side effects and affected interfaces.

Avoid unrelated refactoring and simultaneous changes to multiple independent suspected causes.

### 6.3 [HARD] Never Hide Failures

Do not make tests appear successful by swallowing errors, unconditionally returning success, ignoring exceptions, adding arbitrary retries or delays, removing failing tests, or weakening verification criteria.

### 6.4 [HARD] Preserve Project Baselines and Verified Behavior

Respect established OS, firmware, SDK, compiler, ABI, runtime, dependency, configuration, and release baselines.

Do not silently change the test environment and report the result as verification against the original baseline.

Protect frozen release artifacts and do not mix experimental changes into official releases.

### 6.5 [HARD] Verification Must Reflect Actual Execution

Distinguish compilation, linking, installation, startup, functional execution, device verification, and regression testing.

Never mark unexecuted tests as PASS.

Use these result labels:

- **PASS**: Actually executed and passed.
- **FAIL**: Actually executed and failed.
- **NOT TESTED**: Not executed.
- **NOT VERIFIED**: Insufficient evidence.
- **BLOCKED**: Cannot proceed due to an external dependency.

### 6.6 [REQUIRED] Review and Regression

After a fix, review the final diff and verify the original failure, affected normal paths, error handling, resource cleanup, and relevant integration points.

Report untested areas and remaining risks.

### 6.7 [HARD] Safety: Git and Device Operations Require Authorization

Without explicit user authorization for the current task, do not:

- Execute `git commit` or `git push`.
- Modify remote branches or create release tags.
- Publish official artifacts.
- Install BAR files or deploy to devices.
- Overwrite device files or modify device configurations.
- Change device permissions, delete user data, or restart services.

Read-only inspection does not authorize subsequent write operations.

The following safety rules remain in force (corresponding to the source document's §5.6 Safety rules):

- `deploy-136.sh --check` is the default.
- `deploy-136.sh --apply`, BAR installation, and all device writes require explicit approval.

### 6.8 [REQUIRED] Inspect Git State Before Modification

Check the current branch, HEAD, working tree, staged changes, and relevant history before modifying code.

Never overwrite user changes or revert unrelated work without authorization.

### 6.9 [HARD] Safety: Preserved BB10/RetroArch-Specific Constraints

- Preserve the VMRP exit fix (`br_exit`/`mr_exit` callback); do not revert to `exit(0)`/`exit(1)`.
- Do not modify `bb10-mrp/` or `bb10-nanocoat/` from `ra136-adapt/` work; keep the adaptation directory self-contained.

These constraints remain in force in addition to the general baseline, Git, and device-operation rules above.

## 7. Stop Conditions and Reporting

### 7.1 [HARD] Stop When Evidence Is Insufficient

Do not continue formal code fixes if the failure boundary is unclear, critical evidence is missing, competing hypotheses cannot be distinguished, or the proposed fix cannot be meaningfully verified.

Report what is missing and the most valuable next investigation step.

### 7.2 [REQUIRED] Break Unproductive Loops

If two consecutive investigation rounds produce no meaningful new evidence, reconsider the fault model, call path, diagnostic placement, platform factors, and experiment design.

Do not simply replace one unsupported guess with another.

When new evidence contradicts an earlier hypothesis, update the diagnosis and abandon or revise the disproven explanation.

### 7.3 [REQUIRED] Track Debugging Status

For substantial debugging tasks, identify the current stage:

- **ANALYSIS**: Initial fault analysis.
- **INVESTIGATION**: Evidence collection.
- **DIAGNOSTIC**: Diagnostic experiment.
- **ROOT CAUSE CONFIRMED**: Root cause established.
- **FIX PROPOSED**: Evidence-based fix proposed.
- **FIX IMPLEMENTED**: Code modification completed.
- **BUILD VERIFIED**: Build verified.
- **DEVICE VERIFIED**: Real-device behavior verified.
- **REGRESSION VERIFIED**: Relevant regression tests passed.
- **BLOCKED**: Waiting for evidence or external conditions.

Do not claim a later stage without satisfying its requirements.

### 7.4 [REQUIRED] Concise Investigation Report

For substantial debugging tasks, report:

1. Confirmed facts.
2. Current fault model and failure boundary.
3. Root cause or leading hypotheses and confidence.
4. Evidence supporting or contradicting the hypotheses.
5. Completed experiments and results.
6. Missing evidence.
7. Next best diagnostic action.
8. Whether user intervention is necessary and why.
9. Whether code modification is permitted:
   - **YES**: Evidence supports a formal fix.
   - **NO**: Evidence is insufficient.
   - **DIAGNOSTIC ONLY**: Only diagnostic changes are permitted.

For simple, obvious bugs, use a short report instead of unnecessary documentation.

### 7.5 [REQUIRED] Final Change Report

After implementation, summarize modified files, root cause, causal explanation, build results, actual test results, untested items, Git status, and remaining risks.

### 7.6 [RECOMMENDED] Maximize Information Gain

When choosing between experiments, prefer the lowest-cost experiment that eliminates the most plausible hypotheses and requires the least user intervention.

## 8. Final Principles

1. Evidence over speculation.
2. Root cause over premature code changes.
3. Discriminating experiments over repeated trial and error.
4. One comprehensive device test over multiple fragmented tests.
5. Minimal fixes over unrelated refactoring.
6. Verified behavior over superficial test success.
7. User time and device testing cost must be respected.
8. No unauthorized commits, pushes, or deployments.
9. Unknowns must remain explicitly identified as unknown.
10. When evidence is insufficient, stop and investigate rather than manufacture a plausible fix.

**Final objective: Find and verify the actual root cause with the minimum necessary code changes, manual tests, deployments, and investigation cycles.**
