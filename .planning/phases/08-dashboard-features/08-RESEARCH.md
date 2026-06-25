# Phase 8: Dashboard Features - Research

**Researched:** 2026-06-25
**Domain:** React admin dashboard features (matrix, filter, export, drill-down) + FastAPI roster extensions
**Confidence:** HIGH

## Summary

Phase 8 delivers the analytical layer on top of the Phase 7 dashboard shell: a completeness matrix (UI-02), server-side search/filter (UI-03), CSV export (UI-04), and per-student drill-down. The backend already exposes paginated roster and checklist endpoints via `CompletenessService`; the primary gaps are **`q` and `status` filters**, **six per-type presence booleans for the matrix**, and a **streaming CSV export route**. The frontend shell (`DashboardLayout`, React Query, shadcn primitives) is ready — Phase 8 adds four routes, a shared filter bar with URL sync, and three new page components.

**Primary recommendation:** Extend `CompletenessService.get_cohort()` with SQL-level `q`/`status` filters and conditional aggregation for six document booleans; expose enriched roster via existing `GET /api/v1/students`; add `GET /api/v1/students/export.csv` (registered before `/{student_number}`); build matrix with shadcn `Table` + CSS sticky columns (no TanStack Table); sync filter state via React Router search params.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Completeness matrix rendering | Browser / Client | — | UI-02 is pure presentation over roster JSON; sticky scroll is CSS |
| Search & filter (`q`, class, year, status) | API / Backend | Browser (debounce, URL sync) | D-11 requires server-side filtering at cohort scale |
| CSV export | API / Backend | Browser (download trigger) | D-18/D-19: server streams CSV; client only initiates download |
| Per-student drill-down checklist | API / Backend | Browser (detail page) | API-02 already implemented; page consumes `GET /students/{sn}` |
| Filter dropdown options (class/year) | API / Backend | Browser (cache) | Distinct values from DB avoid full-roster client scan |
| Row click navigation | Browser / Client | — | React Router links; no server involvement |
| Matrix doc-type column order/names | Database / Storage | API (pass-through) | `document_types.sort_order` + `folder_name` seed drives column order |

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

#### Sidebar & Page Layout (UI-02, UI-03, UI-04)
- **D-01:** **Three new pages** — Matrix, Students (search/filter list), and Export; each gets a sidebar nav item per Phase 7 D-06.
- **D-02:** **Dashboard home unchanged** — Existing Bento overview stays at `/`; Matrix, Students, and Export are separate routes (not home page replacement).
- **D-03:** **Nav labels** — "Matrix", "Students", "Export" (concise; matches ROADMAP terminology).
- **D-04:** **Students vs Matrix split** — Students page = flat searchable list (CLI roster style); Matrix page = wide grid with six document-type columns. Complementary views of the same cohort data.

#### Completeness Matrix (UI-02)
- **D-05:** **Cell indicators** — ✓ / ✗ icons: green check for present, red X for missing (not text badges or dots-only).
- **D-06:** **Identity columns** — Student number, Name, Class, Year on the left, then six doc-type columns, then Score column.
- **D-07:** **Large cohort handling** — Scrollable table with sticky header row and sticky left identity columns (no pagination, no virtual scroll library required this phase).
- **D-08:** **Doc column headers** — Full display names: Picture, Academic, ECA, Reference, Testimonial, Transcript (from `document_types` seed / API names).

#### Search & Filter (UI-03)
- **D-09:** **Shared filter bar** — Same filter controls on both Matrix and Students pages; filters apply to whichever view is active.
- **D-10:** **Four filter fields** — Text search (student number/name), Class dropdown, Year dropdown, Status (Complete / Incomplete / All).
- **D-11:** **Server-side filtering** — Extend API with `q`, `class`, `year`, and `status` query params; do not rely on client-only filter over full roster fetch (API currently supports `class` and `year` only).
- **D-12:** **Debounced live search** — Text search updates results after ~300ms pause (not submit-on-Enter, not instant per-keystroke).

#### Student Drill-Down (ROADMAP success criterion 3)
- **D-13:** **Dedicated detail page** — Route `/students/:studentNumber` (or equivalent) with full checklist; not modal/sheet or inline expansion.
- **D-14:** **Row click navigation** — Click anywhere on a student row opens drill-down in Matrix, Students list, and the Dashboard "Needs attention" preview table (unlocks Phase 7 D-11 deferral).
- **D-15:** **Checklist content** — Match API/CLI exactly: six rows with document type name, Present/Missing status, `relative_path` or `MISSING`; uses existing `GET /api/v1/students/{student_number}`.

