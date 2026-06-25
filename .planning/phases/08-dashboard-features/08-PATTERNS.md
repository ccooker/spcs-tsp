# Phase 8: Dashboard Features - Pattern Map

**Mapped:** 2026-06-25
**Files analyzed:** 26
**Analogs found:** 23 / 26

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `src/spcs/services/completeness.py` | service | batch/transform | `src/spcs/services/completeness.py` | exact |
| `src/spcs/schemas/api/students.py` | model | transform | `src/spcs/schemas/api/students.py` | exact |
| `src/spcs/api/routes/students.py` | route | request-response | `src/spcs/api/routes/students.py` + `runs.py` | exact |
| `web/src/lib/api.ts` | utility | request-response | `web/src/lib/api.ts` | exact |
| `web/src/lib/filters.ts` | utility | transform | — (new) | no analog |
| `web/src/hooks/useStudents.ts` | hook | request-response | `web/src/hooks/useStudents.ts` | exact |
| `web/src/hooks/useFilteredStudents.ts` | hook | batch | `web/src/hooks/useStudents.ts` + `api.ts` | role-match |
| `web/src/hooks/useStudentDetail.ts` | hook | request-response | `web/src/hooks/useLatestScanRun.ts` | role-match |
| `web/src/hooks/useDebouncedValue.ts` | hook | event-driven | — (new) | no analog |
| `web/src/App.tsx` | config/route | request-response | `web/src/App.tsx` | exact |
| `web/src/components/layout/AppSidebar.tsx` | component | request-response | `web/src/components/layout/AppSidebar.tsx` | exact |
| `web/src/components/filters/StudentFilterBar.tsx` | component | event-driven | `NeedsAttentionTable.tsx` + `Input` | partial |
| `web/src/components/matrix/CompletenessMatrix.tsx` | component | transform | `NeedsAttentionTable.tsx` | role-match |
| `web/src/components/students/StudentsTable.tsx` | component | transform | `NeedsAttentionTable.tsx` | exact |
| `web/src/components/students/StudentChecklist.tsx` | component | transform | `NeedsAttentionTable.tsx` + API detail shape | role-match |
| `web/src/components/export/ExportPanel.tsx` | component | file-I/O | `StatTiles.tsx` + `RecentActivityPanel.tsx` | partial |
| `web/src/components/dashboard/NeedsAttentionTable.tsx` | component | transform | `NeedsAttentionTable.tsx` | exact |
| `web/src/pages/MatrixPage.tsx` | page | request-response | `DashboardPage.tsx` | exact |
| `web/src/pages/StudentsPage.tsx` | page | request-response | `DashboardPage.tsx` | exact |
| `web/src/pages/ExportPage.tsx` | page | file-I/O | `DashboardPage.tsx` | role-match |
| `web/src/pages/StudentDetailPage.tsx` | page | request-response | `DashboardPage.tsx` + detail endpoint | role-match |
| `web/src/components/ui/select.tsx` | component | — | `web/src/components/ui/input.tsx` | partial |
| `tests/integration/test_api_students.py` | test | batch | `tests/integration/test_api_students.py` | exact |
| `web/src/lib/filters.test.ts` | test | transform | `web/src/lib/cohort-stats.test.ts` | role-match |
| `web/src/lib/api.test.ts` | test | request-response | `web/src/lib/cohort-stats.test.ts` | role-match |

## Pattern Assignments

### `src/spcs/services/completeness.py` (service, batch/transform)

**Analog:** `src/spcs/services/completeness.py`

**Dataclass + SQL pattern** (lines 41-79):

```python
@dataclass
class CohortRow:
    """One student row in a flat cohort completeness report."""

    student_number: str
    full_name: str | None
    class_name: str | None
    year: str | None
    score: str
    status: str
    missing_types: str


COHORT_SQL = """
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
    ...
WHERE (CAST(:class_name AS VARCHAR) IS NULL OR s.class_name = :class_name)
  AND (CAST(:year AS VARCHAR) IS NULL OR s.year = :year)
ORDER BY ss.present_count ASC, s.student_number ASC
"""
```

**Session lifecycle pattern** (lines 142-176):

```python
def get_cohort(
    self,
    class_name: str | None,
    year: str | None,
) -> list[CohortRow]:
    """Return flat cohort roster sorted by lowest completeness score first."""
    session = SessionLocal()
    try:
        return self._get_cohort(session, class_name, year)
    finally:
        session.close()

def _get_cohort(
    self,
    session,
    class_name: str | None,
    year: str | None,
) -> list[CohortRow]:
    rows = session.execute(
        text(COHORT_SQL),
        {"class_name": class_name, "year": year},
    ).mappings().all()
    return [CohortRow(...) for row in rows]
```

