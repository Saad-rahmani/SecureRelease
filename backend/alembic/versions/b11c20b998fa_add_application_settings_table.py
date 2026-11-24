
"""add application settings table

Revision ID: b11c20b998fa
Revises: 26438a6751a3
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b11c20b998fa"
down_revision: Union[str, Sequence[str], None] = "26438a6751a3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create the global application settings table."""

    op.create_table(
        "application_settings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("semgrep_enabled", sa.Boolean(), nullable=False),
        sa.Column("trivy_enabled", sa.Boolean(), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    """Remove the application settings table."""

    op.drop_table("application_settings")
