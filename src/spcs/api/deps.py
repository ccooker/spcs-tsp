"""FastAPI dependencies and shared constants."""

from collections.abc import Generator
from pathlib import Path

from sqlalchemy.orm import Session

from spcs.db.session import SessionLocal

TEMPLATES_ROOT = Path("/app/data/templates")


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
