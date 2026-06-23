# Phase 4: Completeness & Operations - Research

**Researched:** 2026-06-23
**Domain:** PostgreSQL derived views, completeness reporting, Typer CLI operations, Docker batch workflow
**Confidence:** HIGH

## Summary

Phase 4 is the first completeness and operations surface in this codebase. Phase 3 established `student_documents` link rows with stale-delete on re-scan (D-04); Phase 4 derives present/missing at query time from link absence (D-01) and exposes that through a `completeness_status` SQL view (D-02) plus read-only CLI report commands. No filesystem access at report time — reports reflect DB link state only, which may be stale until `spcs scan documents` runs (D-03, acceptable batch model).

The implementation is greenfield for completeness: one Alembic migration (`004_*`) creating the view, a `CompletenessService` (or equivalent) querying it with SQLAlchemy `text()`/`select()`, a new `report` Typer sub-app mirroring existing `import`/`scan` patterns in `cli.py`, and README workflow docs for OPS-01. COMP-05 requires no new scan code — `DocumentScanService` and `spcs scan documents` already satisfy re-scan; Phase 4 documents that workflow and ensures reports work on never-scanned students (all six types missing, D-04).

Human-readable type labels come from `document_types.folder_name` (seed values: Picture, Academic, ECA, Reference, Testimonial, Transcript) — there is no separate `display_name` column [VERIFIED: codebase grep on `document_types` model and migration 002].

**Primary recommendation:** Add migration `004_completeness_status_view.py` with row-level cross-join view, implement `CompletenessService` with cohort aggregation SQL (`string_agg` + `FILTER` for missing types, sort by `present_count ASC`), wire `spcs report roster` (recommended name) and `spcs report student {number}` with Rich tables, and extend README with Docker workflow examples. No new Python dependencies.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

#### Missing Status Storage (COMP-01, COMP-02)
- **D-01:** **Derive at query time** — missing = no `student_documents` row for that student × document type; present = link row exists. Aligns with Phase 3 D-04 (stale links deleted on re-scan).
- **D-02:** **DB view** — create a `completeness_status` SQL view (Alembic migration) so missing/present is explicitly queryable in the database and reusable by CLI and future API.
- **D-03:** **Automatic staleness** — view reflects current link rows only; no stale-age warnings. Data may be stale until next `spcs scan documents` (acceptable per research batch model).
- **D-04:** **Never-scanned = all missing** — students with zero link rows show all six types as missing; no blocking gate before first report.

#### Cohort Report Format (COMP-03)
- **D-05:** **Flat list** — one row per student in a Rich table (not wide matrix, not summary-first).
- **D-06:** **Human-readable missing types** — use document type display names from `document_types` seed (e.g., "Academic, Transcript"), not filename prefix codes.
- **D-07:** **Completeness score column** — show `present_count/6` (e.g., `4/6`) on every row.
- **D-08:** **Standard columns** — `student_number`, `full_name`, `class_name`, `year`, `score`, `status`, `missing_types`.

#### Report Filters & Defaults
- **D-09:** **All students by default** — cohort report includes complete and incomplete students (not incomplete-only).
- **D-10:** **Optional filters** — `--class` and `--year` Typer flags; omit = no filter (full roster).
- **D-11:** **Sort by score ascending** — most incomplete students (lowest score) appear first.
- **D-12:** **Status column** — `Complete` or `Incomplete`; `missing_types` blank or `—` when student is 6/6 complete.

#### Per-Student Checklist (COMP-04)
- **D-13:** **`spcs report student {number}`** — per-student checklist under new `report` Typer group; student number normalized per Phase 2 rules.
- **D-14:** **Six-row table** — one row per document type: type name, status (Present/Missing), `relative_path`.
- **D-15:** **Student header** — show `student_number`, `full_name`, `class_name`, `year`, and score above the checklist table; no last-scan metadata in header.
- **D-16:** **MISSING label** — present rows show `relative_path`; missing rows show `MISSING` in path column.

