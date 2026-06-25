# Phase 8: Dashboard Features - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-06-25
**Phase:** 8-Dashboard Features
**Areas discussed:** Sidebar & page layout, Matrix presentation, Search & filter UX, Student drill-down, CSV export

---

## Sidebar & Page Layout

| Option | Description | Selected |
|--------|-------------|----------|
| Three pages | Matrix, Students (search/filter list), Export | ✓ |
| Two pages | Matrix (with filters) + Export; no separate Students list | |
| One roster page | Matrix and search combined; Export is button only | |

**User's choice:** Three pages — Matrix, Students, Export

| Option | Description | Selected |
|--------|-------------|----------|
| Keep Dashboard at / | Bento overview stays; new views are separate routes | ✓ |
| Make Matrix home | Matrix at /; dashboard moves to /dashboard | |
| Replace Dashboard | Matrix becomes /; retire Bento tiles | |

**User's choice:** Keep Dashboard at / as overview

| Option | Description | Selected |
|--------|-------------|----------|
| Matrix / Students / Export | Concise labels matching ROADMAP | ✓ |
| Completeness / Roster / Export | Longer descriptive labels | |

**User's choice:** Matrix / Students / Export

| Option | Description | Selected |
|--------|-------------|----------|
| List vs grid | Students = flat list; Matrix = six-column grid | ✓ |
| Students as drill-down entry | List doubles as detail entry; Matrix read-only | |

**User's choice:** Students = flat searchable list; Matrix = wide grid

---

## Matrix Presentation

| Option | Description | Selected |
|--------|-------------|----------|
| ✓ / ✗ icons | Green check present, red X missing | ✓ |
| Colored badges | Present/Missing text in Badge components | |
| Minimal dots | Filled/hollow circles only | |

**User's choice:** Check/X icons

| Option | Description | Selected |
|--------|-------------|----------|
| Full identity + score | Student #, Name, Class, Year + six doc columns + Score | ✓ |
| Minimal identity | Student #, Name + six doc columns | |
| Score not year | Student #, Name, Class, Score + six doc columns | |

**User's choice:** Full identity columns plus Score

| Option | Description | Selected |
|--------|-------------|----------|
| Sticky scroll | Sticky header and left columns; scroll for large cohorts | ✓ |
| Paginated | 50 rows per page | |
| Virtual scroll | Render visible rows only | |

**User's choice:** Sticky header row and sticky left identity columns

| Option | Description | Selected |
|--------|-------------|----------|
| Full display names | Picture, Academic, ECA, Reference, Testimonial, Transcript | ✓ |
| Abbreviated + tooltips | Pic, Acad, ECA, Ref, Test, Trans | |
| Icons only | Column headers as icons with tooltips | |

**User's choice:** Full display names

---

## Search & Filter UX

| Option | Description | Selected |
|--------|-------------|----------|
| Both pages | Shared filter bar on Matrix and Students | ✓ |
| Students only | Filters only on Students page | |
| Matrix only | Filters only on Matrix page | |

**User's choice:** Shared filter bar on both Matrix and Students

| Option | Description | Selected |
|--------|-------------|----------|
| All four fields | Search, Class, Year, Status | ✓ |
| No status | Search + Class + Year only | |
| Search + Class only | Minimal filters | |

**User's choice:** All four filter fields

| Option | Description | Selected |
|--------|-------------|----------|
| Server-side | Extend API with q, class, year, status | ✓ |
| Client-side | Filter full roster in browser | |
| Hybrid | Server for class/year/status; client for text | |

**User's choice:** Server-side filtering

| Option | Description | Selected |
|--------|-------------|----------|
| Debounced live search | ~300ms pause before query | ✓ |
| Submit on Enter | Search button or Enter key | |
| Instant | Every keystroke hits API | |

**User's choice:** Debounced live search

---

## Student Drill-Down

| Option | Description | Selected |
|--------|-------------|----------|
| Dedicated page | /students/:studentNumber with full checklist | ✓ |
| Slide-over sheet | Modal without route change | |
| Inline expansion | Expand row in place | |

**User's choice:** Dedicated detail page

| Option | Description | Selected |
|--------|-------------|----------|
| Row click | Click anywhere on row in Matrix, Students, Dashboard preview | ✓ |
| Name link only | Student number or name is link | |
| Matrix cell only | Doc cell click opens detail | |

**User's choice:** Row click navigation everywhere

| Option | Description | Selected |
|--------|-------------|----------|
| Match API/CLI | Six rows: type, Present/Missing, path or MISSING | ✓ |
| Copyable paths | Same plus copy-to-clipboard | |
| Minimal | Type and status only | |

**User's choice:** Match API/CLI exactly

---

## CSV Export

| Option | Description | Selected |
|--------|-------------|----------|
| Export page + quick button | Dedicated page plus filter-bar shortcut | ✓ |
| Export page only | Sidebar nav only | |
| Toolbar only | No separate page | |

**User's choice:** Export page with download button plus quick Export in filter bar

| Option | Description | Selected |
|--------|-------------|----------|
| Current filters | CSV reflects active search/class/year/status | ✓ |
| Full cohort | Always export all students | |
| User toggle | Choose filtered vs all on Export page | |

**User's choice:** Export current filters

| Option | Description | Selected |
|--------|-------------|----------|
| Server CSV | API endpoint streams file | ✓ |
| Client CSV | Build from JSON in browser | |
| You decide | Planner picks by cohort size | |

**User's choice:** Server-generated CSV

| Option | Description | Selected |
|--------|-------------|----------|
| CLI roster columns | student_number, name, class, year, score, status, missing_types | ✓ |
| Wide matrix format | One column per document type | |
| Both formats | Offer roster and matrix CSV | |

**User's choice:** Match CLI roster columns and sort order

---

## Claude's Discretion

- Exact route paths, API endpoint naming, matrix data enrichment strategy, debounce timing, table implementation choice (CSS sticky vs TanStack Table).

## Deferred Ideas

None captured during discussion.
