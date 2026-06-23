---
phase: 02
slug: student-import
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-06-22
---

# Phase 02 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest ≥8.3 (dev dependency group) |
| **Config file** | `pyproject.toml` `[tool.pytest.ini_options]` |
| **Quick run command** | `uv run pytest tests/unit/test_student_number.py tests/unit/test_student_csv_schema.py -x` |
| **Full suite command** | `uv run pytest tests/ -x` |
| **Estimated runtime** | ~30 seconds (unit); ~60 seconds (full with integration) |

---

## Sampling Rate

- **After every task commit:** `uv run pytest tests/unit/ -x -q`
- **After every plan wave:** `uv run pytest tests/ -x`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 60 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 02-01-01 | 01 | 1 | STUD-04 | — | Normalize student_number to 6-digit text | unit | `uv run pytest tests/unit/test_student_number.py -x` | ❌ W0 | ⬜ pending |
| 02-01-02 | 01 | 1 | STUD-01 | — | CSV schema + header validation | unit | `uv run pytest tests/unit/test_student_csv_schema.py -x` | ❌ W0 | ⬜ pending |
| 02-02-01 | 02 | 2 | STUD-02 | T-02-01 | Invalid rows → import_errors, not silently skipped | unit | `uv run pytest tests/unit/test_student_import_service.py::test_rejects_invalid_rows -x` | ❌ W0 | ⬜ pending |
| 02-02-02 | 02 | 2 | STUD-03 | — | Re-import upserts by student_number | integration | `uv run pytest tests/integration/test_student_import.py::test_reimport_upserts -x` | ❌ W0 | ⬜ pending |
| 02-03-01 | 03 | 3 | STUD-01 | — | Import valid CSV creates students | integration | `uv run pytest tests/integration/test_student_import.py::test_import_valid_csv -x` | ❌ W0 | ⬜ pending |
| 02-03-02 | 03 | 3 | STUD-05 | — | Summary counts + queryable errors | integration | `uv run pytest tests/integration/test_student_import.py::test_import_summary_and_errors -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `src/spcs/cli.py` — Typer app + `import students` command
- [ ] `[project.scripts] spcs = "spcs.cli:app"` in `pyproject.toml`
- [ ] `src/spcs/services/student_import.py` — orchestration service
- [ ] `src/spcs/schemas/student_csv.py` — Pydantic row model
- [ ] `src/spcs/services/student_number.py` — normalization function
- [ ] `data/templates/students_import_template.csv` — canonical template (D-03)
- [ ] `tests/fixtures/csv/` — valid, bad-header, duplicate, bad-date, placeholder fixtures
- [ ] `tests/unit/test_student_number.py`, `test_student_csv_schema.py`, `test_student_import_service.py`
- [ ] `tests/integration/test_student_import.py` — requires DATABASE_URL / Compose

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Rich CLI summary table display | STUD-05 | Terminal rendering | Run `spcs import students --file data/templates/students_import_template.csv` inside Docker; verify accepted/rejected/updated table |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 60s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
