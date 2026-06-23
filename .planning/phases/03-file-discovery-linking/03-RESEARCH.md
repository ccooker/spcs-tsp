# Phase 3: File Discovery & Linking - Research

**Researched:** 2026-06-22
**Domain:** Filesystem scan, convention-based file linking, PostgreSQL upsert, orphan detection
**Confidence:** HIGH

## Summary

Phase 3 is the first implementation of document discovery in this codebase. Schema hooks (`student_documents`, `scan_runs`, `document_types`) and mount validation already exist from Phase 1; Phase 2 added student import with a partial `_student_has_matching_file` helper that must be refactored into a shared matcher to avoid drift. The scan service is greenfield: walk six folders under `DATA_ROOT`, match filenames using DB-seeded regex patterns with case-insensitive prefixes, upsert links on `(student_number, document_type_id)`, delete stale rows when files disappear, persist orphans per scan run, and expose a Typer CLI command following the Phase 2 import pattern.

The locked CONTEXT decisions materially change two PITFALLS.md defaults: stale links are **deleted** (not soft-marked missing), and duplicate-file resolution prefers **exact canonical basename** (not newest mtime). Orphans are **persisted to a new table** scoped by `scan_run_id`, with CLI showing counts only.

**Primary recommendation:** Implement `DocumentScanService` + shared `filename_matcher` module using DB-loaded `DocumentType` rows, PostgreSQL `INSERT … ON CONFLICT DO UPDATE` on `uq_student_document`, a new Alembic migration for `scan_orphans`, and `spcs scan documents` CLI with mount re-validation and post-commit audit events.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

#### Duplicate File Conflicts
- **D-01:** **Exact canonical name wins** — when multiple files in the same folder match one student + document type, link only the file whose basename exactly matches the canonical pattern (e.g., `AC001234.pdf` wins over `AC001234 (1).pdf`). Extras are skipped, not linked.
- **D-02:** **Audit log only for conflicts** — duplicate-file resolutions are recorded in `audit_log`; do not list each conflict in CLI output (keeps scan summary concise).
- **D-03:** **Same tie-break for Picture** — recursive Picture scan uses the same exact-canonical rule (`{student_number}.jpg` / `.jpeg`); no special newest-mtime behavior for photos.

#### Stale Link Behavior (Re-Scan)
- **D-04:** **Clear link when file gone** — if a previously-linked file no longer exists at its stored `relative_path`, delete the `student_documents` row on re-scan. Phase 4 derives "missing" from absence of link rows.
- **D-05:** **Update path when file moved** — if the canonical file exists at a different location within scan depth (e.g., Picture moved to `Archive/2024/`), update `relative_path` to the new location.
- **D-06:** **Summary counts for stale changes** — CLI scan summary shows aggregate counts (`links_cleared`, `links_updated`); no per-row listing in terminal.

#### Orphan Reporting (LINK-05)
- **D-07:** **Persist orphans to database** — files on disk matching a naming pattern but with no matching student record are stored in DB (not CLI-only).
- **D-08:** **Scoped per scan run** — orphan records are tied to `scan_run_id`; each scan replaces the orphan snapshot for that run (not cumulative history across all scans).
- **D-09:** **CLI count only** — terminal output shows `orphans_found` count; full orphan path list is queryable from DB by `scan_run_id`.

#### Filename Edge Cases
- **D-10:** **Picture: .jpg and .jpeg** — accept both extensions case-insensitively (aligns with migration 002 seed regex).
- **D-11:** **Normalize extension casing in stored paths** — `relative_path` stored with lowercase extensions (e.g., `Picture/110018.jpg`, `Academic/ac001234.pdf`); matching remains case-insensitive at scan time.
- **D-12:** **Skip near-miss reporting in v1** — files that fail naming conventions are silently ignored; near-match diagnostics deferred to v2 (ENH-02).

