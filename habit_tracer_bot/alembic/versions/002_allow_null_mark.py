"""habit_marks.is_completed может быть NULL

Revision ID: 002
Revises: 001
Create Date: 2026-03-29

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "002"
down_revision: Union[str, Sequence[str], None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # если базу уже поднимали со старой 001 где NOT NULL - чиним
    op.alter_column(
        "habit_marks",
        "is_completed",
        existing_type=sa.Boolean(),
        nullable=True,
    )


def downgrade() -> None:
    op.alter_column(
        "habit_marks",
        "is_completed",
        existing_type=sa.Boolean(),
        nullable=False,
    )
