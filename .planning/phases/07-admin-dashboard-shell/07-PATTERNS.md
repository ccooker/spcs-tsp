# Phase 7: Admin Dashboard Shell - Pattern Map

**Mapped:** 2026-06-24
**Files analyzed:** 28 new/modified files
**Analogs found:** 14 / 28

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `src/spcs/api/main.py` | config | request-response | `src/spcs/api/main.py` (Phase 6) + `.planning/research/STACK.md` | exact |
| `src/spcs/api/routes/runs.py` | route | CRUD | `src/spcs/api/routes/runs.py` (existing `{id}` polls) | exact |
| `Dockerfile` | config | batch | `Dockerfile` (existing Python multi-stage) | exact |
| `README.md` | config | — | `README.md` (Quickstart + import-and-scan) | role-match |
| `docker-compose.yml` | config | — | `docker-compose.yml` (port 8000 already exposed) | exact |
| `tests/integration/test_api_frontend.py` | test | request-response | `tests/integration/test_api_health.py` | role-match |
| `tests/integration/test_api_runs_latest.py` | test | CRUD | `tests/integration/test_api_operations.py` | exact |
| `web/package.json` | config | — | — (greenfield) | no analog |
| `web/vite.config.ts` | config | request-response | — (greenfield; RESEARCH Pattern 5) | no analog |
| `web/src/main.tsx` | provider | request-response | — (greenfield; RESEARCH React Query pattern) | no analog |
| `web/src/App.tsx` | component | request-response | — (greenfield; RESEARCH routing shell) | no analog |
| `web/src/lib/api.ts` | utility | request-response | `src/spcs/schemas/api/students.py` + `tests/integration/test_api_students.py` | partial |
| `web/src/lib/cohort-stats.ts` | utility | transform | `tests/integration/test_api_students.py` (`SCORE_PATTERN`) | partial |
| `web/src/hooks/useStudents.ts` | hook | request-response | `tests/integration/test_api_students.py` (pagination loop) | partial |
| `web/src/hooks/useLatestImportRun.ts` | hook | request-response | `tests/integration/test_api_operations.py` (`_poll_import_run`) | partial |
| `web/src/hooks/useLatestScanRun.ts` | hook | request-response | `tests/integration/test_api_operations.py` (`_poll_scan_run`) | partial |
| `web/src/components/layout/AppSidebar.tsx` | component | request-response | — (shadcn sidebar block; RESEARCH Pattern 4) | no analog |
| `web/src/components/layout/DashboardLayout.tsx` | component | request-response | — (shadcn `SidebarInset`; RESEARCH Pattern 4) | no analog |
| `web/src/components/dashboard/StatTiles.tsx` | component | transform | — (RESEARCH Pattern 4 Bento grid) | no analog |
| `web/src/components/dashboard/NeedsAttentionTable.tsx` | component | transform | `src/spcs/cli.py` (`_render_cohort_report`) | partial |
| `web/src/components/dashboard/RecentActivityPanel.tsx` | component | request-response | `src/spcs/schemas/api/runs.py` | partial |
| `web/src/pages/DashboardPage.tsx` | component | request-response | — (compose dashboard subcomponents) | no analog |
| `web/src/components/ui/*` | component | — | — (shadcn CLI copy-in) | no analog |
| `web/src/lib/cohort-stats.test.ts` | test | transform | `tests/unit/test_api_path_validation.py` | role-match |

## Pattern Assignments

### `src/spcs/api/main.py` (config, request-response) — MODIFY

**Analog:** Current Phase 6 `main.py` + `.planning/research/STACK.md` FastAPI skeleton

**Current router registration** (lines 1-11):

```python
"""FastAPI application entry point."""

from fastapi import FastAPI

from spcs.api.routes import health, operations, runs, students

app = FastAPI(title="SPCS Transcript API", version="2.0.0")
app.include_router(health.router, prefix="/api/v1")
app.include_router(students.router, prefix="/api/v1")
app.include_router(operations.router, prefix="/api/v1")
app.include_router(runs.router, prefix="/api/v1")
```

**Add after all routers** (STACK.md lines 128-134):

```python
# dist populated at Docker build time — skip startup dir check
app.frontend("/", directory="web/dist", check_dir=False)
```

**Critical ordering:** All `/api/v1` routers must register before `app.frontend()`. Do not add CORS middleware in production (D-22). Bootstrap stays in `scripts/entrypoint.sh`, not in `main.py`.