### Claude's Discretion
- Exact Typer command name and flags (e.g., `spcs scan documents`).
- Orphan persistence table schema and migration (columns: `scan_run_id`, `relative_path`, inferred `document_type_code`, `detected_at` — exact shape at plan time).
- Whether duplicate conflicts use a dedicated `audit_log` event type or embed in `scan.completed` details JSONB.
- File size capture (`file_size` column) — populate on link or defer.
- Reuse vs. refactor `_student_has_matching_file` logic from `student_import.py` into shared scan matcher.
- Integration test scope with fixture files under `tests/fixtures/`.
- Batch upsert strategy for `student_documents` (single transaction per scan run).

### Deferred Ideas (OUT OF SCOPE)
- **Near-match diagnostics (ENH-02)** — Files with recognizable student numbers but wrong prefix/extension; user confirmed skip for v1.
- **Completeness flags and reports (COMP-01–04)** — Phase 4 scope; Phase 3 only creates/clears link rows.
- **Non-conforming file quarantine folder** — PITFALLS suggests `Failed/` quarantine; out of scope for v1 scan.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| LINK-01 | Scan six folders and match files to students by naming convention | Use `document_types` seed (migration 002) + `MountValidator.DEFAULT_FOLDERS` scan depths; shared matcher with regex from DB |
| LINK-02 | Persist matched files with student ID, document type, relative path, last-scan timestamp | `student_documents` model + upsert via `uq_student_document`; set `last_seen_at` on each scan |
| LINK-03 | Case-insensitive prefix matching in Linux container | Compile DB regex with `re.IGNORECASE`; normalize extracted student numbers via existing `normalize_student_number` / zfill(6) |
| LINK-04 | Idempotent re-scan without duplicate link rows | PostgreSQL `INSERT … ON CONFLICT DO UPDATE` on `(student_number, document_type_id)` — same pattern as Phase 2 import |
| LINK-05 | Detect orphan files and report separately | New `scan_orphans` table keyed by `scan_run_id`; CLI shows `orphans_found` count only |
</phase_requirements>

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Folder walk & filename parsing | API / Backend (CLI service) | — | Filesystem reads happen in app container against read-only bind mount; never in DB or future web tier |
| Student number extraction & normalization | API / Backend | — | Must match Phase 2 import normalization before DB lookup |
| Link upsert / stale row delete | Database / Storage | API / Backend | PostgreSQL owns link state; service orchestrates DML in one transaction |
| Orphan persistence | Database / Storage | API / Backend | Orphans stored per `scan_run_id` for Phase 4 reporting queries |
| Mount validation before scan | API / Backend | — | Reuses `MountValidator.validate_or_raise()` per Phase 1 D-05 |
| Scan summary CLI output | Browser / Client (terminal) | API / Backend | Rich table in Typer command; counts only per D-06/D-09 |
| Audit trail for scan lifecycle | Database / Storage | API / Backend | `audit_log` writes after commit via fresh `SessionLocal` (Pitfall 6 pattern) |
| Path resolution safety | API / Backend | — | `resolve_document_path` validates stored paths stay under `DATA_ROOT` |

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Python | 3.12.x (Docker) | Runtime | Project pin in `Dockerfile`; batch scan fits sync Python [CITED: project Dockerfile] |
| SQLAlchemy | ≥2.0.51 | ORM + upsert DML | Already used in Phase 2; official PostgreSQL `insert().on_conflict_do_update()` [CITED: docs.sqlalchemy.org/dialects/postgresql.html] |
| psycopg | ≥3.3.4 | PostgreSQL driver | Existing `postgresql+psycopg` dialect |
| Alembic | ≥1.18.4 | Orphan table migration | Schema changes after first boot must not use initdb.d [CITED: project PITFALLS.md Pitfall 12] |
| Typer | ≥0.26.7 | `spcs scan documents` CLI | Matches Phase 2 `import students` pattern |
| pydantic-settings | ≥2.14.2 | `DATA_ROOT`, `DATABASE_URL` | Existing settings module |
| pathlib + re (stdlib) | built-in | Directory walk, regex match | STACK.md recommendation; no watchdog needed |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| Rich | (Typer dep) | Scan summary tables | Already used in `cli.py` for import summaries |
| pytest | ≥8.3 | Unit + integration tests | Existing test layout under `tests/` |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| DB-loaded regex patterns | Hardcoded `DOCUMENT_RULES` dict | Hardcoding drifts from migration 002 seed; violates Phase 1 D-07 |
| Per-file ORM merge | Bulk `insert().on_conflict_do_update()` | N+1 upserts slow at ~10k files (PITFALLS Performance Trap) |
| Soft-delete stale links | Delete row (locked D-04) | User locked delete; Phase 4 derives missing from absent rows |
| Newest-mtime tie-break | Exact canonical basename (locked D-01) | User locked canonical; differs from PITFALLS Pitfall 13 default |

