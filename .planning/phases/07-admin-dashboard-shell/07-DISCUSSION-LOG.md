# Phase 7: Admin Dashboard Shell - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-06-24
**Phase:** 7-Admin Dashboard Shell
**Areas discussed:** Bento tile composition, Navigation shell, Home page depth, Recent activity panel

---

## Bento Tile Composition

| Option | Description | Selected |
|--------|-------------|----------|
| Four core tiles | Total students, Complete %, Missing docs count, Last scan time | ✓ |
| Five tiles | Core four plus wide Recent activity tile | |
| Minimal three | Total, Complete %, Missing docs only | |

**User's choice:** Four core tiles

| Option | Description | Selected |
|--------|-------------|----------|
| Hero Complete % | Large 2×2 tile for Complete %; three smaller tiles | ✓ |
| Equal four | Same-sized 1×1 tiles in 2×2 grid | |
| Wide total | Total students spans 2 columns | |

**User's choice:** Hero Complete % layout

| Option | Description | Selected |
|--------|-------------|----------|
| Color-coded status | Green/amber/red thresholds on Complete % and Missing count | ✓ |
| Neutral cards | Uniform styling, numbers only | |
| Badge accent | Neutral cards with status badge on Complete % only | |

**User's choice:** Color-coded health thresholds

| Option | Description | Selected |
|--------|-------------|----------|
| Client-side aggregate | Fetch paginated roster and compute stats in browser | ✓ |
| First-page estimate | Stats from first page only with partial note | |
| New stats API endpoint | Server-side GET /stats/cohort | |

**User's choice:** Client-side aggregation from roster API

---

## Navigation Shell

| Option | Description | Selected |
|--------|-------------|----------|
| Left sidebar | Fixed sidebar with app title; main content for Bento grid | ✓ |
| Top navigation bar | Horizontal nav below header | |
| Collapsible sidebar | Icon-only collapse mode | |

**User's choice:** Left sidebar

| Option | Description | Selected |
|--------|-------------|----------|
| Dashboard only | Single nav item; Phase 8 adds Matrix, Students, Export | ✓ |
| Future placeholders | Grayed-out coming-soon nav items | |
| Dashboard + Students | Two items including simple roster page | |

**User's choice:** Dashboard-only navigation

| Option | Description | Selected |
|--------|-------------|----------|
| SPCS Student Transcript System | Matches PROJECT.md title | ✓ (default — question skipped) |
| Short SPCS Admin | Abbreviated title | |
| School-branded | Custom school name | |

**User's choice:** Recommended default applied (question skipped)

| Option | Description | Selected |
|--------|-------------|----------|
| Header actions deferred | No refresh/import buttons in Phase 7 | ✓ |
| Refresh data button | Invalidate React Query cache | |
| Utility links | API Docs link to /docs | |

**User's choice:** Defer header actions

---

## Home Page Depth

| Option | Description | Selected |
|--------|-------------|----------|
| Preview list below tiles | "Needs attention" table with top 10 lowest-score students | ✓ (default — question skipped) |
| Tiles only | Stat tiles + activity only | |
| Mini matrix preview | Partial 5×6 grid | |

**User's choice:** Recommended default applied (question skipped); confirmed by subsequent answers

| Option | Description | Selected |
|--------|-------------|----------|
| Top 10 lowest scores | student #, name, class, score, missing types | ✓ |
| Top 5 only | Shorter list | |
| Incomplete only capped at 10 | Filter Incomplete before top N | |

**User's choice:** Top 10 lowest scores

| Option | Description | Selected |
|--------|-------------|----------|
| Read-only list | No row click navigation in Phase 7 | ✓ |
| Click row → detail | Basic checklist page | |
| Click disabled toast | "Coming in Phase 8" | |

**User's choice:** Read-only preview list

| Option | Description | Selected |
|--------|-------------|----------|
| Guided empty state | Message with CLI import-and-scan command example | ✓ |
| Zeros on tiles | Minimal "No data" text | |
| Hide preview section | Omit list when total=0 | |

**User's choice:** Guided empty state with CLI guidance

---

## Recent Activity Panel

| Option | Description | Selected |
|--------|-------------|----------|
| Last import + last scan | Two cards with most recent run per type | ✓ |
| Skip activity panel | Defer recent activity | |
| Last scan only | Single tile, no separate panel | |

**User's choice:** Last import + last scan cards

| Option | Description | Selected |
|--------|-------------|----------|
| Wide panel below preview list | Two columns: Last Import \| Last Scan | ✓ |
| Fifth Bento tile | 2-column-span tile in grid | |
| Sidebar footer | Compact timestamps in sidebar | |

**User's choice:** Wide panel below preview list

| Option | Description | Selected |
|--------|-------------|----------|
| Status + key metrics | Import: status, accepted/rejected, timestamp; Scan: status, linked/orphans, timestamp | ✓ |
| Status + timestamp only | Minimal text | |
| Include run IDs | Show run ID for correlation | |

**User's choice:** Metrics summary detail level

| Option | Description | Selected |
|--------|-------------|----------|
| Never-run placeholders | "No import/scan recorded yet" when empty | ✓ |
| Hide panel | Omit until runs exist | |
| Never run + CLI hint | Placeholder includes docker exec command | |

**User's choice:** Never-run placeholder messages

---

## Claude's Discretion

- Exact color threshold percentages
- shadcn/Tailwind grid implementation details
- Recent-run API endpoint shape (`/latest` vs list limit=1)
- React Query pagination strategy for full-roster aggregate
- Optional sidebar subtitle

## Deferred Ideas

- Completeness matrix, search/filter, CSV export → Phase 8
- Header operation triggers → later phase
- Row drill-down navigation → Phase 8
- Dedicated stats API endpoint → rejected by user
- Grayed-out future nav placeholders → user chose dashboard-only