#### CLI Workflow & Audit (COMP-05, OPS-01)
- **D-17:** **`report` command group** — `spcs report incomplete` (cohort roster report) and `spcs report student {number}` (checklist). Note: cohort command shows all students per D-09; planner may rename subcommand if `incomplete` is misleading (e.g., `roster`).
- **D-18:** **Keep `actor='system'`** — no CLI user identity in `audit_log`; RBAC deferred to v2 (ENH-04).
- **D-19:** **README workflow section** — document `docker compose up`, `docker compose exec app spcs import students …`, `spcs scan documents`, and report commands with copy-paste examples.
- **D-20:** **Re-scan via existing command** — COMP-05 satisfied by `spcs scan documents` (Phase 3); no `rescan` alias or `report --refresh` combo.

### Claude's Discretion
- Exact `completeness_status` view SQL, column names, and migration file numbering.
- Cohort subcommand final name (`incomplete` vs `roster`/`students` given D-09 shows all students).
- Whether cohort report lives in `CompletenessService` or split query module.
- Rich table styling, column widths, and empty-result messaging.
- Integration tests: fixture students with partial links, filter combinations, never-scanned student.
- Exit codes: report commands succeed with exit 0 even when students have missing docs (informational, not error).
- Whether `report student` errors on unknown student number vs empty checklist.

### Deferred Ideas (OUT OF SCOPE)
- **CSV export (UI-04)** — v2 web/API scope; v1 CLI tables only.
- **Single import+scan command (ENH-01)** — v2 enhancement; v1 README documents sequential steps.
- **Per-student requirement exceptions (ENH-03)** — all six types required for every student in v1.
- **CLI audit actor / RBAC (ENH-04)** — keep `actor='system'` per D-18.
- **Stale scan warning** — user declined; automatic view-only model per D-03.
- **Wide matrix terminal view** — user chose flat list per D-05.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| COMP-01 | System flags each of the six document types as present or missing per student | Row-level `completeness_status` view: `CROSS JOIN document_types` + `LEFT JOIN student_documents`; `is_present` boolean per student×type |
| COMP-02 | Missing document types are explicitly recorded — never silently ignored | View emits one row per required type; missing rows have `is_present = false` and NULL `relative_path` — no silent omission |
| COMP-03 | Admin can view a completeness report listing students with any missing document types | `spcs report roster` (recommended) — flat Rich table, all students by default, filters, score/status/missing_types columns |
| COMP-04 | Admin can view per-student document checklist with paths where present | `spcs report student {number}` — six-row checklist ordered by `sort_order`, MISSING in path column |
| COMP-05 | Admin can trigger on-demand re-scan to refresh file links | Existing `spcs scan documents` / `DocumentScanService.run()` — document in README workflow only |
| OPS-01 | Admin can run import and scan via CLI inside Docker container | README workflow: `docker compose up`, `docker compose exec app uv run spcs import students …`, `scan documents`, `report …` |
</phase_requirements>

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Present/missing derivation | Database / Storage | — | `completeness_status` view owns cross-join logic; single source for CLI and future API |
| Cohort aggregation & filters | API / Backend (CLI service) | Database / Storage | Service applies `--class`/`--year`, sort, and `string_agg` over view rows |
| Per-student checklist lookup | API / Backend | Database / Storage | Service queries view + `students` by normalized `student_number` |
| Rich terminal rendering | Browser / Client (terminal) | API / Backend | `cli.py` Rich tables — same pattern as import/scan summaries |
| Re-scan / link refresh | API / Backend | Database / Storage | Phase 3 `DocumentScanService` — no Phase 4 changes |
| Filesystem reads at report time | — | — | **Forbidden** — completeness is DB-only per ARCHITECTURE Pattern 3 |
| OPS workflow documentation | CDN / Static (README) | — | Copy-paste Docker exec examples for admins |
| Audit on report views | — | — | Read-only commands; no new audit events unless planner adds optional `report.viewed` (not required by CONTEXT) |

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Python | 3.12.x (Docker) | Runtime | Project pin in `Dockerfile` [VERIFIED: codebase] |
| PostgreSQL | 17 (Compose) | View storage + aggregation | `string_agg`, `FILTER`, cross join — native SQL completeness [CITED: postgresql.org/docs/17/functions-aggregate.html] |
| SQLAlchemy | ≥2.0.51 | Read queries against view | Existing session pattern; `text()` for view SELECT [CITED: docs.sqlalchemy.org/en/20/orm/queryguide/select.html] |
| Alembic | ≥1.18.4 | `004_*` view migration | `op.execute('CREATE VIEW …')` — Alembic does not autogenerate views [CITED: learnbatta.com/blog/alembic-ddl-operations/] |
| Typer | ≥0.26.7 | `report` command group | Matches `import_app`/`scan_app` in `cli.py` [CITED: typer.tiangolo.com/tutorial/subcommands/nested-subcommands/] |
| Rich | 15.0.0 (via Typer) | Cohort and checklist tables | Already used in `_render_summary` / `_render_scan_summary` [VERIFIED: uv.lock] |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| pydantic-settings | ≥2.14.2 | Settings (unchanged) | No new env vars expected for reports |
| pytest | ≥8.3 | Unit + integration tests | Existing `tests/` layout with `@pytest.mark.integration` |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| SQL view (D-02) | Python-only cross join in service | Locked decision — view required for DB queryability and future API |
| Materialized view | Plain view | Stale until refresh anyway; materialized adds refresh complexity with no v1 benefit |
| ORM model for view | `text()` + dataclass rows | ORM reflection possible but overkill; dataclass/`Row` mapping matches read-only report pattern |
| `report incomplete` subcommand | `report roster` | D-09 shows all students — `roster` avoids misleading name (planner discretion) |

