"""FastAPI dependencies and shared constants."""

from collections.abc import Generator
from dataclasses import dataclass
from pathlib import Path

from fastapi import HTTPException, Query
from sqlalchemy.orm import Session

from spcs.db.session import SessionLocal

TEMPLATES_ROOT = Path("/app/data/templates")


@dataclass
class StudentFilterParams:
    """Shared roster filter query params for list and export endpoints."""

    q: str | None = None
    class_name: str | None = None
    year: str | None = None
    status: str | None = None


def get_student_filter_params(
    q: str | None = None,
    class_name: str | None = Query(None, alias="class"),
    year: str | None = None,
    status: str | None = Query(None, pattern="^(complete|incomplete)$"),
) -> StudentFilterParams:
    return StudentFilterParams(
        q=q,
        class_name=class_name,
        year=year,
        status=status,
    )


def resolve_import_path(path: str | None) -> Path:
    """Resolve a CSV path under TEMPLATES_ROOT; reject traversal and missing files."""
    root = TEMPLATES_ROOT.resolve()
    try:
        candidate = TEMPLATES_ROOT / (path or "students.csv")
        resolved = candidate.resolve()
    except (OSError, ValueError) as exc:
        raise HTTPException(
            status_code=400,
            detail="Path must stay under templates directory",
        ) from exc

    if not resolved.is_relative_to(root):
        raise HTTPException(
            status_code=400,
            detail="Path must stay under templates directory",
        )
    if not resolved.is_file():
        raise HTTPException(status_code=404, detail="CSV file not found")
    return resolved


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
