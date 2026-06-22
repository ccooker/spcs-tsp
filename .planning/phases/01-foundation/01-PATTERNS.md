# Phase 1: Foundation - Pattern Map

**Mapped:** 2026-06-21
**Files analyzed:** 28
**Analogs found:** 0 / 28 (greenfield — research patterns used instead)

## Greenfield Status

**No application code exists in the repository.** Verified: zero `.py` files, no `Dockerfile`, no `docker-compose.yml`, no Alembic migrations. GSD/Cursor tooling and planning artifacts exist; the Python app layer is entirely new.

**Pattern source for this phase:** `.planning/research/` (ARCHITECTURE.md, STACK.md, PITFALLS.md, SUMMARY.md) and `01-RESEARCH.md` code examples — not existing codebase files. The planner should treat research excerpts as the canonical implementation templates.

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `docker-compose.yml` | config | batch (startup orchestration) | `01-RESEARCH.md` Pattern 1 | research-pattern |
| `Dockerfile` | config | batch (image build) | `01-RESEARCH.md` Dockerfile uv Pattern | research-pattern |
| `.env.example` | config | transform (env vars) | `01-RESEARCH.md` pydantic-settings | research-pattern |
| `.gitignore` | config | — | `01-RESEARCH.md` project structure | research-pattern |
| `pyproject.toml` | config | — | `STACK.md` Installation block | research-pattern |
| `uv.lock` | config | — | `STACK.md` uv pattern | research-pattern |
| `README.md` | config | — | `01-RESEARCH.md` D-17 Windows docs | research-pattern |
| `alembic.ini` | config | — | `01-RESEARCH.md` Alembic-only schema | research-pattern |
| `alembic/env.py` | config | transform (DB URL from settings) | `01-RESEARCH.md` Alembic env pattern | research-pattern |
| `alembic/versions/001_initial_schema.py` | migration | CRUD (DDL) | `01-RESEARCH.md` Pattern 3 | research-pattern |
| `alembic/versions/002_seed_document_types.py` | migration | CRUD (DML seed) | `01-RESEARCH.md` Alembic bulk_insert | research-pattern |
| `scripts/entrypoint.sh` | utility | batch (orchestration) | `01-RESEARCH.md` Pattern 4 | research-pattern |
| `src/spcs/__init__.py` | utility | — | `ARCHITECTURE.md` project structure | research-pattern |
| `src/spcs/config/settings.py` | config | transform (env → typed config) | `01-RESEARCH.md` pydantic-settings | research-pattern |
| `src/spcs/db/base.py` | model | — | `01-RESEARCH.md` SQLAlchemy 2.0 sketch | research-pattern |
| `src/spcs/db/session.py` | utility | request-response (DB sessions) | `01-RESEARCH.md` Don't Hand-Roll table | research-pattern |
| `src/spcs/models/*.py` | model | CRUD | `01-RESEARCH.md` Pattern 3 table list | research-pattern |
| `src/spcs/services/mount_validator.py` | service | file-I/O | `01-RESEARCH.md` Pattern 5 | research-pattern |
| `src/spcs/services/audit.py` | service | CRUD (audit writes) | `01-RESEARCH.md` AuditLog model sketch | research-pattern |
| `src/spcs/paths.py` | utility | transform (path resolution) | `01-RESEARCH.md` resolve_document_path | research-pattern |
| `src/spcs/bootstrap.py` | service | batch (migrate→validate→audit) | `01-RESEARCH.md` Pattern 4 | research-pattern |
| `tests/unit/test_mount_validator.py` | test | file-I/O | `01-RESEARCH.md` Validation Architecture | research-pattern |
| `tests/unit/test_paths.py` | test | transform | `01-RESEARCH.md` INFR-04 test map | research-pattern |
| `tests/integration/test_migrations.py` | test | CRUD | `01-RESEARCH.md` Wave 0 gaps | research-pattern |
| `tests/integration/test_audit_startup.py` | test | CRUD | `01-RESEARCH.md` OPS-02 test map | research-pattern |

## Pattern Assignments

### `docker-compose.yml` (config, batch)

**Analog:** `01-RESEARCH.md` Pattern 1 — Healthcheck-Gated Startup

**Core pattern** (from `01-RESEARCH.md` lines 243–267):

```yaml
services:
  db:
    image: postgres:17-bookworm
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U $${POSTGRES_USER} -d $${POSTGRES_DB}"]
      interval: 5s
      timeout: 5s
      retries: 5
      start_period: 10s
    # Do NOT publish 5432:5432 to host (FERPA / security)

  app:
    build: .
    depends_on:
      db:
        condition: service_healthy
    volumes:
      - ./data/Student:/data/Student:ro
    environment:
      DATABASE_URL: postgresql+psycopg://spcs:${POSTGRES_PASSWORD}@db:5432/spcs
      DATA_ROOT: /data/Student
    entrypoint: ["/app/scripts/entrypoint.sh"]
```

