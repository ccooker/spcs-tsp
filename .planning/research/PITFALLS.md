# Pitfalls Research

**Domain:** School student transcript/document management (CSV import, file linking, Docker deployment)
**Researched:** 2026-06-21
**Confidence:** MEDIUM

## Critical Pitfalls

### Pitfall 1: Student Number Normalization Mismatch Between CSV and Filenames

**What goes wrong:**
CSV imports store student numbers as integers (`1234`) while document files use zero-padded strings (`001234.jpg`, `AC001234.pdf`). The scan reports every document as missing even though files exist on disk — or worse, links files to the wrong student when partial matches occur.

**Why it happens:**
Excel strips leading zeros when admins open or re-save CSV exports. PostgreSQL may also coerce numeric-looking IDs if the column is typed as integer. Filenames in `data/Student/` preserve the school's canonical padded format, but the import pipeline normalizes them differently.

**How to avoid:**
- Store `student_number` as `TEXT` (or `VARCHAR`) with a fixed-width normalization function applied at import AND scan time (e.g., always left-pad to N digits).
- Reject or quarantine CSV rows where `student_number` fails a format regex before insert.
- Document for admins: never open CSV in Excel for editing — use UTF-8 CSV export from the source system or a text editor.
- Add a pre-import validation report showing sample IDs from CSV vs. sample filenames found on disk.

**Warning signs:**
- High missing-document rate (>50%) immediately after first scan despite files being visible in Explorer.
- Student numbers in DB are shorter than filenames in `Picture/` or `Academic/`.
- Re-importing the "same" CSV creates duplicate students instead of updating existing ones.

**Phase to address:**
Phase 2 (CSV Import Pipeline) — define canonical ID normalization; Phase 3 (File Discovery & Linking) — apply identical normalization before filename matching.

---

### Pitfall 2: Atomic COPY Failure Leaves Admins With Zero Students

**What goes wrong:**
A single malformed row (bad date, BOM-prefixed first field, embedded comma in an unquoted name) causes the entire CSV import to roll back. Admins believe import succeeded because the command ran, but the students table is empty or unchanged.

**Why it happens:**
PostgreSQL `COPY` is all-or-nothing. School CSV exports commonly have Windows-1252 encoding, `MM/DD/YYYY` dates, `N/A` placeholders, and UTF-8 BOM from Excel "CSV UTF-8" saves. Developers default to direct `COPY` into the production `students` table.

**How to avoid:**
- Use a two-stage pipeline: load raw CSV into an unconstrained `students_staging` table, validate row-by-row, quarantine bad rows to `import_errors` with line numbers and reasons.
- Explicitly handle: `HEADER`, `ENCODING 'UTF8'`, `NULL ''` (empty cells → SQL NULL), BOM stripping on first field.
- Promote clean staging rows via `INSERT ... ON CONFLICT (student_number) DO UPDATE` for idempotent re-imports.
- Return an import summary: accepted / rejected / updated counts — never silent success.

**Warning signs:**
- Import command exits with error but admin only sees a generic "failed" message.
- Row count in `students` doesn't match CSV line count minus header.
- First student_number in DB has invisible garbage characters (BOM artifact).

**Phase to address:**
Phase 2 (CSV Import Pipeline)

---

### Pitfall 3: Docker Volume Mount Silently Points at an Empty Directory

**What goes wrong:**
The scan service runs successfully but finds zero files. The container's `/data/Student` mount is an auto-created empty directory because the host path in `docker-compose.yml` was wrong, used Git Bash–mangled syntax, or wasn't shared in Docker Desktop settings.

