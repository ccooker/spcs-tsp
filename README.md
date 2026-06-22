# SPCS Student Transcript System

Docker-based student transcript management for school administrators.

## Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) with **WSL2 backend** enabled (required on Windows for reliable bind mounts)
- Copy environment template: `cp .env.example .env`

## Quickstart

```bash
docker compose up --build
```

The app container stays idle after startup for `docker compose exec` workflows in later phases.