**Installation:** No new packages required for Phase 3.

**Version verification:** Existing dependencies in `pyproject.toml` — no additions.

## Package Legitimacy Audit

> Phase 3 installs **no new external packages**. Existing stack verified in `pyproject.toml` and `uv.lock`.

| Package | Registry | Verdict | Disposition |
|---------|----------|---------|-------------|
| (none new) | — | — | No installs this phase |

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

## Architecture Patterns

### System Architecture Diagram

```
Admin: spcs scan documents
         │
         ▼
┌─────────────────────┐     validate_or_raise()     ┌──────────────────┐
│ Typer CLI           │ ───────────────────────────►│ MountValidator   │
│ (scan documents)    │                             │ (6 folders, ro)  │
└─────────┬───────────┘                             └──────────────────┘
          │
          ▼
┌─────────────────────┐   load patterns/depths   ┌──────────────────┐
│ DocumentScanService │ ◄────────────────────────│ document_types   │
└─────────┬───────────┘                          │ (PostgreSQL)     │
          │                                      └──────────────────┘
          │ walk DATA_ROOT/{Picture…Transcript}
          │ regex match + canonical tie-break
          │
          ├──────────────────────┐
          ▼                      ▼
┌──────────────────┐    ┌──────────────────┐
│ student_documents│    │ scan_orphans     │
│ upsert + delete  │    │ replace per run  │
│ stale rows       │    │ (no student row) │
└────────┬─────────┘    └────────┬─────────┘
         │                       │
         └───────────┬───────────┘
                     ▼
              ┌──────────────┐
              │ scan_runs    │
              │ (counts)     │
              └──────┬───────┘
                     │ post-commit
                     ▼
              ┌──────────────┐
              │ audit_log    │
              │ scan.* events│
              └──────────────┘
```

### Recommended Project Structure

```
src/spcs/
├── services/
│   ├── document_scan.py      # DocumentScanService — main orchestrator
│   ├── filename_matcher.py   # Shared regex/canonical logic (refactor from student_import)
│   ├── mount_validator.py    # existing — call before scan
│   ├── student_import.py     # update to import shared matcher
│   └── audit.py              # existing — scan lifecycle events
├── models/
│   ├── scan_orphans.py       # new model (migration 003)
│   └── ...                   # existing student_documents, scan_runs, document_types
├── cli.py                    # add scan_app typer subcommand
tests/
├── unit/
│   ├── test_filename_matcher.py
│   └── test_document_scan_service.py
├── integration/
│   └── test_document_scan.py
└── fixtures/
    └── Student/              # minimal tree: duplicates, orphans, case variants
```

### Pattern 1: DB-Driven Convention Matcher

**What:** Load all `DocumentType` rows at scan start; compile `filename_pattern` with `re.IGNORECASE` for LINK-03; walk `folder_name` at `scan_depth` (`recursive` for Picture, `flat` for others).