**Why it happens:**
On Windows, `-v` shorthand creates missing host paths as empty directories instead of failing. Git Bash converts `/c/@code/...` paths incorrectly. The project lives at `C:\@code\spcs-tsp\data\Student\` — a non-standard path that Docker Desktop may not have in its file-sharing allowlist.

**How to avoid:**
- Use `--mount type=bind,source=...,target=...,readonly` syntax so invalid paths fail loudly.
- In `docker-compose.yml`, use Windows-friendly absolute paths or `${PWD}/data/Student` from PowerShell (not Git Bash).
- Add a startup health check: verify mount exists, is readable, and contains expected subfolders (`Picture`, `Academic`, `ECA`, `Reference`, `Testimonial`, `Transcript`).
- Log file count per subfolder on startup; fail if all counts are zero when CSV has students.

**Warning signs:**
- Scan completes in milliseconds with 0 files found.
- `docker exec` into container shows empty `/data/Student` but host folder has thousands of files.
- Different results running locally vs. in Docker for the same dataset.

**Phase to address:**
Phase 1 (Database Schema & Docker Foundation)

---

### Pitfall 4: Case-Sensitive Filename Matching in Linux Container on Windows Host

**What goes wrong:**
Files named `ac001234.pdf` or `Ac001234.pdf` on a case-insensitive Windows NTFS volume are not matched by a scanner looking for `AC{student_number}.pdf`. Documents flagged missing despite being present. Conversely, two files differing only by case may collide unpredictably.

**Why it happens:**
Docker containers run Linux, which matches filenames case-sensitively. Windows bind mounts via WSL2/9p can exhibit mixed behavior — case-insensitive creation but case-sensitive access from the container. School staff or scanners may produce inconsistent casing.

**How to avoid:**
- Normalize filenames to uppercase prefix convention at scan time: compare `UPPER(prefix) + student_number + extension`.
- Optionally rename non-conforming files to canonical case during a one-time migration (with admin approval).
- Log near-misses: files that match student number but fail prefix/extension rules.
- Document canonical patterns explicitly: `AC`, `ECA`, `R`, `T`, `TR` prefixes are uppercase.

**Warning signs:**
- Files visible in Windows Explorer but reported missing in scan output.
- Same student has duplicate links after manual file renames.
- Intermittent match failures after files are touched on Windows.

**Phase to address:**
Phase 3 (File Discovery & Linking)

---

### Pitfall 5: Orphan Files and Wrong-Student Links Go Undetected

**What goes wrong:**
Files with valid naming conventions but no matching student in the DB accumulate silently (orphans). Worse: a misnamed file (`AC001234.pdf` containing student 005678's transcript) links to the wrong student with no warning — a FERPA data breach risk.

**Why it happens:**
Scanners focus on "find files for known students" (inner join mindset) rather than bidirectional validation. Schools assume filename = content, but staff sometimes misfile documents. PowerSchool and similar SIS systems report "unrecovered documents" when metadata is lost during DB imports — the same class of failure applies here when links break.

**How to avoid:**
- Run bidirectional reconciliation: (a) per-student missing doc report, (b) per-file orphan report for files matching naming patterns but no student.
- Never auto-link without validating prefix maps to the correct document category folder.
- Add optional content-spot-check hooks (v2): flag when PDF metadata or first-page text doesn't match student name.
- Move convention-violating files to a `Failed/` or `Quarantine/` report — don't silently skip.
- Surface orphan count prominently in scan summary.

**Warning signs:**
- Orphan file count grows over time with no admin visibility.
- Admins discover wrong documents only when manually opening files.
- `FileNotExist.txt` placeholder files in folders are counted as real documents.

**Phase to address:**
Phase 3 (File Discovery & Linking); Phase 4 (Missing Document Reporting)

---

### Pitfall 6: Storing Host Filesystem Paths in PostgreSQL

**What goes wrong:**
Database stores `C:\@code\spcs-tsp\data\Student\Academic\AC001234.pdf`. Links break when deployed on Docker (`/data/Student/Academic/AC001234.pdf`), on a different admin machine, or when the volume mount path changes.

**Why it happens:**
Developers store the absolute path returned by the scanner's runtime environment. Quick to implement, breaks across environments.

**How to avoid:**
- Store logical document identity: `(student_number, document_type, relative_path)` where `relative_path` is always from the `Student/` root (e.g., `Academic/AC001234.pdf`).
- Resolve full path at runtime from a configurable `DATA_ROOT` environment variable.
- Never persist container-internal or host-absolute paths in the database.

**Warning signs:**
- File links work in dev but show "not found" in Docker.
- Path column contains backslashes on Windows and forward slashes in Docker for the same record.
- Database dump from one machine unusable on another.

**Phase to address:**
Phase 1 (Database Schema & Docker Foundation); Phase 3 (File Discovery & Linking)

---

### Pitfall 7: Missing-Document Logic Treats "Wrong File" as "No File"

**What goes wrong:**
A student has `AC001234.docx` instead of `AC001234.pdf` in `Academic/`. System reports "Academic: missing" with no explanation, so admins search for a file that partially exists under a non-conforming name.

**Why it happens:**
Strict extension and prefix matching (correct for v1) without a secondary "near match" diagnostic. Admins assume the system checked thoroughly.

**How to avoid:**
- Three-tier status per document category: `present` (exact match), `near_match` (right student number, wrong extension/prefix/folder), `missing` (no file with that student number in category folder).
- Include near-match details in admin reports: "Found AC001234.docx — expected .pdf".
- Exclude known placeholder files (`FileNotExist.txt`) from match candidates via explicit denylist.

**Warning signs:**
- Admins insist "the file is there" but system says missing.
- Picture folder has `.jpeg` or `.png` but convention expects `.jpg` only.

**Phase to address:**
Phase 3 (File Discovery & Linking); Phase 4 (Missing Document Reporting)

---

### Pitfall 8: Non-Idempotent Re-Scan Corrupts Link State

**What goes wrong:**
Running a second CSV import or re-scan duplicates document link rows, clears valid links, or leaves stale links pointing to deleted files. Admins can't trust the missing-document report after routine re-imports.

**Why it happens:**
Import and scan are treated as one-shot scripts without upsert semantics or scan versioning. No `last_scanned_at` or file checksum tracking.

**How to avoid:**
- CSV import: `ON CONFLICT` upsert on `student_number`; never blind `TRUNCATE` + reload in production.
- File links: upsert on `(student_id, document_type)` — update `relative_path`, `file_size`, `last_seen_at` on re-scan; mark `status = 'missing'` when file no longer exists (don't delete the row).
- Track `scan_runs` table with timestamp, file counts, and delta from previous run.
- Make the full pipeline idempotent: running twice produces identical DB state if inputs unchanged.

**Warning signs:**
- Duplicate rows in document_links for same student + category.
- Missing count changes wildly between identical scans.
- Deleted files still show as "present" after re-scan.

**Phase to address:**
Phase 2 (CSV Import Pipeline); Phase 4 (Scan Orchestration & Reporting)

---

### Pitfall 9: FERPA Exposure via Over-Broad Access and Missing Audit Trail

**What goes wrong:**
Any staff member who can reach the Docker host or database can read all student photos, transcripts, and contact info. A CSV export or scan report emailed to the wrong person constitutes a FERPA violation. No log of who queried which student record.

**Why it happens:**
v1 focuses on import/linking and defers auth to "later." Developers assume internal network = safe. Student photos and transcripts are FERPA education records regardless of storage format. FERPA is not a software certification — it governs institutional practices, but systems must support role-based access, audit trails, and consent tracking.

**How to avoid:**
- Even in v1 CLI/backend: require authenticated service account for DB access; don't expose PostgreSQL port publicly in Docker Compose.
- Mount `data/Student/` read-only in the container.
- Design schema now for `audit_log(user, action, student_id, timestamp)` even if v1 only writes scan events.
- Plan role-based access before web UI: registrar vs. homeroom teacher vs. admin scopes.
- Never log full student PII (DOB, contact) at INFO level — use student_number only.
- Encrypt PostgreSQL volume at rest if deployed beyond a single admin workstation.

**Warning signs:**
- `docker-compose.yml` publishes port 5432 to `0.0.0.0`.
- Application logs contain student names + DOB + contact in plain text.
- Scan reports saved to a shared folder with open ACLs.
- No way to answer "who viewed student X's transcript last Tuesday?"

**Phase to address:**
Phase 1 (Database Schema & Docker Foundation) — schema hooks; Phase 5 (API & Web UI) — enforce access controls before any browser access to documents.

---

### Pitfall 10: CSV Column Header Drift Breaks Silent Field Mapping

**What goes wrong:**
Admin exports CSV with columns `Student ID`, `Surname`, `DOB` but importer expects `student_number`, `last_name`, `date_of_birth`. Import maps wrong columns or inserts NULLs into required fields without clear errors.

**Why it happens:**
School SIS exports use vendor-specific headers. Developers hard-code column positions or names without validation.

**How to avoid:**
- Ship a documented CSV template with exact required headers.
- Validate headers before any row processing; fail with explicit "expected X, got Y" message.
- Support a configurable header mapping file (`csv_mapping.yaml`) for known SIS export variants.
- Preview first 5 rows parsed result before committing import.

**Warning signs:**
- All students import but names are blank or DOB is NULL.
- Gender/class fields contain data from wrong columns.
- Import "succeeds" with warnings nobody reads.

**Phase to address:**
Phase 2 (CSV Import Pipeline)

---

### Pitfall 11: Duplicate Student Numbers Within a Single CSV Batch

**What goes wrong:**
The CSV contains two rows with the same `student_number` (e.g., re-enrolled student listed twice, or copy-paste error). PostgreSQL `INSERT ... ON CONFLICT DO UPDATE` fails with "cannot affect row a second time" and the entire batch aborts — or worse, only the last duplicate wins with no warning about the conflict.

**Why it happens:**
School exports sometimes include duplicate rows across cohorts or after manual merges. Developers assume CSV uniqueness without deduplication in staging.

**How to avoid:**
- Detect duplicate `student_number` values in staging before upsert; quarantine all but one (deterministic winner: latest enrollment date, or last row in file).
- Report duplicate count in import summary with line numbers of all conflicting rows.
- Never pass duplicate keys directly to a single `ON CONFLICT` statement.

**Warning signs:**
- Import fails with PostgreSQL error 21000 (ON CONFLICT second update).
- Student count in DB is lower than unique IDs in CSV.
- Same student appears twice with different class/year values after import.

**Phase to address:**
Phase 2 (CSV Import Pipeline)

---

### Pitfall 12: Docker initdb.d Scripts Treated as Schema Migration Tool

**What goes wrong:**
Developer adds a new table or column to `init.sql` in `/docker-entrypoint-initdb.d/` and expects it to apply on `docker compose up`. Nothing changes — or worse, a failed init script on first boot leaves a partially initialized data volume that skips all future init scripts.

**Why it happens:**
Official PostgreSQL Docker image runs init scripts **only when the data directory is empty**. Once a named volume exists, init scripts are permanently skipped. This is by design to prevent overwriting existing databases.

**How to avoid:**
- Use `/docker-entrypoint-initdb.d/` only for first-boot bootstrap (create DB, seed document types).
- Use a dedicated migration tool (Flyway, Alembic, golang-migrate) for all schema changes after initial deploy.
- If init fails mid-run, `docker compose down --volumes` and fix the script before retry — document this in README.
- Ensure init SQL connects to the correct database (`\c spcs` before DDL if not using `POSTGRES_DB`).

**Warning signs:**
- Log shows "Database directory appears to contain a database; Skipping initialization".
- Schema changes in init scripts never appear in running DB.
- Container restarts after init failure but scripts don't re-run.

**Phase to address:**
Phase 1 (Database Schema & Docker Foundation)

---

### Pitfall 13: Ambiguous Multiple Files for Same Student and Document Type

**What goes wrong:**
Folder contains `AC001234.pdf` and `AC001234 (1).pdf` or `AC001234_old.pdf`. Scanner picks one arbitrarily or creates duplicate link rows. Admin sees "present" but opens the wrong version; re-scan flips which file is linked.

**Why it happens:**
Staff re-scan documents, Windows creates "(1)" copies, or corrected versions are saved alongside originals. Scanner uses first-match-wins without tie-breaking rules.

**How to avoid:**
- Define explicit tie-break: prefer exact canonical name match; if multiple, prefer newest `mtime`; log warning for multiples.
- Store `alternate_paths` or flag `multiple_candidates = true` in scan report.
- Never silently overwrite a link without recording the previous path.

**Warning signs:**
- Same student + category has multiple rows in document_links.
- Linked file mtime is older than another file with same student number prefix.
- Admin reports "wrong version" of transcript linked.

**Phase to address:**
Phase 3 (File Discovery & Linking)

---

### Pitfall 14: Excel Serial Dates and Ambiguous Date Formats in CSV

**What goes wrong:**
DOB column contains `45234` (Excel serial) or `03/04/2015` (March 4 vs April 3 ambiguity). Import either fails entirely or silently stores wrong birth dates — a serious PII data integrity issue.

**Why it happens:**
Admins export from Excel without formatting date columns as text. International schools use DD/MM/YYYY while US systems use MM/DD/YYYY. PostgreSQL date parsing is strict.

**How to avoid:**
- Document required date format in CSV template (`YYYY-MM-DD` ISO 8601).
- Reject Excel serial numbers (>30000 integer in date column) with explicit error.
- Parse dates in application layer with explicit format string; never rely on PostgreSQL implicit cast from ambiguous strings.
- Quarantine rows with unparseable dates to `import_errors`.

**Warning signs:**
- All DOBs cluster around 1970 or year 1900 (serial number misinterpretation).
- Import succeeds but DOB values are impossible (future dates, age >100).
- Same CSV works on one admin machine but not another (locale difference).

**Phase to address:**
Phase 2 (CSV Import Pipeline)

---

## Technical Debt Patterns

Shortcuts that seem reasonable but create long-term problems.

| Shortcut | Immediate Benefit | Long-term Cost | When Acceptable |
|----------|-------------------|----------------|-----------------|
| Direct `COPY` into `students` table | Fastest import code | One bad row fails entire batch; no error row details | Never for production school data |
| Store absolute file paths in DB | Simple scanner implementation | All links break on Docker/path change | Never |
| Skip orphan file reporting | Simpler scan logic | Misfiled documents accumulate undetected; FERPA risk | Never |
| `TRUNCATE` + full re-import on every CSV | Clean slate each time | Loses link history, breaks incremental scans, downtime | Never with linked documents |
| Case-sensitive exact filename match only | Simple regex | False missing reports on Windows-hosted files | MVP only if normalization layer planned immediately |
| Defer audit logging to v2 | Faster v1 delivery | FERPA incident response impossible; retrofit is expensive | Only if v1 is single-admin CLI on isolated machine |
| Hardcode 6 document categories in code | Matches current folder structure | Adding categories requires code deploy | Acceptable for v1; use DB enum/config table before web UI |
| Use initdb.d for schema changes after first deploy | No migration tool setup | Schema drift; init scripts silently ignored | Never after first boot |
| First-match-wins for duplicate files | Simple scan loop | Wrong document version linked; non-deterministic re-scans | Never |

## Integration Gotchas

Common mistakes when connecting to external services.

| Integration | Common Mistake | Correct Approach |
|-------------|----------------|------------------|
| PostgreSQL (Docker) | Using `COPY` with host file path inside container | Use application-level CSV read + `COPY FROM STDIN`, or stage via `\copy` from client |
| PostgreSQL (Docker) | Publishing DB port to host network | Keep DB on internal Docker network; only API/CLI connects |
| PostgreSQL (Docker) | Editing init.sql expecting it to apply on restart | Use Flyway/Alembic migrations; initdb.d is first-boot only |
| PostgreSQL (Docker) | Init script fails once, volume persists broken state | `docker compose down --volumes`, fix script, redeploy |
| Windows host filesystem | Mounting with Git Bash path syntax | Use PowerShell paths or `//c/...` prefix; set `COMPOSE_CONVERT_WINDOWS_PATHS=1` |
| School SIS CSV export | Trusting Excel-round-tripped CSV | Require export directly from SIS or UTF-8 save; validate IDs against filename samples |
| Docker volume (`data/Student/`) | Read-write mount for scan-only service | Mount read-only (`:ro`) — scanner must not mutate source documents |
| Future web UI file serving | Serving files by raw path from DB query | Serve via authenticated API that resolves `DATA_ROOT` + relative path; check authorization per student |

