"""Document category catalog model."""

from sqlalchemy import Boolean, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from spcs.db.base import Base


class DocumentType(Base):
    """Six document categories with filename patterns and scan depth."""

    __tablename__ = "document_types"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(32), unique=True)
    folder_name: Mapped[str] = mapped_column(String(64))
    filename_pattern: Mapped[str] = mapped_column(String(256))
    scan_depth: Mapped[str] = mapped_column(String(16))
    sort_order: Mapped[int] = mapped_column(Integer)
    required: Mapped[bool] = mapped_column(Boolean, default=True)
