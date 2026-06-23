"""Create scan_orphans table for orphan file persistence.

Revision ID: 003
Revises: 002
Create Date: 2026-06-22
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "003"
down_revision: str | None = "002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "scan_orphans",
        sa.Column("id", sa.Integer(), sa.Identity(), nullable=False),
        sa.Column("scan_run_id", sa.Integer(), nullable=False),
        sa.Column("relative_path", sa.Text(), nullable=False),
        sa.Column("document_type_code", sa.String(length=32), nullable=False),
        sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["scan_run_id"], ["scan_runs.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_scan_orphans_scan_run_id"), "scan_orphans", ["scan_run_id"], unique=False
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_scan_orphans_scan_run_id"), table_name="scan_orphans")
    op.drop_table("scan_orphans")