## Performance Traps

Patterns that work at small scale but fail as usage grows.

| Trap | Symptoms | Prevention | When It Breaks |
|------|----------|------------|----------------|
| Full directory walk on every scan | Scan takes minutes as `data/Student/` grows | Index scan results; only re-walk changed files (mtime/size); incremental scan per category | ~5,000+ files or slow network mounts |
| N+1 DB queries per file | Scan slows linearly with student count | Batch insert/upsert links; query all students once, match in memory | ~500+ students |
| Loading entire CSV into memory | OOM on large cohort imports | Stream CSV rows; batch commits every N rows | CSV >10MB or 2,000+ rows |
| Synchronous scan blocking API | Timeouts when admin triggers scan via future UI | Background job with progress table; return scan_run_id immediately | Any interactive UI |
| No index on `student_number` | Import and link queries slow | Unique index on `students.student_number`; composite index on `document_links(student_id, document_type)` | ~1,000+ students |

## Security Mistakes

Domain-specific security issues beyond general web security.

| Mistake | Risk | Prevention |
|---------|------|------------|
| Student photos treated as "just images," not FERPA records | Unauthorized disclosure of biometric-adjacent PII | Classify all 6 categories as education records; apply same access controls |
| Scan report CSV emailed unencrypted | FERPA violation if intercepted | Deliver reports in-app or via encrypted school channels; redact contact fields in summary exports |
| Docker Compose secrets in `.env` committed to git | Database credentials + student data path exposed | Use `.env.example`; gitignore `.env`; Docker secrets for production |
| Logging scan results with full student names + DOB | PII in log aggregation systems | Log student_number only; debug logs behind explicit flag |
| No read-only enforcement on document volume | Container compromise allows file tampering/deletion | Bind mount `:ro`; separate backup path outside container |
| Shared admin password for all staff | No accountability for record access | Individual accounts before web UI; audit_log from day one of multi-user |
| Wrong-student file link undetected | FERPA breach — student A sees student B's transcript | Bidirectional reconciliation; orphan + near-match reports |

