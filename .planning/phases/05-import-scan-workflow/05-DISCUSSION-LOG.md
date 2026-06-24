# Phase 5: Import-Scan Workflow - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-06-23
**Phase:** 5-Import-Scan Workflow
**Areas discussed:** Command naming, Failure policy, Combined summary, README positioning

---

## Command Naming

| Option | Description | Selected |
|--------|-------------|----------|
| Flat command: `spcs import-and-scan` | Top-level command matching REQUIREMENTS wording | ✓ |
| Nested group: `spcs workflow import-scan` | Typer sub-app for future workflow combos | |
| Action verb: `spcs refresh <csv>` | Shorter but less explicit about CSV requirement | |
| Required positional CSV path | Same as `import students` | ✓ |
| Optional `--file` flag | Could enable scan-only if omitted | |
| Keep individual commands unchanged | `import students` + `scan documents` stay first-class | ✓ |
| Mark individual commands deprecated | Help text deprecation | |
| Shared workflow service | New service module for Phase 6 API reuse | ✓ |
| CLI-only inline chaining | Extract to service later | |

**User's choice:** Flat `spcs import-and-scan <csv>`, required positional CSV, keep separate commands, shared workflow service.
**Notes:** User selected recommended options for all four questions in this area.

---

## Failure Policy

| Option | Description | Selected |
|--------|-------------|----------|
| Skip scan on import failure | Exit 1 immediately; don't run scan | ✓ |
| Run scan anyway | Link files against potentially stale roster | |
| Import stays committed on scan fail | Show both summaries; no rollback | ✓ |
| Attempt rollback import | Not supported today; out of scope | |
| Exit 1 if import OR scan fails | Matches individual command behavior | ✓ |
| Exit 1 only on import failure | Scan failure as warning | |
| Missing-file warning non-blocking | Show warning, continue to scan, exit 0 if scan OK | ✓ |
| Missing-file warning blocking | Exit 1, skip scan | |

**User's choice:** Skip scan on import failure; import committed if scan fails; exit 1 on either failure; warnings non-blocking.
**Notes:** Aligns with existing transactional boundaries — no new rollback capability.

---

## Combined Summary

| Option | Description | Selected |
|--------|-------------|----------|
| Two sequential tables | Reuse `_render_summary` + `_render_scan_summary` | ✓ |
| One unified "Refresh Summary" table | All metrics in single table | |
| Header banner + two tables | Labeled Import/Scan sections | |
| Show both Import and Scan run IDs | No new workflow run ID | ✓ |
| New workflow run ID | Would need schema changes | |
| Import fail: show import summary, omit scan | Scan section not rendered | ✓ |
| Import fail: suppress all output | | |
| Scan fail: show import summary + scan error | Admin sees import succeeded | ✓ |
| Scan fail: error only | Hide successful import summary | |

**User's choice:** Two sequential tables, both run IDs, import summary on failure (no scan section), both summaries on scan failure.
**Notes:** Output should mirror running the two commands sequentially for idempotency verification.

---

## README Positioning

| Option | Description | Selected |
|--------|-------------|----------|
| Combo as recommended primary path | ROADMAP success criterion 4 | ✓ |
| Combo as optional shortcut | Keep 3-step as primary | |
| Advanced subsection for individual commands | Step-by-step import/scan for partial ops | ✓ |
| Brief inline notes only | "Or run separately" | |
| Remove individual command docs | | |
| Report commands as step 2 after combo | Refresh → check completeness | ✓ |
| Keep report as step 3 unchanged | | |
| Full docker compose exec example | Template CSV path pattern | ✓ |
| Generic placeholder path only | | |

**User's choice:** Combo primary, individual commands in Advanced section, reports as step 2, full copy-paste example.
**Notes:** Typical admin session: import-and-scan → report roster/student.

---

## Claude's Discretion

No "you decide" selections — user chose concrete options for all questions.

## Deferred Ideas

None — discussion stayed within phase scope.
