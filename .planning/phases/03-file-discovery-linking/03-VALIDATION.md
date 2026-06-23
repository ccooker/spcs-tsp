---
phase: 03
slug: file-discovery-linking
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-06-22
---

# Phase 03 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest ≥8.3 (dev dependency group) |
| **Config file** | `pyproject.toml` `[tool.pytest.ini_options]` |
| **Quick run command** | `uv run pytest tests/unit/test_filename_matcher.py tests/unit/test_document_scan_service.py -x` |
| **Full suite command** | `uv run pytest tests/ -x` |
| **Estimated runtime** | ~30 seconds (unit); ~60 seconds (full with integration) |

---

## Sampling Rate

- **After every task commit:** `uv run pytest tests/unit/test_filename_matcher.py -x`
- **After every plan wave:** `uv run pytest tests/unit/ tests/integration/test_document_scan.py -x`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 60 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 03-01-01 | 01 | 1 | LINK-01 | — | Scans six folders with correct depths | unit | `uv run pytest tests/unit/test_document_scan_service.py -k walk -x` | ❌ W0 | ⬜ pending |
| 03-01-02 | 01 | 1 | LINK-01 | — | Picture recursive match in nested folder | unit | `uv run pytest tests/unit/test_filename_matcher.py -k picture -x` | ❌ W0 | ⬜ pending |
| 03-02-01 | 02 | 2 | LINK-02 | T-03-01 | Upsert writes relative_path + last_seen_at | integration | `uv run pytest tests/integration/test_document_scan.py -k link -x` | ❌ W0 | ⬜ pending |
| 03-02-02 | 02 | 2 | LINK-03 | — | `ac001234.pdf` matches Academic | unit | `uv run pytest tests/unit/test_filename_matcher.py -k case_insensitive -x` | ❌ W0 | ⬜ pending |
| 03-03-01 | 03 | 3 | LINK-04 | — | Second scan identical row count, no dupes | integration | `uv run pytest tests/integration/test_document_scan.py -k idempotent -x` | ❌ W0 | ⬜ pending |
| 03-03-02 | 03 | 3 | LINK-04 | — | Stale file deletes link row | integration | `uv run pytest tests/integration/test_document_scan.py -k stale -x` | ❌ W0 | ⬜ pending |
| 03-03-03 | 03 | 3 | LINK-05 | — | Orphan file persisted with scan_run_id | integration | `uv run pytest tests/integration/test_document_scan.py -k orphan -x` | ❌ W0 | ⬜ pending |
| 03-01-03 | 01 | 1 | D-01 | — | Duplicate canonical tie-break | unit | `uv run pytest tests/unit/test_filename_matcher.py -k duplicate -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/unit/test_filename_matcher.py` — regex, case, canonical tie-break
- [ ] `tests/unit/test_document_scan_service.py` — walk depths, placeholder skip, stale delete logic (mocked DB)
- [ ] `tests/integration/test_document_scan.py` — end-to-end against Postgres
- [ ] `tests/fixtures/Student/` — minimal folder tree (matched, orphan, duplicate, case variant, moved picture)
- [ ] `alembic/versions/003_scan_orphans.py` — orphan table + optional scan_runs columns
- [ ] `src/spcs/services/document_scan.py` — service module
- [ ] `src/spcs/services/filename_matcher.py` — shared matcher
- [ ] `src/spcs/models/scan_orphans.py` — ORM model
- [ ] CLI `scan documents` command in `cli.py`

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Rich CLI scan summary table | LINK-05 | Terminal rendering | Run `spcs scan documents` inside Docker; verify files_scanned, files_linked, orphans_found counts |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 60s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
