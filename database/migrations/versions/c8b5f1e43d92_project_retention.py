from alembic import op
import sqlalchemy as sa


revision = "c8b5f1e43d92"
down_revision = "b7a4e0d32c81"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("projects", recreate="always") as batch:
        batch.add_column(sa.Column("last_activity_at", sa.DateTime(), nullable=False, server_default=sa.func.current_timestamp()))
        batch.add_column(sa.Column("deactivated_at", sa.DateTime()))
        batch.add_column(sa.Column("cleanup_action", sa.String()))
    op.create_table(
        "interview_sessions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("project_id", sa.String(), sa.ForeignKey("projects.id"), nullable=False),
        sa.Column("form_id", sa.String(), nullable=False),
        sa.Column("interview_path", sa.String(), nullable=False),
        sa.Column("session_id", sa.String(), nullable=False),
        sa.UniqueConstraint("interview_path", "session_id"),
    )
    op.create_index("ix_interview_sessions_project_id", "interview_sessions", ["project_id"])


    op.execute("UPDATE user_profile_questions SET help_text = replace(help_text, 'the complation of Form SS-4', 'the completion of Form SS-4') WHERE help_text LIKE '%the complation of Form SS-4%'")
    fix_church_option("Chuch", "Church")


def downgrade() -> None:
    fix_church_option("Church", "Chuch")
    op.drop_table("interview_sessions")
    with op.batch_alter_table("projects") as batch:
        batch.drop_column("cleanup_action")
        batch.drop_column("deactivated_at")
        batch.drop_column("last_activity_at")


def fix_church_option(old: str, new: str) -> None:
    old_option = f"{old} or church-controlled organization"
    new_option = f"{new} or church-controlled organization"
    for table, column, condition in (
        ("user_profile_questions", "choices", "id = 'entity_type'"),
        ("user_profile_question_fields", "value_map", "question_id = 'entity_type'"),
        ("project_profile_answers", "answer", "question_id = 'entity_type' AND answer = :old"),
    ):
        statement = sa.text(f"UPDATE {table} SET {column} = replace({column}, :old, :new) WHERE {condition}")
        op.execute(statement.bindparams(old=old_option, new=new_option))


