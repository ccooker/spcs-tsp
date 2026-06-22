# Phase 1: Foundation - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-06-21
**Phase:** 1-Foundation
**Areas discussed:** Mount validation strictness, Schema breadth, Container startup workflow, Windows dev experience, audit_log scope

---

## Mount Validation Strictness

| Option | Description | Selected |
|--------|-------------|----------|
| Folders only | Fail if any of the six subfolders is missing | |
| Folders + non-empty | Fail if missing OR zero files in any subfolder | |
| Folders required, empty is warning | Fail on missing; warn but allow startup if empty | ✓ |

| Option | Description | Selected |
|--------|-------------|----------|
| Flat files only | Scan only direct children of each subfolder | |
| Recursive scan | Walk all nested subfolders | |
| Configurable per folder | Flat for most, recursive for Picture only | ✓ |

| Option | Description | Selected |
|--------|-------------|----------|
| Ignore silently | Skip FileNotExist.txt placeholders | |
| Warn in logs | Log placeholder presence without failing | ✓ |
| Count as empty | Folder with only FileNotExist.txt triggers empty warning | |

| Option | Description | Selected |
|--------|-------------|----------|
| Startup only | Validate mounts once at container start | |
| Startup + before scan | Validate at startup and before each scan command | ✓ |
| Dedicated check command | Manual `check-mounts` command only | |

**User's choice:** Missing folders fail; empty folders warn. Configurable depth (recursive Picture, flat others). FileNotExist.txt warns. Re-validate at startup and before scan.

---

## Schema Breadth

| Option | Description | Selected |
|--------|-------------|----------|
| Full schema upfront | All tables now, empty until later phases | ✓ |
| Foundation minimal | Only document_types + audit_log now | |
| Phase 1 subset | document_types, audit_log, empty students table | |

| Option | Description | Selected |
|--------|-------------|----------|
| Alembic data migration | Seed six document types in migration | ✓ |
| Startup seed script | Insert types on first run if missing | |
| SQL init file | postgres init.d before Alembic | |

| Option | Description | Selected |
|--------|-------------|----------|
| student_number as TEXT PK | Preserves leading zeros | ✓ |
| UUID PK + unique student_number | Internal UUID for FKs | |
| Serial integer PK | Auto-increment with business key | |

| Option | Description | Selected |
|--------|-------------|----------|
| relative_path TEXT | Path from Student/ root | ✓ |
| relative_path + original_filename | Both path and filename stored | |
| document_type + filename only | Reconstruct path from mapping | |

**User's choice:** Full schema upfront. Alembic seed migration for document types. TEXT PK on student_number. relative_path column in student_documents.

---

## Container Startup Workflow

| Option | Description | Selected |
|--------|-------------|----------|
| Auto-migrate on startup | entrypoint runs alembic upgrade head | ✓ |
| Manual migrate command | Admin runs migrate explicitly | |
| Init container pattern | Separate one-shot migrate service | |

| Option | Description | Selected |
|--------|-------------|----------|
| Long-running service | Container stays up after checks | ✓ |
| CLI-only image | Everything via compose run | |
| Both profiles | db default; cli and app profiles | |

| Option | Description | Selected |
|--------|-------------|----------|
| Idle wait (tail -f) | Keep alive without HTTP server | ✓ |
| Minimal health HTTP server | FastAPI /health on :8000 | |
| Typer default command | Typer app in idle/wait mode | |

| Option | Description | Selected |
|--------|-------------|----------|
| depends_on with healthcheck | Wait for pg_isready before migrations | ✓ |
| Retry loop in entrypoint | Backoff retry without compose healthcheck | |
| Both patterns | Healthcheck plus entrypoint retry | |

**User's choice:** Auto-migrate, long-running container, idle tail keep-alive, depends_on postgres healthcheck.

---

## Windows Dev Experience

| Option | Description | Selected |
|--------|-------------|----------|
| Relative path in compose | ./data/Student:/data/Student:ro | ✓ |
| Env override required | Windows devs set host path in .env | |
| Relative default + .env override | Relative works; .env for non-standard layouts | |

| Option | Description | Selected |
|--------|-------------|----------|
| DATA_ROOT=/data/Student | Container mount point; paths relative to Student/ | ✓ |
| DATA_ROOT=/data | Parent directory; paths include Student/ prefix | |
| Match host path | Mirror host path in container | |

| Option | Description | Selected |
|--------|-------------|----------|
| .env.example committed | Template with DATABASE_URL, DATA_ROOT, POSTGRES_* | ✓ |
| Defaults in compose only | All config in docker-compose.yml | |
| pydantic-settings with .env | App loads .env; compose env_file directive | |

| Option | Description | Selected |
|--------|-------------|----------|
| Document in README | Note Docker Desktop WSL2 backend requirement | ✓ |
| WSL2 path required | Repo must live in WSL filesystem | |
| No special handling | Assume Docker Desktop works | |

**User's choice:** Relative bind mount, DATA_ROOT=/data/Student, .env.example committed, document WSL2 requirement in README.

---

## audit_log Scope

| Option | Description | Selected |
|--------|-------------|----------|
| Schema only | Table structure; no writes until Phase 2+ | |
| Schema + startup events | Log startup, migrations, mount validation | ✓ |
| Schema + all operational events | Also log warnings, FileNotExist.txt, empty folders | |

| Option | Description | Selected |
|--------|-------------|----------|
| Structured JSON details | event_type, timestamp, actor, details JSONB | ✓ |
| Flat columns | action, resource_type, resource_id, message | |
| Minimal | timestamp, event_type, message TEXT | |

| Option | Description | Selected |
|--------|-------------|----------|
| system actor for Phase 1 | actor='system' for all Phase 1 events | ✓ |
| Environment user | Read OS/container username | |
| Null actor | Leave actor nullable | |

| Option | Description | Selected |
|--------|-------------|----------|
| Log failures too | Record mount/migration failures before exit | ✓ |
| Success events only | Only log successful startup | |
| Failures to stderr only | Audit for success; failures in container logs | |

**User's choice:** Schema plus startup/migration/mount events. JSONB details. actor='system'. Log failures before exit.

---

## Claude's Discretion

- Alembic migration naming and detailed column constraints
- Entrypoint script implementation
- Warning log message formats
- Phase 1 test scope (minimal smoke vs. defer)

## Deferred Ideas

None — discussion stayed within phase scope.
