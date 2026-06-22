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

The app container stays idle (`tail -f /dev/null`) after startup for `docker compose exec` workflows in later phases. No HTTP server runs in Phase 1.

## Verify stack

After `docker compose up --build -d` and the database healthcheck passes:

```bash
docker compose exec -T app uv run python -c "from spcs.db.session import engine; engine.connect()"
```

Confirm the read-only document mount:

```bash
docker compose exec -T app test -d /data/Student/Picture
```

## Data layout

Student documents live under `data/Student/` with subfolders: Picture, Academic, ECA, Reference, Testimonial, Transcript.
