---
phase: 08-dashboard-features
reviewed: 2026-06-24T23:30:00Z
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
  - web/src/App.tsx
  - web/src/components/layout/AppSidebar.tsx
  - web/src/components/matrix/CompletenessMatrix.tsx
  - web/src/components/students/StudentsTable.tsx
  - web/src/components/students/StudentChecklist.tsx
  - web/src/pages/StudentDetailPage.tsx
  - web/src/components/export/ExportPanel.tsx
  - web/src/components/dashboard/NeedsAttentionTable.tsx
findings:
  critical: 0
  warning: 5
  info: 2
  total: 7
status: issues_found
---

# Phase 8: Code Review Report

**Reviewed:** 2026-06-24T23:30:00Z
**Depth:** standard
**Files Reviewed:** 23
**Status:** issues_found

## Summary

Phase 8 delivers a coherent dashboard feature set: server-side roster filtering with document-presence pivots, streaming CSV export with partial formula-injection mitigation, URL-synced filter infrastructure, sticky completeness matrix, students roster, export panel, and student detail drill-down. Backend SQL parameterization, route ordering (`/meta`, `/export.csv` before `/{student_number}`), and shared `StudentFilterParams` are sound.

No blocker-level defects were found. The main gaps are **filter/export parity during debounced search** (quick Export CSV can omit in-progress search text), **fixed sticky-column offsets** that can overlap on long identity values, **ILIKE wildcard semantics** in the `q` filter, and **accessibility gaps** on clickable table rows. These should be addressed before treating UI-02–UI-04 as fully production-ready.

## Warnings

### WR-01: Quick Export CSV ignores in-progress debounced search text

**File:** `web/src/components/filters/StudentFilterBar.tsx:60-64`
**Issue:** Search input is held in `localQ` and written to the URL only after a 300ms debounce. `handleExportCsv` builds filters from `searchParams`, not `debouncedQ` or `localQ`. If a user types a search term and clicks **Export CSV** before debounce completes, the download uses the previous (or empty) `q` param — violating D-17 filter parity between visible filters and export.
**Fix:**
```typescript
async function handleExportCsv() {
  setExporting(true)
  setExportError(null)
  try {
    await downloadCohortCsv({
      ...filtersFromSearchParams(searchParams),
      q: debouncedQ,
    })
  } catch {
    setExportError("Export failed. Check your connection and try again.")
  } finally {
    setExporting(false)
  }
}
```

### WR-02: Sticky matrix identity columns use fixed offsets that ignore content width

**File:** `web/src/components/matrix/CompletenessMatrix.tsx:39-43`
**Issue:** Sticky `left` offsets are hard-coded (`7rem`, `17rem`, `23rem`) while columns only set `min-w-*`. Long student names or class values wider than the assumed width will overlap subsequent sticky columns when scrolling horizontally — a layout defect on real cohort data.
**Fix:** Measure column widths at runtime (e.g., `ResizeObserver` + CSS variables for cumulative offsets) or switch to a table library with column pinning. At minimum, add `max-w-*` + `truncate` on identity cells and recalculate offsets from measured widths.

### WR-03: Clickable table rows lack keyboard and screen-reader semantics

**File:** `web/src/components/matrix/CompletenessMatrix.tsx:193-224`, `web/src/components/students/StudentsTable.tsx:147-173`, `web/src/components/dashboard/NeedsAttentionTable.tsx:80-89`
**Issue:** Row navigation wraps cells in `<Link className="contents">` inside `<TableRow>`. This pattern breaks table semantics for assistive tech and does not provide the UI-SPEC-required row-level keyboard activation (`Enter` on focused row). Users relying on keyboard or screen readers cannot navigate rows as intended.
**Fix:** Prefer a single focusable cell link per row, or add `tabIndex={0}`, `role="link"`, and `onKeyDown` (Enter/Space) on `TableRow` with programmatic navigation. Alternatively, use React Router `useNavigate` on row click with an explicit accessible name.

### WR-04: Search filter treats `%` and `_` as ILIKE wildcards

**File:** `src/spcs/services/completeness.py:106-107`
**Issue:** The `q` parameter is interpolated into `ILIKE '%' || :q || '%'` without escaping PostgreSQL wildcard characters. Searching for a literal underscore or percent sign returns broader matches than the user expects (e.g., `_` matches any single character).
**Fix:**
```python
def _escape_ilike(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")

# In COHORT_SQL WHERE clause:
# OR s.student_number ILIKE '%' || :q || '%' ESCAPE '\'
# (apply _escape_ilike to :q before binding)
```

### WR-05: CSV formula-injection mitigation skips `score` and `status` columns

**File:** `src/spcs/api/routes/students.py:51-61`
**Issue:** `_sanitize_csv_cell` is applied to name/class/year/missing_types but not `score` or `status`. Values are currently derived (`3/6`, `Complete`), so risk is low today. If future schema changes allow user-influenced values starting with `=`, `+`, `-`, or `@`, Excel could interpret them as formulas.
**Fix:** Apply `_sanitize_csv_cell` to every string column written by `_cohort_csv_generator`, including `score` and `status`, for defense in depth.

## Info

### IN-01: Duplicated `hasActiveFilters` logic across four components

**File:** `web/src/components/filters/StudentFilterBar.tsx:72-76`, `web/src/components/matrix/CompletenessMatrix.tsx:92-96`, `web/src/components/students/StudentsTable.tsx:62-66`, `web/src/components/export/ExportPanel.tsx:25-29`
**Issue:** The same four-field active-filter check is copy-pasted in four places. A future filter field could be added to the bar but not empty-state components, causing inconsistent UX.
**Fix:** Export a shared helper from `web/src/lib/filters.ts`:
```typescript
export function hasActiveFilters(filters: StudentFilters): boolean {
  return Boolean(filters.q || filters.class_name || filters.year || filters.status)
}
```

### IN-02: Student detail subtitle renders empty separators when class/year are null

**File:** `web/src/pages/StudentDetailPage.tsx:69`
**Issue:** Template `` `${data.class_name ?? ""} · Year ${data.year ?? ""} · Score ${data.score}` `` produces strings like ` · Year  · Score 2/6` when optional fields are missing — cosmetic mismatch with UI-SPEC subtitle format.
**Fix:** Build subtitle segments conditionally and join with ` · ` only between non-empty parts.

---

_Reviewed: 2026-06-24T23:30:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
