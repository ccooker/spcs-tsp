"""SQLAlchemy models for all v1 tables."""

from spcs.models.audit_log import AuditLog
from spcs.models.document_types import DocumentType
from spcs.models.import_errors import ImportError
from spcs.models.import_runs import ImportRun
from spcs.models.scan_orphans import ScanOrphan
from spcs.models.scan_runs import ScanRun
from spcs.models.student_documents import StudentDocument
from spcs.models.students import Student
from spcs.models.students_staging import StudentsStaging

__all__ = [
    "AuditLog",
    "DocumentType",
    "ImportError",
    "ImportRun",
    "ScanOrphan",
    "ScanRun",
    "Student",
    "StudentDocument",
    "StudentsStaging",
]
