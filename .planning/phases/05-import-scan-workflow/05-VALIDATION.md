---
phase: 5
slug: import-scan-workflow
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-06-23
---

# Phase 5 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest ≥8.3 |
| **Config file** | `pyproject.toml` `[tool.pytest.ini_options]` |
| **Quick run command** | `pytest tests/unit/test_import_scan_workflow.py -x` |
| **Full suite command** | `pytest tests/ -x` |
| **Estimated runtime (unit)** | ~5–10 seconds |
| **Estimated runtime (integration, wave-level)** | ~30–90 seconds with Docker stack |

---

## Sampling Rate

- **After every task commit (unit plans):** Run `pytest tests/unit/test_import_scan_workflow.py -x` — target **< 30s** feedback latency
- **After plan 05-02 wave (integration):** Run `pytest tests/integration/test_import_scan_workflow.py -x -m integration` with Docker stack up — **wave-level verify**; may exceed 30s; do not use as per-task quick feedback
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency (per-task):** 30 seconds (unit tests only)

---

## Wave-Level Verification (Plan 05-02)

Integration tests in `tests/integration/test_import_scan_workflow.py` require a live PostgreSQL stack (`DATABASE_URL` set) and fixture DATA_ROOT copy. These are **wave-level** checks, not per-task quick feedback:

| When | Command | Expected latency |
|------|---------|------------------|
| After 05-02 completes | `pytest tests/integration/test_import_scan_workflow.py -x -m integration` | 30–90s |
| Docker alternative | `docker compose exec -T app uv run pytest tests/integration/test_import_scan_workflow.py -x -m integration` | 30–90s |

Plan 05-02 Task 1 (CLI registration) uses a fast `python -c` import smoke check for per-task feedback. Plan 05-02 Task 2 integration pytest verify runs at wave completion, not as a sub-30s per-commit gate.

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 05-01-01 | 01 | 1 | ENH-01 | — | N/A | unit | `pytest tests/unit/test_import_scan_workflow.py::test_workflow_skips_scan_on_header_error -x` | ❌ W0 | ⬜ pending |
| 05-01-02 | 01 | 1 | ENH-01 | — | N/A | unit | `pytest tests/unit/test_import_scan_workflow.py::test_workflow_skips_scan_on_rejected_rows -x` | ❌ W0 | ⬜ pending |
| 05-01-03 | 01 | 1 | ENH-01 | — | N/A | unit | `pytest tests/unit/test_import_scan_workflow.py::test_workflow_returns_scan_error_after_successful_import -x` | ❌ W0 | ⬜ pending |
| 05-01-04 | 01 | 1 | ENH-01 | — | N/A | unit | `pytest tests/unit/test_import_scan_workflow.py::test_workflow_success_path -x` | ❌ W0 | ⬜ pending |
| 05-01-05 | 01 | 1 | ENH-01 | — | N/A | unit | `pytest tests/unit/test_import_scan_workflow.py::test_workflow_missing_file_warning_non_blocking -x` | ❌ W0 | ⬜ pending |
| 05-02-01 | 02 | 2 | ENH-01 | — | N/A | smoke | `python -c "from spcs.cli import app; ..."` (Typer registration) | ❌ W0 | ⬜ pending |
| 05-02-02 | 02 | 2 | ENH-01 | — | N/A | integration (wave) | `pytest tests/integration/test_import_scan_workflow.py -x -m integration` | ❌ W0 | ⬜ pending |
| 05-03-01 | 03 | 3 | ENH-01 | — | N/A | doc | `python -c "assert 'import-and-scan' in pathlib.Path('README.md').read_text()"` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/unit/test_import_scan_workflow.py` — orchestration policy (skip scan on header/rejected, scan error, success path, missing-file non-blocking)
- [ ] `tests/integration/test_import_scan_workflow.py` — combo end-to-end + equivalence to sequential
- [ ] `src/spcs/services/import_scan_workflow.py` — workflow service under test

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| README documents combo as primary path | ENH-01 | Doc structure verification | Confirm Admin workflow section leads with import-and-scan; Advanced subsection documents individual commands |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Per-task feedback latency < 30s (unit tests only; integration deferred to wave-level)
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