**When to use:** Every scan — never hardcode the six patterns in Python.

**Example:**

```python
# Source: Python docs — https://docs.python.org/3/library/re.html
import re
from pathlib import Path

def compile_pattern(raw: str) -> re.Pattern[str]:
    return re.compile(raw, re.IGNORECASE)

def iter_files(folder: Path, scan_depth: str) -> list[Path]:
    if scan_depth == "recursive":
        return [p for p in folder.rglob("*") if p.is_file()]
    return [p for p in folder.iterdir() if p.is_file()]
```

### Pattern 2: Canonical Basename Tie-Break (D-01/D-03)

**What:** After regex extracts `student_number`, compute expected canonical basename per type (e.g., `AC011018.pdf`, `011018.jpg`). When multiple files match same `(student_number, document_type_id)`, link only the file whose basename equals canonical (case-insensitive). Log skipped alternates to `audit_log` (D-02), not CLI.

**Canonical basenames (store with lowercase extension per D-11):**

| Code | Canonical basename template |
|------|----------------------------|
| picture | `{num}.jpg` (accept `.jpeg` on disk; normalize stored ext to `.jpg`) |
| academic | `AC{num}.pdf` |
| eca | `ECA{num}.pdf` |
| reference | `R{num}.pdf` |
| testimonial | `T{num}.pdf` |
| transcript | `TR{num}.pdf` |

### Pattern 3: Idempotent Link Upsert (LINK-04)

**What:** Batch upsert matched links; update `relative_path`, `file_size`, `last_seen_at` on conflict.

**Example:**

```python
# Source: SQLAlchemy 2.0 PostgreSQL dialect — https://docs.sqlalchemy.org/dialects/postgresql.html
from sqlalchemy.dialects.postgresql import insert
from spcs.models.student_documents import StudentDocument

stmt = insert(StudentDocument).values(rows)
stmt = stmt.on_conflict_do_update(
    constraint="uq_student_document",
    set_={
        "relative_path": stmt.excluded.relative_path,
        "file_size": stmt.excluded.file_size,
        "last_seen_at": stmt.excluded.last_seen_at,
    },
)
session.execute(stmt)
```

*Note: Phase 2 already uses this pattern in `student_import.py` for `Student` upsert — mirror exactly.*

### Pattern 4: Stale Link Reconciliation (D-04/D-05)

**What:** Track `(student_number, document_type_id)` pairs linked in current scan. After upserts:
1. Delete existing `student_documents` rows where file at `relative_path` no longer exists on disk.
2. Delete rows for `(student_number, document_type_id)` not seen in current scan **when** the canonical file is absent (student still in DB but file removed).
3. Upsert handles path moves (D-05) by updating `relative_path` when canonical file found at new relative location.

**When to use:** End of every scan run, same transaction as link upserts.

### Pattern 5: Orphan Snapshot Replace (D-07/D-08)

**What:** Insert `ScanRun` at start; at end, `DELETE FROM scan_orphans WHERE scan_run_id = :id` then bulk insert orphan rows for files matching pattern with no `students` row.

**When to use:** After filesystem walk completes; orphans never create student records (ARCHITECTURE.md hard boundary).

### Pattern 6: Post-Commit Audit (Pitfall 6)

**What:** Commit scan transaction first; open fresh `SessionLocal` to write `scan.started`, `scan.completed`, and duplicate-conflict details.

**When to use:** Same as Phase 2 import — never audit inside rolled-back transaction.

### Anti-Patterns to Avoid

