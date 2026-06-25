# Phase 8: Dashboard Features - Context

**Gathered:** 2026-06-25
**Status:** Ready for planning

<domain>
## Phase Boundary

Administrators can analyze, filter, and export completeness data in the browser. Phase 8 delivers UI-02 (completeness matrix), UI-03 (student search and filter), UI-04 (CSV export), and per-student drill-down from matrix or search results. Builds on the Phase 7 dashboard shell (`web/` SPA, sidebar layout, React Query hooks, live API data). No RBAC/auth (ENH-04), no header operation triggers (import/scan buttons), no near-match diagnostics (ENH-02), no per-student exceptions (ENH-03), no drag-and-drop widgets, no in-app file upload.

</domain>

<decisions>
## Implementation Decisions

### Sidebar & Page Layout (UI-02, UI-03, UI-04)
- **D-01:** **Three new pages** — Matrix, Students (search/filter list), and Export; each gets a sidebar nav item per Phase 7 D-06.
- **D-02:** **Dashboard home unchanged** — Existing Bento overview stays at `/`; Matrix, Students, and Export are separate routes (not home page replacement).
- **D-03:** **Nav labels** — "Matrix", "Students", "Export" (concise; matches ROADMAP terminology).
- **D-04:** **Students vs Matrix split** — Students page = flat searchable list (CLI roster style); Matrix page = wide grid with six document-type columns. Complementary views of the same cohort data.

### Completeness Matrix (UI-02)
- **D-05:** **Cell indicators** — ✓ / ✗ icons: green check for present, red X for missing (not text badges or dots-only).
- **D-06:** **Identity columns** — Student number, Name, Class, Year on the left, then six doc-type columns, then Score column.
- **D-07:** **Large cohort handling** — Scrollable table with sticky header row and sticky left identity columns (no pagination, no virtual scroll library required this phase).
- **D-08:** **Doc column headers** — Full display names: Picture, Academic, ECA, Reference, Testimonial, Transcript (from `document_types` seed / API names).

### Search & Filter (UI-03)
- **D-09:** **Shared filter bar** — Same filter controls on both Matrix and Students pages; filters apply to whichever view is active.
- **D-10:** **Four filter fields** — Text search (student number/name), Class dropdown, Year dropdown, Status (Complete / Incomplete / All).
- **D-11:** **Server-side filtering** — Extend API with `q`, `class`, `year`, and `status` query params; do not rely on client-only filter over full roster fetch (API currently supports `class` and `year` only).
- **D-12:** **Debounced live search** — Text search updates results after ~300ms pause (not submit-on-Enter, not instant per-keystroke).

### Student Drill-Down (ROADMAP success criterion 3)
- **D-13:** **Dedicated detail page** — Route `/students/:studentNumber` (or equivalent) with full checklist; not modal/sheet or inline expansion.
- **D-14:** **Row click navigation** — Click anywhere on a student row opens drill-down in Matrix, Students list, and the Dashboard "Needs attention" preview table (unlocks Phase 7 D-11 deferral).
- **D-15:** **Checklist content** — Match API/CLI exactly: six rows with document type name, Present/Missing status, `relative_path` or `MISSING`; uses existing `GET /api/v1/students/{student_number}`.

### CSV Export (UI-04)
- **D-16:** **Export page + quick action** — Dedicated Export page with download button and filter summary; also a quick Export button in the shared filter bar on Matrix and Students pages.
- **D-17:** **Export current filters** — CSV reflects active class/year/status/search filters (what admin sees on screen), not always full cohort.
- **D-18:** **Server-generated CSV** — New API endpoint streams CSV (not client-built from JSON); supports large cohorts (~500–1000 students).
- **D-19:** **CLI roster columns** — Export columns match CLI cohort report: `student_number`, `full_name`, `class_name`, `year`, `score`, `status`, `missing_types`; sort lowest-score-first (Phase 4 D-08, D-11).

### Claude's Discretion
- Exact route paths (`/matrix`, `/students`, `/export`) and React Router layout nesting under `DashboardLayout`.
- API extensions: filter param names, pagination defaults for filtered roster, matrix data shape (extend roster with six booleans vs dedicated matrix endpoint vs derive from checklist service without N+1).
- CSV export endpoint path (e.g., `GET /api/v1/students/export.csv` per ARCHITECTURE.md) and `Content-Disposition` filename.
- Debounce exact milliseconds, dropdown population (distinct class/year values from API or client cache).
- Matrix table implementation (CSS sticky + shadcn Table vs TanStack Table v8 per STACK.md).
- Sidebar active-state styling and mobile sidebar behavior for four nav items.
- Loading/empty/error states for filtered views and export failures.
- Whether Export page shows read-only filter summary synced from URL params or local filter state.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Requirements & Roadmap
- `.planning/REQUIREMENTS.md` — UI-02, UI-03, UI-04; out-of-scope (no RBAC, no upload)
- `.planning/ROADMAP.md` — Phase 8 goal and four success criteria (matrix, search/filter, drill-down, CSV export)
- `.planning/PROJECT.md` — v2.0 stack, core value, build order

