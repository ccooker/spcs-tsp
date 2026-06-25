# SPCS Student Transcript System

Docker-based student transcript management for school administrators.

## Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) with **WSL2 backend** enabled (required on Windows for reliable bind mounts)
  - Docker Desktop → Settings → General → *Use the WSL 2 based engine*
- Copy environment template: `cp .env.example .env` (or `copy .env.example .env` on Windows)

## Quickstart

```bash
docker compose up --build
```

On startup the app container:

1. Waits for PostgreSQL to become healthy
2. Runs `spcs.bootstrap` — Alembic migrations, mount validation, audit logging
3. Starts **uvicorn** on port 8000 — API and admin dashboard on the same origin

After `docker compose up --build`, open the admin dashboard at **http://localhost:8000** (or `http://localhost:${APP_PORT:-8000}` if you override the port).

## Web dashboard

Open **http://localhost:8000** in a browser after the stack is up. Interactive API docs are at **http://localhost:8000/docs**.

v2.0 has **no authentication** — this is an internal staff tool intended for use on a trusted network.

## Local frontend development (optional)

For faster UI iteration, run the API in Docker and Vite dev server locally:

1. Terminal 1: `docker compose up` (API on port 8000)
2. Terminal 2: `cd web && npm run dev` (Vite on port 5173 with `/api` proxied to 8000)

Production Docker serves the built SPA from the same origin as the API (no CORS).

## Admin workflow (OPS-01)

Run admin commands inside the Docker app container. **Recommended refresh** uses `spcs import-and-scan` to import the roster and scan all six document folders in one step. Completeness reports reflect the database link state from the **last scan** — to re-scan after files change on disk without re-importing the CSV, use `spcs scan documents` in the [Advanced / step-by-step](#advanced--step-by-step) section below.

```bash
docker compose up --build -d
```

### Recommended refresh

Import the student roster from CSV and scan all six document folders in one command:

```bash
docker compose exec app uv run spcs import-and-scan /app/data/templates/students.csv
```

### Review completeness

After refresh, use report commands to inspect cohort and per-student completeness:

```bash
docker compose exec app uv run spcs report roster
docker compose exec app uv run spcs report student 11018
```

Optional cohort filters:

```bash
docker compose exec app uv run spcs report roster --class "Form 6A" --year 2025
```

The roster includes complete and incomplete students. Each row shows a score (e.g. `4/6`), status (`Complete` or `Incomplete`), and human-readable missing document types.

### Advanced / step-by-step

Use individual commands when you only need part of the refresh workflow. Both remain fully supported for partial operations:

**Re-import roster without re-scan** (CSV changed, document files unchanged on disk):

```bash
docker compose exec app uv run spcs import students /app/data/templates/students.csv
```

**Re-scan after files changed on disk** without re-importing the CSV. This refreshes file links from the read-only `data/Student/` mount — there is no separate `rescan` alias:

```bash
docker compose exec app uv run spcs scan documents
```

## Data layout

Student documents live under `data/Student/` with six required subfolders:

| Subfolder   | Scan depth | Notes                                      |
|-------------|------------|--------------------------------------------|
| Picture     | recursive  | Nested Archive/year subfolders supported   |
| Academic    | flat       | Direct files only                          |
| ECA         | flat       | Direct files only                          |
| Reference   | flat       | Direct files only                          |
| Testimonial | flat       | Direct files only                          |
| Transcript  | flat       | Direct files only                          |

Empty subfolders produce warnings but do not block startup. `FileNotExist.txt` placeholders warn in logs but are not counted as documents.

## Verify stack

After `docker compose up --build -d` and bootstrap completes:

```bash
docker compose exec -T app uv run python -c "from spcs.db.session import engine; engine.connect()"
```

Confirm the read-only document mount:

```bash
docker compose exec -T app test -d /data/Student/Picture
```

Run the startup audit integration test:

```bash
docker compose exec -T app uv run pytest tests/integration/test_audit_startup.py -x -m integration
```

## Troubleshooting

| Symptom | Cause | What to check |
|---------|-------|---------------|
| App container exits immediately | Missing required subfolder under `data/Student/` | `docker compose logs app`; query `audit_log` for `mount.error` |
| App container exits before mount check | Alembic migration failure | `docker compose logs app`; query `audit_log` for `migration.error` |
| Bind mount empty in container | Docker Desktop WSL2 backend disabled or wrong path | Enable WSL2 engine; confirm `./data/Student` exists at repo root |

Query recent audit events (after stack is up):

```bash
docker compose exec -T db psql -U spcs -d spcs -c "SELECT event_type, occurred_at FROM audit_log ORDER BY id DESC LIMIT 10;"
```

## Phase 4+ scope (v2)

- Docker Compose stack with PostgreSQL 17 and long-running app container
- Full v1 schema via Alembic; document types seeded on migrate
- Startup mount validation and structured `audit_log` events
- `spcs import students`, `spcs scan documents`, `spcs report roster`, and `spcs report student` CLI commands
- FastAPI REST API at `/api/v1/*` and React admin dashboard at `/` (Phase 7)
