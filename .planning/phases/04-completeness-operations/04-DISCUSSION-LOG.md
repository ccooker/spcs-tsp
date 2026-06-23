# Phase 4: Completeness & Operations - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-06-23
**Phase:** 4-Completeness & Operations
**Areas discussed:** Missing status storage, Cohort report format, Report filters & defaults, Per-student checklist, CLI workflow & audit identity

---

## Missing Status Storage

| Option | Description | Selected |
|--------|-------------|----------|
| Derive at query time | LEFT JOIN students × document_types; missing = no link row | ✓ |
| Persist after each scan | Write explicit present/missing rows to new table on every scan | |
| You decide | Pick simpler approach satisfying COMP-02 | |

| Option | Description | Selected |
|--------|-------------|----------|
| DB view | Create `completeness_status` SQL view | ✓ |
| Service-layer query only | SQL in Python; no migration for view | |
| You decide | | |

| Option | Description | Selected |
|--------|-------------|----------|
| Automatic | View reflects current links; stale until next scan | ✓ |
| Auto + stale warning | Warn if no scan or old scan | |
| You decide | | |

| Option | Description | Selected |
|--------|-------------|----------|
| All six missing | No link rows = all types missing | ✓ |
| Warn + all missing | Banner if no scan run found | |
| Block report | Refuse until first scan completes | |

**User's choice:** Query-time derivation via DB view; automatic staleness; never-scanned students show all missing.
**Notes:** Aligns with Phase 3 D-04 and ARCHITECTURE Pattern 3.

---

## Cohort Report Format

| Option | Description | Selected |
|--------|-------------|----------|
| Flat incomplete list | One row per student, missing types column | ✓ |
| Wide matrix | Students × six doc columns with ✓/✗ | |
| Summary-first | Aggregate counts then list | |

| Option | Description | Selected |
|--------|-------------|----------|
| Human-readable names | e.g. "Academic, Transcript" | ✓ |
| Short codes | e.g. "AC, TR" | |
| Both | Name with code in parentheses | |

| Option | Description | Selected |
|--------|-------------|----------|
| Yes — score column | Show 4/6 present count | ✓ |
| No | Missing types column only | |

| Option | Description | Selected |
|--------|-------------|----------|
| Standard columns | student_number, full_name, class_name, year, score, missing_types | ✓ |
| Minimal | student_number, full_name, missing_types | |
| Extended | Add gender, enrollment_date, contact | |

**User's choice:** Flat list with display names, score column, standard student columns plus status (added in filters area).
**Notes:** Matrix deferred to v2 UI.

---

## Report Filters & Defaults

| Option | Description | Selected |
|--------|-------------|----------|
| Incomplete only | Only students with gaps | |
| All students | Complete and incomplete | ✓ |
| Default incomplete, --all flag | Incomplete default with override | |

| Option | Description | Selected |
|--------|-------------|----------|
| Both --class and --year | Optional Typer flags | ✓ |
| --class only | Year deferred | |
| No filters in v1 | Full roster only | |

| Option | Description | Selected |
|--------|-------------|----------|
| Lowest score first | Most incomplete at top | ✓ |
| Student number ascending | Roster order | |
| Full name alphabetical | A–Z | |

| Option | Description | Selected |
|--------|-------------|----------|
| Status column | Complete/Incomplete; missing_types blank when 6/6 | ✓ |
| Missing column only | Empty = complete | |
| Complete marker | "✓ Complete" in missing_types | |

**User's choice:** All students, optional class/year filters, score-ascending sort, status column.
**Notes:** Overrides "incomplete-only" default from COMP-03 literal reading; full roster with status distinguishes complete students.

---

## Per-Student Checklist

| Option | Description | Selected |
|--------|-------------|----------|
| spcs report student {number} | Under report command group | ✓ |
| spcs report checklist {number} | Explicit subcommand name | |
| spcs student {number} | Top-level without report group | |

| Option | Description | Selected |
|--------|-------------|----------|
| Six-row table | Type, status, relative_path per row | ✓ |
| Grouped sections | Present first, then missing | |
| Compact two-column | Combined status+path | |

| Option | Description | Selected |
|--------|-------------|----------|
| Student header only | number, name, class, year, score | ✓ |
| Header + last scan | Include scan_run metadata | |
| Table only | Six rows only | |

| Option | Description | Selected |
|--------|-------------|----------|
| MISSING label | Present shows path; missing shows "MISSING" | ✓ |
| Blank path | Empty when missing | |
| Expected path | Show canonical expected filename | |

**User's choice:** `report student` with six-row table, header, MISSING label for absent types.

---

## CLI Workflow & Audit Identity

| Option | Description | Selected |
|--------|-------------|----------|
| report group with subcommands | `report incomplete` + `report student` | ✓ |
| report default + student subcommand | Cohort is default | |
| Separate top-level | completeness + student commands | |

| Option | Description | Selected |
|--------|-------------|----------|
| Keep actor='system' | No auth in v1 | ✓ |
| OS username | getenv USER / getpass | |
| Optional --actor flag | Default system, overridable | |

| Option | Description | Selected |
|--------|-------------|----------|
| README workflow section | docker compose + exec examples | ✓ |
| Minimal | CLI help only | |
| README + compose comments | Inline compose comments too | |

| Option | Description | Selected |
|--------|-------------|----------|
| Use existing spcs scan documents | COMP-05 via Phase 3 command | ✓ |
| Add spcs rescan alias | Thin wrapper | |
| spcs report --refresh | Scan then report combo | |

**User's choice:** report Typer group, system actor, README workflow, existing scan for re-scan.

---

## Claude's Discretion

- Cohort subcommand naming (`incomplete` vs clearer name given all-students default)
- View SQL details, service structure, exit codes, integration test scope

## Deferred Ideas

- CSV export, ENH-01 combo command, ENH-03 exceptions, ENH-04 RBAC, stale scan warnings, wide matrix terminal view
