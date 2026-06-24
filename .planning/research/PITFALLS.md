# Pitfalls Research

**Domain:** v2.0 Web Admin & API — adding FastAPI REST API + React Bento dashboard to existing Docker CLI/SQLAlchemy app
**Researched:** 2026-06-23
**Confidence:** HIGH (codebase-specific integration); MEDIUM (React/FastAPI deployment patterns)

> **Scope:** Pitfalls when **adding** HTTP API and web UI to the shipped v1.0 stack (`StudentImportService`, `DocumentScanService`, `CompletenessService`, sync SQLAlchemy + psycopg, `docker compose exec` CLI workflow). v1 import/scan/Docker pitfalls were addressed in Phases 1–4 — see `.planning/milestones/v1.0-REQUIREMENTS.md`.

## Critical Pitfalls

### Pitfall 1: Re-Implementing Domain Logic in FastAPI Route Handlers

**What goes wrong:**
API endpoints duplicate CSV validation, filename matching, completeness SQL, or upsert logic inline. CLI and API diverge — a bug fixed in `spcs scan documents` still breaks the dashboard; completeness counts differ between CLI report and web matrix.

**Why it happens:**
Developers treat FastAPI routes as the "real" application and copy-paste from `cli.py` render helpers or rewrite queries "for JSON." The existing service layer (`src/spcs/services/`) already encapsulates all v1 business rules.

**How to avoid:**
- Route handlers call existing services only: `StudentImportService().run()`, `DocumentScanService().run()`, `CompletenessService().get_cohort()` / `get_checklist()`.
- Return Pydantic response models mapped from existing dataclasses (`ImportResult`, `ScanResult`, `CohortRow`, `ChecklistRow`).
- CLI remains a thin presentation layer (Rich tables); API is a thin serialization layer (JSON).
- Add integration tests that assert CLI and API produce identical counts for the same fixture DB.

**Warning signs:**
- New SQL strings appear under `src/spcs/api/` instead of `services/completeness.py`.
- API returns different `score` format than `spcs report roster`.
- Import validation rules updated in `schemas/student_csv.py` but API has separate request model.

**Phase to address:**
Phase 5 (REST API Foundation) — enforce "services-only" rule in plan success criteria.

---

### Pitfall 2: Running Import/Scan Synchronously Inside HTTP Request Handlers

**What goes wrong:**
`POST /api/import` or `POST /api/scan` calls `service.run()` inline. The HTTP connection blocks for 30 seconds to several minutes while the filesystem walk completes. Uvicorn worker is occupied; browser/proxy times out; admin clicks "Scan" again, triggering overlapping scans that race on `student_documents` upserts.

**Why it happens:**
v1 CLI runs import/scan synchronously — that pattern is correct for `docker compose exec` but wrong for HTTP. Developers copy `DocumentScanService().run()` directly into a route because it "already works."

**How to avoid:**
- Return immediately with `{ "job_id": <import_run_id|scan_run_id>, "status": "running" }` — tables `import_runs` and `scan_runs` already track `status`, `started_at`, `completed_at`.
- Execute work in a dedicated thread (`run_in_threadpool`) or subprocess, **not** `BackgroundTasks` (same process, no isolation, dies on worker restart).
- Add `GET /api/jobs/{id}` (or separate import/scan status endpoints) polling `import_runs` / `scan_runs`.
- Enforce a mutex: reject new scan/import if another run has `status='running'` (503 + message).
- UI shows progress via poll interval (2–5s) and disables trigger buttons while running.

**Warning signs:**
- Scan API returns full `ScanResult` only after minutes.
- Multiple `scan_runs` rows with `status='running'` and no `completed_at`.
- Gateway timeout (502/504) in Docker logs during scan.
- `links_updated` counts differ between concurrent runs.

**Phase to address:**
Phase 6 (Operations API & Jobs) — API-03 and ENH-01.

---