## UX Pitfalls

Common user experience mistakes in this domain.

| Pitfall | User Impact | Better Approach |
|---------|-------------|-----------------|
| "Import failed" with no row-level detail | Admin can't fix CSV without developer help | Show line number, column, and reason for each rejected row |
| Missing-doc report lists only "missing" | Admin doesn't know if file is misnamed vs. truly absent | Three-tier status: present / near_match / missing with actionable hints |
| No import preview | Admin commits 500-row import before seeing mapping errors | Preview parsed rows + header mapping confirmation step |
| Scan summary shows only counts | Admin can't find which students need attention | Sortable per-student matrix: 6 columns (Picture, Academic, ECA, Reference, Testimonial, Transcript) with status icons |
| Orphan files invisible | Misfiled documents never corrected | Dedicated "unlinked files" report with suggested student matches |
| Re-import requires developer | Admin afraid to update student roster | Idempotent "import again" with clear changed/added/unchanged summary |
| Duplicate CSV rows silently dropped | Admin thinks roster is complete but students missing | Report duplicate IDs with line numbers before commit |

## "Looks Done But Isn't" Checklist

Things that appear complete but are missing critical pieces.

- [ ] **CSV Import:** Often missing staging table and row-level error report — verify rejected rows are queryable with line numbers, not just logged to stderr
- [ ] **CSV Import:** Often missing idempotent re-import — verify importing the same file twice doesn't duplicate students
- [ ] **CSV Import:** Often missing in-batch duplicate detection — verify two rows with same student_number are flagged before upsert
- [ ] **File Scan:** Often missing startup mount validation — verify container fails fast when `data/Student/` is empty or unmounted
- [ ] **File Scan:** Often missing placeholder exclusion — verify `FileNotExist.txt` is not counted as a student document
- [ ] **File Linking:** Often missing leading-zero normalization — verify CSV student `1234` matches file `001234.jpg`
- [ ] **File Linking:** Often missing near-match diagnostics — verify `AC001234.docx` is reported as near-match, not silent missing
- [ ] **File Linking:** Often missing multiple-file warning — verify `AC001234.pdf` + `AC001234 (1).pdf` triggers admin-visible warning
- [ ] **Missing Docs Report:** Often missing per-category breakdown — verify all 6 categories reported per student, not just a single "incomplete" flag
- [ ] **Docker Deployment:** Often missing read-only document mount — verify container cannot write to `data/Student/`
- [ ] **Docker Deployment:** Often missing migration tool — verify schema changes apply after first boot without wiping volume
- [ ] **FERPA Readiness:** Often missing audit trail schema — verify `audit_log` table exists even if v1 only logs scan events
- [ ] **Orphan Files:** Often not reported at all — verify scan output includes files with no matching student

