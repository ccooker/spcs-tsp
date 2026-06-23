# Phase 4: Completeness & Operations - Context

**Gathered:** 2026-06-23
**Status:** Ready for planning

<domain>
## Phase Boundary

Administrators can see document completeness per student and run the full import → scan → report workflow from CLI inside Docker. Phase 4 delivers COMP-01 through COMP-05 and OPS-01 — missing-doc flags, cohort and per-student reports, on-demand re-scan (via existing scan command), and operational CLI documentation. No web UI (UI-01–04), no CSV export (UI-04), no single import+scan combo (ENH-01), no per-student requirement exceptions (ENH-03), no RBAC/auth (ENH-04).

</domain>

<decisions>
## Implementation Decisions

### Missing Status Storage (COMP-01, COMP-02)
- **D-01:** **Derive at query time** — missing = no `student_documents` row for that student × document type; present = link row exists. Aligns with Phase 3 D-04 (stale links deleted on re-scan).
- **D-02:** **DB view** — create a `completeness_status` SQL view (Alembic migration) so missing/present is explicitly queryable in the database and reusable by CLI and future API.
- **D-03:** **Automatic staleness** — view reflects current link rows only; no stale-age warnings. Data may be stale until next `spcs scan documents` (acceptable per research batch model).
- **D-04:** **Never-scanned = all missing** — students with zero link rows show all six types as missing; no blocking gate before first report.

### Cohort Report Format (COMP-03)
- **D-05:** **Flat list** — one row per student in a Rich table (not wide matrix, not summary-first).
- **D-06:** **Human-readable missing types** — use document type display names from `document_types` seed (e.g., "Academic, Transcript"), not filename prefix codes.
- **D-07:** **Completeness score column** — show `present_count/6` (e.g., `4/6`) on every row.
- **D-08:** **Standard columns** — `student_number`, `full_name`, `class_name`, `year`, `score`, `status`, `missing_types`.

### Report Filters & Defaults
- **D-09:** **All students by default** — cohort report includes complete and incomplete students (not incomplete-only).
- **D-10:** **Optional filters** — `--class` and `--year` Typer flags; omit = no filter (full roster).
- **D-11:** **Sort by score ascending** — most incomplete students (lowest score) appear first.
- **D-12:** **Status column** — `Complete` or `Incomplete`; `missing_types` blank or `—` when student is 6/6 complete.

### Per-Student Checklist (COMP-04)
- **D-13:** **`spcs report student {number}`** — per-student checklist under new `report` Typer group; student number normalized per Phase 2 rules.
- **D-14:** **Six-row table** — one row per document type: type name, status (Present/Missing), `relative_path`.
- **D-15:** **Student header** — show `student_number`, `full_name`, `class_name`, `year`, and score above the checklist table; no last-scan metadata in header.
- **D-16:** **MISSING label** — present rows show `relative_path`; missing rows show `MISSING` in path column.

### CLI Workflow & Audit (COMP-05, OPS-01)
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

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Requirements & Roadmap
- `.planning/REQUIREMENTS.md` — COMP-01 through COMP-05, OPS-01 requirement definitions
- `.planning/ROADMAP.md` — Phase 4 goal, success criteria, dependency on Phase 3
- `.planning/PROJECT.md` — Core value, six folder layout, missing-file constraint

### Prior Phase Context
- `.planning/phases/01-foundation/01-CONTEXT.md` — Schema breadth, `document_types` seed, TEXT PK, audit patterns
- `.planning/phases/02-student-import/02-CONTEXT.md` — Student number normalization, import CLI patterns
- `.planning/phases/03-file-discovery-linking/03-CONTEXT.md` — D-04 stale link clearing, derive-missing-from-absence, scan CLI

### Research
- `.planning/research/ARCHITECTURE.md` — Pattern 3: completeness matrix via cross join + left join; batch workflow diagram (`cli report missing-docs`)
- `.planning/research/FEATURES.md` — Cohort audit report patterns, completeness score, missing detection table-stakes
- `.planning/research/PITFALLS.md` — Idempotency, leading-zero matching

### Live Schema & Models
- `alembic/versions/001_initial_schema.py` — `students`, `student_documents`, `document_types`, `scan_runs`
- `alembic/versions/002_seed_document_types.py` — Six required types with `sort_order` and display metadata
- `src/spcs/models/students.py` — Roster fields for report columns
- `src/spcs/models/student_documents.py` — Link rows completeness derives from
- `src/spcs/models/document_types.py` — Type names and sort order for checklist ordering
- `src/spcs/models/scan_runs.py` — Scan history (not shown in report header per D-15)

### Live CLI & Services
- `src/spcs/cli.py` — Existing `import` and `scan` Typer groups; extend with `report` group
- `src/spcs/services/document_scan.py` — Re-scan service (COMP-05, no changes expected)
- `src/spcs/services/student_import.py` — Import service (OPS-01 workflow step 1)
- `src/spcs/services/student_number.py` — Normalize student number for `report student` lookup

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- **`student_documents` + `document_types`:** Completeness view joins these with `students`; no new link table needed.
- **`DocumentScanService`:** COMP-05 re-scan already implemented; report commands read DB only.
- **Rich table renderers:** `_render_summary` and `_render_scan_summary` in `cli.py` — pattern for cohort and checklist tables.
- **`student_number` normalizer:** Reuse for `report student` argument parsing (6-digit pad).

### Established Patterns
- **Query-time completeness:** ARCHITECTURE Pattern 3 — never walk filesystem at report time.
- **Typer command groups:** `import` and `scan` sub-apps; add parallel `report` sub-app.
- **Relative paths in DB:** Present checklist rows show stored `relative_path` from Phase 3.
- **Post-commit audit:** Import/scan audit patterns; report commands likely read-only (no new audit events required unless planner adds `report.viewed`).

### Integration Points
- **New Alembic migration** — `completeness_status` view (D-02).
- **New service** — `CompletenessService` or equivalent querying the view.
- **`cli.py`** — `report incomplete`, `report student` commands.
- **README.md** — OPS-01 workflow section (D-19).
- **Phase 3 scan** — prerequisite step before meaningful reports; never-scanned students still reportable (all missing).

</code_context>

<specifics>
## Specific Ideas

- Flat roster list fits terminal width better than a six-column matrix; matrix deferred to v2 web UI (UI-02).
- Showing all students with a status column gives registrars a full cohort picture, not just problem cases.
- Lowest-score-first sort surfaces the most urgent follow-ups at the top of the table.
- `MISSING` in the checklist path column makes gaps unambiguous for admins scanning output.

</specifics>

<deferred>
## Deferred Ideas

- **CSV export (UI-04)** — v2 web/API scope; v1 CLI tables only.
- **Single import+scan command (ENH-01)** — v2 enhancement; v1 README documents sequential steps.
- **Per-student requirement exceptions (ENH-03)** — all six types required for every student in v1.
- **CLI audit actor / RBAC (ENH-04)** — keep `actor='system'` per D-18.
- **Stale scan warning** — user declined; automatic view-only model per D-03.
- **Wide matrix terminal view** — user chose flat list per D-05.

</deferred>

---

*Phase: 4-Completeness & Operations*
*Context gathered: 2026-06-23*