### Prior Phase Context
- `.planning/phases/07-admin-dashboard-shell/07-CONTEXT.md` — D-06 nav extension, D-11 drill-down deferral, D-04 client roster fetch, sidebar layout, Bento home at `/`
- `.planning/phases/06-rest-api/06-CONTEXT.md` — API shapes, `/api/v1` prefix, roster/checklist endpoints, class/year filters
- `.planning/phases/04-completeness-operations/04-CONTEXT.md` — Cohort columns (D-08), score `4/6`, status Complete/Incomplete, missing type display names, lowest-score-first sort, checklist Present/MISSING (D-14–D-16)

### Research & Architecture
- `.planning/research/STACK.md` — TanStack Table v8 for matrix; React Query patterns; shadcn Table/Badge components
- `.planning/research/FEATURES.md` — UI-02 matrix six columns; UI-03 server-side filter params; UI-04 export matching CLI; matrix may need API enrichment
- `.planning/research/ARCHITECTURE.md` — Export flow via API CSV stream; filter query params sketch
- `.planning/research/PITFALLS.md` — Client-only filter at scale; streaming CSV; export columns match CLI

### Live API & Frontend (Phase 8 consumers)
- `src/spcs/api/routes/students.py` — Extend list endpoint filters; add CSV export route
- `src/spcs/schemas/api/students.py` — `StudentListItem`, `StudentDetailResponse`, checklist DTOs
- `src/spcs/services/completeness.py` — `get_cohort()`, `get_checklist()` — source for filters, matrix booleans, export rows
- `web/src/App.tsx` — Add Matrix, Students, Export, and student detail routes
- `web/src/components/layout/AppSidebar.tsx` — Add three nav items with React Router links
- `web/src/components/layout/DashboardLayout.tsx` — Shared layout shell for all routes
- `web/src/lib/api.ts` — Extend with filter params, export download, student detail fetch
- `web/src/hooks/useStudents.ts` — Evolve for server-side filtered/paginated queries
- `web/src/components/dashboard/NeedsAttentionTable.tsx` — Add row click → drill-down (D-14)

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- **`web/src/lib/api.ts`:** `fetchStudentsPage`, `fetchAllStudents`, `StudentListItem` types — base for filtered queries and export trigger.
- **`web/src/hooks/useStudents.ts`:** React Query pattern for roster fetch; extend with filter-aware query keys.
- **`web/src/components/ui/table.tsx`, `badge.tsx`, `input.tsx`, `button.tsx`, `card.tsx`:** shadcn primitives for matrix, filter bar, export UI.
- **`GET /api/v1/students/{student_number}`:** Checklist detail already implemented (API-02); drill-down page consumes directly.
- **`AppSidebar` + `DashboardLayout`:** SidebarProvider shell ready for four nav items and nested routes.

### Established Patterns
- **Lowest-score-first roster sort:** API default; matrix, Students list, and export must preserve order (Phase 4 D-11).
- **404-as-empty for latest runs:** Phase 7 pattern; apply similar empty states for zero filter results.
- **No auth/CORS:** Same-origin `/api/v1/*` fetch; export download via browser navigation or fetch+blob.
- **Health bands / traffic-light colors:** Phase 7 uses green/amber/red for tiles; matrix uses green/red for present/missing only (D-05).

### Integration Points
- **API gap — filters:** `list_students` supports `class` and `year` only; Phase 8 adds `q` and `status` in service layer (not route-only post-filter).
- **API gap — matrix booleans:** Roster returns aggregate `missing_types` string; matrix needs six present/missing cells per row — planner chooses enrichment strategy (extend `StudentListItem`, matrix endpoint, or completeness service batch query).
- **API gap — CSV export:** No export route yet; implement server-side streaming per D-18/D-19.
- **Frontend routing:** Single Dashboard route today; add Matrix, Students, Export, and `/students/:studentNumber` detail under shared layout.
- **Dashboard home:** `NeedsAttentionTable` rows become clickable links per D-14 without removing preview-only top-10 scope.

</code_context>

<specifics>
## Specific Ideas

- Industry-standard completeness matrix: student rows × six document columns with at-a-glance ✓/✗ — the view that replaces mentally checking six folders per student.
- Students list is the "hunt and filter" workflow (by class, name, incomplete status); Matrix is the "scan the whole cohort" workflow.
- Export is what registrars email to teachers — must match CLI roster columns they already know from `spcs report roster`.
- Drill-down from any student row (including Dashboard preview) completes the Phase 7 "read-only rows" limitation.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope.

</deferred>

---

*Phase: 8-Dashboard Features*
*Context gathered: 2026-06-25*
