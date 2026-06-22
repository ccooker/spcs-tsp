---
phase: 1
slug: foundation
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-06-21
---

# Phase 1 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.1.1 |
| **Config file** | `pyproject.toml` `[tool.pytest.ini_options]` (Wave 0) |
| **Quick run command** | `uv run pytest tests/unit -x` |
| **Full suite command** | `uv run pytest tests/ -x` |
| **Estimated runtime** | ~30 seconds |

---

## Sampling Rate

- **After every task commit:** Run `uv run pytest tests/unit -x`
- **After every plan wave:** Run `uv run pytest tests/ -x`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 01-01-01 | 01 | 1 | INFR-01 | — | N/A | integration/smoke | `uv run pytest tests/integration/test_compose_connectivity.py -x -m integration` | ❌ W0 | ⬜ pending |
| 01-01-02 | 01 | 1 | INFR-01, INFR-02 | T-01-01, T-01-02 | No published DB port; ro mount | config | `docker compose config --quiet` | ❌ W0 | ⬜ pending |
| 01-01-03 | 01 | 1 | INFR-01, INFR-02 | T-01-02 | Read-only mount reachable | integration/smoke | `docker compose exec -T app uv run python -c "from spcs.db.session import engine; engine.connect()"` | ❌ W0 | ⬜ pending |
| 01-02-01 | 02 | 2 | OPS-02 | — | audit_log model schema | unit | `uv run python -c "from spcs.models import audit_log, students, document_types, student_documents; print('models_ok')"` | ❌ W0 | ⬜ pending |
| 01-02-02 | 02 | 2 | OPS-02, D-07 | — | Six document_types seed DDL | unit | `uv run python -c "from alembic.config import Config; from alembic.script import ScriptDirectory; cfg=Config('alembic.ini'); sd=ScriptDirectory.from_config(cfg); revs=list(sd.walk_revisions()); assert len(revs)>=2; print('alembic_ok')"` | ❌ W0 | ⬜ pending |
| 01-02-03 | 02 | 2 | OPS-02 | — | Revision chain integrity | unit | `uv run alembic history 2>&1 \| findstr /C:"001_initial_schema" /C:"002_seed_document_types"` | ❌ W0 | ⬜ pending |
| 01-03-01 | 03 | 3 | INFR-04 | T-01-02 | Path stays under DATA_ROOT | unit | `uv run pytest tests/unit/test_paths.py -x` | ❌ W0 | ⬜ pending |
| 01-03-02 | 03 | 3 | INFR-04 | — | Schema at head against compose db | integration | `docker compose exec -T app uv run pytest tests/integration/test_migrations.py -x -m integration` | ❌ W0 | ⬜ pending |
| 01-04-01 | 04 | 4 | INFR-03 | T-01-07 | scan_depth-aware empty check | unit | `uv run pytest tests/unit/test_mount_validator.py -x` | ❌ W0 | ⬜ pending |
| 01-04-02 | 04 | 4 | OPS-02 | T-01-03 | audit_log migration/mount events | unit | `uv run pytest tests/unit/test_bootstrap_audit.py -x` | ❌ W0 | ⬜ pending |
| 01-04-03 | 04 | 4 | OPS-02 | T-01-03 | Startup audit events in DB | integration | `docker compose exec -T app uv run pytest tests/integration/test_audit_startup.py -x -m integration` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `pyproject.toml` with pytest/ruff config — Plan 01-01 Task 1
- [ ] `tests/integration/test_compose_connectivity.py` — Plan 01-01 Task 1
- [ ] `docker-compose.yml` + `Dockerfile` — Plan 01-01 Task 2
- [ ] `tests/unit/test_paths.py` — Plan 01-03 Task 1 (TDD RED before implementation)
- [ ] `tests/integration/test_migrations.py` — Plan 01-03 Task 2
- [ ] `tests/unit/test_mount_validator.py` — Plan 01-04 Task 1 (TDD RED before implementation)
- [ ] `tests/unit/test_bootstrap_audit.py` — Plan 01-04 Task 2
- [ ] `tests/integration/test_audit_startup.py` — Plan 01-04 Task 3

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Compose stack bootstrap | INFR-01 | `docker compose up --build` exceeds 30s Nyquist latency | Run `docker compose up --build -d`, wait for db healthy, then run exec-only automated verifies |
| Mount failure exits container | INFR-03 | Requires Docker bind mount manipulation | Remove a subfolder, run `docker compose up`, verify non-zero exit and mount.error audit row |
| Full stack smoke | INFR-01 | Docker Compose lifecycle | Run `docker compose up --build`, verify db healthy and app stays running after bootstrap (Plan 01-04) |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s (exec-only verifies; compose up in Manual-Only)
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
