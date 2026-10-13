"""add question_type and choices to user_profile_questions

Revision ID: f1a9c4b6d820
Revises: c3f8a1d27e64
Create Date: 2026-10-13 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "f1a9c4b6d820"
down_revision: Union[str, Sequence[str], None] = "c3f8a1d27e64"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table("user_profile_questions") as batch_op:
        batch_op.add_column(
            sa.Column("question_type", sa.String(), server_default="text", nullable=False)
        )
        batch_op.add_column(sa.Column("choices", sa.JSON(), nullable=True))
        batch_op.create_check_constraint(
            "ck_user_profile_questions_question_type",
            "question_type IN ('text', 'textarea', 'date', 'checkbox', 'select')",
        )


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table("user_profile_questions") as batch_op:
        batch_op.drop_constraint(
            "ck_user_profile_questions_question_type", type_="check"
        )
        batch_op.drop_column("choices")
        batch_op.drop_column("question_type")