---

### `src/spcs/api/routes/runs.py` (route, CRUD) — MODIFY

**Analog:** Existing `get_import_run` / `get_scan_run` in same file

**Imports pattern** (lines 1-13):

```python
"""Import and scan run status polling endpoints (API-03, D-06)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from spcs.api.deps import get_db
from spcs.models.import_runs import ImportRun
from spcs.models.scan_runs import ScanRun
from spcs.schemas.api.runs import ImportRunResponse, ScanRunResponse

router = APIRouter(tags=["runs"])
```

**Existing poll-by-id pattern** (lines 16-31):

```python
@router.get("/import-runs/{run_id}", response_model=ImportRunResponse)
def get_import_run(run_id: int, db: Session = Depends(get_db)) -> ImportRunResponse:
    """Return import run status and metrics for async polling."""
    run = db.get(ImportRun, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Import run not found")
    return ImportRunResponse.model_validate(run)
```

**Latest-run extension** (add `select`, `desc`; register routes **before** `{run_id}` routes or use `/latest` path to avoid path param collision):

```python
from sqlalchemy import desc, select

@router.get("/import-runs/latest", response_model=ImportRunResponse)
def get_latest_import_run(db: Session = Depends(get_db)) -> ImportRunResponse:
    run = db.scalar(select(ImportRun).order_by(desc(ImportRun.started_at)).limit(1))
    if run is None:
        raise HTTPException(status_code=404, detail="No import runs recorded")
    return ImportRunResponse.model_validate(run)

@router.get("/scan-runs/latest", response_model=ScanRunResponse)
def get_latest_scan_run(db: Session = Depends(get_db)) -> ScanRunResponse:
    run = db.scalar(select(ScanRun).order_by(desc(ScanRun.started_at)).limit(1))
    if run is None:
        raise HTTPException(status_code=404, detail="No scan runs recorded")
    return ScanRunResponse.model_validate(run)
```

**Error handling:** Same 404 + `detail` string pattern as existing routes. Reuse `ImportRunResponse` / `ScanRunResponse` — no new schemas (D-17).

---

### `Dockerfile` (config, batch) — MODIFY

**Analog:** Existing two-stage Python build (lines 1-26)

**Existing builder pattern** (lines 1-14):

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
```

**Add web stage before builder** (STACK.md lines 91-101):

```dockerfile
FROM node:22-bookworm-slim AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npm run build
```

**Copy dist into final image** (after `COPY --from=builder /app /app` in runtime stage):

```dockerfile
COPY --from=web /web/dist /app/web/dist
```

**Cache layering:** Copy `package.json` + lockfile before `COPY web/` sources. `.dockerignore` does not exclude `web/` — dist is built inside Docker, not copied from host.

---

### `tests/integration/test_api_frontend.py` (test, request-response) — NEW

**Analog:** `tests/integration/test_api_health.py`

**TestClient setup** (`test_api_health.py` lines 8-13):

```python
import pytest
from fastapi.testclient import TestClient

from spcs.api.main import app

client = TestClient(app)
```

**Integration marker pattern** (`test_api_health.py` lines 16-20):

```python
@pytest.mark.integration
def test_health_returns_ok() -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
```

**Apply to Phase 7:**

```python
@pytest.mark.integration
def test_api_precedence_returns_json_not_spa_html() -> None:
    response = client.get("/api/v1/students")
    assert response.status_code == 200
    assert "application/json" in response.headers.get("content-type", "")

@pytest.mark.integration
def test_spa_index_served_at_root(tmp_path_factory) -> None:
    # Requires minimal web/dist fixture with index.html, or monkeypatch directory
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers.get("content-type", "")
```

Use a minimal `tests/fixtures/web/dist/index.html` fixture if `web/dist` is absent in CI TestClient runs.

---

### `tests/integration/test_api_runs_latest.py` (test, CRUD) — NEW

**Analog:** `tests/integration/test_api_operations.py`

**Client + skip pattern** (`test_api_operations.py` lines 12-18, 59-67):

```python
from fastapi.testclient import TestClient

from spcs.api.main import app

client = TestClient(app)