**Installation:** None — no new packages. Existing `uv sync` / Docker build sufficient.

**Version verification:** All dependencies already pinned in `pyproject.toml` and `uv.lock`.

## Package Legitimacy Audit

> **N/A** — Phase 4 adds no new external packages. Stack reuses existing SQLAlchemy, Alembic, Typer, Rich (transitive), and pytest.

| Package | Registry | Verdict | Disposition |
|---------|----------|---------|-------------|
| — | — | — | No installs required |

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

## Architecture Patterns

### System Architecture Diagram

```
Admin (host)
    │
    ▼
docker compose exec app uv run spcs …
    │
    ├─► import students ──► StudentImportService ──► students (PostgreSQL)
    │
    ├─► scan documents ──► DocumentScanService ──► student_documents (PostgreSQL)
    │                         ▲
    │                         │ read-only bind mount /data/Student
    │
    └─► report roster / report student
              │
              ▼
        CompletenessService (read-only)
              │
              ▼
        completeness_status VIEW
              │
              ├─ students CROSS JOIN document_types (required)
              └─ LEFT JOIN student_documents
              │
              ▼
        Rich table → stdout (terminal)
```

### Recommended Project Structure

```
src/spcs/
├── cli.py                          # Add report_app + render helpers
├── services/
│   └── completeness.py             # NEW: CompletenessService + result dataclasses
alembic/versions/
└── 004_completeness_status.py      # NEW: CREATE VIEW completeness_status
tests/
├── unit/
│   └── test_completeness_service.py   # NEW: aggregation/filter logic (mocked session)
└── integration/
    └── test_completeness_report.py    # NEW: view + CLI against Compose DB
README.md                           # OPS-01 workflow section
```

### Pattern 1: Row-Level Completeness View (D-01, D-02)

**What:** Alembic migration creates `completeness_status` as a plain (non-materialized) view joining every student to every required document type, left-joining link rows.

**When to use:** All completeness queries — cohort aggregation and per-student checklist both read from this view.

**Example:**

```sql
-- Source: ARCHITECTURE.md Pattern 3 + project schema
CREATE VIEW completeness_status AS
SELECT
    s.student_number,
    dt.id AS document_type_id,
    dt.code AS document_type_code,
    dt.folder_name AS document_type_name,
    dt.sort_order,
    sd.relative_path,
    (sd.id IS NOT NULL) AS is_present
FROM students s
CROSS JOIN document_types dt
LEFT JOIN student_documents sd
    ON sd.student_number = s.student_number
   AND sd.document_type_id = dt.id
WHERE dt.required = TRUE;
```

**Migration skeleton:**

```python
# Source: [CITED: learnbatta.com/blog/alembic-ddl-operations/]
def upgrade() -> None:
    op.execute("""
        CREATE VIEW completeness_status AS
        ...
    """)

def downgrade() -> None:
    op.execute("DROP VIEW IF EXISTS completeness_status")
```

