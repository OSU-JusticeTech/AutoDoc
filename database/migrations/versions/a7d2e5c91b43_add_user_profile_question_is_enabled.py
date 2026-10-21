"""add is_enabled to user_profile_questions

Revision ID: a7d2e5c91b43
Revises: f1a9c4b6d820
Create Date: 2026-10-13 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "a7d2e5c91b43"
down_revision: Union[str, Sequence[str], None] = "f1a9c4b6d820"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table("user_profile_questions") as batch_op:
        batch_op.add_column(
            sa.Column("is_enabled", sa.Boolean(), server_default=sa.true(), nullable=False)
        )


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table("user_profile_questions") as batch_op:
        batch_op.drop_column("is_enabled")