@pytest.mark.integration
def test_import_returns_202_and_completes(
    database_url: str | None,
    ...
) -> None:
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")
```

**Poll response shape assertions** (`test_api_operations.py` lines 118-122):

```python
final = _poll_scan_run(run_id)
assert final["status"] == "completed"
assert final["id"] == run_id
assert final["completed_at"] is not None
assert isinstance(final.get("files_scanned"), int)
```

**Apply to latest-run tests:**

```python
@pytest.mark.integration
def test_latest_import_run_404_when_empty(database_url: str | None) -> None:
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")
    response = client.get("/api/v1/import-runs/latest")
    # 404 when no runs, or 200 after seeding via POST /import

@pytest.mark.integration
def test_latest_scan_run_matches_most_recent(
    database_url: str | None, monkeypatch: pytest.MonkeyPatch
) -> None:
    # POST /scan, poll to completion, GET /scan-runs/latest
    # assert latest id == completed run id; metrics fields present
```

Reuse `_poll_import_run` / `_poll_scan_run` helpers from `test_api_operations.py` or import shared helpers.

---

### `web/src/lib/api.ts` (utility, request-response) — NEW

**Analog:** `src/spcs/schemas/api/students.py` + `src/spcs/schemas/api/runs.py` (TypeScript mirrors)

**Student list contract** (`students.py` lines 10-40):

```python
class StudentListItem(BaseModel):
    student_number: str
    full_name: str | None
    class_name: str | None
    year: str | None
    score: str
    status: str
    missing_types: str

class StudentListResponse(BaseModel):
    items: list[StudentListItem]
    total: int
    limit: int
    offset: int
```

**Run response contract** (`runs.py` lines 10-36):

```python
class ImportRunResponse(BaseModel):
    id: int
    started_at: datetime
    completed_at: datetime | None
    status: str | None
    source_filename: str | None
    total_rows: int | None
    success_count: int | None
    error_count: int | None

class ScanRunResponse(BaseModel):
    id: int
    started_at: datetime
    completed_at: datetime | None
    status: str | None
    files_scanned: int | None
    files_linked: int | None
    orphans_found: int | None
```

**Fetch pattern** (mirror integration test pagination in `test_api_students.py` lines 123-142):

```typescript
export async function fetchStudentsPage(limit: number, offset: number): Promise<StudentListResponse> {
  const res = await fetch(`/api/v1/students?limit=${limit}&offset=${offset}`);
  if (!res.ok) throw new Error(`Roster fetch failed: ${res.status}`);
  return res.json();
}