**Checklist row mapping** (lines 132-139) — copy for Present/Missing semantics on detail page parity:

```python
ChecklistRow(
    document_type_name=row["document_type_name"],
    status="Present" if row["is_present"] else "Missing",
    path=row["relative_path"] if row["is_present"] else "MISSING",
)
```

**Extend:** Add `q`, `status` params and six `MAX(CASE WHEN cs.sort_order = N ...)` pivot columns to `student_scores` CTE; add `HAVING`/outer `WHERE` for status filter; extend `CohortRow` with `DocumentPresence` fields. Keep parameterized `text()` binds — never string-interpolate `q`.

---

### `src/spcs/schemas/api/students.py` (model, transform)

**Analog:** `src/spcs/schemas/api/students.py`

**DTO + from_service factory** (lines 10-31, 51-81):

```python
class StudentListItem(BaseModel):
    """One student row in a paginated cohort roster."""

    student_number: str
    full_name: str | None
    class_name: str | None
    year: str | None
    score: str
    status: str
    missing_types: str

    @classmethod
    def from_cohort_row(cls, row: CohortRow) -> StudentListItem:
        return cls(
            student_number=row.student_number,
            full_name=row.full_name,
            ...
        )
```

**Extend:** Add nested `DocumentPresence` model and `StudentRosterMeta` for `/meta`; map new `CohortRow` fields in `from_cohort_row`. `StudentDetailResponse` already matches drill-down — no changes needed.

---

### `src/spcs/api/routes/students.py` (route, request-response)

**Analog:** `src/spcs/api/routes/students.py` (list/detail) + `src/spcs/api/routes/runs.py` (route ordering)

**List route with Query aliases** (lines 17-32):

```python
@router.get("", response_model=StudentListResponse)
def list_students(
    class_name: str | None = Query(None, alias="class"),
    year: str | None = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> StudentListResponse:
    """Return paginated cohort roster sorted lowest-score-first."""
    rows = CompletenessService().get_cohort(class_name, year)
    page = rows[offset : offset + limit]
    return StudentListResponse(
        items=[StudentListItem.from_cohort_row(row) for row in page],
        total=len(rows),
        limit=limit,
        offset=offset,
    )
```

**Detail route error handling** (lines 35-44):

```python
@router.get("/{student_number}", response_model=StudentDetailResponse)
def get_student(student_number: str) -> StudentDetailResponse:
    try:
        header, checklist = CompletenessService().get_checklist(student_number)
    except StudentNotFoundError:
        raise HTTPException(status_code=404, detail="Student not found") from None
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return StudentDetailResponse.from_service(header, checklist)
```

**Route ordering from runs.py** (lines 17-28) — static paths before parameterized:

```python
@router.get("/import-runs/latest", response_model=ImportRunResponse)
def get_latest_import_run(...) -> ImportRunResponse:
    ...

@router.get("/import-runs/{run_id}", response_model=ImportRunResponse)
def get_import_run(run_id: int, ...) -> ImportRunResponse:
    ...
```

**Extend:** Register routes in order: `""` → `"/meta"` → `"/export.csv"` → `"/{student_number}"`. Add `q`, `status` Query params to list and export. CSV route returns `StreamingResponse` with `Content-Disposition` header; reuse same filter args as list.

**CSV column parity source:** `src/spcs/cli.py` lines 196-214 (`_render_cohort_report` column order).

---

### `web/src/lib/api.ts` (utility, request-response)

**Analog:** `web/src/lib/api.ts`

**Types + paginated fetch** (lines 1-16, 41-50):

```typescript
export interface StudentListItem {
  student_number: string
  full_name: string | null
  class_name: string | null
  year: string | null
  score: string
  status: string
  missing_types: string
}

export async function fetchStudentsPage(
  limit: number,
  offset: number,
): Promise<StudentListResponse> {
  const res = await fetch(`/api/v1/students?limit=${limit}&offset=${offset}`)
  if (!res.ok) {
    throw new Error(`Roster fetch failed: ${res.status}`)
  }
  return res.json() as Promise<StudentListResponse>
}
```

**Fetch-all-pages loop** (lines 52-66):

