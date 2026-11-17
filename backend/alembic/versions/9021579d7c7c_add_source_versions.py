
"""add source versions

Revision ID: 9021579d7c7c
Revises: 21cfe9fff93e
Create Date: 2026-11-11 19:47:15.153747
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "9021579d7c7c"
down_revision: Union[str, Sequence[str], None] = "21cfe9fff93e"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


FOREIGN_KEY_NAME = "fk_scans_source_version_id_source_versions"


def upgrade() -> None:
    """Create source versions and link scans to them."""

    op.create_table(
        "source_versions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("project_id", sa.Integer(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("storage_path", sa.String(length=1000), nullable=False),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.Column(
            "uploaded_at",
            sa.DateTime(timezone=True),
            nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["projects.id"],
            ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id")
    )

    op.create_index(
        op.f("ix_source_versions_id"),
        "source_versions",
        ["id"],
        unique=False
    )

    op.create_index(
        op.f("ix_source_versions_project_id"),
        "source_versions",
        ["project_id"],
        unique=False
    )

    op.add_column(
        "scans",
        sa.Column("source_version_id", sa.Integer(), nullable=True)
    )

    op.create_index(
        op.f("ix_scans_source_version_id"),
        "scans",
        ["source_version_id"],
        unique=False
    )

    op.create_foreign_key(
        FOREIGN_KEY_NAME,
        "scans",
        "source_versions",
        ["source_version_id"],
        ["id"],
        ondelete="SET NULL"
    )


def downgrade() -> None:
    """Remove source version support."""

    op.drop_constraint(
        FOREIGN_KEY_NAME,
        "scans",
        type_="foreignkey"
    )

    op.drop_index(
        op.f("ix_scans_source_version_id"),
        table_name="scans"
    )

    op.drop_column("scans", "source_version_id")

    op.drop_index(
        op.f("ix_source_versions_project_id"),
        table_name="source_versions"
    )

    op.drop_index(
        op.f("ix_source_versions_id"),
        table_name="source_versions"
    )

    op.drop_table("source_versions")
