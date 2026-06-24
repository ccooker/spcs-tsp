# Feature Research

**Domain:** School student document completeness — v2.0 Web Admin & API layer
**Researched:** 2026-06-23
**Confidence:** HIGH (v2 requirements + existing v1 backend); MEDIUM (industry UX patterns)

## Feature Landscape

### Table Stakes (Users Expect These)

Features school administrators assume exist once they move from CLI to a browser dashboard. Missing these = the web UI feels like a downgrade from `spcs report roster` / `spcs report student`.

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| **Student roster with completeness summary (API-01)** | Every SIS document module shows a list with present/missing status — GEGI Folders Audit, Anthology Document Tracking, Regent Documents report all start with a filterable student list | LOW | **Depends on:** `CompletenessService.get_cohort()` (shipped). Expose as `GET /students` with `score` (e.g. `4/6`), `status`, `missing_types`, pagination, and optional `class`/`year` query params matching CLI `--class` / `--year`. |
| **Per-student document checklist (API-02)** | Admins drill from list to see all six document types with present/missing and file path — mirrors `spcs report student {number}` | LOW | **Depends on:** `CompletenessService.get_checklist()` (shipped). Return header (name, class, year, score) + six rows with `document_type`, `is_present`, `relative_path`. 404 when student not found. |
| **Completeness matrix view (UI-02)** | Industry gold standard: student rows × document-type columns with green/red (or ✓/✗) cells — GEGI Folders Audit, Genesis Document Flags | MEDIUM | **Depends on:** API-01 extended with per-type booleans (or dedicated matrix endpoint). Frontend renders grid; TanStack Table or CSS grid. Six fixed columns: Picture, Academic, ECA, Reference, Testimonial, Transcript. |
| **Search and filter (UI-03)** | Staff work by class/cohort and hunt individuals by number or name — table stakes in Schoolites, OpenEduCat, Anthology reports | LOW–MEDIUM | **Depends on:** API-01 query params: `q` (number/name), `class`, `year`, `status` (`complete`/`incomplete`). Client-side filter acceptable only for small cohorts; server-side required at scale. |
| **CSV export of completeness report (UI-04)** | Registrars email follow-up lists to teachers — Anthology and GEGI both offer export-to-Excel/CSV from the same report on screen | LOW | **Depends on:** API-01 data shape (same as CLI roster). Either client-side CSV from JSON or `GET /reports/completeness?format=csv`. Match CLI columns: student_number, name, class, year, score, status, missing_types. |
| **Import and scan triggers (API-03)** | Web admin must refresh data without `docker compose exec` — school APIs commonly expose batch operations (Genesis zip import, Spring Boot async CSV upload) | MEDIUM | **Depends on:** `StudentImportService.run(path)` + `DocumentScanService.run()` (shipped). POST endpoints accept CSV path (mounted volume) or multipart upload to temp path. Return run ID + summary counts; surface `import_runs` / `scan_runs` status. Long runs may need async job + poll. |
| **Last-run operational context** | Admins ask "when was this data last refreshed?" before trusting the matrix | LOW | **Depends on:** `scan_runs`, `import_runs`, `audit_log` tables (shipped). Dashboard header: last scan timestamp, files linked, orphan count. Without this, stale data erodes trust. |
| **HTTP health and Docker serving (INFR-05/06)** | Internal tools still need `GET /health` for Compose restarts and ops | LOW | FastAPI `/health` + static React build behind Compose. v1 app container currently idles; v2 adds uvicorn process. |
| **Loading, empty, and error states in UI** | Blank screen or silent failure is unacceptable for non-technical staff | LOW | Standard SPA patterns: skeleton on fetch, "No students — run import first" empty state, toast on API 5xx. CLI already prints these messages; web must match. |
| **Sort by most incomplete first** | Prioritize follow-up work — v1 CLI sorts cohort by ascending score | LOW | **Depends on:** existing `ORDER BY present_count ASC` in `CompletenessService` SQL. Default API/UI sort; allow column override later. |

### Differentiators (Competitive Advantage)