#### CSV Export (UI-04)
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

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within phase scope.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| UI-02 | Completeness matrix view (students × document types) | Extend roster DTO with six `is_present` booleans via SQL pivot in `COHORT_SQL`; `CompletenessMatrix` component with shadcn Table + CSS sticky per 08-UI-SPEC |
| UI-03 | Student search and filter by number, name, class, completeness status | Extend `get_cohort()` + route query params (`q`, `class`, `year`, `status`); `StudentFilterBar` with debounced search and URL sync |
| UI-04 | Admin can export completeness report as CSV from dashboard | `GET /api/v1/students/export.csv` with shared filter params; stdlib `csv` + `StreamingResponse`; fetch+blob download in `ExportPanel` and filter bar quick action |
</phase_requirements>

## Standard Stack

### Core (existing — no version changes)

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| FastAPI | ≥0.138.0 [VERIFIED: pyproject.toml] | REST API, CSV stream | Already serves roster/checklist; sync `def` routes match service layer |
| React | ^19.2.7 [VERIFIED: web/package.json] | Admin SPA | Phase 7 scaffold in place |
| react-router-dom | ^7.18.0 [VERIFIED: web/package.json] | Routes, URL filter sync | Nested routes under `DashboardLayout`; `useSearchParams` for filter state |
| @tanstack/react-query | ^5.101.1 [VERIFIED: web/package.json] | Server state | Filter-aware query keys; stale-while-revalidate on refetch |
| shadcn/ui v4 | registry [VERIFIED: 08-UI-SPEC] | Table, Card, Input, Button, Badge | Matrix + roster tables; add `select` component this phase |
| lucide-react | ^1.21.0 [VERIFIED: web/package.json] | Check/X icons, nav icons | Matrix cell indicators per D-05 |

### Supporting (add this phase)

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| shadcn `select` | registry add | Class/Year/Status dropdowns | Filter bar per 08-UI-SPEC; run `npx shadcn@latest add select` in `web/` |
| Python `csv` (stdlib) | — | CSV serialization | Export endpoint — no pandas dependency |
| FastAPI `StreamingResponse` | via starlette [CITED: fastapi.tiangolo.com/advanced/custom-response] | CSV download body | Generator yields header row + data rows |

### Explicitly NOT adding

| Library | Reason |
|---------|--------|
| `@tanstack/react-table` | 08-UI-SPEC locks shadcn Table + CSS sticky (D-07); TanStack only if sticky pinning fails |
| Client CSV builder (Papa Parse, etc.) | D-18 requires server-generated CSV |
| Debounce library (lodash, use-debounce) | Single `useEffect` + `setTimeout(300)` sufficient for D-12 |
| Virtual scroll library | Out of scope per D-07 |

**Installation:**
```bash
# Frontend — shadcn select only
cd web && npx shadcn@latest add select

# Backend — no new Python dependencies (stdlib csv)
```

## Package Legitimacy Audit

> Phase 8 installs no new npm/PyPI packages. The shadcn `select` component is copied from the official registry into `web/src/components/ui/select.tsx` (same pattern as Phase 7 primitives).

| Package | Registry | Verdict | Disposition |
|---------|----------|---------|-------------|
| shadcn `select` (registry) | ui.shadcn.com | OK | Approved — official registry per 08-UI-SPEC Registry Safety |
| Python `csv` | stdlib | OK | Approved — no install |

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

## Architecture Patterns