export async function fetchLatestScanRun(): Promise<ScanRunResponse | null> {
  const res = await fetch("/api/v1/scan-runs/latest");
  if (res.status === 404) return null;
  if (!res.ok) throw new Error(`Scan run fetch failed: ${res.status}`);
  return res.json();
}
```

Use relative `/api/v1/*` URLs only — no `VITE_API_URL` (D-22, PITFALLS.md Pitfall 7).

---

### `web/src/lib/cohort-stats.ts` (utility, transform) — NEW

**Analog:** `tests/integration/test_api_students.py` score parsing

**Score format validation** (`test_api_students.py` lines 18-22):

```python
SCORE_PATTERN = re.compile(r"^\d/6$")

def _score_value(score: str) -> int:
    return int(score.split("/")[0])
```

**Aggregation logic** (RESEARCH Pattern 3 + API contract):

```typescript
export function computeCohortStats(students: StudentListItem[]) {
  const total = students.length;
  const complete = students.filter((s) => s.status === "Complete").length;
  const completePct = total === 0 ? 0 : Math.round((complete / total) * 100);
  const missingDocs = students.reduce((sum, s) => {
    const present = Number.parseInt(s.score.split("/")[0] ?? "0", 10);
    return sum + (6 - present);
  }, 0);
  return { total, completePct, missingDocs };
}
```

**Health thresholds (D-03):** ≥90% green, 70–89% amber, <70% red — apply to Complete % and derived missing-docs band.

---

### `web/src/hooks/useStudents.ts` (hook, request-response) — NEW

**Analog:** `tests/integration/test_api_students.py` pagination loop

**Multi-page fetch** (`test_api_students.py` lines 123-142):

```python
limit = 2
page1 = client.get(
    "/api/v1/students",
    params={"class": "API-PAG", "year": "2026", "limit": limit, "offset": 0},
)
assert page1.status_code == 200
data1 = page1.json()
assert data1["total"] >= limit
...
page2 = client.get(
    "/api/v1/students",
    params={"class": "API-PAG", "year": "2026", "limit": limit, "offset": limit},
)
```

**React Query hook pattern:**

```typescript
import { useQuery } from "@tanstack/react-query";
import { fetchAllStudents } from "@/lib/api";

export function useStudents() {
  return useQuery({
    queryKey: ["students", "all"],
    queryFn: fetchAllStudents,
    staleTime: 30_000,
  });
}
```

`fetchAllStudents` loops with `limit=200` (API max per `students.py` line 21) until `offset >= total`. No class/year filters on dashboard (D-10).

---

### `web/src/hooks/useLatestImportRun.ts` / `useLatestScanRun.ts` (hook, request-response) — NEW

**Analog:** `tests/integration/test_api_operations.py` poll helpers

**Poll helper** (`test_api_operations.py` lines 46-56):

```python
def _poll_scan_run(run_id: int) -> dict:
    """Poll scan run until status leaves running."""
    deadline = time.monotonic() + _POLL_TIMEOUT_SEC
    while time.monotonic() < deadline:
        response = client.get(f"/api/v1/scan-runs/{run_id}")
        assert response.status_code == 200
        payload = response.json()
        if payload.get("status") not in (None, "running"):
            return payload
        time.sleep(_POLL_INTERVAL_SEC)
```

**React Query hook (read-only, no polling loop):**

```typescript
export function useLatestScanRun() {
  return useQuery({
    queryKey: ["scan-runs", "latest"],
    queryFn: fetchLatestScanRun,
    retry: false, // 404 is valid empty state (D-16)
  });
}
```

Map 404 to `null` in UI for "No scan recorded yet" placeholder. Last scan time tile reads `completed_at ?? started_at` from latest scan run (RESEARCH recommendation).

---

### `web/src/components/dashboard/NeedsAttentionTable.tsx` (component, transform) — NEW

**Analog:** `src/spcs/cli.py` `_render_cohort_report`

**Column set** (`cli.py` lines 193-215):

```python
def _render_cohort_report(rows: list[CohortRow]) -> None:
    console = Console()
    table = Table(title="Student Document Completeness")
    for col in (
        "student_number",
        "full_name",
        "class_name",
        "year",
        "score",
        "status",
        "missing_types",
    ):
        table.add_column(col.replace("_", " ").title())
    for row in rows:
        table.add_row(
            row.student_number,
            row.full_name or "",
            row.class_name or "",
            row.year or "",
            row.score,
            row.status,
            row.missing_types,
        )
```

**Dashboard subset (D-10):** Show `student_number`, `full_name`, `class_name`, `score`, `missing_types` only (omit `year` if space constrained). Slice `students.slice(0, 10)` from cached roster — API already sorts lowest-score-first (`students.py` line 24). Read-only rows, no navigation (D-11).

---

### `web/src/components/dashboard/RecentActivityPanel.tsx` (component, request-response) — NEW

**Analog:** `src/spcs/schemas/api/runs.py` field shapes

**Import card fields (D-15):** `status`, `success_count`, `error_count`, `completed_at` (or `started_at`)

**Scan card fields (D-15):** `status`, `files_linked`, `orphans_found`, `completed_at`

Use shadcn `Card` with two-column layout below preview table (D-14). Empty state strings: "No import recorded yet" / "No scan recorded yet" (D-16).

---

### `web/src/main.tsx` + `web/src/App.tsx` (provider + routing shell) — NEW

**Analog:** RESEARCH.md Pattern (React Query Provider + Dashboard Route) — no in-repo frontend exists

```tsx
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Routes, Route } from "react-router-dom";

const queryClient = new QueryClient({
  defaultOptions: { queries: { staleTime: 30_000, retry: 1 } },
});

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route element={<DashboardLayout />}>
            <Route path="/" element={<DashboardPage />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  );
}
```

---

### `web/vite.config.ts` (config, request-response) — NEW

**Analog:** RESEARCH.md Pattern 5 — no in-repo Vite config

```typescript
import path from "path";
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: { alias: { "@": path.resolve(__dirname, "./src") } },
  server: {
    proxy: { "/api": "http://127.0.0.1:8000" },
  },
});
```

---

### `web/src/lib/cohort-stats.test.ts` (test, transform) — OPTIONAL

**Analog:** `tests/unit/test_api_path_validation.py`

**Unit test structure** (`test_api_path_validation.py` lines 1-24):

```python
"""Unit tests for import path validation (API-03, D-01–D-03)."""

from pathlib import Path

import pytest
from fastapi import HTTPException

import spcs.api.deps as deps
from spcs.api.deps import resolve_import_path


def test_resolve_import_path_default_students_csv(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Omitting path resolves to students.csv under templates root (D-03)."""
```

Test `computeCohortStats` with mocked multi-page student arrays; assert score parsing uses `"4/6"` not decimals.

---

### `README.md` (config) — MODIFY

**Analog:** Existing Quickstart + import-and-scan section

**Empty-state CLI copy already in README** (lines 37-38):

```bash
docker compose exec app uv run spcs import-and-scan /app/data/templates/students.csv
```

**Update:** Replace "Phase 1 has **no HTTP server**" (line 23) with browser URL `http://localhost:8000`, note uvicorn runs after bootstrap (matches `scripts/entrypoint.sh` line 5), add dev two-process instructions (Vite `:5173` + API proxy).

---

## Shared Patterns

### FastAPI Route Registration Order

**Source:** `src/spcs/api/main.py` + `.planning/research/PITFALLS.md` Pitfall 6
**Apply to:** `main.py` only

All `/api/v1` routers before `app.frontend()`. Integration test must assert JSON content-type on `/api/v1/students` after frontend mount.

### DB Session Dependency

**Source:** `src/spcs/api/deps.py`
**Apply to:** `runs.py` latest-run endpoints

```python
def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

### HTTPException 404 Pattern

**Source:** `src/spcs/api/routes/runs.py`, `students.py`
**Apply to:** Latest-run routes, frontend 404 → empty state

```python
if run is None:
    raise HTTPException(status_code=404, detail="Import run not found")
```

Frontend maps 404 on `/latest` to placeholder text, not error toast (D-16).

### Integration Test Conventions

**Source:** `tests/conftest.py` + `tests/integration/test_api_students.py`
**Apply to:** All new integration tests

```python
@pytest.fixture
def database_url() -> str | None:
    return os.environ.get("DATABASE_URL")

@pytest.mark.integration
def test_...(database_url: str | None) -> None:
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")
```

### Score String Contract

**Source:** `tests/integration/test_api_students.py` + `src/spcs/schemas/api/students.py`
**Apply to:** `cohort-stats.ts`, `StatTiles.tsx`, `NeedsAttentionTable.tsx`

Score is `"N/6"` string, not float. Status is `"Complete"` or `"Incomplete"`. Parse with `score.split("/")[0]`.

### Docker Entrypoint (unchanged)

**Source:** `scripts/entrypoint.sh`
**Apply to:** No modification needed — already runs uvicorn on `:8000`

```bash
uv run python -m spcs.bootstrap || exit 1
exec uv run uvicorn spcs.api.main:app --host 0.0.0.0 --port 8000
```

### Compose Port Exposure (unchanged)

**Source:** `docker-compose.yml` lines 29-30

```yaml
ports:
  - "${APP_PORT:-8000}:8000"
```

Healthcheck already probes `/api/v1/health` — no Compose changes required for INFR-06.

---

## No Analog Found

Files with no close match in the codebase (planner should use RESEARCH.md patterns instead):

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| `web/` scaffold (`package.json`, `index.html`, `tsconfig*.json`, `components.json`) | config | — | Greenfield frontend; follow shadcn Vite install guide in RESEARCH Standard Stack |
| `web/src/components/ui/*` | component | — | shadcn CLI copy-in (`card`, `sidebar`, `table`, `badge`, `skeleton`, `separator`) |
| `web/src/components/layout/AppSidebar.tsx` | component | request-response | No React in repo; adapt shadcn `sidebar-07` / `dashboard-01` block |
| `web/src/components/layout/DashboardLayout.tsx` | component | request-response | No React layout shell; `SidebarProvider` + `SidebarInset` from shadcn |
| `web/src/components/dashboard/StatTiles.tsx` | component | transform | No Bento grid UI; Tailwind CSS Grid + shadcn Card per RESEARCH Pattern 4 |
| `web/src/pages/DashboardPage.tsx` | component | request-response | Compose-only page; no page component precedent |

---

## Metadata

**Analog search scope:** `src/spcs/api/`, `src/spcs/schemas/api/`, `src/spcs/cli.py`, `tests/integration/`, `tests/unit/`, `Dockerfile`, `docker-compose.yml`, `scripts/entrypoint.sh`, `.planning/research/STACK.md`
**Files scanned:** 32 Python source files + 11 integration tests + 13 unit tests + 4 infra files
**Pattern extraction date:** 2026-06-24