### Pitfall 3: Using FastAPI BackgroundTasks for Long-Running Scan/Import

**What goes wrong:**
Scan appears "async" but still blocks the worker thread pool, shares the request-scoped DB session (closed when response returns), provides no retry on failure, and vanishes if the container restarts mid-scan. Admin sees "started" but job silently dies.

**Why it happens:**
FastAPI docs prominently feature `BackgroundTasks` for "fire and forget." It feels like the right tool without reading the limitation: same process, no persistence, no concurrency control.

**How to avoid:**
- Use `BackgroundTasks` only for sub-second work (audit log write, cache invalidation).
- For import/scan: thread pool or subprocess calling services with a **fresh** `SessionLocal()` inside the worker — never pass the request session.
- Persist status in `import_runs` / `scan_runs` before returning HTTP 202.
- Defer Celery/Redis until multi-school scale; v2 internal staff tool does not need a broker yet.

**Warning signs:**
- `Session is closed` errors in background task logs.
- Job marked `running` forever after container restart.
- Background task exceptions swallowed with no `status='failed'` update.

**Phase to address:**
Phase 6 (Operations API & Jobs).

---

### Pitfall 4: Blocking the Event Loop with Sync SQLAlchemy in `async def` Routes

**What goes wrong:**
FastAPI routes declared `async def` call sync `SessionLocal()`, sync `service.run()`, and sync filesystem walks. Under concurrent dashboard loads, latency spikes — the event loop serializes all DB and I/O work. "Async API" performs worse than sync CLI.

**Why it happens:**
FastAPI tutorials default to `async def`. The v1 codebase uses sync SQLAlchemy 2.0 + psycopg (`postgresql+psycopg://`) throughout — no `AsyncSession` exists yet.

**How to avoid:**
- **Preferred for v2 (low concurrency, internal tool):** use sync `def` routes for all DB-bound endpoints; FastAPI runs them in a thread pool automatically.
- Wrap existing sync services with `run_in_threadpool` only for the long import/scan trigger endpoints.
- If migrating to async later: add `asyncpg` + `AsyncSession` as a separate phase — do not mix sync sessions inside `async def` without wrapping.
- Read endpoints (`GET /students`, completeness list) stay fast with existing sync queries + indexes; no async migration required for v2.

**Warning signs:**
- All routes are `async def` but grep shows no `await db.execute`.
- CPU low, latency high under 5 concurrent browser tabs.
- MissingGreenlet errors after partial async migration.

**Phase to address:**
Phase 5 (REST API Foundation) — decide sync-vs-async explicitly in plan; default sync for v2.

---

### Pitfall 5: Breaking v1 Bootstrap by Replacing the Entrypoint with Uvicorn Only

**What goes wrong:**
`scripts/entrypoint.sh` changes from `bootstrap → tail -f /dev/null` to `uvicorn` only. Alembic migrations and mount validation (`MountValidator`, `audit_log` events) no longer run on `docker compose up`. Empty mount or schema drift goes undetected until first API call fails.

**Why it happens:**
Adding HTTP is treated as replacing the idle container pattern rather than extending it. Bootstrap logic lives in `spcs.bootstrap`, separate from CLI/API.

**How to avoid:**
- Entrypoint sequence: `uv run python -m spcs.bootstrap || exit 1` → `exec uvicorn spcs.api.main:app --host 0.0.0.0 --port 8000`.
- Keep `docker compose exec app uv run spcs …` working — same image, CLI subcommand unchanged.
- Health check hits `/api/health` only **after** bootstrap succeeds.
- Do not move mount validation into a lazy "first request" hook.

**Warning signs:**
- `docker compose up` serves HTTP but `audit_log` lacks recent `startup.complete`.
- Schema missing new v2 tables because bootstrap was skipped.
- README still documents exec workflow but entrypoint no longer supports idle+exec pattern (both should work).

**Phase to address:**
Phase 8 (Docker HTTP Deployment).

---

