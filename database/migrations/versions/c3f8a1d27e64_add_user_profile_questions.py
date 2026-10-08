"""add user profile questions, form field mappings, project answers

Revision ID: c3f8a1d27e64
Revises: b759e70b1e95
Create Date: 2026-10-08 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "c3f8a1d27e64"
down_revision: Union[str, Sequence[str], None] = "b759e70b1e95"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "user_profile_questions",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("question", sa.String(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "user_profile_question_fields",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("question_id", sa.String(), nullable=False),
        sa.Column("form_id", sa.String(), nullable=False),
        sa.Column("field_name", sa.String(), nullable=False),
        sa.ForeignKeyConstraint(["form_id"], ["forms.id"]),
        sa.ForeignKeyConstraint(["question_id"], ["user_profile_questions.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "form_id", "field_name", name="uq_user_profile_question_fields_form_field"
        ),
    )
    op.create_table(
        "project_profile_answers",
        sa.Column("project_id", sa.Integer(), nullable=False),
        sa.Column("question_id", sa.String(), nullable=False),
        sa.Column("answer", sa.String(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"]),
        sa.ForeignKeyConstraint(["question_id"], ["user_profile_questions.id"]),
        sa.PrimaryKeyConstraint("project_id", "question_id"),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table("project_profile_answers")
    op.drop_table("user_profile_question_fields")
    op.drop_table("user_profile_questions")