**Apply:** D-13, D-14, D-15 — relative bind mount, no published DB port, healthcheck-gated app start.

---

### `Dockerfile` (config, batch)

**Analog:** `01-RESEARCH.md` Dockerfile uv Pattern

**Core pattern** (from `01-RESEARCH.md` lines 471–490):

```dockerfile
FROM python:3.12-slim-bookworm AS builder
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/
WORKDIR /app
ENV UV_LINK_MODE=copy
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-install-project --no-dev
COPY . .
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev

FROM python:3.12-slim-bookworm
WORKDIR /app
COPY --from=builder /app /app
ENV PATH="/app/.venv/bin:$PATH"
```

**Apply:** Use `python:3.12-slim-bookworm` and `postgres:17-bookworm` — avoid Alpine (PITFALLS.md / STACK.md).

---

### `src/spcs/config/settings.py` (config, transform)

**Analog:** `01-RESEARCH.md` pydantic-settings Config

**Imports pattern:**

```python
from pathlib import Path
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
```

**Core pattern** (from `01-RESEARCH.md` lines 406–421):

```python
class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = Field(alias="DATABASE_URL")
    data_root: Path = Field(alias="DATA_ROOT")

    @property
    def data_root_path(self) -> Path:
        return Path(self.data_root)
```

**Apply:** D-15, D-16 — `DATA_ROOT` and `DATABASE_URL` from Compose env; `.env.example` documents vars.

---

### `src/spcs/db/base.py` + `src/spcs/db/session.py` (model/utility, request-response)

**Analog:** `01-RESEARCH.md` Don't Hand-Roll + SQLAlchemy 2.0

**base.py pattern:**

```python
from sqlalchemy.orm import DeclarativeBase

class Base(DeclarativeBase):
    pass
```