### Pitfall 6: SPA Static Mount Shadowing API Routes

**What goes wrong:**
React build mounted at `/` with `StaticFiles` catches all paths including `/api/students` and `/docs`. API returns `index.html` for JSON requests; OpenAPI UI broken; frontend fetch gets HTML instead of JSON.

**Why it happens:**
Tutorial pattern `app.mount("/", StaticFiles(...))` is added before API routers registered, or catch-all SPA fallback is too greedy.

**How to avoid:**
- Register all API routers under `/api` **first**.
- Mount static assets at `/assets` (Vite default) or use `SPAStaticFiles` with fallback to `index.html` only for non-API paths.
- Order: API routes → `/api` prefix → static mount last.
- Integration test: `GET /api/students` returns `application/json`, not HTML.

**Warning signs:**
- Browser network tab shows `index.html` response for API calls.
- `SyntaxError: Unexpected token '<'` in React console.
- Direct URL `/dashboard` works but API calls from same origin fail.

**Phase to address:**
Phase 8 (Docker HTTP Deployment) or Phase 7 if dev proxy configured separately.

---

### Pitfall 7: Hardcoding API Base URL in React Build (Vite `VITE_*`)

**What goes wrong:**
Frontend built with `VITE_API_URL=http://localhost:8000`. Works in dev; breaks in Docker when API and SPA share one origin on port 8080. CORS preflights appear unnecessarily; mixed-content if HTTPS added later.

**Why it happens:**
Create React App / Vite convention embeds env at build time. Dev server runs on `:5173`, API on `:8000` — different origins.

**How to avoid:**
- **Production (same container):** use relative URLs — `fetch('/api/students')` — no env var needed.
- **Dev only:** Vite proxy in `vite.config.ts` forwarding `/api` → `localhost:8000`.
- Single Dockerfile multi-stage build: frontend `npm run build` with empty or relative API base.
- Document both modes in README; never require rebuild to change API host in production.

**Warning signs:**
- `.env.production` contains `localhost` URLs.
- Production dashboard calls wrong port from browser.
- CORS errors only in production, not dev.

**Phase to address:**
Phase 7 (React Admin Dashboard) + Phase 8 (Docker build).

---

### Pitfall 8: Adding CORS `allow_origins=["*"]` for an Internal Same-Origin App

**What goes wrong:**
CORS middleware added because dev used separate ports; shipped to production with wildcard origins. Any website an admin visits can call the unauthenticated API if they reach the school network. Combined with no RBAC (v2 scope), this exposes student roster JSON cross-origin.

**Why it happens:**
Copy-paste from FastAPI CORS tutorial. Dev pain (5173 → 8000) solved with `*` instead of explicit dev origins.

**How to avoid:**
- **Same-origin production (recommended):** omit CORS middleware entirely when SPA served from FastAPI/nginx same host.
- **Dev only:** `CORSMiddleware` gated on `ENVIRONMENT=development` with `allow_origins=["http://localhost:5173"]`.
- Never `allow_credentials=True` with wildcard origins.
- If split containers later: explicit origin list for school admin hostname only.

**Warning signs:**
- `allow_origins=["*"]` in committed code without env guard.
- CORS middleware runs in production Compose profile.
- Preflight OPTIONS succeeds from arbitrary Origin header.

**Phase to address:**
Phase 5 (REST API Foundation) + Phase 8 (deployment config).

---

### Pitfall 9: Shipping HTTP Without Any Auth Perimeter ("Internal Tool")

**What goes wrong:**
Port 8080 published to school LAN with no authentication. API-01 exposes full student roster with names; API-02 exposes document paths including transcript locations. Any device on the network — guest Wi-Fi, compromised laptop — reads FERPA-protected education records. v2 explicitly defers RBAC (ENH-04) but **zero auth ≠ internal-safe**.

**Why it happens:**
PROJECT.md says "staff/admin only" and "no RBAC yet." Teams interpret that as no auth at all rather than network-level or shared-secret gate.

