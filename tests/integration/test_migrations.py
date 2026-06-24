"""Integration tests: Alembic migrations against Compose Postgres."""

import subprocess

import pytest
from sqlalchemy import text

EXPECTED_TABLES = (
    "students",
    "document_types",
    "student_documents",
    "audit_log",
    "import_runs",
    "scan_runs",
    "scan_orphans",
    "students_staging",
    "import_errors",
)


@pytest.mark.integration
def test_alembic_upgrade_head_is_idempotent(database_url: str | None) -> None:
    """upgrade head applies full schema and seed data; second run is a no-op."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    for _ in range(2):
        result = subprocess.run(
            ["uv", "run", "alembic", "upgrade", "head"],
            check=False,
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, result.stderr or result.stdout

    from spcs.db.session import engine

    with engine.connect() as connection:
        rows = connection.execute(
            text(
                """
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = 'public'
                  AND table_type = 'BASE TABLE'
                ORDER BY table_name
                """
            )
        ).fetchall()
        table_names = {row[0] for row in rows}

        for table in EXPECTED_TABLES:
            assert table in table_names, f"missing table: {table}"

        count = connection.execute(text("SELECT COUNT(*) FROM document_types")).scalar_one()
        assert count == 6

        view_rows = connection.execute(
            text(
                """
                SELECT table_name
                FROM information_schema.views
                WHERE table_schema = 'public'
                  AND table_name = 'completeness_status'
                """
            )
        ).fetchall()
        assert len(view_rows) == 1, "missing view: completeness_status"

        scalar = connection.execute(
            text("SELECT 1 FROM completeness_status LIMIT 1")
        ).scalar_one()
        assert scalar == 1