Features that are not universal in commercial SIS document modules but align with SPCS core value and v2.0 scope. These set the product apart without expanding into full SIS territory.

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| **Enterprise Bento grid dashboard (UI-01)** | Dense, scannable layout — summary tiles (total students, complete %, missing count, last scan) plus matrix and filters in one view | MEDIUM | User-specified aesthetic. Tailwind CSS Grid + shadcn Card blocks; not a generic data-table-only admin. Differentiator is UX polish for internal staff, not new data. |
| **Disk-native workflow (no upload UI)** | Admins keep existing `data/Student/` folder discipline; web triggers scan instead of re-uploading files | LOW | **Depends on:** read-only volume mount (shipped). Contrast with Parchment/EnrollWise cloud upload. v2 "Refresh" = API-03 scan trigger, not file picker. |
| **Single import+scan CLI command (ENH-01)** | Reduces Docker exec steps for power users and scripted onboarding | LOW | **Depends on:** existing import + scan services. `spcs import-and-scan <csv>` chains both; same domain logic API-03 will call. Complements web without duplicating business rules. |
| **OpenAPI-documented internal API** | Future integrations (reporting scripts, another school's tooling) without reverse-engineering CLI | LOW | FastAPI auto-generates `/docs`. Differentiator for a small internal tool vs. opaque vendor APIs. |
| **Orphan file visibility in dashboard** | Surfaces misnamed files on disk — Genesis "Orphans" subtab pattern | LOW–MEDIUM | **Depends on:** `ScanOrphan` model + scan service (shipped). Not in v2 requirements but high-value tile or secondary panel; expose via `GET /scan/orphans` if added. |
| **Drill-down from matrix cell to checklist** | Click student row or missing cell → per-student detail with paths | LOW | **Depends on:** API-02 + UI routing. Standard pattern; high impact when combined with Bento layout. |
| **Completeness score badge (`N/6`)** | Quick numeric signal without reading six columns | LOW | Already in v1 CLI output; carry into API JSON and matrix row header. |
| **Audit trail surfacing** | Import/scan events recorded for future FERPA — show recent ops on dashboard | LOW | **Depends on:** `audit_log` + run tables (shipped). v2 can show last 5 events without full RBAC (ENH-04 deferred). |

### Anti-Features (Commonly Requested, Often Problematic)

Features that seem natural for a "web admin" but conflict with v2.0 scope, school constraints, or the existing CLI-first architecture.

| Feature | Why Requested | Why Problematic | Alternative |
|---------|---------------|-----------------|-------------|
| **In-app file upload** | "Let me fix missing docs in the browser" | Duplicates storage, bypasses naming conventions, out of scope per REQUIREMENTS.md | Staff add files to `data/Student/` folders using existing names, then trigger scan (API-03) |
| **Real-time filesystem watching** | "Auto-update when files land" | Brittle in Docker; explicitly deferred (ENH-05) | On-demand scan button + ENH-01 combined CLI workflow |
| **RBAC / login in v2.0** | Security best practice | Trusted internal network; ENH-04 deferred; adds auth complexity before UI proven | Network-level access control; add auth before any external exposure |
| **Per-student document exceptions (ENH-03)** | Exchange students lack certain categories | False reds until implemented; scope creep for v2 | Defer; document workaround (ignore known cases) until ENH-03 phase |
| **Near-match filename diagnostics (ENH-02)** | "Why didn't AC12345.pdf link?" | Requires fuzzy matching UX and backend rules not in v1 | Defer; orphan report + manual filename fix + rescan |
| **Inline CSV editing in browser** | Spreadsheet UX for student records | Reimplements SIS; validation logic already in import pipeline | Upload CSV to mounted path + API-03 import trigger; keep source of truth in school's export tool |
| **WebSocket live scan progress** | Fancy progress bars | Scan is seconds–minutes for single school; SSE/poll simpler | Return `scan_run_id`; poll `GET /scan/runs/{id}` until complete |
| **PDF preview / document viewer in v2** | Click to see the transcript | Path serving + auth + MIME handling; files on read-only mount | v2 shows `relative_path` in checklist; preview deferred |
| **Student/parent self-service portal** | Families upload their own docs | Different product (EnrollWise); staff-only scope | Staff-operated dashboard only |
| **Full student CRUD via web** | "Edit student name in UI" | v2 is completeness visibility, not SIS replacement | Re-import CSV for demographic updates; API read-focused |
| **Transcript generation / editing** | Registrars want to produce PDFs | Different domain entirely | Link existing `TR{n}.pdf` files only |
| **Configurable document types in UI** | Schools want custom categories | v1/v2 fixed six types; high schema + UX cost | Fixed six categories; configurability is post-v2 |
| **Drag-and-drop Bento widget layout** | Customizable dashboard | `react-grid-layout` complexity; user asked for Bento aesthetic not draggable CMS | Fixed responsive Bento grid layout |

## Feature Dependencies

```
[v1 CLI Backend — SHIPPED]
    ├── CompletenessService (get_cohort, get_checklist)
    ├── StudentImportService.run()
    ├── DocumentScanService.run()
    ├── scan_runs / import_runs / audit_log / completeness_status view
    └── Docker volume: data/Student/ (read-only)

[INFR-05 FastAPI HTTP server]
    └──requires──> [v1 CLI Backend services — no logic duplication]

[API-01 Student roster endpoint]
    └──requires──> [CompletenessService.get_cohort]
    └──requires──> [INFR-05]

[API-02 Per-student checklist endpoint]
    └──requires──> [CompletenessService.get_checklist]
    └──requires──> [INFR-05]

[API-03 Import / scan triggers]
    └──requires──> [StudentImportService + DocumentScanService]
    └──requires──> [INFR-05]
    └──enhances──> [API-01/02 data freshness]

[ENH-01 import-and-scan CLI]
    └──requires──> [StudentImportService + DocumentScanService]
    └──parallel──> [API-03] (same orchestration, different entrypoint)

[INFR-06 React SPA]
    └──requires──> [INFR-05 + API-01 at minimum]

[UI-01 Bento dashboard]
    └──requires──> [INFR-06]
    └──requires──> [API-01 + last-run metadata]
    └──enhances──> [UI-02, UI-03, UI-04 layout shell]

[UI-02 Completeness matrix]
    └──requires──> [API-01 with per-type flags]
    └──requires──> [UI-01 or standalone route]

[UI-03 Search / filter]
    └──requires──> [API-01 query parameters]
    └──enhances──> [UI-02 matrix filtering]

[UI-04 CSV export]
    └──requires──> [API-01 roster shape]
    └──conflicts──> [client-only export at scale] (prefer server CSV for large cohorts)

[Orphan panel — optional v2+]
    └──requires──> [ScanOrphan data from v1 scan]
    └──enhances──> [UI-01 summary tiles]
```

### Dependency Notes

- **API layer must call existing services, not re-query SQL ad hoc:** `CompletenessService`, `StudentImportService`, and `DocumentScanService` are the single source of truth; FastAPI routes are thin adapters (ARCHITECTURE.md pattern).
- **UI cannot read filesystem directly:** All document state comes from last scan in PostgreSQL; "Refresh" always means API-03 scan trigger.
- **Matrix view (UI-02) may need API-01 enrichment:** Cohort SQL currently returns aggregate `missing_types` string; matrix needs six booleans per student — extend service or add `GET /reports/matrix` without duplicating completeness logic.
- **API-03 import path:** CSV must land on a path visible inside the container (mounted `data/templates/` or upload-to-temp); same constraint as CLI `spcs import students /app/data/templates/students.csv`.
- **ENH-01 is independent of web but shares orchestration with API-03:** Implement as shared `ImportScanWorkflow` used by CLI and API to avoid drift.

## MVP Definition

### Launch With (v2.0)

Minimum for v2.0 milestone — web/API parity with CLI completeness workflow plus ENH-01.

- [ ] **API-01** — Paginated student roster with completeness summary — essential; UI cannot exist without it
- [ ] **API-02** — Per-student six-type checklist with paths — essential for drill-down
- [ ] **API-03** — Trigger import and scan — essential; replaces `docker compose exec` for refresh
- [ ] **INFR-05** — FastAPI in Docker with health check — essential transport
- [ ] **UI-01** — Bento grid dashboard shell with summary tiles — user's chosen UX frame
- [ ] **UI-02** — Completeness matrix — core value visualization (replaces mental model of six folders)
- [ ] **UI-03** — Search/filter by number, name, class, status — table stakes for daily use
- [ ] **UI-04** — CSV export — staff follow-up workflow
- [ ] **INFR-06** — React SPA served via Compose — delivery mechanism
- [ ] **ENH-01** — Single `import-and-scan` CLI — reduces ops friction; low cost, high ops value

### Add After v2.0 Validation (v2.x)

- [ ] **Orphan file panel on dashboard** — data exists in v1; surfacing helps naming fixes
- [ ] **Scan/import run history page** — list past runs with counts from `scan_runs` / `import_runs`
- [ ] **Server-side CSV export endpoint** — when cohort size makes client export slow
- [ ] **API pagination cursors** — when student count exceeds comfortable page size
- [ ] **Document path copy-to-clipboard** — small UX win for staff locating files on disk

### Future Consideration (post-v2.0)

- [ ] **ENH-03 Per-student exceptions** — reduces false reds in matrix
- [ ] **ENH-04 RBAC** — before any external or multi-school exposure
- [ ] **ENH-05 Scheduled scan** — cron without filesystem watchers
- [ ] **ENH-02 Near-match diagnostics** — misnamed file hints
- [ ] **Document preview API** — authenticated file serve from read-only mount
- [ ] **Configurable document requirements** — beyond fixed six types

## Feature Prioritization Matrix

| Feature | User Value | Implementation Cost | Priority | v2 Requirement |
|---------|------------|---------------------|----------|----------------|
| API-01 roster endpoint | HIGH | LOW | P1 | API-01 |
| API-02 checklist endpoint | HIGH | LOW | P1 | API-02 |
| API-03 import/scan triggers | HIGH | MEDIUM | P1 | API-03 |
| INFR-05 FastAPI + health | HIGH | LOW | P1 | INFR-05 |
| UI-02 completeness matrix | HIGH | MEDIUM | P1 | UI-02 |
| UI-03 search/filter | HIGH | LOW | P1 | UI-03 |
| UI-04 CSV export | HIGH | LOW | P1 | UI-04 |
| UI-01 Bento dashboard shell | MEDIUM | MEDIUM | P1 | UI-01 |
| INFR-06 React SPA in Compose | HIGH | MEDIUM | P1 | INFR-06 |
| ENH-01 import-and-scan CLI | MEDIUM | LOW | P1 | ENH-01 |
| Last scan / import summary tiles | MEDIUM | LOW | P2 | (supports UI-01) |
| Orphan file panel | MEDIUM | LOW | P2 | (optional) |
| OpenAPI `/docs` | LOW | LOW | P2 | (FastAPI default) |
| Server-side CSV endpoint | MEDIUM | LOW | P3 | (alternative to UI-04 client export) |
| Document preview | MEDIUM | HIGH | P3 | Out of scope v2 |

**Priority key:**
- P1: Must have for v2.0 launch (maps to REQUIREMENTS.md)
- P2: Should have soon after launch if time permits
- P3: Defer to post-v2.0

## Competitor Feature Analysis

| Feature | GEGI Folders Audit | Anthology Document Tracking | Genesis SIS Documents | SPCS v2.0 Approach |
|---------|-------------------|------------------------------|------------------------|-------------------|
| Student × doc type matrix | ✓ green/red grid | ✓ status report | ✓ Document Flags | UI-02 matrix over API-01 |
| Filter by missing/complete | ✓ | ✓ status filters | ✓ | UI-03 `status` filter |
| Per-student drill-down | ✓ review link | ✓ | ✓ checklist | API-02 + UI route |
| CSV/Excel export | ✓ | ✓ Export to Excel | ✓ | UI-04 |
| Trigger rescan / refresh | ✓ upload workflow | — | ✓ zip import | API-03 scan; no upload |
| Per-student exceptions | ✓ "Not required" | — | — | Deferred ENH-03 |
| Orphan files | — | — | ✓ Orphans subtab | v1 data; optional v2 panel |
| Batch import | Native SIS | — | ✓ one-time upload | API-03 + ENH-01 CLI |
| Enterprise dashboard UX | Traditional ERP | SSRS reports | SIS tabs | Bento grid (UI-01) |
| Parent portal | — | — | — | Out of scope |

## Sources

- [GEGI Folders Audit](https://gegi.freshdesk.com/support/solutions/articles/24000017935-folders-audit-tracking-the-required-student-documents) — matrix, filters, exceptions, export patterns (MEDIUM confidence — websearch)
- [Anthology Document Tracking](https://help.anthology.com/CNS/25.2/WebClient/Content/GR/CM/p_DocTracking.htm) — status filters, CSV export (MEDIUM confidence — websearch)
- [Genesis SIS — Manage Student Documents](https://support-sis.genesisedu.com/support/solutions/articles/151000075889-manage-student-documents) — orphans, document flags (MEDIUM — prior research)
- [Regent Reports: Student Documents](https://regenteducation.atlassian.net/wiki/spaces/CZ/pages/883589379/Reports+Student+-+Documents) — missing-doc report filters (MEDIUM — websearch)
- [SPCS PROJECT.md](../PROJECT.md) — v2.0 scope and constraints (HIGH — authoritative)
- [SPCS REQUIREMENTS.md](../REQUIREMENTS.md) — API-01–03, UI-01–04, ENH-01, INFR-05/06 (HIGH — authoritative)
- [v1.0 REQUIREMENTS archive](../milestones/v1.0-REQUIREMENTS.md) — deferred v2 items ENH-02–05 (HIGH)
- `src/spcs/services/completeness.py` — `get_cohort`, `get_checklist` (HIGH — codebase)
- `src/spcs/services/student_import.py`, `document_scan.py` — API-03 / ENH-01 dependencies (HIGH — codebase)

---
*Feature research for: SPCS v2.0 Web Admin & API — admin dashboard + REST API for document completeness*
*Researched: 2026-06-23*
