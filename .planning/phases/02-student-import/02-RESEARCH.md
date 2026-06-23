# Phase 2: Student Import - Research

**Researched:** 2026-06-22
**Domain:** CSV import pipeline (Python CLI, staging validation, PostgreSQL upsert)
**Confidence:** HIGH

## Summary

Phase 2 introduces the first user-facing CLI command: import student rosters from a strict-template CSV into the existing `students` table via a two-stage staging pipeline. Phase 1 already created all required tables (`students`, `students_staging`, `import_runs`, `import_errors`, `audit_log`) and patterns (`SessionLocal`, `log_event`, `Settings`). Phase 2 adds application-layer logic only — no schema migration required unless the planner chooses to add an `updated_count` column (not required; counts can be computed at runtime).

The locked workflow is: **read CSV → validate headers (fail-fast) → stage all rows → validate every row → detect in-batch duplicates → if any error, persist `import_errors` + failed `import_run`, upsert zero students → if clean, upsert with blank-keep-existing semantics, emit Rich summary, write audit events.** This satisfies STUD-01 through STUD-05 and aligns with PITFALLS 1, 2, 10, 11, 14.

Student number normalization (strip whitespace, digits-only, left-pad to 6, reject >6 digits) must happen in application code before any DB write — the `TEXT` PK on `students.student_number` does not auto-normalize. Re-import upsert uses PostgreSQL `INSERT … ON CONFLICT (student_number) DO UPDATE` via SQLAlchemy's `postgresql.insert().on_conflict_do_update()` with `COALESCE(excluded.col, students.col)` for optional fields (D-14). [CITED: https://docs.sqlalchemy.org/en/20/dialects/postgresql.html]

**Primary recommendation:** Implement `src/spcs/services/student_import.py` (orchestration) + `src/spcs/schemas/student_csv.py` (Pydantic row model) + `src/spcs/cli.py` (Typer `import students` subcommand), using stdlib `csv` with `encoding='utf-8-sig'` and row-by-row staging inserts — not direct `COPY` to production.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| CSV file read & header validation | API / Backend (CLI service) | — | Parsing and template enforcement belong in application layer, not DB |
| Row-level field validation | API / Backend (Pydantic + validators) | — | Business rules (ISO dates, digit-only IDs, placeholders) are app concerns |
| Student number normalization | API / Backend | — | TEXT PK preserves format; normalization before insert matches Phase 3 filename conventions |
| Staging (`students_staging`) | Database / Storage | API / Backend (write orchestration) | DB holds batch-scoped raw rows; service owns insert order |
| Duplicate detection (in-batch) | API / Backend | Database / Storage (query staging) | Must quarantine all conflicting rows before upsert (D-13); avoids PG error 21000 |
| Production upsert (`students`) | Database / Storage | API / Backend (SQL generation) | PostgreSQL `ON CONFLICT` executes in DB; service builds statement |
| Import run audit (`import_runs`, `import_errors`) | Database / Storage | API / Backend | Persistent error quarantine + batch metadata for STUD-05 |
| FERPA audit trail (`audit_log`) | Database / Storage | API / Backend (`log_event`) | Reuse Phase 1 audit service after transaction commits |
| CLI summary display | Browser / Client (terminal) | — | Rich table rendered in Typer command; not stored in DB |
| Post-import file sanity check (D-08) | API / Backend | CDN / Static (read-only `DATA_ROOT`) | Read-only filesystem probe; full linking is Phase 3 |

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

#### CSV Column Mapping
- **D-01:** **Strict template headers** — import accepts only the canonical header row; no built-in SIS aliases or YAML mapping file in v1.
- **D-02:** **Two separate columns** for class/year — `class_name` and `year` match the DB schema (not a combined "Class 3A" column).
- **D-03:** **Ship template file** — include `data/templates/students_import_template.csv` in repo with exact headers and one example row.
- **D-04:** **Fail before any rows** on header mismatch — show expected vs actual headers; zero rows processed.

Canonical headers: `student_number`, `full_name`, `class_name`, `year`, `date_of_birth`, `gender`, `contact`, `enrollment_date`.