**How to avoid:**
- Minimum v2 gate (pick one, document in README): HTTP basic auth at reverse proxy, single shared API key header, VPN-only access, or IP allowlist on Compose-published port.
- Log API access to existing `audit_log` (extend event types: `api.roster.view`, `api.scan.trigger`).
- Do not expose PostgreSQL port when adding HTTP — keep DB internal-only (v1 correct pattern).
- Disable or protect `/docs` and `/redoc` in production (`ENVIRONMENT=production`).
- Plan ENH-04 RBAC without removing the interim gate.

**Warning signs:**
- `ports: "8080:8080"` in compose with no auth middleware or proxy config.
- OpenAPI docs reachable from browser without login.
- No audit events for web-initiated operations.

**Phase to address:**
Phase 5 (API Foundation — auth dependency stub) + Phase 8 (network perimeter).

---

### Pitfall 10: Exposing Uvicorn Directly on the School Network

**What goes wrong:**
Docker publishes Uvicorn port 8000 to `0.0.0.0`. No reverse proxy validates Host headers or TLS. Vulnerable to misconfigured Host-header auth bypass patterns; no rate limiting; no static asset caching.

**Why it happens:**
Simplest path for v2 "just add a port." Uvicorn is an ASGI server, not an edge proxy.

**How to avoid:**
- Acceptable v2 minimum: Uvicorn bound to `0.0.0.0:8000` **inside** Docker network only; host publishes through Caddy/nginx/Traefik with TLS or IP restriction.
- If uvicorn must be host-published: set `--forwarded-allow-ips` to trusted proxy only; never `"*"`.
- Use `request.scope["path"]` not `request.url.path` in any auth middleware (Host-header reconstruction issues).
- Keep read-only document mount (`:ro`) — API must not serve raw filesystem paths; only metadata from DB.

**Warning signs:**
- No proxy service in compose but port published to host.
- Auth checks use `request.url.path`.
- HTTP (not HTTPS) on network reachable from student devices.

**Phase to address:**
Phase 8 (Docker HTTP Deployment).

---

### Pitfall 11: Concurrent CLI Exec and API-Triggered Scan/Import

**What goes wrong:**
Admin runs `docker compose exec app uv run spcs scan documents` while dashboard triggers scan via API. Two scans interleave upserts on `student_documents`; `scan_runs` shows two `running` rows; completeness view flickers; orphan records inconsistent.

**Why it happens:**
v1 assumed single-operator CLI. v2 adds second entry point without global lock.

**How to avoid:**
- Application-level lock: DB advisory lock (`pg_advisory_lock`) or `scan_runs.status='running'` check at start of `DocumentScanService.run()` and `StudentImportService.run()`.
- API returns 409 Conflict if lock held; CLI prints same message and exits 1.
- UI disables scan/import buttons when job running (poll status endpoint).

**Warning signs:**
- Overlapping `running` rows in `import_runs` / `scan_runs`.
- Different `scan_run_id` on orphans from same logical scan.
- Integration tests pass individually but fail when run in parallel.

**Phase to address:**
Phase 6 (Operations API & Jobs) — add lock to services (shared by CLI and API).

---

### Pitfall 12: Dashboard Shows Stale Completeness Without Last-Scan Context

**What goes wrong:**
Admin uploads new PDFs to `data/Student/`, refreshes browser, matrix still shows old missing flags. Admin trusts UI over filesystem; files "exist" but DB links unchanged because no scan ran. v1 README already documents this for CLI — web UI makes it worse by feeling "live."

**Why it happens:**
API-01/02 read DB state only (correct — CompletenessService is read-only). UI lacks "last scan" timestamp and prominent re-scan action.

**How to avoid:**
- Include `last_scan_at` (from latest completed `scan_runs.completed_at`) in roster API response.
- Bento dashboard header: "Data as of {timestamp} — run scan to refresh."
- After scan job completes, UI auto-refetches roster (poll job → refetch on success).
- Never imply real-time filesystem sync — out of scope per PROJECT.md.