**Alembic note:** Autogenerate will not detect the view. Do not add an ORM `Table` for the view to `Base.metadata` without an `include_object` hook — prefer raw SQL queries to avoid autogenerate conflicts [CITED: medium.com/@bhagyarana80/8-table-vs-view-lessons-with-sqlalchemy-alembic-4a388d214927].

### Pattern 2: Cohort Aggregation Query (COMP-03, D-05–D-12)

**What:** Aggregate view rows per student with `string_agg` for missing type names and `COUNT`/`SUM` for score.

**When to use:** `report roster` command (recommended subcommand name over `incomplete` per D-09).

**Example:**

```sql
-- Source: PostgreSQL aggregate docs + LEFT JOIN pitfall guidance
WITH student_scores AS (
    SELECT
        cs.student_number,
        SUM(CASE WHEN cs.is_present THEN 1 ELSE 0 END) AS present_count,
        string_agg(
            cs.document_type_name,
            ', ' ORDER BY cs.sort_order
        ) FILTER (WHERE NOT cs.is_present) AS missing_types
    FROM completeness_status cs
    GROUP BY cs.student_number
)
SELECT
    s.student_number,
    s.full_name,
    s.class_name,
    s.year,
    ss.present_count || '/6' AS score,
    CASE WHEN ss.present_count = 6 THEN 'Complete' ELSE 'Incomplete' END AS status,
    COALESCE(ss.missing_types, '') AS missing_types_raw
FROM students s
JOIN student_scores ss ON ss.student_number = s.student_number
WHERE (:class_name IS NULL OR s.class_name = :class_name)
  AND (:year IS NULL OR s.year = :year)
ORDER BY ss.present_count ASC, s.student_number ASC;
```

**CLI rendering:** Replace empty `missing_types_raw` with `—` per D-12 in Python before Rich output.

**Critical pitfall:** Keep filter conditions on joined tables in the `JOIN`/`WHERE` clause on `students`, not on `student_documents` — never-scanned students must still appear with `present_count = 0` [CITED: stackoverflow.com/questions/69520670/postgresql-left-join-show-null-values-if-there-is-not-in-condition].

### Pattern 3: Per-Student Checklist (COMP-04, D-13–D-16)

**What:** Lookup student by normalized number; if absent, exit 1 with message (recommended). Query six view rows ordered by `sort_order`.

**Example:**

```python
# Source: project Phase 2 student_number + SQLAlchemy text() pattern
from sqlalchemy import text
from spcs.services.student_number import normalize_student_number

def get_checklist(session, raw_number: str) -> list[ChecklistRow]:
    student_number = normalize_student_number(raw_number)
    rows = session.execute(
        text("""
            SELECT cs.document_type_name, cs.is_present, cs.relative_path
            FROM completeness_status cs
            WHERE cs.student_number = :sn
            ORDER BY cs.sort_order
        """),
        {"sn": student_number},
    ).mappings().all()
    # Map: path = row.relative_path or "MISSING"
    return rows
```

### Pattern 4: Report Typer Group (D-17)

**What:** Mirror existing `import_app` / `scan_app` registration.

**Example:**

```python
# Source: [CITED: typer.tiangolo.com/tutorial/subcommands/nested-subcommands/]
report_app = typer.Typer()
app.add_typer(report_app, name="report")  # explicit name required Typer 0.12+

@report_app.command("roster")  # recommended over "incomplete"
def report_roster(
    class_name: Annotated[str | None, typer.Option("--class")] = None,
    year: Annotated[str | None, typer.Option("--year")] = None,
) -> None:
    ...

@report_app.command("student")
def report_student(
    student_number: Annotated[str, typer.Argument()],
) -> None:
    ...
```

**Exit codes:** Return 0 when report renders successfully even if students have missing docs (informational). Exit 1 only for unknown student, DB errors, or invalid student number normalization [ASSUMED: aligns with import/scan error patterns].

### Anti-Patterns to Avoid

