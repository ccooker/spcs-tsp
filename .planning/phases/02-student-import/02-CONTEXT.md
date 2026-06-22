# Phase 2: Student Import - Context

**Gathered:** 2026-06-22
**Status:** Ready for planning

<domain>
## Phase Boundary

Administrators can import and update student rosters from CSV with reliable row-level validation, upsert by student number, and import summaries. Phase 2 delivers STUD-01 through STUD-05 — no file scanning, completeness reporting, or authentication yet.

</domain>

<decisions>
## Implementation Decisions

### CSV Column Mapping
- **D-01:** **Strict template headers** — import accepts only the canonical header row; no built-in SIS aliases or YAML mapping file in v1.
- **D-02:** **Two separate columns** for class/year — `class_name` and `year` match the DB schema (not a combined "Class 3A" column).
- **D-03:** **Ship template file** — include `data/templates/students_import_template.csv` in repo with exact headers and one example row.
- **D-04:** **Fail before any rows** on header mismatch — show expected vs actual headers; zero rows processed.

Canonical headers: `student_number`, `full_name`, `class_name`, `year`, `date_of_birth`, `gender`, `contact`, `enrollment_date`.

### Student Number Normalization
- **D-05:** **Left-pad to 6 digits** — numeric IDs padded with leading zeros (e.g., `11018` → `011018`) to align with on-disk filenames like `110018.JPG`.
- **D-06:** **Digits only** — strip whitespace; reject rows containing letters or special characters in `student_number`.
- **D-07:** **Reject if >6 digits** after stripping — quarantine rows with student numbers longer than 6 digits.
- **D-08:** **Post-import file sanity check** — after successful import, warn with count of students having zero matching files in any folder (non-blocking; full matching is Phase 3).

### Row Validation Rules
- **D-09:** **Required fields:** `student_number` and `full_name` — all other profile fields optional; blank optional fields become NULL.
- **D-10:** **ISO 8601 dates only** — `YYYY-MM-DD` for `date_of_birth` and `enrollment_date`; reject `MM/DD/YYYY` and Excel serial numbers with explicit row-level errors.
- **D-11:** **Placeholder → NULL** — `N/A`, `NA`, `-`, and empty strings in optional fields stored as NULL.
- **D-12:** **Reject future DOB** — `date_of_birth` must be in the past; `enrollment_date` may be past or future.

### Duplicates & Re-Import Upsert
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

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Requirements & Roadmap
- `.planning/REQUIREMENTS.md` — STUD-01 through STUD-05 requirement definitions
- `.planning/ROADMAP.md` — Phase 2 goal, success criteria, dependency on Phase 1
- `.planning/PROJECT.md` — Core value, filename conventions, CSV import constraint

### Prior Phase Context
- `.planning/phases/01-foundation/01-CONTEXT.md` — Schema breadth (D-06–D-09), TEXT PK for student_number (D-08), staging tables, audit patterns

### Research (import pitfalls)
- `.planning/research/PITFALLS.md` — Leading-zero mismatch, staging pipeline, duplicate detection, Excel dates, header drift (Pitfalls 1, 2, 10, 11, 14)
- `.planning/research/STACK.md` — Python 3.12, Typer CLI, SQLAlchemy 2.0, Alembic
- `.planning/research/ARCHITECTURE.md` — Layered monolith, service boundaries

### Live Schema & Models
- `alembic/versions/001_initial_schema.py` — students, students_staging, import_runs, import_errors tables
- `src/spcs/models/students.py` — Student model field mapping
- `src/spcs/models/students_staging.py` — Staging row structure
- `src/spcs/models/import_runs.py` — Import batch audit model
- `src/spcs/models/import_errors.py` — Row-level error quarantine model
- `src/spcs/services/audit.py` — Audit log write patterns (reuse for import events)

### Template (to be created in Phase 2)
- `data/templates/students_import_template.csv` — Canonical CSV headers and example row (D-03)

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- **SQLAlchemy models:** `Student`, `StudentsStaging`, `ImportRun`, `ImportError` — schema ready, no import service yet.
- **Audit service:** `src/spcs/services/audit.py` — write structured JSONB events; reuse for import start/complete/failure.
- **DB session:** `src/spcs/db/session.py` — session factory for transactional staging→promote workflow.
- **Bootstrap patterns:** `src/spcs/bootstrap.py` — reference for service initialization and error handling.

### Established Patterns
- **Two-stage import expected:** PITFALLS + Phase 1 schema design assume staging → validate → promote (not direct COPY to `students`).
- **TEXT student_number PK:** No integer coercion; normalization in application layer before insert.
- **Typer CLI stack:** No CLI entrypoint yet — Phase 2 introduces first user-facing command(s).
- **actor='system'** in audit_log until Phase 4 CLI user identity.

### Integration Points
- **students table** — upsert target via `ON CONFLICT (student_number) DO UPDATE`.
- **students_staging + import_runs** — batch-scoped staging keyed by `import_id`.
- **import_errors** — row-level quarantine linked to `import_runs.id`.
- **Phase 3 (Scan)** — consumes normalized `student_number` values; post-import file sanity check is a soft bridge.
- **Phase 4 (Completeness)** — derives student roster from import output.

</code_context>

<specifics>
## Specific Ideas

- Strict template reduces SIS header drift risk; admins must use the shipped CSV template or re-export with matching headers.
- All-or-nothing commit still satisfies STUD-02 row-level errors and STUD-05 summary counts — errors reported from staging validation before any production upsert.
- Post-import warning for students with no on-disk files helps catch Excel leading-zero stripping before Phase 3 scan.

</specifics>

<deferred>
## Deferred Ideas

- **Microsoft credential login + admin-only import** — User mentioned staff login via Microsoft credentials with only admins allowed to import. RBAC/auth is v2 (ENH-04); v1 CLI has no authentication layer. Capture for API/Web UI phase.

</deferred>

---

*Phase: 2-Student Import*
*Context gathered: 2026-06-22*
