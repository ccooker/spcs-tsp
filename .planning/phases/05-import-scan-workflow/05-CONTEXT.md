# Phase 5: Import-Scan Workflow - Context

**Gathered:** 2026-06-23
**Status:** Ready for planning

<domain>
## Phase Boundary

Administrators can refresh roster and document links in one CLI step — import a CSV, then scan all six document folders, with a combined summary. Phase 5 delivers ENH-01 only: a single Typer command chaining existing `StudentImportService` and `DocumentScanService`, idempotent with running the two commands separately, and README updated to document the combo as the recommended admin refresh path. No REST API (Phase 6), no web UI, no new import/scan business logic, no workflow run ID schema, no rollback of committed imports.

</domain>

<decisions>
## Implementation Decisions

### Command Naming & CLI Structure
- **D-01:** **Flat command** — `spcs import-and-scan <csv>` as a top-level Typer command (not nested under `workflow` or named `refresh`).
- **D-02:** **Required positional CSV path** — same argument pattern as `spcs import students <csv>`; no optional `--file` flag and no scan-only mode (use existing `spcs scan documents` for that).
- **D-03:** **Keep individual commands first-class** — `spcs import students` and `spcs scan documents` remain unchanged and fully supported for partial operations (re-scan without re-import, etc.).
- **D-04:** **Shared workflow service** — orchestration lives in a new service module (e.g., `ImportScanWorkflow`) that calls `StudentImportService.run()` then `DocumentScanService.run()`; Phase 6 API-03 will reuse this — not CLI-only inline chaining.

### Failure & Exit Policy
- **D-05:** **Skip scan on import failure** — if import fails (header mismatch or any rejected rows), do not run scan; exit 1 immediately after rendering import summary/errors (matches current `import students` behavior extended to combo).
- **D-06:** **Import stays committed if scan fails** — import and scan are separate transactions (no rollback); on scan failure show import summary plus scan error, exit 1.
- **D-07:** **Exit 1 on either failure** — combined command exits 0 only when both import and scan succeed.
- **D-08:** **Missing-file warning non-blocking** — post-import warning about students with no matching files (Phase 2 D-08) does not block scan or cause exit 1; scan proceeds normally.

### Combined Summary Output
- **D-09:** **Two sequential Rich tables** — reuse existing `_render_summary` and `_render_scan_summary` from `cli.py`; no unified "Refresh Summary" table.
- **D-10:** **Both run IDs shown** — display Import run ID and Scan run ID separately; no new workflow-level run ID or schema change.
- **D-11:** **Import failure output** — show import summary and row/header errors; omit scan section entirely.
- **D-12:** **Scan failure output** — show successful import summary first, then scan error message (admin must see import succeeded even when mount validation fails).

### README Documentation
- **D-13:** **Combo as primary path** — README admin workflow leads with `spcs import-and-scan` as the recommended refresh command (ROADMAP success criterion 4).
- **D-14:** **Advanced subsection for individual commands** — document `spcs import students` and `spcs scan documents` under an "Advanced / step-by-step" section for partial operations.
- **D-15:** **Reports as step 2** — after combo refresh, README shows report commands (`spcs report roster`, `spcs report student`) as the next step.
- **D-16:** **Full docker compose exec example** — copy-paste example using existing template path pattern: `docker compose exec app uv run spcs import-and-scan /app/data/templates/students.csv`.

### Claude's Discretion
- Exact service module and class name (`workflow.py`, `ImportScanWorkflow`, return type).
- Typer registration pattern (top-level `@app.command` vs new Typer sub-app).
- Integration test scope: idempotency test comparing combo output/DB state vs sequential `import students` then `scan documents`.
- Whether workflow service adds a combined audit event or relies solely on existing per-operation audit entries.
- Exact README section headings and wording for primary vs advanced workflow.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Requirements & Roadmap
- `.planning/REQUIREMENTS.md` — ENH-01 requirement definition
- `.planning/ROADMAP.md` — Phase 5 goal, success criteria, dependency on Phase 4
- `.planning/PROJECT.md` — Core value, v2.0 build order (ENH-01 early), CLI workflow context

### Prior Phase Context
- `.planning/phases/02-student-import/02-CONTEXT.md` — Import validation, exit codes, post-import missing-file warning (D-08)
- `.planning/phases/03-file-discovery-linking/03-CONTEXT.md` — Scan service, mount validation, idempotent re-scan
- `.planning/phases/04-completeness-operations/04-CONTEXT.md` — Report commands, OPS-01 README workflow (individual import/scan steps deferred ENH-01 to this phase)

### Research & Architecture
- `.planning/research/ARCHITECTURE.md` — Pattern 6: ENH-01 workflow composition; shared orchestrator; v2 write flow diagram
- `.planning/research/FEATURES.md` — ENH-01 as shared `ImportScanWorkflow` for CLI + API-03
- `.planning/research/PITFALLS.md` — Stale data without scan; ENH-01 atomic-from-user-perspective guidance

### Live CLI & Services
- `src/spcs/cli.py` — Existing Typer groups, `_render_summary`, `_render_scan_summary`; extend with `import-and-scan` command
- `src/spcs/services/student_import.py` — `StudentImportService.run(path)` → `ImportResult`
- `src/spcs/services/document_scan.py` — `DocumentScanService.run()` → `ScanResult`
- `src/spcs/services/mount_validator.py` — `MountValidationError` handling pattern from `scan documents`
- `README.md` — OPS-01 admin workflow section to update (primary combo + advanced individual commands)

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- **`StudentImportService` / `DocumentScanService`:** Full import and scan logic already implemented; Phase 5 is pure orchestration + CLI wiring.
- **`_render_summary` / `_render_scan_summary`:** Rich table renderers in `cli.py` — reuse verbatim for combo output (D-09).
- **`ImportResult` / `ScanResult`:** Typed result dataclasses with run IDs and metric counts for summary rendering.

### Established Patterns
- **Typer command groups:** `import`, `scan`, `report` sub-apps; combo is a new top-level command per D-01.
- **Exit codes:** Import exits 1 on rejected/header errors; scan exits 1 on mount failure — combo inherits both (D-07).
- **Separate transactions:** Import commits before scan starts; no cross-operation rollback infrastructure exists.
- **Service layer boundary:** Business logic in `services/`; CLI is thin handler calling services — workflow service follows same pattern for API reuse (D-04).

### Integration Points
- **New service module** — `ImportScanWorkflow` (or equivalent) orchestrating import then scan with D-05–D-08 policy.
- **`cli.py`** — register `import-and-scan` command; delegate to workflow service; call existing renderers.
- **`README.md`** — restructure admin workflow: combo primary (D-13), reports step 2 (D-15), advanced individual commands (D-14).
- **Phase 6 API-03** — will import the same workflow service for `POST /api/workflow/import-and-scan` (not in Phase 5 scope but informs service design).

</code_context>

<specifics>
## Specific Ideas

- Flat `import-and-scan` name matches REQUIREMENTS.md wording and is immediately discoverable for admins running `docker compose exec`.
- Keeping individual commands supports the common "files arrived on disk, just re-scan" workflow without requiring a CSV.
- Two-table output preserves familiarity — combo output looks like running the two commands back-to-back, which aids idempotency verification.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope.

</deferred>

---

*Phase: 5-Import-Scan Workflow*
*Context gathered: 2026-06-23*