```typescript
export async function fetchAllStudents(): Promise<StudentListItem[]> {
  const limit = STUDENTS_PAGE_LIMIT
  let offset = 0
  let total = Infinity
  const items: StudentListItem[] = []

  while (offset < total) {
    const page = await fetchStudentsPage(limit, offset)
    items.push(...page.items)
    total = page.total
    offset += page.limit
  }

  return items
}
```

**404-as-null pattern** (lines 68-77):

```typescript
export async function fetchLatestImportRun(): Promise<ImportRunResponse | null> {
  const res = await fetch("/api/v1/import-runs/latest")
  if (res.status === 404) {
    return null
  }
  if (!res.ok) {
    throw new Error(`Import run fetch failed: ${res.status}`)
  }
  return res.json() as Promise<ImportRunResponse>
}
```

**Extend:** Add `StudentFilters` type, `buildFilterParams()`, `fetchFilteredStudentsPage()`, `fetchAllFilteredStudents()` (same loop with query string), `fetchStudentDetail()`, `fetchRosterMeta()`, `downloadCohortCsv()` (fetch+blob+`<a download>`). Extend `StudentListItem` with `documents` booleans.

---

### `web/src/lib/filters.ts` (utility, transform)

**Analog:** None — first URL-sync utility in codebase.

**Apply RESEARCH Pattern 1** — mirror react-router `useSearchParams` contract:

```typescript
// Omit empty/default params; status "all" = param absent
export interface StudentFilters {
  q: string
  class_name: string
  year: string
  status: "" | "complete" | "incomplete"
}

export function filtersFromSearchParams(params: URLSearchParams): StudentFilters
export function searchParamsFromFilters(filters: StudentFilters): URLSearchParams
```

**Consumer pattern:** Pages read filters from URL; `StudentFilterBar` writes via `setSearchParams(next, { replace: true })`.

---

### `web/src/hooks/useStudents.ts` (hook, request-response)

**Analog:** `web/src/hooks/useStudents.ts`

```typescript
import { useQuery } from "@tanstack/react-query"

import { fetchAllStudents } from "@/lib/api"

export function useStudents() {
  return useQuery({
    queryKey: ["students", "all"],
    queryFn: fetchAllStudents,
    staleTime: 30_000,
  })
}
```

**Extend:** Keep `useStudents()` unchanged for Dashboard home (unfiltered). New filtered hooks use filter-aware keys per RESEARCH Pattern 2.

---

### `web/src/hooks/useFilteredStudents.ts` (hook, batch)

**Analog:** `useStudents.ts` + `fetchAllStudents` loop in `api.ts`

```typescript
useQuery({
  queryKey: ["students", "filtered", { q, class_name, year, status }],
  queryFn: () => fetchAllFilteredStudents({ q, class_name, year, status }),
  staleTime: 30_000,
})
```

**Refetch UX:** Expose `isFetching` for table `opacity-50`; do not disable filter inputs during refetch (08-UI-SPEC).

---

### `web/src/hooks/useStudentDetail.ts` (hook, request-response)

**Analog:** `web/src/hooks/useLatestScanRun.ts`

```typescript
import { useQuery } from "@tanstack/react-query"

import { fetchLatestScanRun } from "@/lib/api"

export function useLatestScanRun() {
  return useQuery({
    queryKey: ["scan-runs", "latest"],
    queryFn: fetchLatestScanRun,
    retry: false,
  })
}
```

**Apply to detail:**

```typescript
export function useStudentDetail(studentNumber: string) {
  return useQuery({
    queryKey: ["students", "detail", studentNumber],
    queryFn: () => fetchStudentDetail(studentNumber),
    retry: false,
  })
}
```

Handle 404 in page component (`isError` + status check) — match `test_student_not_found` API contract.

---

### `web/src/hooks/useDebouncedValue.ts` (hook, event-driven)

**Analog:** None — standard React debounce; no existing hook in codebase.

```typescript
export function useDebouncedValue<T>(value: T, delayMs = 300): T {
  const [debounced, setDebounced] = useState(value)
  useEffect(() => {
    const id = setTimeout(() => setDebounced(value), delayMs)
    return () => clearTimeout(id)
  }, [value, delayMs])
  return debounced
}
```

**Usage:** `StudentFilterBar` debounces local search input; writes `q` to URL only after debounced value changes (D-12).

---

### `web/src/App.tsx` (config/route)

**Analog:** `web/src/App.tsx`

```tsx
<BrowserRouter>
  <Routes>
    <Route element={<DashboardLayout />}>
      <Route path="/" element={<DashboardPage />} />
    </Route>
  </Routes>
</BrowserRouter>
```