- **Hardcoding regex in scanner:** Drifts from migration 002; breaks if seed changes.
- **Creating students from filenames:** Orphans are logged, not enrolled (PITFALLS Pitfall 5).
- **Storing absolute paths:** Use `{folder}/{basename}` relative to `DATA_ROOT` only (PITFALLS Pitfall 6).
- **Listing every duplicate in CLI:** Violates D-02; use audit_log JSONB.
- **Near-match reporting:** Out of scope D-12; silently skip non-matching files.
- **Counting `FileNotExist.txt` as documents:** Skip like `MountValidator` does (Phase 1 D-04).

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| PostgreSQL upsert | Custom SELECT-then-INSERT | `insert().on_conflict_do_update()` | Race-safe, one round-trip, proven in Phase 2 |
| Path traversal safety | Ad-hoc string join | `resolve_document_path()` | Already blocks `../` escape |
| Folder existence checks | Inline os.listdir | `MountValidator.validate_or_raise()` | Shared startup + pre-scan gate |
| Student number padding | Per-caller zfill logic | `normalize_student_number()` | Single normalization function (Phase 2) |
| Filesystem watch / sync daemon | watchdog, inotify | On-demand Typer scan | Explicitly out of scope (PROJECT.md) |
| Regex case insensitivity | Manual `.upper()` on filenames | `re.compile(pattern, re.IGNORECASE)` | Handles prefix + extension consistently [CITED: docs.python.org/3/library/re.html] |

**Key insight:** File linking is a batch ETL problem — walk once, match in memory against a `set` of student numbers loaded from DB, bulk upsert, then reconcile deletes. Avoid per-file SELECT queries.

## Common Pitfalls

### Pitfall 1: Matcher Drift from Import Sanity Check

**What goes wrong:** `_student_has_matching_file` in `student_import.py` uses hardcoded prefixes, only `.jpg`/`.JPG`, and case-sensitive PDF paths — diverges from scan service.

**Why it happens:** Phase 2 bridge was intentionally partial (D-08 Phase 2).

**How to avoid:** Extract `filename_matcher.py`; have both import sanity check and scan import it.

**Warning signs:** Import warns "files present" but scan links zero; different behavior for `.jpeg` or `ac001234.pdf`.

### Pitfall 2: Case-Sensitive Matching on Linux Container

**What goes wrong:** `ac001234.pdf` not linked; false missing in Phase 4.

**Why it happens:** Windows host is case-insensitive; container is case-sensitive (PITFALLS Pitfall 4).

**How to avoid:** `re.IGNORECASE` on all patterns; verify with fixture `Academic/ac001234.pdf`.

**Warning signs:** Files visible in Explorer but not linked after scan in Docker.

### Pitfall 3: Duplicate Link Rows on Re-Scan

**What goes wrong:** Multiple `student_documents` rows per student+type.

**Why it happens:** Missing upsert or wrong conflict target.

**How to avoid:** Upsert on `uq_student_document`; never blind INSERT.

**Warning signs:** PostgreSQL unique violation or duplicate rows in integration tests.

### Pitfall 4: Non-Idempotent Stale State

**What goes wrong:** Deleted files still show linked; re-scan creates duplicates.

**Why it happens:** Upsert without delete pass (PITFALLS Pitfall 8).

**How to avoid:** D-04 delete pass after upsert; identical scans produce identical row counts.

**Warning signs:** `links_cleared` always zero after manual file deletion.

### Pitfall 5: Flat vs Recursive Depth Mismatch

**What goes wrong:** Picture files in `Archive/2024/` missed (if flat) or nested PDFs incorrectly linked (if recursive on flat folders).

**Why it happens:** Ignoring `document_types.scan_depth`.

**How to avoid:** Use seed values: Picture=`recursive`, others=`flat` (migration 002, Phase 1 D-03).

**Warning signs:** Mount validator shows Picture count > 0 but scan links zero photos.

### Pitfall 6: Orphan Snapshot Not Scoped

**What goes wrong:** Orphans accumulate across runs or CLI-only orphans lost for Phase 4.

**Why it happens:** Missing `scan_run_id` FK or failing to replace per-run snapshot.

**How to avoid:** D-08: delete orphans for current run before insert; tie count to `scan_runs.orphans_found`.

**Warning signs:** Orphan count grows without bound; no DB rows for orphans.