**Warning signs:**
- UI has no scan timestamp anywhere.
- Refresh button only re-fetches API without triggering scan.
- Admins report "bug" when files added but UI unchanged (expected without scan).

**Phase to address:**
Phase 7 (React Admin Dashboard) + Phase 5 (API response schema).

---

### Pitfall 13: CSV Upload Path Traversal or Wrong Mount via API Import

**What goes wrong:**
API-03 accepts CSV upload or path parameter. Attacker or misconfigured client passes `../../../etc/passwd` or writes outside `/app/data/templates`. Import reads wrong file or fails opaquely.

**Why it happens:**
CLI uses explicit path argument validated by Typer (`exists=True`). HTTP multipart upload is a new surface; developers save to temp dir without validation.

**How to avoid:**
- Accept multipart upload only; save to controlled temp dir (`/tmp/spcs-imports/`).
- Reuse `StudentImportService.run(path)` — no new import logic.
- Reject path-based import via API entirely (upload bytes only).
- Max file size limit; virus scan out of scope but document in README.
- v1 templates mount stays read-only; uploads land in writable temp, not templates.

**Warning signs:**
- API accepts arbitrary filesystem path string from client.
- Uploaded CSV persists in git-tracked directories.
- Import service invoked with user-controlled absolute paths.

**Phase to address:**
Phase 6 (Operations API & Jobs).

---

### Pitfall 14: Multi-Stage Dockerfile Invalidates Frontend Cache on Every Python Change

**What goes wrong:**
Single Dockerfile copies entire repo before `npm run build`. Any Python file change triggers full Node install + Vite build in CI. Build times balloon; team skips frontend rebuilds and ships stale UI bundle.

**Why it happens:**
Monorepo Docker build without layer ordering discipline.

**How to avoid:**
- Stage 1: `frontend/` — copy `package.json` + lockfile, `npm ci`, then copy sources, `npm run build`.
- Stage 2: Python builder (existing uv pattern).
- Final stage: copy Python venv + `frontend/dist` only.
- Compose build args for `SKIP_FRONTEND_BUILD` in API-only dev profile.

**Warning signs:**
- `COPY . .` before npm install in frontend stage.
- Python commit triggers 3-minute Node build.
- `frontend/dist` missing in container → runtime 404 for assets.

**Phase to address:**
Phase 8 (Docker HTTP Deployment).

---

### Pitfall 15: Removing or Breaking CLI Workflow When Adding Web UI

**What goes wrong:**
Entrypoint only runs Uvicorn; ops runbook still says `docker compose exec app uv run spcs import …` but container has no idle mode. Automation scripts from v1 break; admins lose batch workflow during API outages.

**Why it happens:**
Web UI treated as replacement rather than alternate presentation layer.

**How to avoid:**
- Same image supports both: HTTP server as default CMD, CLI via exec (works while uvicorn runs).
- ENH-01 (`import` then `scan` single command) implemented in services layer, exposed as both CLI subcommand and API endpoint.
- README documents both paths; integration tests cover CLI and API triggers.

