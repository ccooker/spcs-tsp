"""Create completeness_status view for per-student document presence.

Revision ID: 004
Revises: 003
Create Date: 2026-06-23
"""

from collections.abc import Sequence

from alembic import op

revision: str = "004"
down_revision: str | None = "003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("""
        CREATE VIEW completeness_status AS
        SELECT
            s.student_number,
            dt.id AS document_type_id,
            dt.code AS document_type_code,
            dt.folder_name AS document_type_name,
            dt.sort_order,
            sd.relative_path,
            (sd.id IS NOT NULL) AS is_present
        FROM students s
        CROSS JOIN document_types dt
        LEFT JOIN student_documents sd
            ON sd.student_number = s.student_number
           AND sd.document_type_id = dt.id
        WHERE dt.required = TRUE
    """)


def downgrade() -> None:
    op.execute("DROP VIEW IF EXISTS completeness_status")