### System Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────┐
│ Browser (React SPA — Phase 8 pages)                                      │
├─────────────────────────────────────────────────────────────────────────┤
│  StudentFilterBar ──URL params (q, class, year, status)──┐            │
│       │                                                     │            │
│       ├── MatrixPage ──► CompletenessMatrix (sticky table) │            │
│       ├── StudentsPage ──► StudentsTable (flat roster)     │            │
│       ├── ExportPage ──► ExportPanel (summary + download)  │            │
│       └── row click ──► StudentDetailPage (checklist)      │            │
│                              │                              │            │
│                    React Query hooks ◄─────────────────────┘            │
└──────────────────────────────┬──────────────────────────────────────────┘
                               │ fetch /api/v1/*
                               ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ FastAPI (extend students.py)                                             │
│  GET /students?q&class&year&status&limit&offset  → enriched roster      │
│  GET /students/meta                               → distinct class/year   │
│  GET /students/export.csv?...                     → StreamingResponse   │
│  GET /students/{sn}                               → checklist (exists)  │
└──────────────────────────────┬──────────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ CompletenessService.get_cohort(q, class, year, status)                   │
│  COHORT_SQL + pivot aggregation on completeness_status view              │
└──────────────────────────────┬──────────────────────────────────────────┘
                               ▼
                    PostgreSQL completeness_status VIEW
```

### Recommended Project Structure

```
web/src/
├── components/
│   ├── filters/
│   │   └── StudentFilterBar.tsx      # shared q/class/year/status + Export CSV
│   ├── matrix/
│   │   └── CompletenessMatrix.tsx    # sticky shadcn Table, ✓/✗ cells
│   ├── students/
│   │   ├── StudentsTable.tsx         # flat roster table
│   │   └── StudentChecklist.tsx      # detail page six-row table
│   ├── export/
│   │   └── ExportPanel.tsx           # filter summary + Download CSV
│   ├── dashboard/
│   │   └── NeedsAttentionTable.tsx   # extend: row click → detail
│   └── layout/
│       └── AppSidebar.tsx            # extend: Matrix, Students, Export NavLinks
├── hooks/
│   ├── useStudents.ts                # evolve: filter params in queryKey
│   ├── useFilteredStudents.ts        # fetch all pages for matrix/list
│   ├── useStudentDetail.ts           # GET /students/{sn}
│   └── useDebouncedValue.ts          # 300ms search debounce
├── lib/
│   ├── api.ts                        # filter params, export download, meta fetch
│   └── filters.ts                    # URL ↔ FilterState helpers
└── pages/
    ├── MatrixPage.tsx
    ├── StudentsPage.tsx
    ├── ExportPage.tsx
    └── StudentDetailPage.tsx

src/spcs/
├── services/completeness.py          # extend get_cohort + CohortRow + COHORT_SQL
├── schemas/api/students.py           # extend StudentListItem with document_presence
└── api/routes/students.py            # q/status params, export.csv, meta routes
```

### Pattern 1: Shared Filter State via URL Search Params
**What:** Filter bar reads/writes `?q=&class=&year=&status=` via `useSearchParams`.
**When to use:** Matrix, Students, and Export pages share filter context (D-09, D-17).
**Example:**
```typescript
// Source: react-router-dom v7 docs pattern [ASSUMED]
const [searchParams, setSearchParams] = useSearchParams()

function setFilter(key: string, value: string) {
  const next = new URLSearchParams(searchParams)
  if (value) next.set(key, value)
  else next.delete(key)
  setSearchParams(next, { replace: true })
}
```

### Pattern 2: Filter-Aware React Query Keys
**What:** Include all filter params in `queryKey` so matrix and list refetch when filters change.
**When to use:** Every roster fetch on Matrix/Students pages.
**Example:**
```typescript
// Source: existing useStudents.ts pattern [VERIFIED: codebase]
useQuery({
  queryKey: ["students", "filtered", { q, class_name, year, status }],
  queryFn: () => fetchAllFilteredStudents({ q, class_name, year, status }),
  staleTime: 30_000,
})
```

### Pattern 3: Fetch-All-Pages for Unpaginated Matrix
**What:** Loop `GET /students?limit=200&offset=N` with filter params until `offset >= total` (same as Phase 7 `fetchAllStudents`).
**When to use:** Matrix D-07 (no pagination) and Students list when filtered set ≤ ~1000.
**Why not raise limit only:** Keeps API contract unchanged; reuses proven Phase 7 pagination loop.

### Anti-Patterns to Avoid
- **Client-only filter over `fetchAllStudents()`:** Violates D-11; breaks at 500+ students with stale/incomplete data when paginating without filters.
- **N+1 checklist calls for matrix booleans:** Never call `GET /students/{sn}` per row — enrich roster in one SQL query.
- **Register `/{student_number}` before `/export.csv`:** FastAPI matches in definition order; `export.csv` would 404 as unknown student.

## API Extension Strategy

### 1. Extend `CompletenessService.get_cohort()`

Add optional parameters matching route query params:

| Param | Type | SQL behavior |
|-------|------|--------------|
| `q` | `str \| None` | `ILIKE` on `s.student_number` OR `s.full_name` (parameterized; trim whitespace) |
| `class_name` | `str \| None` | Existing — exact match on `s.class_name` |
| `year` | `str \| None` | Existing — exact match on `s.year` |
| `status` | `str \| None` | `"complete"` → `present_count = 6`; `"incomplete"` → `present_count < 6`; omit/`all` → no filter |

Implement filters in the `student_scores` CTE `HAVING`/`WHERE` clause — not Python post-filter on the route (D-11).

### 2. Extend `GET /api/v1/students`

```python
# Source: existing students.py pattern [VERIFIED: codebase]
@router.get("", response_model=StudentListResponse)
def list_students(
    q: str | None = None,
    class_name: str | None = Query(None, alias="class"),
    year: str | None = None,
    status: str | None = Query(None, pattern="^(complete|incomplete)$"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> StudentListResponse:
    rows = CompletenessService().get_cohort(class_name, year, q=q, status=status)
    ...
```

**Status validation:** Accept only `complete` | `incomplete` (case-insensitive in service); omit param = all students (D-10 "All").

### 3. Add `GET /api/v1/students/meta`

Lightweight endpoint for filter dropdown population (planner discretion — recommended over client cache):

```python
@router.get("/meta")
def student_roster_meta() -> StudentRosterMeta:
    """Distinct class_name and year values for filter dropdowns."""
```

SQL: `SELECT DISTINCT class_name FROM students WHERE class_name IS NOT NULL ORDER BY 1` (same for year). Cache-friendly; small payload.

**Route order in `students.py`:**
1. `GET ""` (list)
2. `GET "/meta"`
3. `GET "/export.csv"`
4. `GET "/{student_number}"` (detail — must remain last)

### 4. Shared filter helper

Extract filter param parsing into `deps.py` or a small `FilterParams` dataclass reused by list and export routes — ensures CSV and JSON always apply identical filters (D-17).

## Matrix Data Shape

### Problem

Current `StudentListItem` / `CohortRow` expose aggregate `missing_types` string only. Matrix needs six boolean cells per row (UI-02, D-05–D-08).

### Recommended approach: Extend roster item (single endpoint)

Add to `CohortRow` and `StudentListItem`:

```python
class DocumentPresence(BaseModel):
    """Six booleans in document_types sort_order (Picture → Transcript)."""
    picture: bool
    academic: bool
    eca: bool
    reference: bool
    testimonial: bool
    transcript: bool
```

**SQL pivot** in `student_scores` CTE (extend existing aggregation):

```sql
-- Source: completeness_status view columns [VERIFIED: alembic/004_completeness_status.py]
MAX(CASE WHEN cs.sort_order = 1 THEN cs.is_present END) AS doc_picture,
MAX(CASE WHEN cs.sort_order = 2 THEN cs.is_present END) AS doc_academic,
MAX(CASE WHEN cs.sort_order = 3 THEN cs.is_present END) AS doc_eca,
MAX(CASE WHEN cs.sort_order = 4 THEN cs.is_present END) AS doc_reference,
MAX(CASE WHEN cs.sort_order = 5 THEN cs.is_present END) AS doc_testimonial,
MAX(CASE WHEN cs.sort_order = 6 THEN cs.is_present END) AS doc_transcript
```

Document type display names for column headers: use compile-time constant array matching seed `folder_name` values (`Picture`, `Academic`, `ECA`, `Reference`, `Testimonial`, `Transcript`) [VERIFIED: alembic/002_seed_document_types.py] — same order as `sort_order` 1–6. Optionally expose `GET /meta` `document_types: string[]` for future-proofing if seed changes.

### Alternatives considered

| Approach | Verdict |
|----------|---------|
| Dedicated `GET /reports/matrix` | Unnecessary duplication — same rows as filtered roster with extra columns |
| Derive from N × `get_checklist()` | **Reject** — N+1 HTTP/DB calls; PITFALLS #408 |
| Client parse `missing_types` string | **Reject** — fragile; cannot distinguish present vs missing per column reliably |

### TypeScript mirror

```typescript
export interface StudentListItem {
  // ... existing fields
  documents: {
    picture: boolean
    academic: boolean
    eca: boolean
    reference: boolean
    testimonial: boolean
    transcript: boolean
  }
}
```

## Filter Implementation

### Backend (D-11)

| Filter | Query param | Service logic |
|--------|-------------|---------------|
| Text search | `q` | `(s.student_number ILIKE '%' || :q || '%' OR s.full_name ILIKE '%' || :q || '%')` when q non-empty |
| Class | `class` | Exact match (existing) |
| Year | `year` | Exact match (existing) |
| Status | `status` | `complete` / `incomplete` on `present_count` |

**Sort:** Preserve `ORDER BY present_count ASC, student_number ASC` (Phase 4 D-11) — unchanged.

### Frontend (D-09, D-10, D-12)

**`StudentFilterBar` component** (per 08-UI-SPEC):
- `Input` + Search icon → debounced `q` (300ms via `useDebouncedValue`)
- Three `Select` controls: Class, Year, Status
- `Export CSV` outline button → same download as Export page

**URL sync:** Omit empty/default params from URL. Status default "All" = param absent.

**React Query behavior:**
- Keep stale data visible during refetch (`opacity-50` on table per UI-SPEC)
- Do not disable filter inputs while fetching

**Dropdown data:** Fetch `GET /api/v1/students/meta` once on layout mount; cache with React Query key `["students", "meta"]`.

### Pagination vs full cohort (D-07)

Matrix and Students pages render **full filtered result set** without UI pagination:
- Reuse `fetchAllStudents` loop pattern with filter query string appended
- API max `limit=200` per page is sufficient for ~1000 students (5 requests max)
- Do not fetch unfiltered full roster then filter client-side

## CSV Export

### Endpoint

```
GET /api/v1/students/export.csv?q=&class=&year=&status=
```

**Response:**
- `Content-Type: text/csv`
- `Content-Disposition: attachment; filename="cohort-report-2026-06-25.csv"` [CITED: fastapi.tiangolo.com/advanced/custom-response]

### Implementation

```python
# Source: FastAPI StreamingResponse pattern [CITED: fastapi.tiangolo.com/advanced/custom-response]
import csv
import io
from datetime import date
from fastapi.responses import StreamingResponse

def _cohort_csv_generator(rows: list[CohortRow]):
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["student_number", "full_name", "class_name", "year", "score", "status", "missing_types"])
    for row in rows:
        writer.writerow([row.student_number, row.full_name or "", ...])
        yield buffer.getvalue()
        buffer.seek(0)
        buffer.truncate(0)
```

For cohorts ≤1000, a single `StringIO` + `iter([buffer.getvalue()])` is acceptable [VERIFIED: PITFALLS.md — stream for large cohorts]. Prefer generator that yields row batches if planner wants true streaming.

**Columns:** Match CLI `_render_cohort_report` exactly [VERIFIED: src/spcs/cli.py lines 196–204]:
`student_number`, `full_name`, `class_name`, `year`, `score`, `status`, `missing_types`

**Sort:** Same as `get_cohort()` — lowest score first (D-19).

**Filters:** Identical to list endpoint — pass same `FilterParams` (D-17).

### Frontend download

```typescript
// Source: same-origin fetch pattern [VERIFIED: web/src/lib/api.ts]
export async function downloadCohortCsv(filters: StudentFilters): Promise<void> {
  const params = buildFilterParams(filters)
  const res = await fetch(`/api/v1/students/export.csv?${params}`)
  if (!res.ok) throw new Error("Export failed")
  const blob = await res.blob()
  const filename = parseContentDisposition(res.headers.get("Content-Disposition"))
    ?? `cohort-report-${new Date().toISOString().slice(0, 10)}.csv`
  // trigger browser download via temporary <a> element
}
```

Show "Preparing download…" disabled button state during fetch (08-UI-SPEC). Inline error on failure — no toast library.

## Frontend Routing

### Routes (under `DashboardLayout`)

| Route | Component | Sidebar | Notes |
|-------|-----------|---------|-------|
| `/` | `DashboardPage` | Dashboard (existing) | Unchanged (D-02) |
| `/matrix` | `MatrixPage` | Matrix | Filter bar + CompletenessMatrix |
| `/students` | `StudentsPage` | Students | Filter bar + StudentsTable |
| `/export` | `ExportPage` | Export | Read-only filter summary + Download CSV |
| `/students/:studentNumber` | `StudentDetailPage` | Students highlighted | No sidebar item (D-13) |

### App.tsx structure

```tsx
// Source: existing App.tsx pattern [VERIFIED: codebase]
<Route element={<DashboardLayout />}>
  <Route path="/" element={<DashboardPage />} />
  <Route path="/matrix" element={<MatrixPage />} />
  <Route path="/students" element={<StudentsPage />} />
  <Route path="/export" element={<ExportPage />} />
  <Route path="/students/:studentNumber" element={<StudentDetailPage />} />
</Route>
```

**Note:** `/students/:studentNumber` must not conflict with `/students` — React Router v7 matches static segments first when ordered correctly (list route is exact `/students`; detail is parameterized).

### AppSidebar updates

Replace static `SidebarMenuButton` with `NavLink` + `isActive` for four items (08-UI-SPEC):
- Dashboard → `LayoutDashboard`
- Matrix → `Grid3x3`
- Students → `Users`
- Export → `Download`

Student detail: set Students nav item active via `useMatch("/students/*")`.

### Row click navigation (D-14)

Wrap table rows in `Link` to `/students/${student_number}` preserving current search params:

```tsx
<Link to={{ pathname: `/students/${sn}`, search: location.search }} ...>
```

Apply to: `CompletenessMatrix`, `StudentsTable`, `NeedsAttentionTable`.

### Sticky matrix CSS (D-07)

Per 08-UI-SPEC — no TanStack Table:
- Container: `overflow-auto max-h-[calc(100vh-280px)]`
- `thead`: `sticky top-0 z-30 bg-muted`
- Identity columns 1–4: cumulative `left` offsets, `sticky`, `z-20`, shadow on last sticky column
- Cell icons: `Check` / `X` from lucide with `aria-label`

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Per-type presence for matrix | N checklist API calls per row | SQL pivot in `COHORT_SQL` | N+1 at 500+ students |
| CSV generation in browser | Client-side JSON→CSV | `GET /export.csv` + stdlib `csv` | D-18; large cohort memory; column parity with CLI |
| Filter logic in route handlers | Python list comprehension post-filter | `CompletenessService.get_cohort()` SQL | D-11; CLI/API parity |
| Virtual scroll / pagination UI | Custom windowing | Full filtered fetch + native scroll | D-07 explicitly defers virtual scroll |
| Auth / RBAC | Login flow | None (deferred ENH-04) | Out of scope; same-origin trusted network |

**Key insight:** All completeness logic lives in `CompletenessService` querying `completeness_status` — Phase 8 extends that single seam rather than adding parallel query paths.

## Common Pitfalls

### Pitfall 1: Client-Only Filtering at Scale
**What goes wrong:** Phase 7 `fetchAllStudents()` loads unfiltered roster; Matrix/Students filter in browser.
**Why it happens:** Fastest path reusing existing hook without API changes.
**How to avoid:** Pass filter params to API; include in React Query key (D-11).
**Warning signs:** Network tab shows full cohort fetch when class filter selected.

### Pitfall 2: Route Shadowing on export.csv
**What goes wrong:** `GET /students/export.csv` hits detail handler; 404 "Student not found".
**How to avoid:** Register `/export.csv` and `/meta` before `/{student_number}`.
**Warning signs:** Export returns JSON error body instead of CSV.

### Pitfall 3: Matrix Column Order Drift
**What goes wrong:** UI hard-codes columns in wrong order vs `document_types.sort_order`.
**How to avoid:** Constant array ordered by `sort_order` 1–6 matching seed folder names.
**Warning signs:** Picture column shows Academic data.

### Pitfall 4: Export Columns ≠ CLI Roster
**What goes wrong:** CSV missing columns or uses different `missing_types` format.
**How to avoid:** Share row serialization between CLI table and CSV writer from `CohortRow`.
**Warning signs:** Registrar compares CLI output to export — columns differ (PITFALLS UI-04 checklist).

### Pitfall 5: Sticky Column Scroll Jank
**What goes wrong:** Transparent sticky cells overlap; horizontal scroll breaks identity columns.
**How to avoid:** Explicit `bg-background` / `bg-muted` on sticky cells; cumulative `left` in px/rem.
**Warning signs:** Text bleeds through scrolled columns.

## Code Examples

### Extended COHORT_SQL pivot fragment

```sql
-- Source: extend existing COHORT_SQL [VERIFIED: src/spcs/services/completeness.py]
WITH student_scores AS (
    SELECT
        cs.student_number,
        SUM(CASE WHEN cs.is_present THEN 1 ELSE 0 END) AS present_count,
        MAX(CASE WHEN cs.sort_order = 1 THEN cs.is_present END) AS doc_picture,
        MAX(CASE WHEN cs.sort_order = 2 THEN cs.is_present END) AS doc_academic,
        MAX(CASE WHEN cs.sort_order = 3 THEN cs.is_present END) AS doc_eca,
        MAX(CASE WHEN cs.sort_order = 4 THEN cs.is_present END) AS doc_reference,
        MAX(CASE WHEN cs.sort_order = 5 THEN cs.is_present END) AS doc_testimonial,
        MAX(CASE WHEN cs.sort_order = 6 THEN cs.is_present END) AS doc_transcript,
        string_agg(cs.document_type_name, ', ' ORDER BY cs.sort_order)
            FILTER (WHERE NOT cs.is_present) AS missing_types
    FROM completeness_status cs
    GROUP BY cs.student_number
)
-- ... existing JOIN + filters ...
```

### CSV export route

```python
# Source: FastAPI StreamingResponse [CITED: fastapi.tiangolo.com/advanced/custom-response]
@router.get("/export.csv")
def export_students_csv(
    q: str | None = None,
    class_name: str | None = Query(None, alias="class"),
    year: str | None = None,
    status: str | None = None,
) -> StreamingResponse:
    rows = CompletenessService().get_cohort(class_name, year, q=q, status=status)
    filename = f"cohort-report-{date.today().isoformat()}.csv"
    return StreamingResponse(
        _cohort_csv_generator(rows),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
```

### Debounced search hook

```typescript
// Source: standard React pattern [ASSUMED]
export function useDebouncedValue<T>(value: T, delayMs = 300): T {
  const [debounced, setDebounced] = useState(value)
  useEffect(() => {
    const id = setTimeout(() => setDebounced(value), delayMs)
    return () => clearTimeout(id)
  }, [value, delayMs])
  return debounced
}
```

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Backend framework | pytest ≥8.3 [VERIFIED: pyproject.toml] |
| Backend config | `pyproject.toml [tool.pytest.ini_options]` |
| Backend quick run | `uv run pytest tests/integration/test_api_students.py -x -m integration` |
| Backend full integration | `uv run pytest tests/integration/ -m integration` |
| Frontend framework | Vitest ^4.1.9 [VERIFIED: web/package.json] |
| Frontend quick run | `cd web && npm run test` |
| Frontend config | Vite-embedded Vitest (no separate config file) |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| UI-02 | Roster includes six document booleans per student | integration | `uv run pytest tests/integration/test_api_students.py::test_roster_document_presence -x` | ❌ Wave 0 |
| UI-03 | `q` filters by student number/name | integration | `uv run pytest tests/integration/test_api_students.py::test_roster_q_filter -x` | ❌ Wave 0 |
| UI-03 | `status=complete/incomplete` filters | integration | `uv run pytest tests/integration/test_api_students.py::test_roster_status_filter -x` | ❌ Wave 0 |
| UI-03 | Combined filters preserve sort order | integration | `uv run pytest tests/integration/test_api_students.py::test_roster_combined_filters -x` | ❌ Wave 0 |
| UI-04 | CSV export columns match CLI roster | integration | `uv run pytest tests/integration/test_api_students.py::test_export_csv_columns -x` | ❌ Wave 0 |
| UI-04 | CSV export respects filters | integration | `uv run pytest tests/integration/test_api_students.py::test_export_csv_filtered -x` | ❌ Wave 0 |
| UI-02/03 | Filter URL param builder | unit | `cd web && npm run test -- filters.test.ts` | ❌ Wave 0 |
| UI-04 | Export URL builder includes filters | unit | `cd web && npm run test -- api.test.ts` | ❌ Wave 0 (extend existing api.test) |

### Sampling Rate
- **Per task commit:** `uv run pytest tests/integration/test_api_students.py -x` (when DATABASE_URL set) + `cd web && npm run test`
- **Per wave merge:** Full integration suite + frontend tests
- **Phase gate:** All new tests green before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `tests/integration/test_api_students.py` — add q, status, document_presence, export.csv tests
- [ ] `web/src/lib/filters.test.ts` — URL ↔ FilterState round-trip
- [ ] `web/src/lib/api.test.ts` — extend with filter params and export URL (or add to existing test file)
- [ ] shadcn `select` component install via `npx shadcn@latest add select`

*(Existing infrastructure: TestClient, fixture helpers `_ensure_student`, Vitest + jsdom — no framework install needed)*

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | Deferred ENH-04; trusted network |
| V3 Session Management | no | No sessions this phase |
| V4 Access Control | no | Same-origin internal tool |
| V5 Input Validation | yes | Parameterized SQL for `q`, `class`, `year`, `status`; Pydantic `pattern` on status enum |
| V6 Cryptography | no | CSV export is read-only aggregate data |

### Known Threat Patterns

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| SQL injection via `q` search | Tampering | SQLAlchemy `text()` with bound params — never string-interpolate user input |
| CSV formula injection | Tampering | Prefix cells starting with `=`, `+`, `-`, `@` with `'` if exporting user-controlled names [ASSUMED] |
| Large export DoS | Denial of Service | Acceptable at school scale (~1000 rows); no auth gate per v2 scope |
| Student PII in export | Information disclosure | Expected feature; same data as CLI roster; no new exposure surface |

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Node.js | shadcn select add, frontend build | ✓ [ASSUMED] | 22 LTS in Docker | — |
| PostgreSQL | Integration tests, API | ✓ [ASSUMED] | 17 via Compose | Skip integration tests without DATABASE_URL |
| FastAPI / uvicorn | API extensions | ✓ [VERIFIED: pyproject.toml] | ≥0.138.0 | — |
| Docker Compose | Full-stack verification | ✓ [VERIFIED: project] | — | Local uvicorn + Vite dev proxy |

**Missing dependencies with no fallback:** none for implementation (DATABASE_URL only blocks integration tests)

## Risks / Pitfalls

| Risk | Severity | Mitigation |
|------|----------|------------|
| API max page size (200) requires 5+ fetches for 1000-student matrix | Low | Acceptable; reuse pagination loop; show loading skeleton |
| Sticky CSS breaks on Safari/iOS | Medium | Test horizontal scroll + sticky in browser; fallback: identity columns scroll with body |
| `q` ILIKE on full_name without index | Low | Cohort ≤1000; add index later if slow |
| Export route registered after detail route | High | Code review checklist; integration test for export 200 |
| Filter state lost on detail → back navigation | Medium | Preserve `location.search` on back link (08-UI-SPEC) |
| Matrix re-renders entire table on each keystroke | Medium | Debounce 300ms before updating URL/query key (D-12) |

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | React Router v7 matches `/students` before `/students/:id` when static route listed first | Frontend Routing | Detail route swallows list page |
| A2 | 300ms debounce via useEffect is sufficient (no debounce library) | Filter Implementation | UX too sluggish or too chatty |
| A3 | CSV formula injection prefix is needed for Excel safety | Security | Rare; malformed spreadsheet formulas |
| A4 | Five paginated fetches (200×5) acceptable for 1000-student matrix load | Matrix Data Shape | Slow initial matrix render |

## Open Questions (RESOLVED)

1. **Distinct values endpoint vs client cache** — **RESOLVED:** Add `GET /api/v1/students/meta` returning `StudentRosterMeta` with distinct `class_names` and `years` (08-01-PLAN Task 3).

2. **Single-pass CSV vs batched generator** — **RESOLVED:** Single-pass stdlib `csv` + `StreamingResponse` acceptable at ~1000 rows; use `_cohort_csv_generator` in 08-01-PLAN Task 3.

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| STACK.md suggests TanStack Table for matrix | 08-UI-SPEC locks shadcn Table + CSS sticky | Phase 8 UI-SPEC 2026-06-25 | Do not add @tanstack/react-table unless sticky fails |
| FEATURES.md listed client CSV as option | D-18 locks server CSV | Phase 8 CONTEXT | Export must be API route |
| Phase 7 client-side unfiltered roster | Server-side filtered queries | Phase 8 D-11 | Replace `useStudents` all-roster pattern on Matrix/Students |

## Sources

### Primary (HIGH confidence)
- `src/spcs/services/completeness.py` — COHORT_SQL, get_cohort, get_checklist
- `src/spcs/api/routes/students.py` — existing list/detail routes
- `src/spcs/schemas/api/students.py` — StudentListItem DTO
- `web/src/lib/api.ts`, `web/src/hooks/useStudents.ts`, `web/src/App.tsx` — frontend patterns
- `alembic/versions/002_seed_document_types.py` — six doc type names and sort_order
- `src/spcs/cli.py` — roster column order for CSV parity
- `.planning/phases/08-dashboard-features/08-CONTEXT.md` — locked decisions
- `.planning/phases/08-dashboard-features/08-UI-SPEC.md` — UI contract

### Secondary (MEDIUM confidence)
- [FastAPI Custom Response — StreamingResponse](https://fastapi.tiangolo.com/advanced/custom-response/) — CSV streaming pattern
- `.planning/research/ARCHITECTURE.md` — export flow, endpoint sketch
- `.planning/research/PITFALLS.md` — client filter, CSV streaming, export parity

### Tertiary (LOW confidence — marked ASSUMED in body)
- React Router v7 static vs dynamic route precedence
- CSV formula injection mitigation

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — verified from pyproject.toml, package.json, UI-SPEC
- Architecture: HIGH — codebase inspection confirms gaps and extension points
- Pitfalls: HIGH — aligned with PITFALLS.md and locked CONTEXT decisions

**Research date:** 2026-06-25
**Valid until:** 2026-07-25 (stable stack; API shape may refine during planning)