**session.py pattern** (from `01-RESEARCH.md` Don't Hand-Roll table):

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from spcs.config.settings import Settings

settings = Settings()
engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
```

**Apply:** Sync `postgresql+psycopg://` URL; single engine for audit + bootstrap (STACK.md).

---

### `src/spcs/models/*.py` (model, CRUD)

**Analog:** `01-RESEARCH.md` Pattern 3 — Full Schema Upfront

**Tables to implement** (from `01-RESEARCH.md` lines 280–291):

| Table | Purpose | Key columns |
|-------|---------|-------------|
| `students` | Student registry | `student_number TEXT PK`, name/class/DOB/contact/enrollment fields, timestamps |
| `document_types` | Six categories + patterns | `code`, `folder_name`, `filename_pattern`, `scan_depth`, `sort_order`, `required` |
| `student_documents` | File links | FK `student_number`, FK `document_type_id`, `relative_path TEXT`, `file_size`, `last_seen_at`; UNIQUE `(student_number, document_type_id)` |
| `import_runs` | Import audit | `id`, timestamps, counts, status |
| `students_staging` | CSV staging | `import_id`, `row_no`, raw columns |
| `import_errors` | Row-level quarantine | `import_id`, `row_no`, `error_message` |
| `scan_runs` | Scan audit | `id`, timestamps, file counts, status |
| `audit_log` | FERPA-ready events | `event_type`, `occurred_at`, `actor`, `details JSONB` |

**AuditLog model sketch** (from `01-RESEARCH.md` lines 423–441):

```python
from datetime import datetime
from sqlalchemy import DateTime, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from spcs.db.base import Base

class AuditLog(Base):
    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(primary_key=True)
    event_type: Mapped[str] = mapped_column(String(64), index=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    actor: Mapped[str] = mapped_column(String(64), default="system")
    details: Mapped[dict] = mapped_column(JSONB)
```

**Apply:** D-06, D-08, D-09 — full schema upfront; `student_number` TEXT PK; relative paths only.

---

### `alembic/versions/001_initial_schema.py` (migration, CRUD)

**Analog:** `01-RESEARCH.md` Pattern 2 — Alembic-Only Schema

**Anti-pattern to avoid** (from `01-RESEARCH.md` lines 269–273):

> Adding `init.sql` to `/docker-entrypoint-initdb.d/` for schema changes after first boot.

**Apply:** D-10 — all DDL in Alembic; entrypoint runs `alembic upgrade head` before mount validation.

---

### `alembic/versions/002_seed_document_types.py` (migration, CRUD)

**Analog:** `01-RESEARCH.md` Alembic Document Type Seed

**Core pattern** (from `01-RESEARCH.md` lines 443–469):

```python
from alembic import op
import sqlalchemy as sa

def upgrade() -> None:
    doc_types = sa.table(
        "document_types",
        sa.column("code", sa.String),
        sa.column("folder_name", sa.String),
        sa.column("filename_pattern", sa.String),
        sa.column("scan_depth", sa.String),
        sa.column("sort_order", sa.Integer),
        sa.column("required", sa.Boolean),
    )
    op.bulk_insert(
        doc_types,
        [
            {"code": "picture", "folder_name": "Picture",
             "filename_pattern": r"^(?P<num>\d+)\.(?i:jpg|jpeg)$",
             "scan_depth": "recursive", "sort_order": 1, "required": True},
            # ... five more rows
        ],
    )
```

**Seed data** (from `01-RESEARCH.md` lines 293–302): picture (recursive), academic/eca/reference/testimonial/transcript (flat).

**Apply:** D-07 — identical document types in every environment via data migration.

---

### `src/spcs/services/mount_validator.py` (service, file-I/O)

**Analog:** `01-RESEARCH.md` Pattern 5 — Mount Validation Service

**Decision tree** (from `01-RESEARCH.md` lines 324–330):

1. `DATA_ROOT` exists, is directory, readable → else **FAIL** + audit `mount.error`
2. Each of six subfolders exists → else **FAIL** (D-01)
3. Per subfolder: count files (respect `scan_depth` for listing warnings only in Phase 1) → zero files → **WARN** (D-02)
4. Detect `FileNotExist.txt` → **WARN** (D-04)
5. Optional: if `DATA_ROOT` has zero subdirectories at all → **FAIL** (misconfigured empty mount)

**Folder list** (from CONTEXT D-01): Picture, Academic, ECA, Reference, Testimonial, Transcript.

**Apply:** D-03 — recursive depth config for Picture only; flat for other five (used at scan time; startup checks folder existence only per A3).

---

### `src/spcs/services/audit.py` (service, CRUD)

**Analog:** `01-RESEARCH.md` audit_log + D-18–D-21

**Core pattern:**

```python
def log_event(session, event_type: str, details: dict, actor: str = "system") -> None:
    record = AuditLog(
        event_type=event_type,
        occurred_at=datetime.now(timezone.utc),
        actor=actor,
        details=details,
    )
    session.add(record)
    session.commit()
```

**Event types for Phase 1:** `startup.begin`, `startup.complete`, `migration.success`, `migration.error`, `mount.validation`, `mount.error`.

**Apply:** D-20 actor=`system`; D-21 log failures before container exit; structured JSONB details (D-19).

---

### `src/spcs/paths.py` (utility, transform)

**Analog:** `01-RESEARCH.md` Path resolution helper + PITFALLS.md Pitfall 6

**Core pattern** (from `01-RESEARCH.md` lines 334–344):

```python
from pathlib import Path

def resolve_document_path(data_root: Path, relative_path: str) -> Path:
    """relative_path e.g. 'Picture/110018.JPG' — no Student/ prefix."""
    full = (data_root / relative_path).resolve()
    if not str(full).startswith(str(data_root.resolve())):
        raise ValueError("Path escapes DATA_ROOT")
    return full
```

**Apply:** D-09, D-15 — store `Picture/110018.JPG`; resolve via `DATA_ROOT / relative_path`.

---

### `src/spcs/bootstrap.py` (service, batch)

**Analog:** `01-RESEARCH.md` Pattern 4 — Entrypoint Orchestration

**Shell entrypoint** (from `01-RESEARCH.md` lines 310–316):

```bash
#!/usr/bin/env bash
set -euo pipefail
uv run alembic upgrade head
uv run python -m spcs.bootstrap || { echo "Bootstrap failed"; exit 1; }
exec tail -f /dev/null
```

**bootstrap.py flow** (from `01-RESEARCH.md` line 318):

> open DB session → log `startup.begin` → run mount validation → log results → log `startup.complete`

**Apply:** D-10, D-11, D-12 — migrate first, then validate, then idle keep-alive; audit on failure before exit.

---

### `scripts/entrypoint.sh` (utility, batch)

**Analog:** Same as `bootstrap.py` — orchestrates shell-level steps before Python bootstrap.

**Error handling:** Wrap migration in try/except at Python layer; shell uses `set -euo pipefail`; write audit_log on failure (D-21) before `exit 1`.

---

### `tests/unit/test_mount_validator.py` (test, file-I/O)

**Analog:** `01-RESEARCH.md` Validation Architecture

**Test approach:** Use `tmp_path` fixture to create mock folder trees; assert fail on missing subfolder, warn on empty folder, warn on `FileNotExist.txt`.

**Command:** `uv run pytest tests/unit/test_mount_validator.py -x`

---

### `tests/unit/test_paths.py` (test, transform)

**Analog:** `01-RESEARCH.md` INFR-04 test map

**Test cases:**
- Valid relative path resolves under `DATA_ROOT`
- Path traversal attempt (`../etc/passwd`) raises `ValueError`

---

### `tests/integration/test_migrations.py` (test, CRUD)

**Analog:** `01-RESEARCH.md` Wave 0 — alembic upgrade head against Postgres

**Approach:** testcontainers Postgres OR compose `db` service; run `alembic upgrade head`; assert all tables exist.

---

### `tests/integration/test_audit_startup.py` (test, CRUD)

**Analog:** `01-RESEARCH.md` OPS-02 test map

**Assert:** After bootstrap, `audit_log` contains `startup.begin` and `startup.complete` (or `mount.error` on failure path).

---

### `.env.example` (config, transform)

**Analog:** `01-RESEARCH.md` D-16

**Required vars:**

```
DATABASE_URL=postgresql+psycopg://spcs:changeme@db:5432/spcs
DATA_ROOT=/data/Student
POSTGRES_DB=spcs
POSTGRES_USER=spcs
POSTGRES_PASSWORD=changeme
```

---

### `README.md` (config)

**Analog:** `01-RESEARCH.md` D-17 + ARCHITECTURE.md Docker workflow

**Must document:**
- Docker Desktop with WSL2 backend required on Windows
- `cp .env.example .env` then `docker compose up --build`
- Six subfolder layout under `data/Student/`
- Phase 1: no HTTP server; use `docker compose exec app ...` in later phases

---

## Shared Patterns

### Alembic-Only Schema (No initdb.d)
**Source:** `01-RESEARCH.md` Pattern 2, `PITFALLS.md` Pitfall 2
**Apply to:** `alembic/`, `scripts/entrypoint.sh`, `docker-compose.yml`

```python
# Anti-pattern: initdb.d for schema — runs once on empty volume only
# Correct: entrypoint runs alembic upgrade head (idempotent)
```

### Relative Paths in DB
**Source:** `PITFALLS.md` Pitfall 6, `ARCHITECTURE.md` Pattern 2
**Apply to:** `src/spcs/models/`, `src/spcs/paths.py`, `src/spcs/services/mount_validator.py`

```python
# Store: "Picture/110018.JPG" (no Student/ prefix, no absolute path)
# Resolve: DATA_ROOT / relative_path
```

### TEXT student_number Primary Key
**Source:** `PITFALLS.md` Pitfall 1, CONTEXT D-08
**Apply to:** `src/spcs/models/students.py`, migration 001

```python
student_number: Mapped[str] = mapped_column(Text, primary_key=True)
# Never use Integer — strips leading zeros
```

### Healthcheck-Gated Startup
**Source:** `01-RESEARCH.md` Pattern 1, `ARCHITECTURE.md` Integration Points
**Apply to:** `docker-compose.yml`, `scripts/entrypoint.sh`

```yaml
depends_on:
  db:
    condition: service_healthy
```

### Audit Before Exit on Failure
**Source:** CONTEXT D-21, `01-RESEARCH.md` Pitfall 5
**Apply to:** `src/spcs/bootstrap.py`, `src/spcs/services/audit.py`

```python
try:
    run_mount_validation()
except MountValidationError as e:
    log_event(session, "mount.error", {"message": str(e), "folders": e.details})
    raise
```

### Read-Only Document Mount
**Source:** `01-RESEARCH.md` Security Domain, `ARCHITECTURE.md` hard boundaries
**Apply to:** `docker-compose.yml`

```yaml
volumes:
  - ./data/Student:/data/Student:ro
```

### Layered Monolith Structure
**Source:** `ARCHITECTURE.md` Recommended Project Structure
**Apply to:** all `src/spcs/` modules

```
config/ → db/ → models/ → services/ → bootstrap.py
CLI (Phase 2+) calls services; no business logic in entrypoint shell
```

## No Analog Found

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| *(none)* | — | — | Greenfield project — all patterns sourced from `.planning/research/` and `01-RESEARCH.md` |

**Note:** Even though no codebase analogs exist, every Phase 1 file has a **research-pattern analog** documented above. The planner should not invent patterns outside research unless explicitly marked as Claude's discretion in CONTEXT.md.

## Metadata

**Analog search scope:** entire repo (`src/`, `alembic/`, `scripts/`, root config files)
**Files scanned:** 626 (repo total); 0 Python application files
**Pattern extraction date:** 2026-06-21
**Research sources used:**
- `.planning/phases/01-foundation/01-RESEARCH.md` (primary)
- `.planning/research/ARCHITECTURE.md`
- `.planning/research/STACK.md`
- `.planning/research/PITFALLS.md`
- `.planning/research/SUMMARY.md`
- `.claude/.cursor/rules` (stack lock)
