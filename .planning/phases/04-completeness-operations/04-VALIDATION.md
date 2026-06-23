---
phase: 4
slug: completeness-operations
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-06-23
---

# Phase 4 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest ≥8.3 |
| **Config file** | `pyproject.toml` `[tool.pytest.ini_options]` |
| **Quick run command** | `docker compose exec -T app uv run pytest tests/unit/test_completeness_service.py -x` |
| **Full suite command** | `docker compose exec -T app uv run pytest tests/ -x -m "not integration"` then integration subset |
| **Estimated runtime** | ~30 seconds |

---

## Sampling Rate

- **After every task commit:** Run `docker compose exec -T app uv run pytest tests/unit/test_completeness_service.py -x`
- **After every plan wave:** Run `docker compose exec -T app uv run pytest tests/integration/test_completeness_report.py -x -m integration`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 60 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| TBD | 01 | 1 | COMP-01 | — | View returns six rows per student | integration | `pytest tests/integration/test_completeness_report.py::test_view_six_rows_per_student -x -m integration` | ❌ W0 | ⬜ pending |
| TBD | 01 | 1 | COMP-02 | — | Missing types explicitly listed | unit | `pytest tests/unit/test_completeness_service.py::test_missing_types_includes_all_absent -x` | ❌ W0 | ⬜ pending |
| TBD | 02 | 2 | COMP-03 | T-4-01 | Parameterized SQL for filters | integration | `pytest tests/integration/test_completeness_report.py::test_cohort_report_filters_and_sort -x -m integration` | ❌ W0 | ⬜ pending |
| TBD | 02 | 2 | COMP-04 | T-4-01 | Student number normalized | integration | `pytest tests/integration/test_completeness_report.py::test_student_checklist_paths -x -m integration` | ❌ W0 | ⬜ pending |
| TBD | 03 | 3 | COMP-05 | — | Re-scan via existing scan command | integration | `pytest tests/integration/test_document_scan.py::test_rescan_idempotent -x -m integration` | ✅ | ⬜ pending |
| TBD | 03 | 3 | OPS-01 | — | README Docker workflow docs | manual | README contains import/scan/report exec examples | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `alembic/versions/004_completeness_status.py` — creates view for COMP-01/COMP-02
- [ ] `src/spcs/services/completeness.py` — service + dataclasses for COMP-03/COMP-04
- [ ] `tests/unit/test_completeness_service.py` — missing_types aggregation, score formatting, empty missing → `—`
- [ ] `tests/integration/test_completeness_report.py` — view rows, never-scanned student, partial links, `--class`/`--year` filters
- [ ] `tests/integration/test_migrations.py` — extend to verify `completeness_status` view exists post-upgrade
- [ ] `README.md` — OPS-01 workflow section with copy-paste Docker commands

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Docker workflow copy-paste | OPS-01 | README prose not unit-testable | Verify README contains `docker compose up`, `docker compose exec app spcs import students`, `spcs scan documents`, and report commands |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 60s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