**Extend:** Add sibling routes under `DashboardLayout` — static `/students` before `/students/:studentNumber`:

```tsx
<Route path="/matrix" element={<MatrixPage />} />
<Route path="/students" element={<StudentsPage />} />
<Route path="/export" element={<ExportPage />} />
<Route path="/students/:studentNumber" element={<StudentDetailPage />} />
```

---

### `web/src/components/layout/AppSidebar.tsx` (component, nav)

**Analog:** `web/src/components/layout/AppSidebar.tsx`

```tsx
<SidebarMenuItem>
  <SidebarMenuButton isActive tooltip="Dashboard">
    <LayoutDashboardIcon />
    <span>Dashboard</span>
  </SidebarMenuButton>
</SidebarMenuItem>
```

**Extend:** Wrap each item in React Router `NavLink` with `className={({ isActive }) => ...}` passing `isActive` to `SidebarMenuButton`. Add `Grid3x3`, `Users`, `Download` icons. Student detail: `useMatch("/students/*")` to highlight Students parent.

---

### `web/src/components/filters/StudentFilterBar.tsx` (component, event-driven)

**Analog:** `NeedsAttentionTable.tsx` (Card container) + `Input` + new `Select`

**Card wrapper pattern** from NeedsAttentionTable (lines 56-61):

```tsx
<Card>
  <CardHeader>
    <CardTitle>Needs attention</CardTitle>
  </CardHeader>
  <CardContent>
    ...
  </CardContent>
</Card>
```

**Filter bar uses:** `bg-muted/40 rounded-lg border p-4` flex wrap per UI-SPEC (lighter than full Card).

**Input control** from `web/src/components/ui/input.tsx` (lines 5-16):

```tsx
<Input
  placeholder="Search by student number or name"
  className="min-w-[200px] flex-1 max-w-sm"
  value={localQ}
  onChange={(e) => setLocalQ(e.target.value)}
/>
```

**Export button** from `button.tsx` — `variant="outline"` with `Download` icon for quick action; `variant="default"` on Export page.

**URL sync:** `useSearchParams` + `filtersFromSearchParams` / `searchParamsFromFilters`.

---

### `web/src/components/matrix/CompletenessMatrix.tsx` (component, transform)

**Analog:** `web/src/components/dashboard/NeedsAttentionTable.tsx`

**Table structure** (lines 62-83):

```tsx
<Table>
  <TableHeader>
    <TableRow>
      <TableHead>Student Number</TableHead>
      ...
    </TableRow>
  </TableHeader>
  <TableBody>
    {preview.map((student) => (
      <TableRow key={student.student_number}>
        <TableCell>{student.student_number}</TableCell>
        ...
      </TableRow>
    ))}
  </TableBody>
</Table>
```

**Extend:** Wrap scroll region in `Card` with `overflow-auto max-h-[calc(100vh-280px)]`. Add sticky classes on `thead` and identity columns. Cell icons: `Check`/`X` from lucide with `text-green-600`/`text-red-600`. Row click via `Link` to `/students/${sn}` preserving `location.search`.

**Empty states** from NeedsAttentionTable (lines 35-50) — reuse empty cohort `pre` block; add filtered-empty variant with Clear filters ghost button.

---

### `web/src/components/students/StudentsTable.tsx` (component, transform)

**Analog:** `NeedsAttentionTable.tsx` (exact table pattern)

**Columns:** Student Number, Name, Class, Year, Score, Status, Missing Types.

**Status Badge** from `badge.tsx`:

```tsx
<Badge variant={student.status === "Complete" ? "secondary" : "outline"}>
  {student.status}
</Badge>
```

**Row click:** Same `Link` pattern as matrix (D-14). No sticky columns — standard `Card` + `Table`.

---

### `web/src/components/students/StudentChecklist.tsx` (component, transform)

**Analog:** `NeedsAttentionTable.tsx` + API checklist shape from `StudentDetailResponse`

**Table columns** per UI-SPEC:

| Document Type | Status (green/red text) | Path (`font-mono text-xs`) |

**Status coloring** matches matrix semantics:

```tsx
<span className={item.status === "Present" ? "text-green-600" : "text-red-600"}>
  {item.status}
</span>
```

Six rows from `checklist` array — API already returns sort_order order (`test_student_detail_six_rows`).

---

### `web/src/components/export/ExportPanel.tsx` (component, file-I/O)

