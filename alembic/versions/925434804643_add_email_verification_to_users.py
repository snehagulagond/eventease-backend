"""add email verification to users

Revision ID: 925434804643
Revises: 7a01d562b477
Create Date: 2026-12-07 22:22:54.696548

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '925434804643'
down_revision: Union[str, Sequence[str], None] = '7a01d562b477'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'users',
        sa.Column('is_verified', sa.Boolean(), nullable=True)
    )

    # Mark existing users as verified
    op.execute(
        "UPDATE users SET is_verified = TRUE WHERE is_verified IS NULL"
    )

    op.alter_column(
        'users',
        'is_verified',
        existing_type=sa.Boolean(),
        nullable=False
    )


def downgrade() -> None:
    op.drop_column('users', 'is_verified')