## Recovery Strategies

When pitfalls occur despite prevention, how to recover.

| Pitfall | Recovery Cost | Recovery Steps |
|---------|---------------|----------------|
| Leading-zero mismatch | MEDIUM | Add normalization function; run one-time `UPDATE students SET student_number = LPAD(...)` ; re-scan all folders |
| Corrupted partial import | LOW | Truncate staging (not production); fix CSV; re-import via staging pipeline |
| Wrong Docker mount | LOW | Fix compose path; restart container; re-run scan (idempotent upsert rebuilds links) |
| Absolute paths in DB | MEDIUM | Migration: strip `DATA_ROOT` prefix from stored paths; set relative_path column |
| Duplicate link rows | MEDIUM | `DELETE` duplicates keeping latest `last_seen_at`; add unique constraint on `(student_id, document_type)` |
| Wrong-student file links | HIGH | Manual audit of affected students; quarantine misnamed files; notify school per FERPA incident protocol |
| FERPA exposure (open DB port) | HIGH | Immediately restrict network; rotate credentials; review access logs; document incident |
| Broken init volume after failed bootstrap | LOW | `docker compose down --volumes`; fix init script; redeploy fresh |
| Excel serial dates imported | MEDIUM | Identify affected rows; re-import with corrected ISO dates via staging pipeline |