### Pitfall 7: Storing Wrong Path Prefix

**What goes wrong:** Paths include `Student/` prefix or absolute host paths.

**Why it happens:** Using `Path.resolve()` output directly.

**How to avoid:** Store `relative_path = file.relative_to(data_root).as_posix()` with normalized lowercase extension (D-11).

**Warning signs:** `resolve_document_path` fails or paths differ between host and container.

## Code Examples

### Case-Insensitive Match + Student Number Extraction

```python
# Source: Python re docs — https://docs.python.org/3/library/re.html
import re

pattern = re.compile(r"^AC(?P<num>\d+)\.pdf$", re.IGNORECASE)
match = pattern.match("ac001234.pdf")
if match:
    student_number = match.group("num").zfill(6)  # align with Phase 2 normalization
```

### Relative Path Normalization (D-11)

```python
from pathlib import Path

def normalize_relative_path(data_root: Path, file_path: Path) -> str:
    rel = file_path.relative_to(data_root).as_posix()
    parent, name = rel.rsplit("/", 1)
    stem, dot, ext = name.rpartition(".")
    if dot:
        name = f"{stem}.{ext.lower()}"
    return f"{parent}/{name}" if parent else name
```

### Skip Placeholder Files

```python
# Source: src/spcs/services/mount_validator.py
PLACEHOLDER_FILENAME = "FileNotExist.txt"

def is_scannable_file(path: Path) -> bool:
    return path.is_file() and path.name != PLACEHOLDER_FILENAME
```

### Scan Run Lifecycle (mirrors ImportRun)

