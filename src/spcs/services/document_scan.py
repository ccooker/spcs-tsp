"""Document folder scan orchestration: walk, match, link, and orphan persistence."""

from __future__ import annotations

import logging
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert

from spcs.config.settings import Settings
from spcs.db.session import SessionLocal
from spcs.models.document_types import DocumentType
from spcs.models.scan_orphans import ScanOrphan
from spcs.models.scan_runs import ScanRun
from spcs.models.student_documents import StudentDocument
from spcs.services.audit import log_event
from spcs.services.filename_matcher import (
    canonical_basename,
    compile_pattern,
    iter_scannable_files,
    match_filename,
    normalize_relative_path,
    pick_canonical_match,
)
from spcs.services.mount_validator import MountValidator, ScanDepth

logger = logging.getLogger(__name__)

_UPSERT_CHUNK_SIZE = 500


@dataclass
class ScanResult:
    """Outcome of a document folder scan run."""

    scan_run_id: int
    files_scanned: int = 0
    files_linked: int = 0
    orphans_found: int = 0
    links_cleared: int = 0
    links_updated: int = 0


class DocumentScanService:
    """Walk DATA_ROOT, link matched files to students, persist orphans."""

    def run(self) -> ScanResult:
        """Run a full document scan against configured DATA_ROOT."""
        session = SessionLocal()
        try:
            return self._run(session)
        finally:
            session.close()

    def _run(self, session) -> ScanResult:
        settings = Settings()
        data_root = Path(settings.data_root)
        now = datetime.now(UTC)

        scan_run = ScanRun(started_at=now, status="running")
        session.add(scan_run)
        session.flush()
        scan_run_id = scan_run.id

        MountValidator(settings).validate_or_raise()

        from spcs.models.students import Student

        student_numbers = set(session.scalars(select(Student.student_number)).all())

        document_types = list(session.scalars(select(DocumentType)).all())

        candidates: dict[tuple[str, int], list[Path]] = defaultdict(list)
        orphan_entries: list[dict[str, object]] = []
        duplicate_skips: list[dict[str, object]] = []
        files_scanned = 0

        for doc_type in document_types:
            folder_path = data_root / doc_type.folder_name
            if not folder_path.is_dir():
                continue

            scan_depth = ScanDepth(doc_type.scan_depth)
            pattern = compile_pattern(doc_type.filename_pattern)

            for file_path in iter_scannable_files(folder_path, scan_depth):
                files_scanned += 1
                matched = match_filename(
                    pattern,
                    file_path.name,
                    document_type_code=doc_type.code,
                    document_type_id=doc_type.id,
                    source_path=file_path,
                    data_root=data_root,
                )
                if matched is None:
                    continue

                if matched.student_number not in student_numbers:
                    orphan_entries.append(
                        {
                            "scan_run_id": scan_run_id,
                            "relative_path": normalize_relative_path(data_root, file_path),
                            "document_type_code": doc_type.code,
                            "detected_at": now,
                        }
                    )
                    continue

                key = (matched.student_number, doc_type.id)
                candidates[key].append(file_path)

        upsert_rows: list[dict[str, object]] = []
        for (student_number, document_type_id), paths in candidates.items():
            doc_type = next(dt for dt in document_types if dt.id == document_type_id)
            canonical = canonical_basename(doc_type.code, student_number)
            chosen = pick_canonical_match(paths, canonical)
            if chosen is None:
                continue

            for alternate in paths:
                if alternate != chosen:
                    duplicate_skips.append(
                        {
                            "student_number": student_number,
                            "document_type_code": doc_type.code,
                            "skipped_path": normalize_relative_path(data_root, alternate),
                            "linked_path": normalize_relative_path(data_root, chosen),
                        }
                    )

            upsert_rows.append(
                {
                    "student_number": student_number,
                    "document_type_id": document_type_id,
                    "relative_path": normalize_relative_path(data_root, chosen),
                    "file_size": chosen.stat().st_size,
                    "last_seen_at": now,
                }
            )

        for offset in range(0, len(upsert_rows), _UPSERT_CHUNK_SIZE):
            chunk = upsert_rows[offset : offset + _UPSERT_CHUNK_SIZE]
            if not chunk:
                continue
            stmt = insert(StudentDocument).values(chunk)
            stmt = stmt.on_conflict_do_update(
                constraint="uq_student_document",
                set_={
                    "relative_path": stmt.excluded.relative_path,
                    "file_size": stmt.excluded.file_size,
                    "last_seen_at": stmt.excluded.last_seen_at,
                },
            )
            session.execute(stmt)

        session.execute(
            delete(ScanOrphan).where(ScanOrphan.scan_run_id == scan_run_id)
        )
        if orphan_entries:
            session.execute(insert(ScanOrphan).values(orphan_entries))

        files_linked = len(upsert_rows)
        orphans_found = len(orphan_entries)

        scan_run.completed_at = datetime.now(UTC)
        scan_run.status = "completed"
        scan_run.files_scanned = files_scanned
        scan_run.files_linked = files_linked
        scan_run.orphans_found = orphans_found
        session.commit()

        logger.info(
            "scan completed scan_run_id=%s scanned=%s linked=%s orphans=%s",
            scan_run_id,
            files_scanned,
            files_linked,
            orphans_found,
        )

        _log_scan_event(
            "scan.started",
            {"scan_run_id": scan_run_id, "data_root": str(data_root)},
        )
        completed_details: dict[str, object] = {
            "scan_run_id": scan_run_id,
            "files_scanned": files_scanned,
            "files_linked": files_linked,
            "orphans_found": orphans_found,
        }
        if duplicate_skips:
            completed_details["duplicate_skips"] = duplicate_skips
        _log_scan_event("scan.completed", completed_details)

        for skip in duplicate_skips:
            _log_scan_event("scan.duplicate_skipped", skip)

        return ScanResult(
            scan_run_id=scan_run_id,
            files_scanned=files_scanned,
            files_linked=files_linked,
            orphans_found=orphans_found,
        )


def _log_scan_event(event_type: str, details: dict) -> None:
    """Write scan lifecycle event after main transaction commit (Pitfall 6)."""
    audit_session = SessionLocal()
    try:
        log_event(audit_session, event_type, details, actor="system")
    finally:
        audit_session.close()