**Analog:** `StatTiles.tsx` (error inline) + `RecentActivityPanel.tsx` (summary dl layout)

**Error pattern** from StatTiles (lines 72-79):

```tsx
if (isError) {
  return (
    <Card>
      <CardContent className="py-6 text-muted-foreground">
        Unable to load cohort statistics. Please try again later.
      </CardContent>
    </Card>
  )
}
```

**Export error:** `text-destructive text-sm` below button per UI-SPEC.

**Download state:** Disable button + "Preparing download…" label during `downloadCohortCsv()` fetch.

**Filter summary:** Read-only `dl` listing active filters from URL params; "All students (no filters applied)" when empty.

---

### `web/src/components/dashboard/NeedsAttentionTable.tsx` (component, extend)

**Analog:** Self — add row navigation only

**Current row** (lines 73-80):

```tsx
<TableRow key={student.student_number}>
  <TableCell>{student.student_number}</TableCell>
  ...
</TableRow>
```

**Extend:**

```tsx
<TableRow
  key={student.student_number}
  className="cursor-pointer hover:bg-muted/50"
  asChild
>
  <Link to={`/students/${student.student_number}`}>
    ...
  </Link>
</TableRow>
```

Or wrap row contents in `Link`. Optional footer: "View all students →" to `/students`. Scope stays `roster.slice(0, 10)`.

---

### `web/src/pages/MatrixPage.tsx` | `StudentsPage.tsx` | `ExportPage.tsx` (page)

**Analog:** `web/src/pages/DashboardPage.tsx`

**Page shell** (lines 11-17):

```tsx
<div className="mx-auto flex w-full max-w-6xl flex-col gap-8">
  <div>
    <h1 className="text-2xl font-semibold tracking-tight">Dashboard</h1>
    <p className="text-sm text-muted-foreground">
      Cohort completeness overview and recent import/scan activity.
    </p>
  </div>
  ...
</div>
```

**Loading skeleton** (lines 25-29):

```tsx
{isLoading ? (
  <div className="space-y-3">
    <Skeleton className="h-6 w-40" />
    <Skeleton className="h-48 w-full" />
  </div>
) : (
  <NeedsAttentionTable ... />
)}
```

**MatrixPage:** Title "Completeness matrix" + `StudentFilterBar` + `CompletenessMatrix`.
**StudentsPage:** Title "Students" + filter bar + `StudentsTable`.
**ExportPage:** Title "Export" + `ExportPanel` (filter summary from URL, no editable filter bar).

---

### `web/src/pages/StudentDetailPage.tsx` (page, request-response)

**Analog:** `DashboardPage.tsx` + detail API consumption

**Back link** per UI-SPEC:

```tsx
<Link
  to={{ pathname: "/students", search: location.search }}
  className="text-sm text-muted-foreground hover:text-foreground"
>
  ← Students
</Link>
```

**Header:** `full_name` or `student_number`; subtitle `{class_name} · Year {year} · Score {score}`.

**404 layout:** "Student not found" + "Back to Students" CTA — mirror API 404 from `test_student_not_found`.

---

### `web/src/components/ui/select.tsx` (component, shadcn)

**Analog:** `web/src/components/ui/input.tsx` (shadcn registry copy pattern)

Install via `npx shadcn@latest add select` in `web/`. Match existing primitive conventions: `cn()` utility, `data-slot` attributes, `@/lib/utils` import path.

---

### `tests/integration/test_api_students.py` (test, batch)

**Analog:** `tests/integration/test_api_students.py`

**Fixture helpers** (lines 25-86):

```python
def _ensure_student(session, student_number: str, *, class_name=None, year=None) -> None:
    ...

def _link_all_document_types(session, student_number: str) -> None:
    ...
```

**Integration test structure** (lines 89-154):

```python
@pytest.mark.integration
def test_roster_pagination(database_url: str | None) -> None:
  if not database_url:
    pytest.skip("DATABASE_URL not set — run against Docker Compose stack")
  ...
  page1 = client.get("/api/v1/students", params={"class": "API-PAG", ...})
  assert page1.status_code == 200
```

**Extend:** Add tests for `q`, `status`, `documents` booleans on roster items, `/meta`, `/export.csv` columns matching CLI, route order (export not 404), filtered export. Reuse `_score_value` and lowest-score-first assertions.

---

### `web/src/lib/filters.test.ts` | `web/src/lib/api.test.ts` (test)

**Analog:** `web/src/lib/cohort-stats.test.ts`

