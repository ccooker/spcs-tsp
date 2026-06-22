"""Student document link model."""

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from spcs.db.base import Base


class StudentDocument(Base):
    """Filesystem link between a student and a document category."""

    __tablename__ = "student_documents"
    __table_args__ = (
        UniqueConstraint("student_number", "document_type_id", name="uq_student_document"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    student_number: Mapped[str] = mapped_column(
        Text, ForeignKey("students.student_number"), index=True
    )
    document_type_id: Mapped[int] = mapped_column(
        ForeignKey("document_types.id"), index=True
    )
    relative_path: Mapped[str] = mapped_column(Text)
    file_size: Mapped[int | None] = mapped_column(BigInteger)
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
