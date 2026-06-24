# Phase 6: REST API - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-06-23
**Phase:** 6-REST API
**Areas discussed:** Import input method, Operation response timing

---

## Import Input Method

| Option | Description | Selected |
|--------|-------------|----------|
| Mounted path only | POST with JSON `{ "path": "..." }`; matches disk-native workflow | ✓ |
| Multipart upload | Browser sends CSV file; server writes to temp | |
| Both | Mounted path + multipart for dashboard UX | |
| You decide | Claude picks best fit | |

**Path validation**

| Option | Description | Selected |
|--------|-------------|----------|
| Templates directory only | Reject paths outside `/app/data/templates` | ✓ |
| Any path under DATA_ROOT | Allow any CSV under data mount | |
| Fixed filename | Always import `students.csv`; no path param | |

**Default path**

| Option | Description | Selected |
|--------|-------------|----------|
| Path required | Client must always send explicit path | |
| Optional with default | Omit path → `/app/data/templates/students.csv` | ✓ |

**Request format**

| Option | Description | Selected |
|--------|-------------|----------|
| JSON body | `Content-Type: application/json` | ✓ |
| Query parameter | `POST /import?path=...` | |

**User's choice:** Mounted path only, templates-dir validation, optional default path, JSON body.
**Notes:** Aligns with REQUIREMENTS out-of-scope (no in-app upload); matches existing `./data/templates` Docker mount.

---

## Operation Response Timing

| Option | Description | Selected |
|--------|-------------|----------|
| Async + poll | POST returns 202 + run ID; poll until complete | ✓ |
| Synchronous | POST blocks until finished; full summary in body | |
| Hybrid | Sync import, async scan | |

**Status polling**

| Option | Description | Selected |
|--------|-------------|----------|
| Separate run endpoints | `GET /import-runs/{id}`, `GET /scan-runs/{id}` | ✓ |
| Unified jobs | `GET /jobs/{id}` | |

**Combined import-and-scan**

| Option | Description | Selected |
|--------|-------------|----------|
| Two run IDs | Return both import_run_id and scan_run_id in 202 | ✓ |
| Chained single response | One workflow endpoint with staged IDs | |

**Concurrent operations**

| Option | Description | Selected |
|--------|-------------|----------|
| Mutex 409 | Reject second scan with 409 Conflict | ✓ |
| Allow concurrent | No mutex | |
| Queue | Second request queued | |

**User's choice:** Async 202 + poll, separate run endpoints, two run IDs for combo workflow, scan mutex with 409.
**Notes:** Avoids HTTP timeout on long scans; mirrors Phase 5 two-table/two-run-ID CLI model.

---

## Claude's Discretion

- Endpoint layout (separate `/import`, `/scan`, `/workflow/import-and-scan`)
- Roster pagination defaults and undiscussed filter params
- Background task implementation for async ops
- Docker/uvicorn wiring (INFR-05)

## Deferred Ideas

- Multipart upload (user explicitly rejected for v2)
- Unified jobs endpoint (user chose separate run tables)
- Endpoint layout and roster pagination (not selected for discussion — planner discretion)