- **Filesystem walk at report time:** Violates ARCHITECTURE Pattern 3 and INFR-04 separation; reports must not call `resolve_document_path` or scan folders.
- **Storing missing flags in a table:** D-01 locks derive-at-query-time; do not add `completeness_flags` table.
- **Filtering cohort to incomplete-only by default:** Violates D-09.
- **Using `document_types.code` in missing_types column:** Violates D-06 — use `folder_name` (Picture, Academic, …).
- **Adding `report --refresh` combo:** Violates D-20 — document separate `scan documents` step.
- **Writing audit events with fake user identity:** Violates D-18.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Completeness matrix SQL | Python nested loops over students×types | PostgreSQL view + aggregation | Correctness, performance, future API reuse |
| View migration tooling | Custom migration runner | Alembic `op.execute` | One view; alembic-utils extension is unnecessary overhead |
| CLI table rendering | Manual column padding | Rich `Table` | Already established in `cli.py` |
| Student number parsing | Ad-hoc zfill in report CLI | `normalize_student_number()` | Phase 2 canonical normalizer prevents mismatch (Pitfall 1) |
| Re-scan orchestration | New `rescan` command | Existing `DocumentScanService` | COMP-05 already implemented in Phase 3 |

**Key insight:** Completeness is a pure relational query over existing link rows. The complexity lives in correct SQL (cross join, FILTER, sort), not in application logic.

## Common Pitfalls

### Pitfall 1: LEFT JOIN Filters Excluding Never-Scanned Students

**What goes wrong:** Cohort report omits students with zero link rows because `WHERE sd.id IS NOT NULL` or similar turns the join into an inner join.

**Why it happens:** Filter predicates on nullable joined columns in `WHERE` eliminate rows where the join missed.

**How to avoid:** Start from `students`, cross join types in the view, aggregate in a CTE. Apply `--class`/`--year` filters only on `students` columns.

**Warning signs:** Student count in report < `SELECT COUNT(*) FROM students`; newly imported never-scanned students absent from roster.

### Pitfall 2: Wrong Display Names in missing_types

**What goes wrong:** Column shows `academic, transcript` (codes) instead of `Academic, Transcript`.

**Why it happens:** `document_types.code` used instead of `folder_name`.

**How to avoid:** Use `dt.folder_name` in view and aggregation; order by `sort_order`.

**Warning signs:** Admin confusion — codes don't match folder names on disk.

### Pitfall 3: Misleading Subcommand Name `incomplete`

**What goes wrong:** Admins assume `report incomplete` lists only incomplete students; D-09 requires all students.

**Why it happens:** COMP-03 wording vs D-09 default scope conflict.

**How to avoid:** Rename to `report roster` or document prominently in help text. Research recommends `roster`.

**Warning signs:** Support questions about "missing complete students from report."

### Pitfall 4: Report Before Scan Interpreted as Error

**What goes wrong:** All students show 0/6; admin thinks scan failed.

**Why it happens:** D-04 allows never-scanned reports; no scan prerequisite gate.

**How to avoid:** README workflow order: import → scan → report. Optional empty-state message when zero links exist globally (planner discretion).

**Warning signs:** 100% Incomplete rate on first report before any scan.

### Pitfall 5: Migration Test Drift

**What goes wrong:** `test_migrations.py` passes but view missing after upgrade.

**Why it happens:** Test only checks `BASE TABLE` names, not views.

**How to avoid:** Extend integration test to query `information_schema.views` for `completeness_status` or `SELECT 1 FROM completeness_status LIMIT 1`.

**Warning signs:** Report commands fail with "relation completeness_status does not exist" on fresh deploy.

## Code Examples

### Alembic View Migration

```python
# Source: [CITED: learnbatta.com/blog/alembic-ddl-operations/]
from alembic import op

revision = "004"
down_revision = "003"

def upgrade() -> None:
    op.execute("""
        CREATE VIEW completeness_status AS
        SELECT
            s.student_number,
            dt.id AS document_type_id,
            dt.code AS document_type_code,
            dt.folder_name AS document_type_name,
            dt.sort_order,
            sd.relative_path,
            (sd.id IS NOT NULL) AS is_present
        FROM students s
        CROSS JOIN document_types dt
        LEFT JOIN student_documents sd
            ON sd.student_number = s.student_number
           AND sd.document_type_id = dt.id
        WHERE dt.required = TRUE
    """)

def downgrade() -> None:
    op.execute("DROP VIEW IF EXISTS completeness_status")
```

### SQLAlchemy Read Query

```python
# Source: [CITED: docs.sqlalchemy.org/en/20/orm/queryguide/select.html]
from sqlalchemy import text

def fetch_cohort_rows(session, class_name: str | None, year: str | None):
    return session.execute(
        text(COHORT_SQL),
        {"class_name": class_name, "year": year},
    ).mappings().all()
```

