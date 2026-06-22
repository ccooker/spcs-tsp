# Phase 1: Foundation - Research

**Researched:** 2026-06-21
**Domain:** Docker Compose + PostgreSQL 17 + SQLAlchemy/Alembic foundation (greenfield Python 3.12)
**Confidence:** HIGH

## Summary

Phase 1 bootstraps a greenfield Python application with no existing app code. The deliverable is a **two-service Docker Compose stack** (`db` + long-running `app`) where the app entrypoint auto-runs Alembic migrations, validates the read-only `data/Student/` bind mount, writes startup events to `audit_log`, and stays alive for future `docker compose exec` CLI work. PostgreSQL schema is created **in full upfront** (all v1 tables empty) with document types seeded via an Alembic data migration — not via `docker-entrypoint-initdb.d`, which only runs on empty volumes and cannot evolve schema. [CITED: https://docs.docker.com/guides/postgresql/advanced-configuration-and-initialization/]

Locked decisions from discuss-phase refine ROADMAP wording: **missing subfolder = fail**, **empty subfolder = warn**, **`FileNotExist.txt` = warn**. Stored paths are relative to `DATA_ROOT` (`/data/Student` in container) with **no `Student/` prefix** (e.g., `Picture/110018.JPG`). Local workspace data confirms six folders exist; Picture holds ~7,788 files with nested subfolders; four PDF folders currently contain only `FileNotExist.txt` placeholders — startup must warn but not fail on those empty folders per D-02/D-04.

The standard implementation path: `uv` + `pyproject.toml` for deps, multi-stage `python:3.12-slim-bookworm` Dockerfile copying `uv` binary, `postgres:17-bookworm` with `pg_isready` healthcheck and **no published 5432 port**, Alembic autogenerate from SQLAlchemy 2.0 models, `pydantic-settings` for `DATABASE_URL`/`DATA_ROOT`, and a shell entrypoint orchestrating migrate → validate → audit → `tail -f /dev/null`.

**Primary recommendation:** Bootstrap with uv + Alembic-only schema (skip initdb.d DDL), gate app startup on `depends_on: db: condition: service_healthy`, and implement mount validation as a dedicated Python service module invoked from entrypoint — not inline in compose.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| PostgreSQL persistence | Database / Storage | — | Canonical student records, document links, audit trail |
| Schema migrations | API / Backend (app container) | — | Alembic runs in app entrypoint; not in DB init scripts |
| Bind mount file access | CDN / Static (filesystem) | API / Backend | Files stay on host disk; app reads via read-only volume |
| Mount validation | API / Backend | — | Runs at container startup in app process; fail-fast before idle |
| Config (`DATA_ROOT`, `DATABASE_URL`) | API / Backend | Frontend Server — | Env vars injected by Compose; pydantic-settings loads at runtime |
| Audit logging (startup) | Database / Storage | API / Backend | App writes structured events to `audit_log` table |
| Long-running container | API / Backend | — | Idle keep-alive enables `docker compose exec` for later CLI phases |

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

#### Mount Validation
- **D-01:** Startup **fails** if any of the six required subfolders is missing (Picture, Academic, ECA, Reference, Testimonial, Transcript).
- **D-02:** An empty subfolder (zero files) **warns but does not fail** startup — catches misconfiguration without blocking initial setup when data is still arriving.
- **D-03:** Scan depth is **configurable per folder** — recursive walk for Picture (nested Archive/year subfolders exist today); flat (direct children only) for the other five folders.
- **D-04:** `FileNotExist.txt` placeholder files **warn in logs** but do not fail startup or count as real documents.
- **D-05:** Mount validation runs at **startup and before each scan command** (scan re-validation implemented in Phase 3; schema/config hooks prepared in Phase 1).

#### Schema Breadth
- **D-06:** Create the **full schema upfront** in Phase 1 — all tables for later phases (students, document_types, student_documents, scan_runs, import staging/errors, audit_log) exist but remain empty until populated.
- **D-07:** Seed the six document types (with filename patterns) via an **Alembic data migration** — every environment gets identical types.
- **D-08:** `student_number` is the **TEXT primary key** on students — preserves leading zeros for filename matching.
- **D-09:** `student_documents` stores a single **`relative_path` TEXT** column — path from `Student/` root (e.g., `Picture/110018.JPG`); resolved at runtime via `DATA_ROOT`.

#### Container Startup Workflow
- **D-10:** **Auto-migrate on startup** — entrypoint runs `alembic upgrade head` before mount validation; idempotent.
- **D-11:** App container is **long-running** after startup checks — stays alive for `docker compose exec app <command>` in later phases.
- **D-12:** Phase 1 keep-alive is **idle wait** (`tail -f /dev/null` or equivalent) — no HTTP server until API phase.
- **D-13:** App waits for PostgreSQL via **`depends_on` with healthcheck** (`pg_isready`) before running migrations.

#### Windows Dev Experience
- **D-14:** Bind mount uses **relative path in compose** — `./data/Student:/data/Student:ro` from repo root; works with Docker Desktop on Windows.
- **D-15:** Container `DATA_ROOT=/data/Student` — DB paths are relative to this root (no `Student/` prefix in stored paths).
- **D-16:** Commit **`.env.example`** with `DATABASE_URL`, `DATA_ROOT`, `POSTGRES_*` vars; devs copy to `.env`.
- **D-17:** Document in README that **Docker Desktop with WSL2 backend** is required for reliable bind mounts on Windows.

#### audit_log Scope
- **D-18:** Phase 1 creates schema **and writes startup events** — container startup, migration runs, mount validation results.
- **D-19:** Records use **structured JSONB details** — columns include event_type, timestamp, actor, details JSONB payload.
- **D-20:** Phase 1 events use **`actor='system'`** — CLI user identity deferred to Phase 4.
- **D-21:** **Log failures too** — mount validation failures and migration errors written to audit_log before container exit.

### Claude's Discretion
- Exact Alembic migration file naming and table column types beyond the decisions above (indexes, constraints, nullable fields on deferred-use columns).
- Entrypoint shell script implementation details.
- Specific warning log message format for empty folders and FileNotExist.txt detection.
- pytest/testcontainers setup scope for Phase 1 (minimal smoke test vs. defer to plan phase).

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within phase scope.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| INFR-01 | System runs via Docker Compose with PostgreSQL and an application service container | Two-service compose with `db` + `app`, healthcheck-gated startup, long-running app [CITED: Docker Compose startup order docs] |
| INFR-02 | Application reads student document files from a volume-mounted `data/Student/` directory (read-only mount) | `./data/Student:/data/Student:ro` bind mount; `DATA_ROOT` config; validation reads mount at startup |
| INFR-03 | Startup validates six document subfolders exist; fails fast if mount empty or misconfigured | `MountValidator` service: fail on missing subfolder (D-01); fail if `DATA_ROOT` missing/unreadable; warn on empty subfolder (D-02); warn on `FileNotExist.txt` (D-04) |
| INFR-04 | Database stores relative file paths from `Student/` root, resolved via configurable `DATA_ROOT` | `student_documents.relative_path` TEXT; path helper `resolve_path(data_root, relative_path)`; no absolute paths in DB |
| OPS-02 | Database schema includes `audit_log` table for future FERPA compliance | `audit_log` table with JSONB details; Phase 1 writes startup/migration/validation events (D-18–D-21) |
</phase_requirements>

## Project Constraints (from .cursor/rules/)

- **Stack locked:** PostgreSQL required; Docker required; Python 3.12 + uv + SQLAlchemy 2.0 + Alembic + psycopg 3 per project research — do not substitute Node/Django/raw SQL. [CITED: `.claude/.cursor/rules` stack section]
- **Data-on-disk:** Files stay on filesystem; DB stores metadata and relative paths only — no file bytes in PostgreSQL.
- **Missing files:** Must flag absent document types per student in later phases; Phase 1 schema must support completeness queries (students × document_types × student_documents).
- **GSD workflow:** Phase work should flow through GSD execute/plan commands; foundation is greenfield — no existing patterns to match.
- **v1 scope:** No web UI, no file upload, no filesystem watchers, no transcript generation.

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| **Python** | 3.12.x | Runtime | Locked in STACK.md; `python:3.12-slim-bookworm` base image avoids Alpine/musl psycopg issues |
| **uv** | 0.11.23+ | Dependency lock + Docker installs | Reproducible builds; official Docker integration pattern with multi-stage sync [CITED: https://github.com/astral-sh/uv/blob/main/docs/guides/integration/docker.md] |
| **SQLAlchemy** | 2.0.51 | ORM + metadata for Alembic | Production standard; `mapped_column` style; sync `postgresql+psycopg` dialect for v1 CLI |
| **Alembic** | 1.18.4 | Schema + data migrations | Official SQLAlchemy migration tool; `op.bulk_insert` for document type seed (D-07) [CITED: https://alembic.sqlalchemy.org/en/latest/ops.html] |
| **psycopg** | 3.3.4 (`psycopg[binary]`) | PostgreSQL driver | SQLAlchemy 2 recommended driver; no system libpq with `[binary]` |
| **pydantic** | 2.13.4 | Settings validation types | Foundation for Phase 2 CSV models; pairs with pydantic-settings |
| **pydantic-settings** | 2.14.2 | Env-based config | Loads `DATABASE_URL`, `DATA_ROOT` from Compose env [CITED: https://docs.pydantic.dev/latest/concepts/pydantic_settings/] |
| **PostgreSQL** | 17.x (`postgres:17-bookworm`) | Primary datastore | Required; PG 17 avoids PG 18 PGDATA volume path change |
| **Docker Compose** | v2 (v5.x plugin observed) | Orchestration | `depends_on` + healthcheck startup ordering |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| **Typer** | 0.26.7 | CLI entry point | Stub `spcs` console script in Phase 1; full commands in Phases 2–4 |
| **pytest** | 9.1.1 | Test runner | Mount validator unit tests + optional compose smoke |
| **Ruff** | 0.15.18 | Lint/format | Dev dependency; matches STACK.md |
| **testcontainers** | 4.14.2 | Postgres in tests | Optional Phase 1; Compose-based smoke may suffice (Claude's discretion) |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Alembic migrations | `docker-entrypoint-initdb.d` SQL | initdb.d runs once on empty volume only — cannot evolve schema (Pitfall 12) |
| uv | pip + requirements.txt | Slower Docker builds; no lockfile guarantees |
| `postgres:18` | `postgres:17-bookworm` | PG 18 changed default PGDATA path — unnecessary migration risk |
| Alpine images | Debian bookworm slim | musl breaks psycopg binary wheels |

**Installation (Phase 1 bootstrap):**

```bash
uv init --package spcs-tsp
uv python pin 3.12
uv add "sqlalchemy>=2.0.51" "alembic>=1.18.4" "psycopg[binary]>=3.3.4" \
  "pydantic>=2.13.4" "pydantic-settings>=2.14.2" "typer>=0.26.7"
uv add --dev "pytest>=8.3" "ruff>=0.15.18"
```

**Version verification (2026-06-21, `pip index versions`):** sqlalchemy 2.0.51, alembic 1.18.4, psycopg 3.3.4, pydantic 2.13.4, pydantic-settings 2.14.2, typer 0.26.7, pytest 9.1.1, ruff 0.15.18, testcontainers 4.14.2.

## Package Legitimacy Audit

> Seam `package-legitimacy check` flagged all packages `[SUS]` due to missing download telemetry in the seam — all are canonical packages with official source repos verified on PyPI this session. No `[SLOP]` packages.

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| sqlalchemy | PyPI | Mature | — | sqlalchemy.org / github.com/sqlalchemy | SUS (seam) | Approved — official ORM |
| alembic | PyPI | Mature | — | github.com/sqlalchemy/alembic | SUS (seam) | Approved — official migrations |
| psycopg | PyPI | Mature | — | psycopg.org | SUS (seam) | Approved — official PG driver |
| pydantic | PyPI | Mature | — | github.com/pydantic/pydantic | SUS (seam) | Approved |
| pydantic-settings | PyPI | Mature | — | github.com/pydantic/pydantic-settings | SUS (seam) | Approved |
| typer | PyPI | Mature | — | github.com/fastapi/typer | SUS (seam) | Approved |
| pytest | PyPI | Mature | — | github.com/pytest-dev/pytest | SUS (seam) | Approved |
| testcontainers | PyPI | Mature | — | github.com/testcontainers/testcontainers-python | SUS (seam) | Approved — optional |

**Packages removed due to [SLOP] verdict:** none

**Packages flagged as suspicious [SUS]:** none actionable — seam false positives on established packages

## Architecture Patterns

### System Architecture Diagram

```mermaid
flowchart TB
    subgraph Host["Host (Windows + Docker Desktop)"]
        FS["data/Student/ bind mount"]
    end

    subgraph Compose["Docker Compose"]
        subgraph DB["db service"]
            PG[(PostgreSQL 17)]
            HC["healthcheck: pg_isready"]
        end

        subgraph APP["app service"]
            EP["entrypoint.sh"]
            MIG["alembic upgrade head"]
            MV["MountValidator"]
            AL["AuditService → audit_log"]
            IDLE["tail -f /dev/null"]
        end
    end

    Admin["Admin: docker compose up"] --> Compose
    FS -->|":ro mount"| MV
    EP --> MIG
    MIG -->|SQL| PG
    MIG --> MV
    MV --> AL
    AL -->|INSERT| PG
    MV -->|fail or warn| AL
    AL --> IDLE
    DB -->|service_healthy| APP
```

### Recommended Project Structure

```
spcs-tsp/
├── docker-compose.yml
├── Dockerfile
├── .env.example
├── .gitignore                 # .env, pgdata, __pycache__
├── alembic.ini
├── alembic/
│   ├── env.py                 # SQLAlchemy URL from settings
│   └── versions/
│       ├── 001_initial_schema.py
│       └── 002_seed_document_types.py
├── pyproject.toml
├── uv.lock
├── README.md
├── scripts/
│   └── entrypoint.sh
├── data/Student/              # existing; bind-mounted ro
├── src/spcs/
│   ├── __init__.py
│   ├── config/
│   │   └── settings.py        # pydantic-settings: DATABASE_URL, DATA_ROOT
│   ├── db/
│   │   ├── base.py            # DeclarativeBase
│   │   └── session.py         # engine + SessionLocal
│   ├── models/                # SQLAlchemy models (all v1 tables)
│   ├── services/
│   │   ├── mount_validator.py
│   │   └── audit.py
│   ├── paths.py               # resolve_path(data_root, relative_path)
│   └── bootstrap.py           # migrate → validate → audit (called from entrypoint)
└── tests/
    ├── unit/
    │   └── test_mount_validator.py
    └── integration/
        └── test_migrations.py
```

### Pattern 1: Healthcheck-Gated Startup

**What:** `app` depends on `db` with `condition: service_healthy`; db healthcheck uses `pg_isready`.
**When to use:** Always — prevents Alembic racing PostgreSQL init.
**Example:**

```yaml
# Source: https://docs.docker.com/compose/how-tos/startup-order/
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

### Pattern 2: Alembic-Only Schema (No initdb.d DDL)

**What:** All tables + seed data via Alembic revisions; PostgreSQL container uses only `POSTGRES_*` env vars.
**When to use:** Always — init scripts skip when volume has data. [CITED: https://docs.docker.com/guides/postgresql/advanced-configuration-and-initialization/]
**Anti-pattern:** Adding `init.sql` to `/docker-entrypoint-initdb.d/` for schema changes after first boot.

### Pattern 3: Full Schema Upfront + Data Seed Migration

**What:** Migration 001 creates all tables; migration 002 seeds `document_types` via `op.bulk_insert`.
**When to use:** D-06, D-07.

**Recommended tables (Phase 1):**

| Table | Purpose | Key columns |
|-------|---------|-------------|
| `students` | Student registry | `student_number TEXT PK`, name/class/DOB/contact/enrollment fields, timestamps |
| `document_types` | Six categories + patterns | `code`, `folder_name`, `filename_pattern`, `scan_depth` (`recursive`\|`flat`), `sort_order`, `required` |
| `student_documents` | File links | FK `student_number`, FK `document_type_id`, `relative_path TEXT`, `file_size`, `last_seen_at`; UNIQUE `(student_number, document_type_id)` |
| `import_runs` | Import audit | `id`, timestamps, counts, status |
| `students_staging` | CSV staging | `import_id`, `row_no`, raw columns |
| `import_errors` | Row-level quarantine | `import_id`, `row_no`, `error_message` |
| `scan_runs` | Scan audit | `id`, timestamps, file counts, status |
| `audit_log` | FERPA-ready events | `event_type`, `occurred_at`, `actor`, `details JSONB` |

**Seed data (migration 002):**

| code | folder | pattern | scan_depth |
|------|--------|---------|------------|
| picture | Picture | `{num}.jpg` (case-insensitive ext) | recursive |
| academic | Academic | `AC{num}.pdf` | flat |
| eca | ECA | `ECA{num}.pdf` | flat |
| reference | Reference | `R{num}.pdf` | flat |
| testimonial | Testimonial | `T{num}.pdf` | flat |
| transcript | Transcript | `TR{num}.pdf` | flat |

Store patterns as regex strings in DB; matching logic implemented in Phase 3.

### Pattern 4: Entrypoint Orchestration

**What:** Shell entrypoint runs ordered steps with exit-on-error; writes audit on failure before exit (D-21).

```bash
#!/usr/bin/env bash
set -euo pipefail
uv run alembic upgrade head
uv run python -m spcs.bootstrap || { echo "Bootstrap failed"; exit 1; }
exec tail -f /dev/null
```

`bootstrap.py`: open DB session → log `startup.begin` → run mount validation → log results → log `startup.complete`.

### Pattern 5: Mount Validation Service

**What:** Python module using `pathlib`; configurable folder list from seeded `document_types` or constants module shared with Phase 3.

**Decision tree (locked):**

1. `DATA_ROOT` exists, is directory, readable → else **FAIL** + audit `mount.error`
2. Each of six subfolders exists → else **FAIL** (D-01)
3. Per subfolder: count files (respect `scan_depth` for listing warnings only in Phase 1) → zero files → **WARN** (D-02)
4. Detect `FileNotExist.txt` → **WARN** (D-04)
5. Optional: if `DATA_ROOT` has zero subdirectories at all → **FAIL** (misconfigured empty mount)

**Path resolution helper:**

```python
# Source: project ARCHITECTURE.md + D-15
from pathlib import Path

def resolve_document_path(data_root: Path, relative_path: str) -> Path:
    """relative_path e.g. 'Picture/110018.JPG' — no Student/ prefix."""
    full = (data_root / relative_path).resolve()
    if not str(full).startswith(str(data_root.resolve())):
        raise ValueError("Path escapes DATA_ROOT")
    return full
```

### Anti-Patterns to Avoid

- **Publishing PostgreSQL port to `0.0.0.0`:** exposes student metadata; keep DB on internal compose network only.
- **Read-write document mount:** use `:ro`; scanner must not mutate source files.
- **Absolute paths in `student_documents.relative_path`:** breaks across host/container (Pitfall 6).
- **initdb.d for schema evolution:** silently skipped after first boot (Pitfall 12).
- **Integer `student_number`:** strips leading zeros (D-08, Pitfall 1).
- **HTTP server in Phase 1:** D-12 requires idle keep-alive only.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Schema versioning | Custom SQL scripts in initdb.d | Alembic migrations | initdb.d is one-shot; Alembic is idempotent and versioned |
| Env config parsing | Manual `os.environ` | pydantic-settings `BaseSettings` | Validation, type coercion, `.env` support |
| DB connection pooling | Raw psycopg connections everywhere | SQLAlchemy `create_engine` + session | Consistent session lifecycle for audit + migrations |
| PostgreSQL readiness | Sleep loops in entrypoint | Compose `depends_on: service_healthy` | Official pattern; avoids arbitrary delays |
| JSONB audit payloads | TEXT + manual json.dumps | SQLAlchemy `JSONB` type | Queryable structured details [CITED: SQLAlchemy PostgreSQL dialect] |
| Dependency installs in Docker | pip without lockfile | uv sync --frozen | Reproducible layers; faster CI |

**Key insight:** Phase 1's complexity is operational (Docker + migrations + mount correctness), not algorithmic — use battle-tested migration and config libraries.

## Common Pitfalls

### Pitfall 1: Empty Docker Bind Mount

**What goes wrong:** Scan/validation finds zero files; host has thousands.
**Why it happens:** Windows path wrong, Docker Desktop file sharing, Git Bash path mangling.
**How to avoid:** Relative compose path `./data/Student`; startup validation logs per-folder counts; fail if `DATA_ROOT` not readable; document WSL2 requirement (D-17).
**Warning signs:** Validation completes instantly; container `/data/Student` empty while host is not.

### Pitfall 2: initdb.d Treated as Migration Tool

**What goes wrong:** Schema changes in init SQL never apply after first volume creation.
**How to avoid:** Alembic only for DDL/DML; entrypoint `alembic upgrade head` (D-10).

### Pitfall 3: ROADMAP vs D-02 Interpretation

**What goes wrong:** Planner fails startup when Academic folder has only `FileNotExist.txt`.
**How to avoid:** Locked decisions win: empty subfolder = warn; missing subfolder = fail.

### Pitfall 4: Path Prefix Mismatch

**What goes wrong:** DB stores `Student/Picture/x.jpg` but `DATA_ROOT` already points at `Student/`.
**How to avoid:** D-15: store `Picture/x.jpg`; resolve with `DATA_ROOT / relative_path`.

### Pitfall 5: Migration Failure Without Audit Trail

**What goes wrong:** Container exits; admin has no DB record of why.
**How to avoid:** D-21 — wrap migration/validation in try/except; write `audit_log` with error JSONB before exit.

### Pitfall 6: Audit Write Failure Blocks Startup

**What goes wrong:** Catch-22 if audit insert fails on fresh DB.
**How to avoid:** Run migrations before audit writes; if audit write fails after successful validation, log to stderr and still fail startup with clear message.

## Code Examples

### pydantic-settings Config

```python
# Source: https://docs.pydantic.dev/latest/concepts/pydantic_settings/
from pathlib import Path
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = Field(alias="DATABASE_URL")
    data_root: Path = Field(alias="DATA_ROOT")

    @property
    def data_root_path(self) -> Path:
        return Path(self.data_root)
```

### SQLAlchemy 2.0 Model Sketch (audit_log)

```python
# Source: SQLAlchemy 2.0 docs + PostgreSQL JSONB dialect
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

### Alembic Document Type Seed

```python
# Source: https://alembic.sqlalchemy.org/en/latest/ops.html#alembic.operations.Operations.bulk_insert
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

### Dockerfile uv Pattern

```dockerfile
# Source: https://github.com/astral-sh/uv/blob/main/docs/guides/integration/docker.md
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

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| psycopg2 | psycopg 3 | 2021+ | Use `postgresql+psycopg://` URL |
| SQLAlchemy 1.x declarative | 2.0 `Mapped[]` style | 2023+ | All new models use 2.0 style |
| Pydantic v1 `BaseSettings` in pydantic | pydantic-settings package | Pydantic v2 | Separate import path |
| pip in Docker | uv sync --frozen | 2024+ | Faster reproducible builds |
| PostgreSQL 18 default image | PG 17 bookworm for v1 | PG 18 image PGDATA change | Avoid volume path surprises |

**Deprecated/outdated:**
- `typer-cli` package — merged into `typer`
- `docker-compose` v1 binary — use Compose v2 plugin
- initdb.d for ongoing schema changes

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Host `uv` not required — only Docker needs uv inside image | Environment | Local dev without Docker needs uv install docs |
| A2 | `testcontainers` deferred unless planner chooses minimal integration tests | Validation Architecture | CI may rely on manual compose smoke only |
| A3 | Picture subfolders include Archive/year nesting — recursive depth applies at scan time, not startup folder-existence check | Mount Validation | Startup only checks folder exists, not nested structure |

**If A1 matters:** README should document both `docker compose up` path and optional local `uv sync` for IDE support.

## Open Questions (RESOLVED)

1. **Exact nullable columns on deferred tables** — RESOLVED (Plan 01-02)
   - Decision: Only `students.student_number` is NOT NULL at schema level (TEXT PK per D-08). All other student profile columns, import staging columns, and scan metadata columns are nullable TEXT/Date/Timestamp — import-required field enforcement deferred to Phase 2 CSV validation, not schema NOT NULL gates.
   - Rationale: D-06 requires tables exist empty; premature NOT NULL constraints would block partial imports during rollout.

2. **testcontainers vs compose-only tests** — RESOLVED (Plan 01-03)
   - Decision: Compose-only integration tests against the running `db` service; no `testcontainers` dependency in Phase 1. Unit tests use `tmp_path` fixtures for MountValidator and paths.py.
   - Rationale: Docker Compose is already required for INFR-01; duplicating Postgres via testcontainers adds dependency without benefit for a two-service stack.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Docker | INFR-01 | ✓ | 29.3.1 | — |
| Docker Compose | INFR-01 | ✓ | v5.1.1 | — |
| Node.js | gsd-tools only | ✓ | v24.16.0 | — |
| Python (host) | Local dev optional | ✓ | 3.14.5 | Use Docker app container |
| uv (host) | Local dev optional | ✗ | — | Install via astral docs OR dev only inside Docker |
| PostgreSQL (host) | — | ✗ | — | Compose `db` service only |
| `data/Student/` | INFR-02/03 | ✓ | ~10k files | Six folders present; 4 PDF folders placeholder-only |

**Missing dependencies with no fallback:**
- None blocking — Docker + Compose available; app builds uv inside image.

**Missing dependencies with fallback:**
- Host `uv` — use Docker-based workflow exclusively in Phase 1.

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest 9.1.1 |
| Config file | `pyproject.toml` `[tool.pytest.ini_options]` (Wave 0) |
| Quick run command | `uv run pytest tests/unit -x` |
| Full suite command | `uv run pytest tests/ -x` |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| INFR-01 | Compose starts db + app; app connects to Postgres | integration/smoke | `docker compose up -d && docker compose exec app uv run python -c "from spcs.db.session import engine; engine.connect()"` | ❌ Wave 0 |
| INFR-02 | App reads files from ro mount | unit | `uv run pytest tests/unit/test_paths.py -x` | ❌ Wave 0 |
| INFR-03 | Missing subfolder fails; empty folder warns | unit | `uv run pytest tests/unit/test_mount_validator.py -x` | ❌ Wave 0 |
| INFR-04 | relative_path resolves under DATA_ROOT | unit | `uv run pytest tests/unit/test_paths.py -x` | ❌ Wave 0 |
| OPS-02 | audit_log exists; startup event written | integration | `uv run pytest tests/integration/test_audit_startup.py -x` | ❌ Wave 0 |

### Sampling Rate

- **Per task commit:** `uv run pytest tests/unit -x`
- **Per wave merge:** `uv run pytest tests/ -x`
- **Phase gate:** `docker compose up --build` succeeds; manual verify mount failure path

### Wave 0 Gaps

- [ ] `pyproject.toml` with pytest/ruff config
- [ ] `tests/unit/test_mount_validator.py` — covers INFR-03
- [ ] `tests/unit/test_paths.py` — covers INFR-04
- [ ] `tests/integration/test_migrations.py` — alembic upgrade head
- [ ] `tests/integration/test_audit_startup.py` — covers OPS-02
- [ ] `docker-compose.yml` + `Dockerfile` — required for INFR-01 smoke

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|------------------|
| V2 Authentication | no (Phase 1) | Deferred to API/UI phase |
| V3 Session Management | no | — |
| V4 Access Control | partial | DB on internal network only; ro document mount |
| V5 Input Validation | yes | pydantic-settings for env; path traversal guard on `resolve_path` |
| V6 Cryptography | partial | `POSTGRES_PASSWORD` via env; no secrets in git |

### Known Threat Patterns for Stack

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Exposed PostgreSQL port | Information disclosure | No `ports:` on `db` service |
| Writable document mount | Tampering | Bind mount `:ro` |
| Path traversal via stored relative_path | Elevation | Resolve and verify path stays under `DATA_ROOT` |
| Secrets in git | Information disclosure | `.env.example` only; gitignore `.env` |
| Missing audit trail for access | Repudiation | `audit_log` JSONB schema + startup writes (OPS-02) |
| PII in logs | Information disclosure | Log folder counts and event types only — not student names |

## Sources

### Primary (HIGH confidence)
- `.planning/phases/01-foundation/01-CONTEXT.md` — locked decisions D-01–D-21
- `.planning/research/STACK.md` — version matrix verified PyPI 2026-06-21
- `.planning/research/ARCHITECTURE.md` — layered monolith, compose layout
- `.planning/research/PITFALLS.md` — Docker mount, initdb.d, relative paths
- Local `data/Student/` inventory — folder counts verified in research session

### Secondary (MEDIUM confidence)
- [Docker Compose startup order](https://docs.docker.com/compose/how-tos/startup-order/) — `service_healthy` + `pg_isready`
- [Docker PostgreSQL initialization](https://docs.docker.com/guides/postgresql/advanced-configuration-and-initialization/) — initdb.d once-only
- [Alembic bulk_insert](https://alembic.sqlalchemy.org/en/latest/ops.html) — document type seeding
- [pydantic-settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/) — env loading
- [uv Docker guide](https://github.com/astral-sh/uv/blob/main/docs/guides/integration/docker.md) — multi-stage sync

### Tertiary (LOW confidence)
- FERPA enforcement specifics — schema hooks only in Phase 1; school counsel validation deferred

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — PyPI versions verified; patterns from official Docker/Alembic/pydantic docs
- Architecture: HIGH — locked decisions + project research aligned; local data layout confirmed
- Pitfalls: HIGH — PITFALLS.md + CONTEXT refine ROADMAP ambiguities (empty folder vs missing folder)

**Research date:** 2026-06-21
**Valid until:** 2026-07-21 (stable Docker/Python/Postgres ecosystem)