## Pitfall-to-Phase Mapping

How roadmap phases should address these pitfalls.

| Pitfall | Prevention Phase | Verification |
|---------|------------------|--------------|
| Student number normalization mismatch | Phase 2 + Phase 3 | Import student `001234`, file `AC001234.pdf` links correctly; Excel-stripped `1234` is rejected or normalized |
| Atomic COPY failure | Phase 2 | Import CSV with one bad row: 499 accepted, 1 in `import_errors` with line number |
| Docker volume empty mount | Phase 1 | Container startup fails when mount path wrong; succeeds with file count > 0 |
| Case-sensitive filename mismatch | Phase 3 | `ac001234.pdf` matches as near-match or canonical match after normalization |
| Orphan files undetected | Phase 3 + Phase 4 | Scan report lists files in `Academic/` with no matching student |
| Absolute paths in DB | Phase 1 + Phase 3 | DB stores `Academic/AC001234.pdf`; resolves correctly with different `DATA_ROOT` values |
| Wrong-file vs missing-file | Phase 3 + Phase 4 | `AC001234.docx` shows near-match, not missing; `FileNotExist.txt` ignored |
| Non-idempotent re-scan | Phase 2 + Phase 4 | Two identical scans produce identical row counts and statuses |
| FERPA audit/access gaps | Phase 1 (schema) + Phase 5 (enforcement) | `audit_log` table exists; DB port not published; document mount is read-only |
| CSV header drift | Phase 2 | Wrong headers fail with explicit mapping error before row insert |
| Duplicate IDs in single CSV batch | Phase 2 | CSV with duplicate student_number: quarantined with line numbers, not batch abort |
| initdb.d as migration tool | Phase 1 | Schema change via Flyway applies on existing volume without wipe |
| Multiple files same student+type | Phase 3 | Warning logged; deterministic winner chosen; alternate paths reported |
| Excel serial / ambiguous dates | Phase 2 | Serial `45234` rejected; `2015-03-04` parsed correctly as ISO |