### Rich Cohort Table

```python
# Source: project cli.py _render_scan_summary pattern
def _render_cohort_report(rows: list[CohortRow]) -> None:
    console = Console()
    table = Table(title="Student Document Completeness")
    for col in ("student_number", "full_name", "class_name", "year",
                "score", "status", "missing_types"):
        table.add_column(col.replace("_", " ").title())
    for row in rows:
        missing = row.missing_types if row.missing_types else "—"
        table.add_row(
            row.student_number, row.full_name or "", row.class_name or "",
            row.year or "", row.score, row.status, missing,
        )
    console.print(table)
```

### README Workflow (OPS-01)

```bash
# Source: project docker-compose.yml + entrypoint pattern
docker compose up --build -d

docker compose exec app uv run spcs import students /app/data/templates/students.csv
docker compose exec app uv run spcs scan documents
docker compose exec app uv run spcs report roster
docker compose exec app uv run spcs report student 11018
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Scan filesystem at report time | DB view over link rows | Phase 4 D-01/D-02 | Faster reports; consistent with batch scan model |
| Soft-mark stale links missing | Delete stale rows (Phase 3 D-04) | Phase 3 | View absence = missing; no dual semantics |
| CLI-only import/scan | + report commands | Phase 4 | Completes v1 admin workflow |

**Deprecated/outdated:**
- ARCHITECTURE.md reference to `cli report missing-docs` — implement as `spcs report roster` per locked Typer group naming (D-17).

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | `document_types.folder_name` is the intended "display name" for D-06 | Pattern 1 | Wrong labels in missing_types if a display_name column was planned |
| A2 | Cohort subcommand should be renamed `roster` not `incomplete` | Pattern 4 | Admin confusion if kept as `incomplete` |
| A3 | `report student` should exit 1 on unknown student number | Pattern 3 | Empty checklist vs error — planner must confirm with user |
| A4 | No new audit events for report commands | Architecture | FERPA traceability gap if compliance requires view logging |
| A5 | CLI invoked as `uv run spcs` inside container | OPS-01 | README examples wrong if entrypoint changes |

## Open Questions

1. **Cohort subcommand name: `incomplete` vs `roster`**
   - What we know: D-17 allows rename; D-09 shows all students.
   - What's unclear: User-facing preference.
   - Recommendation: Use `roster` with help text "all students, sorted by completeness."

2. **`report student` behavior for unknown student**
   - What we know: Discretion item; empty checklist vs error.
   - What's unclear: Registrar workflow when typo in student number.
   - Recommendation: Exit 1 with "Student {number} not found" — matches import validation UX.

3. **Global empty-state when no students imported**
   - What we know: View returns zero rows.
   - What's unclear: Whether to print guidance message.
   - Recommendation: Print "No students in roster. Run import first." and exit 0.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Docker | OPS-01 workflow | ✓ | 29.3.1 | — |
| Docker Compose | OPS-01 workflow | ✓ | v5.1.1 | — |
| PostgreSQL 17 | View + reports | ✓ (Compose) | 17-bookworm | — |
| Python 3.12 | App container | ✓ (Dockerfile) | 3.12-slim | Host Python 3.14 not used for app |
| uv | Container CLI | ✓ (in image) | bundled in Dockerfile | `uv run spcs` inside container |
| uv (host) | Local dev tests | ✗ | — | Run tests via `docker compose exec app uv run pytest …` |
| DATABASE_URL | Integration tests | ✓ (Compose env) | postgresql+psycopg://… | Skip with pytest.skip when unset |

**Missing dependencies with no fallback:**
- None for Docker-based workflow (primary OPS-01 path).

**Missing dependencies with fallback:**
- Host `uv` missing — use `docker compose exec app` for all CLI and test commands.

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest ≥8.3 |
| Config file | `pyproject.toml` `[tool.pytest.ini_options]` |
| Quick run command | `docker compose exec -T app uv run pytest tests/unit/test_completeness_service.py -x` |
| Full suite command | `docker compose exec -T app uv run pytest tests/ -x -m "not integration"` then integration subset |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| COMP-01 | Six present/missing flags per student | integration | `pytest tests/integration/test_completeness_report.py::test_view_six_rows_per_student -x -m integration` | ❌ Wave 0 |
| COMP-02 | Missing types explicitly listed (not omitted) | unit | `pytest tests/unit/test_completeness_service.py::test_missing_types_includes_all_absent -x` | ❌ Wave 0 |
| COMP-03 | Cohort flat report with filters and sort | integration | `pytest tests/integration/test_completeness_report.py::test_cohort_report_filters_and_sort -x -m integration` | ❌ Wave 0 |
| COMP-04 | Per-student six-row checklist with MISSING | integration | `pytest tests/integration/test_completeness_report.py::test_student_checklist_paths -x -m integration` | ❌ Wave 0 |
| COMP-05 | Re-scan refreshes links (existing) | integration | `pytest tests/integration/test_document_scan.py::test_rescan_idempotent -x -m integration` | ✅ existing |
| OPS-01 | Docker workflow documented | manual | README contains import/scan/report exec examples | ❌ Wave 0 (README) |

### Sampling Rate

- **Per task commit:** `pytest tests/unit/test_completeness_service.py -x`
- **Per wave merge:** `pytest tests/integration/test_completeness_report.py -x -m integration`
- **Phase gate:** Full suite green before `/gsd-verify-work`

### Wave 0 Gaps

- [ ] `alembic/versions/004_completeness_status.py` — creates view for COMP-01/COMP-02
- [ ] `src/spcs/services/completeness.py` — service + dataclasses for COMP-03/COMP-04
- [ ] `tests/unit/test_completeness_service.py` — missing_types aggregation, score formatting, empty missing → `—`
- [ ] `tests/integration/test_completeness_report.py` — view rows, never-scanned student, partial links, `--class`/`--year` filters
- [ ] `tests/integration/test_migrations.py` — extend to verify `completeness_status` view exists post-upgrade
- [ ] `README.md` — OPS-01 workflow section with copy-paste Docker commands

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|------------------|
| V2 Authentication | no | Deferred ENH-04 |
| V3 Session Management | no | CLI batch tool |
| V4 Access Control | no | Single admin; no RBAC in v1 |
| V5 Input Validation | yes | `normalize_student_number()` on `report student` arg; parameterized SQL for `--class`/`--year` |
| V6 Cryptography | no | No secrets in report path |

### Known Threat Patterns for Stack

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| SQL injection via filter flags | Tampering | SQLAlchemy `text()` with bound params (`:class_name`, `:year`) — never f-string user input |
| Path traversal via stored relative_path | Info disclosure | Display DB-stored paths only; do not resolve to filesystem at report time |
| Misleading completeness (stale data) | Repudiation | Document scan-before-report in README; D-03 accepts staleness |

## Sources

### Primary (HIGH confidence)

- Project `04-CONTEXT.md` — locked decisions D-01 through D-20
- Project `ARCHITECTURE.md` Pattern 3 — completeness matrix SQL
- Project `src/spcs/cli.py` — Typer/Rich patterns
- Project `alembic/versions/001_initial_schema.py`, `002_seed_document_types.py` — schema and type names
- Project `src/spcs/services/document_scan.py` — COMP-05 existing re-scan

### Secondary (MEDIUM confidence)

- [Alembic op.execute for views](https://learnbatta.com/blog/alembic-ddl-operations/) — view creation pattern
- [PostgreSQL string_agg / FILTER](https://www.postgresql.org/docs/17/functions-aggregate.html) — missing_types aggregation
- [Typer nested subcommands](https://typer.tiangolo.com/tutorial/subcommands/nested-subcommands/) — `add_typer` pattern
- [SQLAlchemy text() SELECT](https://docs.sqlalchemy.org/en/20/orm/queryguide/select.html) — read-only view queries

### Tertiary (LOW confidence)

- Stack Overflow LEFT JOIN + aggregate patterns — validated against PostgreSQL docs; filter-in-WHERE pitfall

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — no new packages; patterns verified in codebase and prior phases
- Architecture: HIGH — locked CONTEXT decisions + existing schema align with ARCHITECTURE Pattern 3
- Pitfalls: HIGH — derived from Phase 3 stale-link model and PostgreSQL join semantics

**Research date:** 2026-06-23
**Valid until:** 2026-07-23 (stable stack; view SQL unlikely to change before v2 API)
