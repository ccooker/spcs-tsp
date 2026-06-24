---
phase: 07
slug: admin-dashboard-shell
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-06-24
---

# Phase 07 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest ≥8.3 (backend); Vitest optional (frontend) |
| **Config file** | `pyproject.toml` `[tool.pytest.ini_options]` |
| **Quick run command** | `uv run pytest tests/integration/test_api_students.py -x -q` |
| **Full suite command** | `uv run pytest tests/ -q` |
| **Estimated runtime** | ~30 seconds |

---

## Sampling Rate

- **After every task commit:** `uv run pytest tests/integration/test_api_runs_latest.py tests/integration/test_api_frontend.py -x -q` (once created)
- **After every plan wave:** `uv run pytest tests/ -q`
- **Before `/gsd-verify-work`:** Full suite must be green; manual browser check at `http://localhost:8000`
- **Max feedback latency:** 60 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 07-01-01 | 01 | 1 | INFR-06 | — | N/A | integration | `pytest tests/integration/test_api_frontend.py -x` | ❌ W0 | ⬜ pending |
| 07-01-02 | 01 | 1 | INFR-06 | — | API routes precede SPA fallback | integration | `pytest tests/integration/test_api_frontend.py::test_api_precedence -x` | ❌ W0 | ⬜ pending |
| 07-02-01 | 02 | 2 | INFR-06 | — | Latest run endpoints return 200/404 | integration | `pytest tests/integration/test_api_runs_latest.py -x` | ❌ W0 | ⬜ pending |
| 07-03-01 | 03 | 3 | UI-01 | T-07-01 | React JSX escapes API strings | unit (optional) | `cd web && npm test -- cohort-stats` | ❌ W0 | ⬜ pending |
| 07-03-02 | 03 | 3 | UI-01 | — | Preview list lowest-score-first | integration | Extend `test_api_students.py` parity | ✅ partial | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/integration/test_api_frontend.py` — SPA mount + API precedence (INFR-06)
- [ ] `tests/integration/test_api_runs_latest.py` — latest-run endpoints (D-17)
- [ ] `web/` scaffold with `package.json`, `vite.config.ts`, shadcn init
- [ ] Minimal `web/dist` fixture or CI build step for TestClient static tests
- [ ] Optional: `web/src/lib/cohort-stats.test.ts` + Vitest config

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Bento grid layout and color thresholds | UI-01 | Visual layout | Open `http://localhost:8000`, verify 2×2 hero tile + 3 stat tiles |
| Sidebar navigation shell | INFR-06 | Visual layout | Verify left sidebar with "Dashboard" active item |
| Recent activity panel | UI-01 | Visual layout | Verify Last Import / Last Scan cards with metrics or placeholders |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 60s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
