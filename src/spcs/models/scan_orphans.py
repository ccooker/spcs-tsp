"""Orphan file records from document scan runs."""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from spcs.db.base import Base


class ScanOrphan(Base):
    """File matching naming pattern with no corresponding student row (D-07)."""

    __tablename__ = "scan_orphans"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    scan_run_id: Mapped[int] = mapped_column(ForeignKey("scan_runs.id"), index=True)
    relative_path: Mapped[str] = mapped_column(Text)
    document_type_code: Mapped[str] = mapped_column(String(32))
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
