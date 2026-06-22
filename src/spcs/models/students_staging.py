"""CSV staging rows for import validation."""

from datetime import date

from sqlalchemy import Date, ForeignKey, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column

from spcs.db.base import Base


class StudentsStaging(Base):
    """Raw CSV rows staged before merge into students."""

    __tablename__ = "students_staging"

    import_id: Mapped[int] = mapped_column(ForeignKey("import_runs.id"), primary_key=True)
    row_no: Mapped[int] = mapped_column(Integer, primary_key=True)
    student_number: Mapped[str | None] = mapped_column(Text)
    full_name: Mapped[str | None] = mapped_column(Text)
    class_name: Mapped[str | None] = mapped_column(Text)
    year: Mapped[str | None] = mapped_column(Text)
    date_of_birth: Mapped[date | None] = mapped_column(Date)
    gender: Mapped[str | None] = mapped_column(Text)
    contact: Mapped[str | None] = mapped_column(Text)
    enrollment_date: Mapped[date | None] = mapped_column(Date)
