"""несколько аккаунтов на один telegram + уникальный username

Revision ID: 003
Revises: 002
Create Date: 2026-03-29

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "003"
down_revision: Union[str, Sequence[str], None] = "002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        """
        UPDATE users
        SET username = 'user_' || id::text
        WHERE username IS NULL OR btrim(username) = ''
        """
    )

    op.execute("DROP INDEX IF EXISTS ix_users_telegram_id")
    op.create_index("ix_users_telegram_id", "users", ["telegram_id"], unique=False)

    op.alter_column(
        "users",
        "username",
        existing_type=sa.String(length=100),
        nullable=False,
    )

    op.execute("DROP INDEX IF EXISTS ix_users_username")
    op.create_index("ix_users_username", "users", ["username"], unique=True)


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_users_username")
    op.alter_column(
        "users",
        "username",
        existing_type=sa.String(length=100),
        nullable=True,
    )
    op.execute("DROP INDEX IF EXISTS ix_users_telegram_id")
    op.create_index("ix_users_telegram_id", "users", ["telegram_id"], unique=True)