```python
# Source: src/spcs/services/student_import.py pattern
scan_run = ScanRun(started_at=datetime.now(UTC), status="running")
session.add(scan_run)
session.flush()
# ... scan work ...
scan_run.completed_at = datetime.now(UTC)
scan_run.status = "completed"
scan_run.files_scanned = files_scanned
scan_run.files_linked = files_linked
scan_run.orphans_found = orphans_found
session.commit()
_log_scan_event("scan.completed", {...})  # fresh SessionLocal
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Hardcoded DOCUMENT_RULES in scanner | DB seed via migration 002 | Phase 1 | Scanner must load from `document_types` |
| Partial import file check | Full scan service + shared matcher | Phase 3 | Refactor `_student_has_matching_file` |
| PITFALLS soft stale links | Delete row on missing file | Phase 3 CONTEXT D-04 | Phase 4 missing = no row |
| PITFALLS mtime tie-break | Exact canonical basename | Phase 3 CONTEXT D-01 | Deterministic linking |
| CLI-only orphan report | DB `scan_orphans` per run | Phase 3 CONTEXT D-07 | Enables Phase 4 queries |

**Deprecated/outdated:**
- `_student_has_matching_file` inline logic — replace with shared module in Phase 3.
- Picture pattern checking only `.jpg`/`.JPG` — must include `.jpeg` per D-10 and seed regex.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Rich is available via Typer dependency for CLI tables | Standard Stack | CLI import already uses Rich; if missing, add explicit dep |
| A2 | Canonical Picture stored extension is `.jpg` when source is `.jpeg` | Pattern 2 | Low — D-11 requires lowercase ext; planner should confirm one canonical form |
| A3 | `scan_runs` needs no new columns for `links_cleared`/`links_updated` — can live in audit JSONB or CLI-only computed counts | Pattern 6 | Medium — D-06 requires CLI counts; may extend ScanRun or ScanResult dataclass |
| A4 | Academic/ECA/Transcript folders may be empty in dev data (host counts showed 0 flat files) | Environment | Integration tests must use fixtures, not rely on full `data/Student/` |

## Open Questions

1. **`scan_runs` extended metrics storage**
   - What we know: D-06 requires `links_cleared` and `links_updated` in CLI summary; `scan_runs` table has no such columns today.
   - What's unclear: Add columns vs. compute from audit JSONB vs. return-only in service dataclass.
   - Recommendation: Add optional columns in migration 003 **or** keep in `ScanResult` dataclass for CLI only; audit JSONB holds detail. Planner decides (low risk).

2. **Picture canonical: `.jpg` vs `.jpeg` when both exist**
   - What we know: D-01 exact canonical for Picture references `{student_number}.jpg` / `.jpeg`; D-03 same tie-break.
   - What's unclear: If both `011018.jpg` and `011018.jpeg` exist, which wins?
   - Recommendation: Prefer `.jpg` over `.jpeg` when both match (deterministic); log conflict to audit. Flag `[ASSUMED]` for user confirmation if both exist in production data.

3. **Batch upsert size for ~10k Picture files**
   - What we know: Real data has ~7788 Picture files; Reference ~1586.
   - What's unclear: Single executemany vs. chunked batches.
   - Recommendation: Chunk upserts (e.g., 500 rows) within one transaction — planner discretion per CONTEXT.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Docker | Integration tests, scan in container | ✓ | 29.3.1 | — |
| Docker Compose | Stack orchestration | ✓ | v5.1.1 | — |
| Python 3.12 | App runtime (Dockerfile) | ✓ (in container) | 3.12-slim-bookworm | Host has 3.14.5 — use Docker for parity |
| uv | Local dev runs | ✗ | — | Use `docker compose exec app` or install uv |
| PostgreSQL 17 | Link storage | ✓ (via Compose) | 17-bookworm | — |
| `data/Student/` mount | Filesystem scan | ✓ | ~10k files (Picture/Reference/Testimonial) | Fixture tree for unit tests |
| DATABASE_URL | Integration tests | ✓ when Compose up | — | Skip integration tests locally |

**Missing dependencies with no fallback:**
- None blocking — scan runs inside Docker app container per project design.

**Missing dependencies with fallback:**
- `uv` on host — use Docker exec for pytest/integration.

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest ≥8.3 |
| Config file | `pyproject.toml` `[tool.pytest.ini_options]` |
| Quick run command | `pytest tests/unit/test_filename_matcher.py tests/unit/test_document_scan_service.py -x` |
| Full suite command | `pytest tests/ -x` (integration: `DATABASE_URL` set via Compose) |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| LINK-01 | Scans six folders with correct depths | unit | `pytest tests/unit/test_document_scan_service.py -k walk -x` | ❌ Wave 0 |
| LINK-01 | Picture recursive match in nested folder | unit | `pytest tests/unit/test_filename_matcher.py -k picture -x` | ❌ Wave 0 |
| LINK-02 | Upsert writes relative_path + last_seen_at | integration | `pytest tests/integration/test_document_scan.py -k link -x` | ❌ Wave 0 |
| LINK-03 | `ac001234.pdf` matches Academic | unit | `pytest tests/unit/test_filename_matcher.py -k case_insensitive -x` | ❌ Wave 0 |
| LINK-04 | Second scan identical row count, no dupes | integration | `pytest tests/integration/test_document_scan.py -k idempotent -x` | ❌ Wave 0 |
| LINK-04 | Stale file deletes link row | integration | `pytest tests/integration/test_document_scan.py -k stale -x` | ❌ Wave 0 |
| LINK-05 | Orphan file persisted with scan_run_id | integration | `pytest tests/integration/test_document_scan.py -k orphan -x` | ❌ Wave 0 |
| D-01 | Duplicate canonical tie-break | unit | `pytest tests/unit/test_filename_matcher.py -k duplicate -x` | ❌ Wave 0 |

### Sampling Rate

- **Per task commit:** `pytest tests/unit/test_filename_matcher.py -x`
- **Per wave merge:** `pytest tests/unit/ tests/integration/test_document_scan.py -x`
- **Phase gate:** Full suite green before `/gsd-verify-work`

### Wave 0 Gaps

- [ ] `tests/unit/test_filename_matcher.py` — regex, case, canonical tie-break
- [ ] `tests/unit/test_document_scan_service.py` — walk depths, placeholder skip, stale delete logic (mocked DB)
- [ ] `tests/integration/test_document_scan.py` — end-to-end against Postgres
- [ ] `tests/fixtures/Student/` — minimal folder tree (matched, orphan, duplicate, case variant, moved picture)
- [ ] `alembic/versions/003_scan_orphans.py` — orphan table + optional scan_runs columns
- [ ] `src/spcs/services/document_scan.py` — service module
- [ ] `src/spcs/services/filename_matcher.py` — shared matcher
- [ ] `src/spcs/models/scan_orphans.py` — ORM model
- [ ] CLI `scan documents` command in `cli.py`

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|------------------|
| V2 Authentication | no | Deferred — v1 CLI only |
| V3 Session Management | no | N/A |
| V4 Access Control | partial | Read-only volume mount; DB not published publicly (Compose internal network) |
| V5 Input Validation | yes | Regex-bound filename parsing; `resolve_document_path` blocks traversal |
| V6 Cryptography | no | No encryption of files in v1 |

### Known Threat Patterns for Python scan stack

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Path traversal via malicious relative_path | Tampering | `resolve_document_path` rejects escape [VERIFIED: codebase `paths.py`] |
| Wrong-student link from misnamed file | Information disclosure | Filename convention + orphan report; no content inspection in v1 |
| Container write to document volume | Tampering | Compose `:ro` mount on `./data/Student` [VERIFIED: docker-compose.yml] |
| PII in logs | Information disclosure | Log `student_number` only in scan summaries; not full paths at INFO |
| Orphan files for unknown IDs | Information disclosure | Persist for admin review; do not auto-create student rows |

## Project Constraints (from .cursor/rules/)

- **Tech stack:** PostgreSQL + Docker required; v1 is import + file linking backend only.
- **File access:** Read from volume-mounted `data/Student/`; flag missing docs (Phase 4); do not silently ignore.
- **GSD workflow:** Phase work through GSD commands; planning artifacts stay in sync.
- **No web UI / API in v1 scope** for this phase — CLI only.
- **Stack pins:** Python 3.12, SQLAlchemy 2.0, Typer, Alembic — do not introduce alternate frameworks.

## Sources

### Primary (HIGH confidence)

- `alembic/versions/001_initial_schema.py`, `002_seed_document_types.py` — live schema and patterns
- `src/spcs/services/student_import.py` — upsert and audit patterns to mirror
- `src/spcs/services/mount_validator.py` — folder list, scan depth, placeholder handling
- [SQLAlchemy 2.0 PostgreSQL INSERT ON CONFLICT](https://docs.sqlalchemy.org/dialects/postgresql.html) — upsert API
- [Python re.IGNORECASE](https://docs.python.org/3/library/re.html) — case-insensitive matching

### Secondary (MEDIUM confidence)

- `.planning/research/PITFALLS.md` — Pitfalls 4, 5, 8, 13 (adapted per locked CONTEXT overrides)
- `.planning/research/ARCHITECTURE.md` — scanner boundaries, batch workflow
- `.planning/research/STACK.md` — pathlib/re for scan; no watchdog

### Tertiary (LOW confidence)

- Host folder file counts (Academic/ECA/Transcript showing 0 flat files) — may reflect empty folders or data not at flat depth; integration tests must use controlled fixtures

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — no new packages; patterns verified in existing Phase 2 code and official SQLAlchemy/Python docs
- Architecture: HIGH — schema and service boundaries exist; scan service is greenfield but well-constrained by CONTEXT
- Pitfalls: HIGH — PITFALLS.md plus explicit CONTEXT overrides cover dominant failure modes

**Research date:** 2026-06-22
**Valid until:** 2026-07-22 (stable domain; 30 days)