#### Student Number Normalization
- **D-05:** **Left-pad to 6 digits** — numeric IDs padded with leading zeros (e.g., `11018` → `011018`) to align with on-disk filenames like `110018.JPG`.
- **D-06:** **Digits only** — strip whitespace; reject rows containing letters or special characters in `student_number`.
- **D-07:** **Reject if >6 digits** after stripping — quarantine rows with student numbers longer than 6 digits.
- **D-08:** **Post-import file sanity check** — after successful import, warn with count of students having zero matching files in any folder (non-blocking; full matching is Phase 3).

#### Row Validation Rules
- **D-09:** **Required fields:** `student_number` and `full_name` — all other profile fields optional; blank optional fields become NULL.
- **D-10:** **ISO 8601 dates only** — `YYYY-MM-DD` for `date_of_birth` and `enrollment_date`; reject `MM/DD/YYYY` and Excel serial numbers with explicit row-level errors.
- **D-11:** **Placeholder → NULL** — `N/A`, `NA`, `-`, and empty strings in optional fields stored as NULL.
- **D-12:** **Reject future DOB** — `date_of_birth` must be in the past; `enrollment_date` may be past or future.

#### Duplicates & Re-Import Upsert
- **D-13:** **Quarantine all in-batch duplicates** — if two+ rows share a `student_number`, flag every conflicting row; none promoted until admin fixes CSV.
- **D-14:** **Blank keeps existing on re-import** — empty/NULL optional fields do not overwrite existing DB values; only provided values update.
- **D-15:** **All-or-nothing commit** — validate entire file in staging first; if any row fails (validation, duplicate, or header error), commit zero students to production table. Row-level errors still reported via `import_errors` with line numbers. Summary shows `accepted=0`, `rejected=N`, `updated=0` on failure; on success shows actual counts.
- **D-16:** **CLI summary table + DB records** — Rich terminal table with accepted/rejected/updated counts; errors queryable via `import_errors` by `import_run` ID.

### Claude's Discretion
- Exact Typer command name and flags (e.g., `spcs import students --file path.csv`).
- Staging pipeline implementation details (batch size, COPY vs row-by-row insert into `students_staging`).
- BOM stripping and UTF-8 encoding handling for CSV reads.
- Whether post-import file sanity check runs synchronously or as a follow-up subcommand.
- `import_runs.status` enum values and audit_log event types for import lifecycle.
- Test fixture CSV files and integration test scope.

### Deferred Ideas (OUT OF SCOPE)
- **Microsoft credential login + admin-only import** — User mentioned staff login via Microsoft credentials with only admins allowed to import. RBAC/auth is v2 (ENH-04); v1 CLI has no authentication layer. Capture for API/Web UI phase.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| STUD-01 | Admin can import students from CSV with all profile fields | Canonical headers map 1:1 to `students` columns; template file (D-03); Typer CLI entry (recommended `spcs import students <file>`) |
| STUD-02 | Row-level validation; invalid rows rejected with messages, not silently skipped | Staging + `import_errors` pipeline; Pydantic/stdlib validators; all-or-nothing (D-15) still records every error with `row_no` |
| STUD-03 | Upsert by student number on re-import | `INSERT … ON CONFLICT (student_number) DO UPDATE` via SQLAlchemy `postgresql.insert` [CITED: SQLAlchemy PG dialect docs] |
| STUD-04 | Text student numbers with leading-zero normalization | Application normalizer (pad to 6 digits); TEXT PK already in schema (Phase 1 D-08) |
| STUD-05 | Summary: accepted/rejected/updated + listable error details | Rich CLI table (D-16); `import_runs` counts + `import_errors` queryable by `import_id` |
</phase_requirements>

## Project Constraints (from .cursor/rules/)

