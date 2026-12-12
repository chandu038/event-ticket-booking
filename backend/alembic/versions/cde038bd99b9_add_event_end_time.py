
"""add event end time

Revision ID: cde038bd99b9
Revises: a78ac66853bd
Create Date: 2026-12-12 22:58:03.803569
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# Revision identifiers
revision: str = "cde038bd99b9"
down_revision: Union[str, Sequence[str], None] = "a78ac66853bd"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add nullable event end time and validate its ordering."""

    op.add_column(
        "events",
        sa.Column(
            "end_time",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
    )

    op.create_check_constraint(
        "ck_events_end_time_after_start",
        "events",
        "end_time IS NULL OR end_time > date_time",
    )


def downgrade() -> None:
    """Remove event end time and its constraint."""

    op.drop_constraint(
        "ck_events_end_time_after_start",
        "events",
        type_="check",
    )

    op.drop_column(
        "events",
        "end_time",
    )
