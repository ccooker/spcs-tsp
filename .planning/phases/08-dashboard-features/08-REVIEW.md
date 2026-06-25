---
phase: 08-dashboard-features
reviewed: 2026-06-24T12:00:00Z
depth: standard
files_reviewed: 23
files_reviewed_list:
  - src/spcs/services/completeness.py
  - src/spcs/schemas/api/students.py
  - src/spcs/api/routes/students.py
  - src/spcs/api/deps.py
  - web/src/lib/filters.ts
  - web/src/lib/api.ts
  - web/src/hooks/useDebouncedValue.ts
  - web/src/hooks/useFilteredStudents.ts
  - web/src/hooks/useRosterMeta.ts
  - web/src/hooks/useStudentDetail.ts
  - web/src/components/ui/select.tsx
  - web/src/components/filters/StudentFilterBar.tsx
  - web/src/pages/MatrixPage.tsx
  - web/src/pages/StudentsPage.tsx
  - web/src/pages/ExportPage.tsx
  - web/src/pages/StudentDetailPage.tsx
  - web/src/App.tsx
  - web/src/components/layout/AppSidebar.tsx
  - web/src/components/matrix/CompletenessMatrix.tsx
  - web/src/components/students/StudentsTable.tsx
  - web/src/components/students/StudentChecklist.tsx
  - web/src/components/export/ExportPanel.tsx
  - web/src/components/dashboard/NeedsAttentionTable.tsx
findings:
  critical: 1
  warning: 4
  info: 2
  total: 7
status: issues_found
---

# Phase 8: Code Review Report

**Reviewed:** 2026-06-24T12:00:00Z
**Depth:** standard
**Files Reviewed:** 23
**Status:** issues_found

## Summary

Phase 8 delivers backend roster filtering/export, URL-synced filter infrastructure, matrix and students tables, drill-down detail, and CSV export UI. Backend SQL uses parameterized queries, static routes are registered before the detail route, and CSV export includes basic formula-injection mitigation. The main defect is a debounce race in `StudentFilterBar` that can resurrect a cleared search query. Secondary issues include stale export filters before debounce completes, unescaped ILIKE wildcards in server-side search, and a not-found back link that drops filter query params required by the UI-SPEC.

## Narrative Findings (AI reviewer)

## Critical Issues

### CR-01: Clear filters can restore the search query after debounce lag

**File:** `web/src/components/filters/StudentFilterBar.tsx:36-45`
**Issue:** The debounce sync effect writes `debouncedQ` to the URL whenever it differs from `searchParams.get("q")`, without checking whether `localQ` has already caught up. When filters are cleared (via "Clear filters" in the filter bar or in matrix/students empty states), `localQ` and the URL are reset immediately, but `debouncedQ` still holds the previous value for up to 300ms. The effect then sees `debouncedQ !== ""` and writes the old query back into the URL, undoing the clear.
**Fix:**
```typescript
useEffect(() => {
  const currentQ = searchParams.get("q") ?? ""
  // Only push debounced value to URL once it matches local input
  if (localQ !== debouncedQ) {
    return
  }
  if (debouncedQ !== currentQ) {
    const nextFilters: StudentFilters = {
      ...filtersFromSearchParams(searchParams),
      q: debouncedQ,
    }
    setSearchParams(searchParamsFromFilters(nextFilters), { replace: true })
  }
}, [debouncedQ, localQ, searchParams, setSearchParams])
```

## Warnings

### WR-01: Export CSV can use stale search text before debounce commits

**File:** `web/src/components/filters/StudentFilterBar.tsx:60-64`
**Issue:** `handleExportCsv` reads filters from `searchParams`, not from `localQ`/`debouncedQ`. If the user types a search term and clicks "Export CSV" within the 300ms debounce window, the download uses the previous URL query (or no query), not the text visible in the input.
**Fix:** Build export filters from the current input state, e.g. `{ ...filtersFromSearchParams(searchParams), q: debouncedQ }` (or `localQ` if export should reflect exactly what is typed).

### WR-02: Student not-found back link drops active filter query params

**File:** `web/src/pages/StudentDetailPage.tsx:30-31`
**Issue:** `NotFoundLayout` links to `/students` without `location.search`. UI-SPEC requires back navigation to preserve filter query params when available; users who arrived from a filtered matrix/students view lose their filter context on 404.
**Fix:**
```tsx
function NotFoundLayout({
  studentNumber,
  backSearch,
}: {
  studentNumber: string
  backSearch: string
}) {
  return (
    // ...
    <Link to={{ pathname: "/students", search: backSearch }}>Back to Students</Link>
  )
}
// In StudentDetailPage: pass location.search to NotFoundLayout
```

### WR-03: Search query `%` and `_` characters act as SQL ILIKE wildcards

**File:** `src/spcs/services/completeness.py:106-107`
**Issue:** The `q` filter is interpolated into `ILIKE '%' || :q || '%'` without escaping `%` or `_`. A user searching for literal `%` or `_` gets broader matches than intended (e.g. `%` matches all students). Parameterization prevents injection, but wildcard semantics are a logic bug.
**Fix:** Escape LIKE metacharacters before binding, e.g. `q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")` and use `ESCAPE '\\'` in the ILIKE clause, or strip/reject `%` and `_` in `get_student_filter_params`.

### WR-04: CSV sanitization omits leading tab character

**File:** `src/spcs/api/routes/students.py:35-39`
**Issue:** `_sanitize_csv_cell` prefixes `=`, `+`, `-`, and `@` but not `\t`. Spreadsheet apps can treat a leading tab as formula context. Fields like `full_name` and `missing_types` are sanitized, but the check is incomplete relative to common CSV-injection guidance.
**Fix:**
```python
def _sanitize_csv_cell(value: str) -> str:
    if value and value[0] in ("=", "+", "-", "@", "\t", "\r"):
        return f"'{value}"
    return value
```

## Info

### IN-01: Duplicated empty-state CLI command string

**File:** `web/src/components/matrix/CompletenessMatrix.tsx:24-25`, `web/src/components/students/StudentsTable.tsx:24-25`, `web/src/components/dashboard/NeedsAttentionTable.tsx:19-20`
**Issue:** The same `EMPTY_STATE_COMMAND` constant is copy-pasted in three components. Drift risk if the import command changes.
**Fix:** Extract to a shared constant (e.g. `web/src/lib/copy.ts`).

### IN-02: Duplicated `hasActiveFilters` logic

**File:** `web/src/components/filters/StudentFilterBar.tsx:72-76`, `web/src/components/matrix/CompletenessMatrix.tsx:92-96`, `web/src/components/students/StudentsTable.tsx:62-66`, `web/src/components/export/ExportPanel.tsx:25-28`
**Issue:** Four components independently derive "active filters" from the same URL fields with slightly different helpers. Inconsistent future changes could cause empty-state vs filter-bar mismatches.
**Fix:** Add `hasActiveFilters(filters: StudentFilters): boolean` to `web/src/lib/filters.ts` and reuse everywhere.

---

_Reviewed: 2026-06-24T12:00:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
