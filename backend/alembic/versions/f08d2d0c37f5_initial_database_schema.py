"""initial database schema

Revision ID: f08d2d0c37f5
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "f08d2d0c37f5"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "projects",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("repository_url", sa.String(length=500), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False
        ),
        sa.PrimaryKeyConstraint("id")
    )

    op.create_index(
        "ix_projects_id",
        "projects",
        ["id"],
        unique=False
    )


def downgrade() -> None:
    op.drop_index("ix_projects_id", table_name="projects")
    op.drop_table("projects")