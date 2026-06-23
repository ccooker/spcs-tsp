# Phase 3: File Discovery & Linking - Context

**Gathered:** 2026-06-22
**Status:** Ready for planning

<domain>
## Phase Boundary

Administrators can scan document folders and have existing files automatically linked to student records by naming convention. Phase 3 delivers LINK-01 through LINK-05 — scan six folders, persist file links in PostgreSQL, idempotent re-scan, and orphan detection. No completeness flags/reports (Phase 4), no near-match diagnostics (v2 ENH-02), no authentication.

</domain>

<decisions>
## Implementation Decisions

### Duplicate File Conflicts
- **D-01:** **Exact canonical name wins** — when multiple files in the same folder match one student + document type, link only the file whose basename exactly matches the canonical pattern (e.g., `AC001234.pdf` wins over `AC001234 (1).pdf`). Extras are skipped, not linked.
- **D-02:** **Audit log only for conflicts** — duplicate-file resolutions are recorded in `audit_log`; do not list each conflict in CLI output (keeps scan summary concise).
- **D-03:** **Same tie-break for Picture** — recursive Picture scan uses the same exact-canonical rule (`{student_number}.jpg` / `.jpeg`); no special newest-mtime behavior for photos.

### Stale Link Behavior (Re-Scan)
- **D-04:** **Clear link when file gone** — if a previously-linked file no longer exists at its stored `relative_path`, delete the `student_documents` row on re-scan. Phase 4 derives "missing" from absence of link rows.
- **D-05:** **Update path when file moved** — if the canonical file exists at a different location within scan depth (e.g., Picture moved to `Archive/2024/`), update `relative_path` to the new location.
- **D-06:** **Summary counts for stale changes** — CLI scan summary shows aggregate counts (`links_cleared`, `links_updated`); no per-row listing in terminal.

### Orphan Reporting (LINK-05)
- **D-07:** **Persist orphans to database** — files on disk matching a naming pattern but with no matching student record are stored in DB (not CLI-only).
- **D-08:** **Scoped per scan run** — orphan records are tied to `scan_run_id`; each scan replaces the orphan snapshot for that run (not cumulative history across all scans).
- **D-09:** **CLI count only** — terminal output shows `orphans_found` count; full orphan path list is queryable from DB by `scan_run_id`.

### Filename Edge Cases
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

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Requirements & Roadmap
- `.planning/REQUIREMENTS.md` — LINK-01 through LINK-05 requirement definitions
- `.planning/ROADMAP.md` — Phase 3 goal, success criteria, dependency on Phase 2
- `.planning/PROJECT.md` — Filename conventions, six folder layout, core value

### Prior Phase Context
- `.planning/phases/01-foundation/01-CONTEXT.md` — Mount validation (D-01–D-05), relative paths (D-09), recursive Picture scan (D-03), schema breadth
- `.planning/phases/02-student-import/02-CONTEXT.md` — Student number normalization (D-05–D-07), post-import file sanity check bridge

### Research (scan/linking pitfalls)
- `.planning/research/PITFALLS.md` — Pitfalls 4 (case sensitivity), 5 (orphans), 8 (idempotent re-scan), 13 (duplicate files)
- `.planning/research/STACK.md` — Python 3.12, Typer CLI, SQLAlchemy 2.0, Alembic
- `.planning/research/ARCHITECTURE.md` — Layered monolith, service boundaries

### Live Schema & Models
- `alembic/versions/001_initial_schema.py` — `student_documents`, `scan_runs`, `document_types` tables
- `alembic/versions/002_seed_document_types.py` — Six document types with filename regex patterns and scan depth
- `src/spcs/models/student_documents.py` — Link model with `uq_student_document` constraint
- `src/spcs/models/scan_runs.py` — Scan run audit model (`files_scanned`, `files_linked`, `orphans_found`)
- `src/spcs/models/document_types.py` — Document category catalog
- `src/spcs/services/mount_validator.py` — `DEFAULT_FOLDERS`, `ScanDepth`, mount re-validation before scan
- `src/spcs/services/student_import.py` — `_student_has_matching_file` (partial matcher to reuse/refactor)
- `src/spcs/paths.py` — `resolve_document_path` for runtime path resolution
- `src/spcs/services/audit.py` — Audit log write patterns

### Live Data Layout
- `data/Student/` — Six subfolders with real student files; Picture has nested Archive/year subfolders and mixed-case extensions

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- **`MountValidator` + `DEFAULT_FOLDERS`:** Folder list and scan depth already defined; call `validate_or_raise()` before scan per Phase 1 D-05.
- **`DocumentType` seed data:** Regex patterns in DB for each category — scan service should load types from DB, not hardcode patterns.
- **`StudentDocument` model:** Unique constraint on `(student_number, document_type_id)` supports idempotent upsert (LINK-04).
- **`ScanRun` model:** Audit record ready; needs service to populate counts.
- **`_student_has_matching_file`:** Phase 2 import sanity check implements partial matching logic — extract shared matcher to avoid drift.
- **`resolve_document_path`:** Validates paths stay under `DATA_ROOT` when resolving stored relative paths.

### Established Patterns
- **Typer CLI + Rich tables:** Phase 2 `import students` command pattern for scan command output.
- **Audit after commit:** Import uses fresh `SessionLocal` for audit events post-transaction (Pitfall 6) — apply same for scan lifecycle events.
- **Relative paths without Student/ prefix:** `DATA_ROOT=/data/Student`; store `Picture/110018.jpg` not `Student/Picture/...`.
- **TEXT student_number PK:** Match using normalized 6-digit padded numbers from Phase 2 import.

### Integration Points
- **`students` table** — inner join target for linking; orphans are files whose extracted student number has no row.
- **`student_documents`** — upsert on re-scan; clear rows when files disappear (D-04).
- **New orphan table (migration needed)** — per D-07/D-08; FK to `scan_runs.id`.
- **Phase 4 (Completeness)** — derives present/missing from presence/absence of `student_documents` rows per student × document type.
- **Phase 2 import sanity check** — should call shared matcher once scan service exists.

</code_context>

<specifics>
## Specific Ideas

- Duplicate conflicts are operational noise — audit trail suffices; admins fix filesystem, not CLI.
- Orphan persistence enables Phase 4 reporting and admin investigation without re-walking disk.
- Lowercase extension normalization keeps paths consistent across Windows-hosted files and Linux container scans.

</specifics>

<deferred>
## Deferred Ideas

- **Near-match diagnostics (ENH-02)** — Files with recognizable student numbers but wrong prefix/extension; user confirmed skip for v1.
- **Completeness flags and reports (COMP-01–04)** — Phase 4 scope; Phase 3 only creates/clears link rows.
- **Non-conforming file quarantine folder** — PITFALLS suggests `Failed/` quarantine; out of scope for v1 scan.

</deferred>

---

*Phase: 3-File Discovery & Linking*
*Context gathered: 2026-06-22*