**Vitest + fetch mock** (lines 64-82):

```typescript
describe("fetchStudentsPage", () => {
  it("requests /api/v1/students with limit=200", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ items: [], total: 0, limit: 200, offset: 0 }),
    })
    vi.stubGlobal("fetch", fetchMock)

    await fetchStudentsPage(200, 0)

    expect(fetchMock).toHaveBeenCalledWith("/api/v1/students?limit=200&offset=0")

    vi.unstubAllGlobals()
  })
})
```

**filters.test.ts:** Round-trip `filtersFromSearchParams` ↔ `searchParamsFromFilters`; omit empty params.
**api.test.ts:** Assert filter query string on `fetchFilteredStudentsPage`; export URL includes active filters.

---

## Shared Patterns

### API Error Handling (404 → HTTPException)
**Source:** `src/spcs/api/routes/students.py` lines 38-41
**Apply to:** Detail route (existing); export/list routes use standard 200/422 only

```python
except StudentNotFoundError:
    raise HTTPException(status_code=404, detail="Student not found") from None
```

### Frontend 404-as-null
**Source:** `web/src/lib/api.ts` lines 68-72
**Apply to:** Optional meta endpoints if ever 404; detail page uses thrown error instead

```typescript
if (res.status === 404) {
  return null
}
```

### React Query Hook Convention
**Source:** `web/src/hooks/useLatestScanRun.ts`
**Apply to:** `useFilteredStudents`, `useStudentDetail`, `useRosterMeta`

```typescript
return useQuery({
  queryKey: ["resource", "scope", ...params],
  queryFn: () => fetchFn(...params),
  staleTime: 30_000,
})
```

### Paginated Full-Roster Fetch
**Source:** `web/src/lib/api.ts` lines 52-66
**Apply to:** `fetchAllFilteredStudents` on Matrix and Students pages

```typescript
while (offset < total) {
  const page = await fetchStudentsPage(limit, offset)
  items.push(...page.items)
  total = page.total
  offset += page.limit
}
```

### Page Layout Shell
**Source:** `web/src/pages/DashboardPage.tsx` lines 11-17
**Apply to:** All four new pages

```tsx
<div className="mx-auto flex w-full max-w-6xl flex-col gap-8">
  <div>
    <h1 className="text-2xl font-semibold tracking-tight">{title}</h1>
    <p className="text-sm text-muted-foreground">{subtitle}</p>
  </div>
  ...
</div>
```

### Table + Card Presentation
**Source:** `web/src/components/dashboard/NeedsAttentionTable.tsx`
**Apply to:** Matrix, Students list, Student checklist, Needs attention preview

```tsx
<Card>
  <CardHeader><CardTitle>...</CardTitle></CardHeader>
  <CardContent>
    <Table>...</Table>
  </CardContent>
</Card>
```

### Inline Error Messages (no toasts)
**Source:** `web/src/components/dashboard/StatTiles.tsx` lines 72-79
**Apply to:** Roster load errors, export failures, filter empty states

```tsx
<CardContent className="py-6 text-muted-foreground">
  Unable to load student data. Please try again later.
</CardContent>
```

### CSV Column Parity with CLI
**Source:** `src/spcs/cli.py` lines 196-214
**Apply to:** `export.csv` route and integration tests

```python
for col in (
    "student_number", "full_name", "class_name", "year",
    "score", "status", "missing_types",
):
```

### Route Registration Order (static before dynamic)
**Source:** `src/spcs/api/routes/runs.py` + RESEARCH pitfall #2
**Apply to:** `students.py` — `/meta` and `/export.csv` before `/{student_number}`

### Row Click Navigation with Filter Preservation
**Source:** 08-RESEARCH.md Pattern + UI-SPEC D-14
**Apply to:** CompletenessMatrix, StudentsTable, NeedsAttentionTable

```tsx
<Link to={{ pathname: `/students/${sn}`, search: location.search }}>
```

## No Analog Found

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| `web/src/lib/filters.ts` | utility | transform | No URL param helpers exist; use RESEARCH Pattern 1 |
| `web/src/hooks/useDebouncedValue.ts` | hook | event-driven | No debounce hook in codebase; standard useEffect pattern |
| `web/src/components/ui/select.tsx` | component | — | New shadcn registry install; follow `input.tsx` conventions |

## Metadata

**Analog search scope:** `src/spcs/`, `web/src/`, `tests/integration/`
**Files scanned:** ~35
**Pattern extraction date:** 2026-06-25