**Warning signs:**
- CLI commands fail with "database locked" or port conflict when HTTP running (shouldn't happen with proper session handling).
- v1 integration tests removed instead of extended.
- Ops documentation only mentions browser URL.

**Phase to address:**
Phase 6 (ENH-01) + Phase 8 (entrypoint design).

---

## Technical Debt Patterns

| Shortcut | Immediate Benefit | Long-term Cost | When Acceptable |
|----------|-------------------|----------------|-----------------|
| Duplicate query logic in API routes | Faster first endpoint | CLI/API drift, double maintenance | Never |
| `BackgroundTasks` for scan/import | Quick "async" demo | Lost jobs, session errors, no mutex | Never for scan/import |
| `async def` + sync SQLAlchemy unwrapped | Matches tutorials | Event loop blocking under load | Never on hot paths |
| Full asyncpg migration for v2 | "Modern" stack | Large refactor of tested sync services | Defer until concurrency proves insufficient |
| CORS `*` in all environments | Dev works immediately | Cross-origin data leak on LAN | Never in production |
| No auth ("internal tool") | Ship UI faster | FERPA exposure via API-01/02 | Never — use network gate minimum |
| Separate dev API URL baked into build | Dev clarity | Production misconfiguration | Dev-only via Vite proxy |
| Celery + Redis for v2 | "Proper" job queue | Ops complexity for single school | Defer until proven need |
| Skip job status polling UI | Simpler frontend | Admins trigger duplicate scans | Never for API-03 |
| Mount SPA at `/` before API | One-line FastAPI setup | Broken API routes | Never |

## Integration Gotchas

| Integration | Common Mistake | Correct Approach |
|-------------|----------------|------------------|
| FastAPI ↔ SQLAlchemy (v1 sync) | New async engine alongside sync without plan | Sync `def` routes + existing `SessionLocal` for v2; optional async phase later |
| FastAPI ↔ Typer CLI | Separate code paths for import/scan | Both call `StudentImportService` / `DocumentScanService` |
| FastAPI ↔ `import_runs` / `scan_runs` | Ignore existing audit tables | Return run IDs; poll status from same tables CLI writes |
| React (Vite) ↔ FastAPI dev | CORS `*` + absolute localhost URL | Vite proxy `/api`; relative URLs in production |
| React SPA ↔ FastAPI prod | Separate ports, CORS everywhere | Same-origin: FastAPI serves `dist/` or nginx reverse proxy |
| Docker Compose ↔ HTTP | Publish DB port for debugging | Publish app port only; DB stays internal network |
| Docker entrypoint ↔ bootstrap | Uvicorn replaces bootstrap | `bootstrap && uvicorn` chain in entrypoint.sh |
| OpenAPI `/docs` ↔ production | Public docs on school LAN | Disable or auth-gate in production env |
| `data/Student/` mount | Writable mount for API convenience | Keep `:ro` — v2 still no file upload to disk |
| `audit_log` ↔ web ops | Web actions not audited | Log `api.import.trigger`, `api.scan.trigger`, `api.roster.export` |
| Windows Docker ↔ new port | Same Git Bash path issues as v1 | Document PowerShell URL; test bind mount + port together |

## Performance Traps

| Trap | Symptoms | Prevention | When It Breaks |
|------|----------|------------|----------------|
| N+1 queries in roster API | Slow dashboard load | Reuse `CompletenessService` cohort SQL (single query); paginate if roster >500 | ~500+ students without pagination |
| Unpaginated student list JSON | Multi-MB response, browser hang | `?limit=&offset=` or cursor pagination on API-01 | ~1000+ students |
| Synchronous scan blocking worker | All API requests slow during scan | Job queue in thread + mutex; scan outside request lifecycle | Any scan during school hours |
| Full cohort CSV export in memory | OOM on export | Stream CSV response (`StreamingResponse`) | Large cohort CSV export (UI-04) |
| StaticFiles serving large JS bundle without cache headers | Slow repeat visits | Nginx cache headers or `StaticFiles` cache-control for hashed assets | Noticeable on remote admin VPN |
| Missing index on filter columns | Slow search by class/year | Indexes on `students.class_name`, `students.year` (verify in migrations) | Filter-heavy UI-03 usage |

## Security Mistakes

| Mistake | Risk | Prevention |
|---------|------|------------|
| API exposes raw filesystem paths for download | Direct file access bypassing audit | API-02 returns metadata only; file serving deferred (out of scope v1/v2) |
| No auth on roster endpoint | FERPA violation — bulk student PII | Minimum shared-secret or network gate; audit_log writes |
| `/docs` public on LAN | Attack surface mapping | Disable in production settings |
| Trusting `X-Forwarded-*` from any client | IP allowlist bypass | `--forwarded-allow-ips` set to proxy IP only |
| Upload CSV without size/type validation | DoS or malicious content | Max size, `.csv` only, temp dir isolation |
| Logging full API responses | PII in log aggregation | Log student_number counts, not full roster JSON |
| Publishing PostgreSQL when adding HTTP | DB bypass of API controls | Keep v1 pattern — no host DB port |

## UX Pitfalls

| Pitfall | User Impact | Better Approach |
|---------|-------------|-----------------|
| Scan button with no progress | Admin clicks repeatedly | Job ID + spinner + poll until complete |
| Matrix shows missing with no "last updated" | Distrust of system | Prominent last-scan timestamp |
| Export CSV unlike CLI roster columns | Confusion across tools | Same columns as `spcs report roster` (UI-04) |
| Bento grid without mobile consideration | Unusable on tablet | Responsive grid — admin may use iPad on floor |
| Error messages from API raw stack traces | Scary/unclear | Map service exceptions to stable error codes |
| Search/filter client-side only | Slow with full roster fetch | Server-side filter params matching CLI `--class` / `--year` |
| No empty state after first deploy | Blank dashboard confusion | "Import students to begin" with link to upload/import |

## "Looks Done But Isn't" Checklist

- [ ] **API-01 roster:** Returns same completeness score format as CLI (`4/6`, not decimal 0.67)
- [ ] **API-02 detail:** All six document types present with `Present`/`MISSING` — not just aggregate flag
- [ ] **API-03 import:** Returns job ID immediately — does not block until import completes
- [ ] **API-03 scan:** Mutex prevents concurrent scan with CLI or second API call
- [ ] **Job status:** Failed import/scan sets `status='failed'` with retrievable error — not stuck `running`
- [ ] **CLI parity:** `docker compose exec app uv run spcs report roster` matches API after same scan
- [ ] **Bootstrap:** `audit_log` contains `startup.complete` after compose up with HTTP
- [ ] **SPA routing:** Direct browser URL to dashboard route returns 200 (not 404)
- [ ] **API vs SPA:** `/api/students` returns JSON when SPA mounted at `/`
- [ ] **CORS:** Production same-origin has no wildcard CORS middleware
- [ ] **Auth gate:** Unauthenticated request to `/api/students` returns 401/403 (or connection blocked at proxy)
- [ ] **Read-only docs:** Container cannot write to `data/Student/` after HTTP added
- [ ] **DB internal:** PostgreSQL port still not published to host
- [ ] **OpenAPI:** `/docs` disabled or protected in production compose profile
- [ ] **ENH-01:** Single import+scan operation atomic from user perspective (one button / one CLI command)
- [ ] **UI-04 export:** CSV matches CLI roster columns and sort order (incomplete first)

## Recovery Strategies

| Pitfall | Recovery Cost | Recovery Steps |
|---------|---------------|----------------|
| API/CLI logic drift | MEDIUM | Diff service outputs; delete duplicate route logic; add parity integration test |
| Stuck `running` job row | LOW | Admin script to mark failed; fix mutex release in `finally` block; re-trigger scan |
| Concurrent scan corruption | MEDIUM | Pick latest `scan_run_id`; re-run idempotent scan; verify orphan counts |
| SPA mount broke API | LOW | Re-register routers before static mount; redeploy |
| CORS/auth misconfiguration | LOW | Remove wildcard CORS; add proxy auth; rotate shared secret |
| Hardcoded API URL in prod build | LOW | Rebuild frontend with relative URLs; redeploy single container |
| Bootstrap skipped | MEDIUM | Fix entrypoint; `docker compose up --force-recreate`; verify migrations |
| Event loop blocking | MEDIUM | Convert hot paths to sync `def` routes; measure latency before async migration |

## Pitfall-to-Phase Mapping

| Pitfall | Prevention Phase | Verification |
|---------|------------------|--------------|
| Logic duplication in routes | Phase 5: REST API Foundation | Integration test: API vs CLI same counts on fixture DB |
| Sync import/scan in HTTP handler | Phase 6: Operations API & Jobs | POST returns <1s with job ID; completion via poll |
| BackgroundTasks for long jobs | Phase 6 | Kill worker mid-scan — job status reflects failure |
| Sync SQLAlchemy in async routes | Phase 5 | Load test 10 concurrent GETs — p95 stable |
| Entrypoint skips bootstrap | Phase 8: Docker HTTP Deployment | `audit_log` startup events after compose up |
| SPA shadows API routes | Phase 8 | `curl /api/students` returns JSON not HTML |
| Hardcoded VITE API URL | Phase 7 + Phase 8 | Production build works with no `VITE_*` env |
| CORS wildcard in production | Phase 5 + Phase 8 | No CORS headers on same-origin prod requests |
| No auth perimeter | Phase 5 + Phase 8 | Unauthenticated curl rejected |
| Uvicorn exposed without proxy | Phase 8 | Document proxy or IP restrict; verify Host header handling |
| Concurrent CLI + API jobs | Phase 6 | Parallel CLI + API scan — second call gets 409 |
| Stale completeness UX | Phase 7 | UI shows `last_scan_at`; refetch after job completes |
| CSV upload path traversal | Phase 6 | API rejects path parameters; upload-only |
| Dockerfile cache busting | Phase 8 | Python-only commit — frontend layer cached |
| CLI workflow broken | Phase 6 + Phase 8 | `docker compose exec` import/scan succeed while HTTP up |

**Suggested v2 phase ordering rationale:**
1. **Phase 5 (REST API Foundation)** — FastAPI skeleton, read endpoints (API-01/02), sync routes over existing services, auth stub, no CORS in prod
2. **Phase 6 (Operations API & Jobs)** — API-03 triggers, job polling, mutex in services, ENH-01, upload handling
3. **Phase 7 (React Admin Dashboard)** — Bento UI (UI-01–04), relative API URLs, job progress UX, last-scan display
4. **Phase 8 (Docker HTTP Deployment)** — entrypoint bootstrap+uvicorn, multi-stage frontend build, port publish, SPA mount order, `/docs` prod guard

## Sources

- Project codebase: `src/spcs/cli.py`, `services/*.py`, `db/session.py`, `scripts/entrypoint.sh`, `docker-compose.yml` (HIGH confidence)
- `.planning/PROJECT.md` — v2 requirements API-01–03, UI-01–04, ENH-01 (HIGH confidence)
- [FastAPI Behind a Proxy](https://fastapi.tiangolo.com/advanced/behind-a-proxy/) — forwarded headers, root_path (HIGH confidence)
- [Serving React SPA with FastAPI StaticFiles](https://stackoverflow.com/questions/64493872/how-do-i-serve-a-react-built-front-end-on-a-fastapi-backend) — SPA fallback routing (MEDIUM confidence)
- [FastAPI async vs sync SQLAlchemy](https://www.logiclooptech.dev/fastapi-async-vs-sync-when-to-use-each-benchmarks-and-real-world-tips/) — sync routes for blocking ORM (MEDIUM confidence)
- [BadHost / Starlette auth bypass](https://letsdatascience.com/blog/badhost-starlette-auth-bypass-fastapi-vllm-litellm) — reverse proxy importance (MEDIUM confidence)
- `.planning/research/STACK.md` — defer asyncpg; uvicorn; same-container pattern (HIGH confidence)
- `.planning/research/ARCHITECTURE.md` — thin API over services; skip Redis at v1 scale (HIGH confidence)
- v1 shipped patterns: `import_runs.status`, `scan_runs.status` for job tracking (HIGH confidence — codebase)

---
*Pitfalls research for: SPCS v2.0 Web Admin & API milestone*
*Researched: 2026-06-23*
