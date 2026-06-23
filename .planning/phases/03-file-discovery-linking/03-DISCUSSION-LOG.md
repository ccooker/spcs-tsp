# Phase 3: File Discovery & Linking - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-06-22
**Phase:** 3-File Discovery & Linking
**Areas discussed:** Duplicate file conflicts, Stale link behavior, Orphan reporting, Filename edge cases

---

## Duplicate File Conflicts

| Option | Description | Selected |
|--------|-------------|----------|
| Prefer exact canonical name | e.g. AC001234.pdf wins over AC001234 (1).pdf; log warning for extras | ✓ |
| Prefer newest file | Link file with most recent mtime; log warning | |
| Fail the scan | Treat duplicates as errors blocking link for that student+type | |
| You decide | Planner picks sensible default | |

**User's choice:** Prefer exact canonical name
**Notes:** Conflict notifications via audit_log only (not CLI). Same exact-canonical rule applies to Picture folder despite recursive nesting.

### Conflict notification

| Option | Description | Selected |
|--------|-------------|----------|
| CLI warning + log entry | Count in summary + list each conflict | |
| CLI warning only | Terminal output only | |
| Audit log only | Write to audit_log; minimal CLI | ✓ |
| You decide | | |

**User's choice:** Audit log only

### Picture folder tie-break

| Option | Description | Selected |
|--------|-------------|----------|
| Same rule everywhere | Exact canonical {student_number}.jpg wins | ✓ |
| Different for Picture | Prefer newest .jpg for photos | |
| You decide | | |

**User's choice:** Same rule everywhere

---

## Stale Link Behavior

| Option | Description | Selected |
|--------|-------------|----------|
| Clear the link row | Delete student_documents when file gone; Phase 4 derives missing | ✓ |
| Keep stale path | Leave old relative_path until new file found | |
| Mark status field | Add status column (e.g. missing) now | |
| You decide | | |

**User's choice:** Clear the link row when file no longer exists

### Moved file within folder

| Option | Description | Selected |
|--------|-------------|----------|
| Update to new path | Update relative_path when canonical file found elsewhere at scan depth | ✓ |
| Treat as missing | Clear link; only re-link exact canonical at expected location | |
| You decide | | |

**User's choice:** Update to new path

### Stale change notification

| Option | Description | Selected |
|--------|-------------|----------|
| Summary count only | links_cleared and links_updated in scan summary | ✓ |
| List each change | CLI table per cleared/updated link | |
| Audit log only | Minimal CLI | |
| You decide | | |

**User's choice:** Summary count only

---

## Orphan Reporting

| Option | Description | Selected |
|--------|-------------|----------|
| CLI table at end of scan | List orphan paths grouped by folder | |
| Count only | orphans_found in summary; manual filesystem check | |
| Persist to database | Store orphan paths in table for querying | ✓ |
| You decide | | |

**User's choice:** Persist to database

### Orphan persistence scope

| Option | Description | Selected |
|--------|-------------|----------|
| Per scan run | Tied to scan_run_id; latest run is current snapshot | ✓ |
| Cumulative history | Keep all sightings across scans | |
| You decide | | |

**User's choice:** Per scan run

### CLI output with DB persistence

| Option | Description | Selected |
|--------|-------------|----------|
| Summary + sample | Count + first N paths; full list in DB | |
| DB only | CLI shows count; query DB for details | ✓ |
| Full CLI list | Print every orphan in terminal | |
| You decide | | |

**User's choice:** DB only (count in CLI)

---

## Filename Edge Cases

| Option | Description | Selected |
|--------|-------------|----------|
| .jpg and .jpeg (case-insensitive) | Matches migration 002 seed regex | ✓ |
| .jpg only | Reject .jpeg as non-conforming | |
| You decide | | |

**User's choice:** .jpg and .jpeg accepted

### Stored path casing

| Option | Description | Selected |
|--------|-------------|----------|
| Store path as found on disk | Preserve actual casing | |
| Normalize to lowercase extensions | Always store .jpg/.pdf lowercase | ✓ |
| You decide | | |

**User's choice:** Normalize to lowercase extensions in relative_path

### Near-miss / non-conforming files

| Option | Description | Selected |
|--------|-------------|----------|
| Skip for v1 | Silently ignore; ENH-02 deferred | ✓ |
| Log count only | non_conforming_files count per folder | |
| Log each near-miss | List in audit_log | |
| You decide | | |

**User's choice:** Skip for v1

---

## Claude's Discretion

- Orphan table schema and migration details
- Typer command naming, audit event types, file_size population
- Shared matcher refactor from student_import.py
- Batch upsert and test fixture scope

## Deferred Ideas

- Near-match diagnostics (ENH-02) — v2
- Completeness flags/reports — Phase 4
- Non-conforming file quarantine folder — out of v1 scope