- **Stack locked:** Python 3.12, Typer CLI, SQLAlchemy 2.0 + Alembic + psycopg 3, PostgreSQL 17, Docker Compose, stdlib `csv` + Pydantic (not pandas for v1). [CITED: `.claude/.cursor/rules` stack section]
- **GSD workflow:** Phase work should flow through GSD execute/plan commands; follow existing `src/spcs/` layered patterns.
- **Import format:** CSV with extended student fields; files on disk use student-number-based naming — normalization at import is mandatory for Phase 3 linking.
- **FERPA posture:** Log `student_number` only at INFO; avoid full PII (name, DOB, contact) in application logs.
- **No web UI / API / auth in Phase 2** — CLI only inside Docker app container.

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| **stdlib `csv`** | (built-in) | Parse CSV rows | Project stack explicitly rejects pandas for v1 rectangular import; sufficient with DictReader [CITED: `.planning/research/STACK.md`] |
| **Pydantic** | 2.13.4 | Row validation model | Already in `pyproject.toml`; validates optional fields, dates; shared with future API |
| **Typer** | 0.26.7 | CLI subcommands | Already in deps; nested `import students` command; `Path` file args; `typer.Exit(code=1)` on failure [CITED: https://typer.tiangolo.com/tutorial/terminating/] |
| **SQLAlchemy** | 2.0.51 | ORM + upsert | Existing session factory; PostgreSQL `insert().on_conflict_do_update()` [CITED: https://docs.sqlalchemy.org/en/20/dialects/postgresql.html] |
| **Rich** | 15.0.0 (transitive via Typer) | Summary/error tables | Typer dependency in `uv.lock`; use `rich.table.Table` for import summary [CITED: https://rich.readthedocs.io/en/stable/tables.html] |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| **pydantic-settings** | 2.14.2 | `DATABASE_URL`, `DATA_ROOT` | Already used by `Settings` — import service reads same config |
| **pathlib** | (built-in) | CSV path + file sanity check | Post-import warning (D-08) scans `DATA_ROOT` subfolders |
| **pytest** | ≥8.3 | Unit + integration tests | Follow Phase 1 test layout under `tests/` |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Row-by-row staging insert | PostgreSQL `COPY` to `students_staging` | COPY faster but harder error attribution; row-by-row matches row_no semantics and existing ORM models |
| Direct COPY to `students` | Staging pipeline | **Never** — one bad row fails entire batch (Pitfall 2) |
| pandas | stdlib csv + Pydantic | Heavy; out of stack for v1 |
| YAML header mapping | Strict template only | Explicitly rejected in D-01 |

**Installation:**

No new production dependencies required. Rich is already available transitively through Typer. Optionally add `rich>=15.0.0` explicitly to `pyproject.toml` if direct import clarity is preferred (planner discretion).

**Version verification (2026-06-22, `pip index versions`):** typer 0.26.7, pydantic 2.13.4, sqlalchemy 2.0.51, rich 15.0.0.

## Package Legitimacy Audit

> Seam flagged all PyPI packages `[SUS]` due to missing download stats in the legitimacy API. All four are established packages with official documentation and source repos — approved for use.

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| typer | PyPI | Mature | — (API null) | github.com/fastapi/typer | OK | Approved |
| pydantic | PyPI | Mature | — (API null) | github.com/pydantic/pydantic | OK | Approved |
| sqlalchemy | PyPI | Mature | — (API null) | sqlalchemy.org | OK | Approved |
| rich | PyPI | Mature | — (API null) | github.com/Textualize/rich | OK | Approved |

**Packages removed due to [SLOP] verdict:** none

**Packages flagged as suspicious [SUS]:** none (seam false positives overridden by official docs + pip index verification)

## Architecture Patterns

### System Architecture Diagram

```
Admin (docker compose exec)
        │
        ▼
┌───────────────────┐
│  Typer CLI        │  spcs import students <csv_path>
│  (cli.py)         │
└─────────┬─────────┘
          │ calls
          ▼
┌───────────────────┐     read utf-8-sig      ┌─────────────┐
│ StudentImport     │◄───────────────────────│ CSV file    │
│ Service           │                         │ (template)  │
└─────────┬─────────┘                         └─────────────┘
          │
    ┌─────┴─────┐
    │ 1. Validate headers (exact match) ──► fail fast, no staging
    │ 2. Create import_run (status=running)
    │ 3. Insert all rows → students_staging
    │ 4. Validate each row + normalize student_number
    │ 5. Detect in-batch duplicate student_numbers
    │ 6. Write import_errors for every failure
    └─────┬─────┘
          │
     any errors? ──yes──► update import_run (failed), commit, Rich summary, audit
          │
         no
          ▼
    UPSERT students (ON CONFLICT, blank-keep-existing)
          │
          ▼
    update import_run (completed), optional file sanity warning (D-08)
          │
          ▼
    Rich summary + audit_log events
```

### Recommended Project Structure

```
src/spcs/
├── cli.py                      # Typer app: import students subcommand
├── schemas/
│   └── student_csv.py          # Pydantic StudentCsvRow + normalizers
├── services/
│   ├── student_import.py       # Import orchestration (staging → validate → promote)
│   ├── student_number.py       # normalize_student_number() — shared with Phase 3
│   └── audit.py                # (existing) import.started / import.completed / import.failed
data/templates/
└── students_import_template.csv  # D-03 canonical template
tests/
├── unit/
│   ├── test_student_number.py
│   ├── test_student_csv_schema.py
│   └── test_student_import_service.py
├── integration/
│   └── test_student_import.py
└── fixtures/csv/                 # valid, bad-header, duplicate, bad-date samples
```

### Pattern 1: Strict Header Gate (Fail Before Rows)

**What:** Compare `DictReader.fieldnames` to exact canonical list before inserting any staging row.

**When to use:** Every import invocation (D-01, D-04).

**Example:**

```python
# Source: Python csv docs + D-01/D-04 decisions
import csv
from pathlib import Path

CANONICAL_HEADERS = [
    "student_number", "full_name", "class_name", "year",
    "date_of_birth", "gender", "contact", "enrollment_date",
]

def read_csv_rows(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        headers = list(reader.fieldnames or [])
        if headers != CANONICAL_HEADERS:
            raise HeaderMismatchError(expected=CANONICAL_HEADERS, actual=headers)
        return headers, list(reader)
```

[CITED: Python `utf-8-sig` codec strips BOM — https://docs.python.org/3/library/codecs.html#encodings-and-unicode]

### Pattern 2: Two-Stage Staging Pipeline

**What:** Insert raw parsed rows into `students_staging` keyed by `(import_id, row_no)`, validate in Python, quarantine errors to `import_errors`, promote only when zero errors.

**When to use:** All imports (D-15, Pitfall 2).

**Anti-pattern:** Direct `COPY` or bulk insert into `students` — one malformed row aborts entire batch with no row-level detail.

### Pattern 3: Student Number Normalization

**What:** Pure function applied before validation and upsert.

**When to use:** Every row's `student_number` field (D-05–D-07, STUD-04).

**Example:**

```python
import re

def normalize_student_number(raw: str) -> str:
    cleaned = raw.strip()
    if not cleaned:
        raise ValueError("student_number is required")
    if not re.fullmatch(r"\d+", cleaned):
        raise ValueError("student_number must contain digits only")
    if len(cleaned) > 6:
        raise ValueError("student_number exceeds 6 digits")
    return cleaned.zfill(6)
```

### Pattern 4: Upsert with Blank-Keep-Existing (D-14)

**What:** On conflict, update only columns where the incoming staged value is non-NULL.

**When to use:** Promotion step after clean validation.

**Example:**

```python
# Source: https://docs.sqlalchemy.org/en/20/dialects/postgresql.html
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy import func
from spcs.models.students import Student

def build_upsert_stmt(rows: list[dict]):
    stmt = insert(Student).values(rows)
    update_cols = {
        c.name: func.coalesce(stmt.excluded[c.name], getattr(Student, c.name))
        for c in Student.__table__.columns
        if c.name not in ("student_number", "created_at")
    }
    update_cols["updated_at"] = func.now()
    return stmt.on_conflict_do_update(
        index_elements=[Student.student_number],
        set_=update_cols,
    )
```

**Updated count:** Query existing `student_number` values before upsert (`SELECT student_number FROM students WHERE student_number IN (...)`), then `updated = len(existing ∩ batch)` and `created = accepted - updated`.

### Pattern 5: In-Batch Duplicate Detection (D-13)

**What:** After normalization, group staging rows by `student_number`. If any group has count > 1, add an `import_errors` row for **every** member with a message citing all conflicting `row_no` values. Do not promote any row from duplicated IDs.

**When to use:** Before upsert; prevents PostgreSQL error 21000 ("cannot affect row a second time") (Pitfall 11).

### Pattern 6: Typer CLI Entry

**What:** Nested subcommand with file path validation and exit codes.

**Example:**

```python
# Source: https://typer.tiangolo.com/tutorial/subcommands/
# Source: https://typer.tiangolo.com/tutorial/terminating/
import typer
from pathlib import Path
from typing import Annotated

app = typer.Typer()
import_app = typer.Typer()
app.add_typer(import_app, name="import")

@import_app.command("students")
def import_students(
    file: Annotated[
        Path,
        typer.Argument(exists=True, file_okay=True, dir_okay=False, readable=True),
    ],
) -> None:
    result = run_import(file)
    render_summary(result)
    if result.rejected > 0 or result.header_error:
        raise typer.Exit(code=1)
```

Add to `pyproject.toml`:

```toml
[project.scripts]
spcs = "spcs.cli:app"
```

Invocation: `docker compose exec app uv run spcs import students /path/to/roster.csv`

### Pattern 7: Audit Events (Reuse Phase 1)

**What:** Call `log_event()` after the import transaction commits (same pattern as bootstrap — each call commits independently).

**Recommended event types (planner discretion):**

| event_type | When | details payload |
|------------|------|-----------------|
| `import.started` | After `import_run` created | `import_id`, `source_filename`, `total_rows` |
| `import.completed` | All rows promoted | `import_id`, `accepted`, `created`, `updated`, `rejected` |
| `import.failed` | Validation/header failure | `import_id`, `rejected`, `error_count`, `header_mismatch` |

Actor: `system` (Phase 4 adds CLI user identity).

### Anti-Patterns to Avoid

- **Silent NULL mapping from header drift:** Strict template + header gate prevents this (Pitfall 10).
- **Integer student_number column coercion:** Schema is TEXT; never `int()` the ID.
- **Partial promote on validation failure:** D-15 requires zero production writes when any row fails.
- **Logging full row PII:** Log `import_id`, `row_no`, `student_number` only in error diagnostics.
- **Passing duplicate keys to single upsert statement:** Detect duplicates in staging first (Pitfall 11).

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| CSV parsing | Custom split-by-comma | stdlib `csv.DictReader` | Handles quoting, embedded commas |
| UTF-8 BOM | Manual byte stripping | `encoding='utf-8-sig'` | Standard codec; works with/without BOM [CITED: Python codecs docs] |
| Row schema validation | Ad-hoc if/else chains | Pydantic model + `field_validator(mode='before')` | Consistent errors; ISO date rejection with custom validators [CITED: https://docs.pydantic.dev/latest/concepts/validators/] |
| Upsert SQL | Raw string concatenation | SQLAlchemy `postgresql.insert().on_conflict_do_update()` | Parameterized; dialect-correct |
| CLI parsing | argparse boilerplate | Typer nested subcommands | Stack standard; Rich output built-in |
| Duplicate detection in SQL upsert | Hope PG deduplicates | Pre-validate staging groups | PG aborts batch on duplicate conflict keys |
| Excel date conversion | Heuristic locale guessing | Reject non-ISO with explicit error (D-10) | Ambiguous MM/DD vs DD/MM; serial dates are data integrity risk (Pitfall 14) |

**Key insight:** The deceptive part of CSV import is not reading files — it is normalization, error attribution, and transactional semantics. Use staging tables and library validators; keep custom code in thin domain functions (`normalize_student_number`, `is_placeholder`).

## Common Pitfalls

### Pitfall 1: Leading-Zero Mismatch (PITFALLS #1)

**What goes wrong:** Excel-stripped IDs (`11018`) don't match files (`110018.JPG`).

**How to avoid:** Pad to 6 digits (D-05); reject non-digit characters (D-06); document template usage.

**Verification:** Import `11018` → DB stores `011018`; integration test asserts padded form.

### Pitfall 2: Atomic COPY Failure (PITFALLS #2)

**What goes wrong:** One bad row rolls back entire import with no row details.

**How to avoid:** Stage → validate → promote; never COPY directly to `students`.

### Pitfall 3: Header Drift (PITFALLS #10)

**What goes wrong:** Wrong columns map silently to NULL.

**How to avoid:** Exact header list comparison (D-01/D-04); ship template (D-03).

### Pitfall 4: In-Batch Duplicates (PITFALLS #11)

**What goes wrong:** PostgreSQL upsert fails with error 21000 or last-row-wins without warning.

**How to avoid:** Quarantine all duplicate rows (D-13) before upsert.

### Pitfall 5: Excel Serial Dates (PITFALLS #14)

**What goes wrong:** `45234` stored as wrong DOB.

**How to avoid:** Accept only `YYYY-MM-DD` strings matching `^\d{4}-\d{2}-\d{2}$`; reject pure integers in date columns with explicit message. Use Pydantic `date` parsing in strict/before-validator mode — do not rely on lax int-to-date coercion for import.

**Warning signs:** DOBs clustering around 1970/1900; `03/04/2015` in CSV.

### Pitfall 6: audit.log_event Mid-Transaction

**What goes wrong:** `log_event()` calls `session.commit()` immediately (existing pattern), breaking atomic import transaction if called inside it.

**How to avoid:** Commit import transaction first; call `log_event()` with a fresh session or after main commit completes.

## Code Examples

### CSV Read with BOM + Header Check

```python
# Source: Python codecs + csv module
import csv
from pathlib import Path

def load_students_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if list(reader.fieldnames or []) != CANONICAL_HEADERS:
            raise HeaderMismatchError(...)
        return [{k: (v or "") for k, v in row.items()} for row in reader]
```

### Pydantic Row Validation (ISO Date + Placeholders)

```python
# Source: https://docs.pydantic.dev/latest/concepts/validators/
from datetime import date, datetime, timezone
from pydantic import BaseModel, field_validator

PLACEHOLDERS = {"N/A", "NA", "-"}

class StudentCsvRow(BaseModel):
    student_number: str
    full_name: str
    class_name: str | None = None
    year: str | None = None
    date_of_birth: date | None = None
    gender: str | None = None
    contact: str | None = None
    enrollment_date: date | None = None

    @field_validator(
        "class_name", "year", "gender", "contact",
        "date_of_birth", "enrollment_date",
        mode="before",
    )
    @classmethod
    def empty_to_none(cls, v: object) -> object:
        if v is None:
            return None
        if isinstance(v, str) and (not v.strip() or v.strip().upper() in PLACEHOLDERS):
            return None
        return v

    @field_validator("date_of_birth", "enrollment_date", mode="before")
    @classmethod
    def iso_date_only(cls, v: object) -> object:
        if v is None or v == "":
            return None
        if isinstance(v, str):
            if v.isdigit():
                raise ValueError("date must be YYYY-MM-DD, not Excel serial")
            if not __import__("re").fullmatch(r"\d{4}-\d{2}-\d{2}", v):
                raise ValueError("date must be ISO 8601 YYYY-MM-DD")
        return v

    @field_validator("date_of_birth")
    @classmethod
    def dob_in_past(cls, v: date | None) -> date | None:
        if v is not None and v >= datetime.now(timezone.utc).date():
            raise ValueError("date_of_birth must be in the past")
        return v
```

### Rich Import Summary Table

```python
# Source: https://rich.readthedocs.io/en/stable/tables.html
from rich.console import Console
from rich.table import Table

def render_import_summary(result: ImportResult) -> None:
    table = Table(title=f"Import #{result.import_id} — {result.source_filename}")
    table.add_column("Metric", style="cyan")
    table.add_column("Count", justify="right", style="green")
    for label, value in [
        ("Accepted", result.accepted),
        ("Created", result.created),
        ("Updated", result.updated),
        ("Rejected", result.rejected),
    ]:
        table.add_row(label, str(value))
    Console().print(table)
    if result.errors:
        # second table or rich print lines: row_no, message
        ...
```

### Post-Import File Sanity Check (D-08, Non-Blocking)

```python
# Lightweight bridge to Phase 3 — check any file exists for student_number
def count_students_without_files(data_root: Path, student_numbers: list[str]) -> int:
    missing = 0
    for sn in student_numbers:
        if not _any_matching_file(data_root, sn):
            missing += 1
    return missing

def _any_matching_file(data_root: Path, sn: str) -> bool:
    patterns = [
        f"Picture/{sn}.jpg", f"Picture/{sn}.JPG",  # case variants
        f"Academic/AC{sn}.pdf", f"ECA/ECA{sn}.pdf",
        f"Reference/R{sn}.pdf", f"Testimonial/T{sn}.pdf", f"Transcript/TR{sn}.pdf",
    ]
    return any((data_root / p).exists() for p in patterns)
```

Use `MountValidator.DEFAULT_FOLDERS` scan depths for a more accurate check (recursive Picture) — planner discretion.

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Direct COPY to production | Staging → validate → promote | Phase 1 schema design | Row-level errors without losing valid rows |
| Integer student IDs | TEXT + app normalization | Phase 1 D-08 | Leading zeros preserved |
| SIS alias header mapping | Strict shipped template | Phase 2 D-01 | Admins must use template; fewer silent NULLs |
| psycopg2 | psycopg 3 | Project stack | Use `postgresql+psycopg` dialect |

**Deprecated/outdated:**
- `typer-cli` package — merged into `typer`
- Pydantic v1 validators — use `@field_validator` in v2

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | `rich` can be imported directly without adding to `pyproject.toml` (transitive via Typer) | Standard Stack | ImportError in minimal env — mitigated by explicit `rich` dep if needed |
| A2 | `import_runs.success_count` stores total accepted rows (created + updated), not a separate DB column for `updated` | Architecture | Summary still works via runtime counts; only persistence format differs |
| A3 | Row numbers in errors use 1-based CSV line numbers (header = line 1, first data row = line 2) | Common Pitfalls | Admin confusion if 0-based — document in CLI output |
| A4 | File sanity check uses simple existence probe, not Phase 3 case-insensitive prefix rules | Code Examples | May false-negative on case variants — acceptable for non-blocking warning |

## Open Questions (RESOLVED)

1. **Should staging rows be deleted after successful import?**
   - What we know: Schema supports retention keyed by `import_id`.
   - Recommendation: Retain staging rows for audit/debug; optional cleanup job deferred. No delete required for MVP.
   - **RESOLVED:** Retain staging rows per import_id; no post-success delete in MVP (Plan 02-02 Pattern 2).

2. **Console script vs `python -m spcs.cli`?**
   - What we know: Phase 1 uses `python -m spcs.bootstrap`; STACK.md recommends `spcs` entry point.
   - Recommendation: Add `[project.scripts] spcs = "spcs.cli:app"` for OPS-01 alignment.
   - **RESOLVED:** Add `[project.scripts] spcs = "spcs.cli:app"` in Plan 02-01 Task 3.

3. **`import_runs.status` values?**
   - Recommendation: `running`, `completed`, `failed` (planner discretion per D-16).
   - **RESOLVED:** Use `running`, `completed`, `failed` enum values in Plans 02-02 and 02-03.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python 3.12 | Project runtime (Docker) | ✓ (host: 3.14) | Host 3.14.5 / Docker 3.12 | Run tests in Docker app container where 3.12 is pinned |
| Docker | INFR-01, integration tests | ✓ | 29.3.1 | — |
| Docker Compose | Stack orchestration | ✓ | v5.1.1 | — |
| uv | Phase 1 Dockerfile/tests | ✗ (host PATH) | — | Use `docker compose exec app uv run …` |
| pytest | Unit/integration tests | ✗ (host) | — | `uv run pytest` inside app container |
| PostgreSQL 17 | Import persistence | ✓ (via Compose) | 17-bookworm | Integration tests require `DATABASE_URL` |
| `DATA_ROOT` mount | D-08 file sanity check | ✓ (Compose bind) | `/data/Student` | Skip sanity check with warning if path missing in unit tests |

**Missing dependencies with no fallback:**
- None for implementation — Docker app container provides uv, Python 3.12, pytest, and DB connectivity.

**Missing dependencies with fallback:**
- Host uv/pytest missing → run all verification inside Docker (matches production path).

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest ≥8.3 (in dev dependency group) |
| Config file | `pyproject.toml` `[tool.pytest.ini_options]` |
| Quick run command | `uv run pytest tests/unit/test_student_number.py tests/unit/test_student_csv_schema.py -x` |
| Full suite command | `uv run pytest tests/ -x` |
| Integration (Compose) | `DATABASE_URL=postgresql+psycopg://spcs:changeme@localhost:5432/spcs uv run pytest tests/integration/test_student_import.py -x` |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| STUD-01 | Import valid CSV creates students | integration | `uv run pytest tests/integration/test_student_import.py::test_import_valid_csv -x` | ❌ Wave 0 |
| STUD-02 | Invalid rows → `import_errors` with row_no; not silently skipped | unit + integration | `uv run pytest tests/unit/test_student_import_service.py::test_rejects_invalid_rows -x` | ❌ Wave 0 |
| STUD-03 | Re-import upserts same student_number | integration | `uv run pytest tests/integration/test_student_import.py::test_reimport_upserts -x` | ❌ Wave 0 |
| STUD-04 | Leading zeros preserved (`11018` → `011018`) | unit | `uv run pytest tests/unit/test_student_number.py::test_pad_to_six_digits -x` | ❌ Wave 0 |
| STUD-05 | Summary counts + queryable errors | integration | `uv run pytest tests/integration/test_student_import.py::test_import_summary_and_errors -x` | ❌ Wave 0 |

### Sampling Rate

- **Per task commit:** `uv run pytest tests/unit/ -x -q`
- **Per wave merge:** `uv run pytest tests/ -x`
- **Phase gate:** Full suite green before `/gsd-verify-work`

### Wave 0 Gaps

- [ ] `src/spcs/cli.py` — Typer app + `import students` command
- [ ] `[project.scripts] spcs = "spcs.cli:app"` in `pyproject.toml`
- [ ] `src/spcs/services/student_import.py` — orchestration service
- [ ] `src/spcs/schemas/student_csv.py` — Pydantic row model
- [ ] `src/spcs/services/student_number.py` — normalization function (Phase 3 reuse)
- [ ] `data/templates/students_import_template.csv` — D-03 template
- [ ] `tests/fixtures/csv/` — valid, bad-header, duplicate, bad-date, placeholder fixtures
- [ ] `tests/unit/test_student_number.py`, `test_student_csv_schema.py`, `test_student_import_service.py`
- [ ] `tests/integration/test_student_import.py` — requires DATABASE_URL / Compose

## Security Domain

### Applicable ASVS Categories (Level 1)

| ASVS Category | Applies | Standard Control |
|---------------|---------|------------------|
| V2 Authentication | no | Deferred to v2 (ENH-04); CLI has no auth |
| V3 Session Management | no | N/A for batch CLI |
| V4 Access Control | no | Single-admin CLI on trusted host in v1 |
| V5 Input Validation | yes | Pydantic row model + explicit date/ID validators; header allowlist |
| V6 Cryptography | no | No crypto in import path |
| V9 Logging | yes | Log `student_number` + `import_id` only; no full PII in stdout/logs |
| V12 Filesystem | partial | Validate CSV path is a file (`typer.Argument(exists=True, file_okay=True)`); do not follow symlinks outside expected paths [ASSUMED: sufficient for v1 CLI] |

### Known Threat Patterns

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| CSV formula injection (`=cmd\|…`) | Tampering | Store as literal text; optional strip leading `=` in string fields [ASSUMED: low risk for internal admin CSV] |
| Path traversal via CSV file arg | Elevation | Typer `Path` resolves file; reject directories; run inside container with limited mounts |
| PII in logs | Information disclosure | Structured logging with student_number only; Rich error table shows row details to admin stdout (acceptable for v1 trusted operator) |
| SQL injection | Tampering | SQLAlchemy parameterized inserts/upserts — never string-format SQL |
| Oversized CSV DoS | Denial of service | Stream rows; optional max row count guard in discretion |

## Sources

### Primary (HIGH confidence)
- SQLAlchemy 2.0 PostgreSQL dialect — INSERT ON CONFLICT upsert, `excluded`, `set_` — https://docs.sqlalchemy.org/en/20/dialects/postgresql.html
- Typer terminating / exit codes — https://typer.tiangolo.com/tutorial/terminating/
- Typer subcommands — https://typer.tiangolo.com/tutorial/subcommands/
- Typer Path parameters — https://typer.tiangolo.com/tutorial/parameter-types/path/
- Rich Table — https://rich.readthedocs.io/en/stable/tables.html
- Pydantic validators — https://docs.pydantic.dev/latest/concepts/validators/
- Pydantic date types — https://docs.pydantic.dev/latest/api/standard_library_types/
- Python `utf-8-sig` codec — https://docs.python.org/3/library/codecs.html#encodings-and-unicode
- Live schema — `alembic/versions/001_initial_schema.py`, `src/spcs/models/*.py`
- Phase 2 CONTEXT — `.planning/phases/02-student-import/02-CONTEXT.md`

### Secondary (MEDIUM confidence)
- `.planning/research/PITFALLS.md` — import pitfalls 1, 2, 10, 11, 14
- `.planning/research/STACK.md` — stdlib csv + Pydantic stack decision
- `.planning/research/ARCHITECTURE.md` — CSV import pipeline component boundary
- PostgreSQL INSERT ON CONFLICT — https://www.postgresql.org/docs/current/sql-insert.html

### Tertiary (LOW confidence)
- Community CSV BOM articles (Elysiate, Stack Overflow) — consistent with Python docs; used for playbook confirmation only

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — matches locked project stack + verified package versions
- Architecture: HIGH — schema and patterns exist in codebase; CONTEXT locks workflow
- Pitfalls: HIGH — PITFALLS.md + CONTEXT decisions cover domain comprehensively

**Research date:** 2026-06-22
**Valid until:** 2026-07-22 (30 days — stable Python/SQLAlchemy ecosystem)
