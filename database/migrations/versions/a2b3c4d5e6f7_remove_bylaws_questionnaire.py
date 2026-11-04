from alembic import op
import sqlalchemy as sa


revision = "a2b3c4d5e6f7"
down_revision = "f0b1c2d3e4f5"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    question_ids = bind.execute(
        sa.text("SELECT id FROM user_profile_questions WHERE section = :section"),
        {"section": "Bylaws"},
    ).scalars().all()
    for question_id in question_ids:
        bind.execute(
            sa.text("DELETE FROM project_profile_answers WHERE question_id = :question_id"),
            {"question_id": question_id},
        )
        bind.execute(
            sa.text("DELETE FROM user_profile_question_fields WHERE question_id = :question_id"),
            {"question_id": question_id},
        )
        bind.execute(
            sa.text("DELETE FROM user_profile_questions WHERE id = :question_id"),
            {"question_id": question_id},
        )


def downgrade() -> None:
    raise RuntimeError("Cannot restore deleted Bylaws questionnaire answers.")
