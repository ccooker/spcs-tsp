"""Seed six document types.

Revision ID: 002
Revises: 001
Create Date: 2026-06-22
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "002"
down_revision: str | None = "001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    doc_types = sa.table(
        "document_types",
        sa.column("code", sa.String),
        sa.column("folder_name", sa.String),
        sa.column("filename_pattern", sa.String),
        sa.column("scan_depth", sa.String),
        sa.column("sort_order", sa.Integer),
        sa.column("required", sa.Boolean),
    )
    op.bulk_insert(
        doc_types,
        [
            {
                "code": "picture",
                "folder_name": "Picture",
                "filename_pattern": r"^(?P<num>\d+)\.(?i:jpg|jpeg)$",
                "scan_depth": "recursive",
                "sort_order": 1,
                "required": True,
            },
            {
                "code": "academic",
                "folder_name": "Academic",
                "filename_pattern": r"^AC(?P<num>\d+)\.pdf$",
                "scan_depth": "flat",
                "sort_order": 2,
                "required": True,
            },
            {
                "code": "eca",
                "folder_name": "ECA",
                "filename_pattern": r"^ECA(?P<num>\d+)\.pdf$",
                "scan_depth": "flat",
                "sort_order": 3,
                "required": True,
            },
            {
                "code": "reference",
                "folder_name": "Reference",
                "filename_pattern": r"^R(?P<num>\d+)\.pdf$",
                "scan_depth": "flat",
                "sort_order": 4,
                "required": True,
            },
            {
                "code": "testimonial",
                "folder_name": "Testimonial",
                "filename_pattern": r"^T(?P<num>\d+)\.pdf$",
                "scan_depth": "flat",
                "sort_order": 5,
                "required": True,
            },
            {
                "code": "transcript",
                "folder_name": "Transcript",
                "filename_pattern": r"^TR(?P<num>\d+)\.pdf$",
                "scan_depth": "flat",
                "sort_order": 6,
                "required": True,
            },
        ],
    )


def downgrade() -> None:
    op.execute(
        sa.text(
            "DELETE FROM document_types WHERE code IN "
            "('picture', 'academic', 'eca', 'reference', 'testimonial', 'transcript')"
        )
    )
