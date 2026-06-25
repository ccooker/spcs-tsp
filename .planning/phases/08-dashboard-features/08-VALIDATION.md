---
phase: 8
slug: dashboard-features
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-06-25
---

# Phase 8 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest ≥8.3 (backend), Vitest ^4.1.9 (frontend) |
| **Config file** | `pyproject.toml [tool.pytest.ini_options]`, Vite-embedded Vitest |
| **Quick run command** | `uv run pytest tests/integration/test_api_students.py -x -m integration` + `cd web && npm run test` |
| **Full suite command** | `uv run pytest tests/integration/ -m integration` + `cd web && npm run test` |
| **Estimated runtime** | ~45 seconds |

---

## Sampling Rate

- **After every task commit:** Run backend students integration quick run + frontend Vitest
- **After every plan wave:** Run full integration suite + frontend tests
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 60 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 08-01-01 | 01 | 1 | UI-03 | T-08-01 | Parameterized SQL for q/class/year/status | integration | `uv run pytest tests/integration/test_api_students.py::test_roster_q_filter -x` | ❌ W0 | ⬜ pending |
| 08-01-02 | 01 | 1 | UI-02 | — | Six document booleans per roster row | integration | `uv run pytest tests/integration/test_api_students.py::test_roster_document_presence -x` | ❌ W0 | ⬜ pending |
| 08-01-03 | 01 | 1 | UI-04 | T-08-02 | CSV columns match CLI roster | integration | `uv run pytest tests/integration/test_api_students.py::test_export_csv_columns -x` | ❌ W0 | ⬜ pending |
| 08-02-01 | 02 | 2 | UI-03 | — | Filter URL param round-trip | unit | `cd web && npm run test -- filters.test.ts` | ❌ W0 | ⬜ pending |
| 08-02-02 | 02 | 2 | UI-04 | — | Export URL includes active filters | unit | `cd web && npm run test -- api.test.ts` | ✅ extend | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/integration/test_api_students.py` — add q, status, document_presence, export.csv tests
- [ ] `web/src/lib/filters.test.ts` — URL ↔ FilterState round-trip
- [ ] `web/src/lib/api.test.ts` — extend with filter params and export URL
- [ ] shadcn `select` component install via `npx shadcn@latest add select`

*Existing infrastructure: TestClient, fixture helpers, Vitest + jsdom — no framework install needed.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Matrix sticky columns in browser | UI-02 | CSS sticky behavior varies by browser | Open `/matrix` with 50+ rows; verify header + identity columns stay fixed while scrolling |
| Row click drill-down from Dashboard preview | UI-02/03 | Cross-page navigation UX | Click row in Needs Attention table → lands on `/students/:id` checklist |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 60s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
