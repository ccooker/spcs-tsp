---
phase: 6
slug: rest-api
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-06-23
---

# Phase 6 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 8.3+ (existing) |
| **Config file** | `pyproject.toml` `[tool.pytest.ini_options]` |
| **Quick run command** | `uv run pytest tests/unit/test_api_*.py -x` |
| **Full suite command** | `uv run pytest tests/ -x` |
| **Estimated runtime** | ~30 seconds |
| **API client** | `fastapi.testclient.TestClient` |

---

## Sampling Rate

- **After every task commit:** Run `uv run pytest tests/unit/test_api_*.py -x`
- **After every plan wave:** Run `uv run pytest tests/integration/test_api_*.py -x` (requires `DATABASE_URL`)
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 06-01-01 | 01 | 1 | INFR-05 | — | N/A | integration | `pytest tests/integration/test_api_health.py -x` | ❌ W0 | ⬜ pending |
| 06-02-01 | 02 | 2 | API-01 | — | N/A | integration | `pytest tests/integration/test_api_students.py::test_roster_pagination -x` | ❌ W0 | ⬜ pending |
| 06-02-02 | 02 | 2 | API-02 | — | N/A | integration | `pytest tests/integration/test_api_students.py::test_student_detail -x` | ❌ W0 | ⬜ pending |
| 06-03-01 | 03 | 3 | API-03 | T-06-01 | Path traversal rejected | unit | `pytest tests/unit/test_api_path_validation.py -x` | ❌ W0 | ⬜ pending |
| 06-03-02 | 03 | 3 | API-03 | T-06-02 | Concurrent scan → 409 | integration | `pytest tests/integration/test_api_operations.py::test_scan_mutex -x` | ❌ W0 | ⬜ pending |
| 06-03-03 | 03 | 3 | API-03 | — | N/A | integration | `pytest tests/integration/test_api_operations.py -x` | ❌ W0 | ⬜ pending |
| 06-03-04 | 03 | 3 | D-09 | — | API vs CLI roster parity | integration | `pytest tests/integration/test_api_cli_parity.py -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `src/spcs/api/main.py` — FastAPI app factory
- [ ] `src/spcs/api/deps.py` — `get_db()`
- [ ] `src/spcs/schemas/api/` — response models
- [ ] `tests/unit/test_api_path_validation.py` — traversal rejection
- [ ] `tests/integration/test_api_health.py` — INFR-05
- [ ] `tests/integration/test_api_students.py` — API-01, API-02
- [ ] `tests/integration/test_api_operations.py` — API-03, mutex, 202 poll
- [ ] `pyproject.toml` — add fastapi, uvicorn, httpx dev
- [ ] `docker-compose.yml` + `scripts/entrypoint.sh` — HTTP port, healthcheck

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| OpenAPI `/docs` accessible in browser | INFR-05 | Visual discovery check | Start compose, open `http://localhost:8000/docs`, confirm endpoints listed |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