**Suggested phase ordering rationale:**
1. **Phase 1** — Schema, Docker, relative paths, mount validation, audit_log schema, read-only volumes, migration tool (not just initdb.d)
2. **Phase 2** — Staging import, normalization, idempotent upsert, header validation, duplicate detection, date parsing, error reporting
3. **Phase 3** — File scanner, case normalization, orphan detection, near-match logic, placeholder exclusion, multiple-file tie-breaking
4. **Phase 4** — Missing-document matrix, scan orchestration, idempotent re-scan, scan_runs tracking
5. **Phase 5** — API/Web UI with FERPA access controls (deferred but schema-ready)

## Sources

- [Idempotent CSV Loads into PostgreSQL (Elysiate)](https://www.elysiate.com/blog/idempotent-csv-loads-into-postgresql-patterns-and-pitfalls) — staging table, replay-safe imports (MEDIUM confidence)
- [Upserts from CSV: ON CONFLICT patterns (Elysiate)](https://www.elysiate.com/blog/upserts-from-csv-on-conflict-patterns-that-scale) — duplicate keys in batch break ON CONFLICT (MEDIUM confidence)
- [PostgreSQL CSV COPY Error Fix (SplitForge)](https://splitforge.app/blog/postgresql-csv-copy-error-fix) — BOM, encoding, NULL handling (MEDIUM confidence)
- [Leading zero in CSV (Microsoft Q&A)](https://learn.microsoft.com/en-us/answers/questions/5202117/leading-zero-in-csv-document) — Excel strips zeros on open (MEDIUM confidence)
- [Docker volumes & case insensitive directories (JDriven)](https://jdriven.com/blog/2019/09/docker-volumes-case-insensitive-directories) — Windows bind mount case behavior (MEDIUM confidence)
- [Docker for Win: Case sensitivity (#6013)](https://github.com/docker/for-win/issues/6013) — case-sensitive access on Windows bind mounts (MEDIUM confidence)
- [Advanced PostgreSQL Docker Initialization (Docker Docs)](https://docs.docker.com/guides/postgresql/advanced-configuration-and-initialization/) — initdb.d runs only on empty data dir (HIGH confidence)
- [PowerSchool Document Attachments Troubleshooting](https://ps.powerschool-docs.com/pssis-admin/latest/troubleshooting-document-attachments) — orphaned documents, metadata loss on import (MEDIUM confidence)
- [GEGI Folders Audit](https://gegi.freshdesk.com/support/solutions/articles/24000017935-folders-audit-tracking-the-required-student-documents) — missing document tracking patterns (MEDIUM confidence)
- [FERPA Compliance Best Practices (DocuWare)](https://start.docuware.com/blog/document-management/ferpa-compliance) — RBAC, audit trails, education record classification (MEDIUM confidence)
- Project context: `C:/@code/spcs-tsp/.planning/PROJECT.md` — filename conventions, folder structure, Docker requirement (HIGH confidence)
- Local data: `data/Student/*/FileNotExist.txt` placeholder files confirmed in workspace (HIGH confidence)

---
*Pitfalls research for: SPCS Student Transcript System*
*Researched: 2026-06-21*
