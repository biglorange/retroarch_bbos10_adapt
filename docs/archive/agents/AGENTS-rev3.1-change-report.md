# AGENTS.md candidate rev3.1 — Change Report

Base: `AGENTS-candidate-rev3.md` (469 lines)
Result: `AGENTS-candidate-rev3.1.md` (469 lines)

Scope: single-line wording clarification in §3.3, implementing the user-approved D-6 decision.
No other policy, structure, numbering, or wording was changed.

## 1. Location

- Section: §3.3 "Session lifecycle and state handoff"
- Line number in `AGENTS-candidate-rev3.md`: **115**
- Line number in `AGENTS-candidate-rev3.1.md`: **115**
- Only line changed in the whole document: **115**

## 2. Exact old wording (rev3, line 115)

```text
- A new session must read the current project state first and the task/session handoff if one exists. Do not re-explore completed phases.
```

## 3. Exact new wording (rev3.1, line 115)

```text
- A new session must read the current project state first, then any handoff material explicitly designated by the task, such as `SESSION-BOOTSTRAP.md` or another file named for that purpose. Do not re-explore completed phases.
```

## 4. Rationale (as authorized)

The generic phrase `task/session handoff if one exists` was ambiguous: read alongside the
BB10/RetroArch exception bullet, it could be taken to mean that an existing `TASK_STATE.md`
is the default handoff file for this repository.

The clarified rule states that handoff material must be **explicitly designated by the
task**, and names `SESSION-BOOTSTRAP.md` only as an example of such material. It therefore
does not establish `TASK_STATE.md` as a default handoff, and it does not change the generic
rule for other repositories.

Preserved distinctions (unchanged bullets, lines 116-117):

| Document | Role | Source |
|---|---|---|
| `PROJECT-STATE.md` | Sole authoritative project state for BB10/RetroArch | rev3 line 116 (unchanged) |
| `SESSION-BOOTSTRAP.md` | Optional temporary handoff | rev3 line 116 (unchanged) |
| `TASK_STATE.md` | Non-authoritative; read-only reference only when a task specifically depends on it; never auto-deleted/overwritten/migrated | rev3 line 116 (unchanged) |
| `TASK_STATE.md` in other repositories | Retains that repository's own established convention | rev3 line 117 (unchanged) |

## 5. `diff --stat`

```text
 AGENTS-candidate-rev3.md => AGENTS-candidate-rev3.1.md | 2 +-
 1 file changed, 1 insertion(+), 1 deletion(-)
```

Unified diff (context suppressed to show extent):

```diff
@@ -115 +115 @@ Optimize context and token consumption without sacrificing correctness.
-- A new session must read the current project state first and the task/session handoff if one exists. Do not re-explore completed phases.
+- A new session must read the current project state first, then any handoff material explicitly designated by the task, such as `SESSION-BOOTSTRAP.md` or another file named for that purpose. Do not re-explore completed phases.
```

## 6. Confirmation that no other content changed

Verified mechanically:

- `sed -n '1,114p'` of both files: **identical**.
- `sed -n '116,$p'` of both files: **identical**.
- Total line count: **469** in both files.
- `diff --stat`: 1 insertion, 1 deletion, in 1 file — i.e. exactly one line replaced.

Therefore the following are unchanged: all section numbering and headings, all policy labels
(`[HARD]`, `[REQUIRED]`, `[RECOMMENDED]`), all other tables and bullets, §3.3 exceptions for
the BB10/RetroArch repository and other repositories, §3.4 state-document table, §4-§9, and
all Markdown structure.

## 7. Confirmation that official/project files were not touched

- Original workspace `AGENTS.md`: **not modified**. Its last modification time remains
  `2026-12-09 14:53:58`, i.e. before this task; the existing `M AGENTS.md` entry in
  `git status` is pre-existing working-tree state, not produced by this task.
- `TASK_STATE.md`: **not modified, not deleted, not renamed, not migrated**
  (last modified `2026-12-10 09:41:41`, before this task). It was not read or written.
- `PROJECT-STATE.md`: **not modified** (last modified `2026-12-10 10:34:41`, before this task).
- `SESSION-BOOTSTRAP.md`: does not exist in the workspace; none was created.
- Any other project file, source tree, build output, log, or device state: **not modified**.
- No build, deploy, install, commit, push, or device interaction was performed.

## 8. Operation status

- `AGENTS-candidate-rev3.md`: unchanged (read-only baseline).
- `AGENTS-candidate-rev3.1.md`: created, single-line clarification applied.
- `AGENTS-rev3.1-change-report.md`: created (this file).
- No official file was replaced; no commit or push was made.
