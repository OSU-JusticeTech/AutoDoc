"""Release baseline."""

import json
from pathlib import Path

from alembic import op
import sqlalchemy as sa


revision = "c8b5f1e43d92"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("email", sa.String()),
        sa.Column("created_at", sa.DateTime()),
        sa.Column("is_admin", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("username", sa.String()),
        sa.Column("password_hash", sa.String()),
        sa.Column("must_reset_password", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("is_disabled", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("token_version", sa.Integer(), nullable=False, server_default="0"),
        sa.UniqueConstraint("username", name="uq_users_username"),
        sa.UniqueConstraint("email"),
    )
    op.create_table(
        "projects",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("owner_id", sa.String(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.DateTime()),
        sa.Column("last_activity_at", sa.DateTime(), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column("deactivated_at", sa.DateTime()),
        sa.Column("cleanup_action", sa.String()),
    )
    op.create_table(
        "project_members",
        sa.Column("project_id", sa.String(), sa.ForeignKey("projects.id"), primary_key=True),
        sa.Column("user_id", sa.String(), sa.ForeignKey("users.id"), primary_key=True),
    )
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
    forms = op.create_table(
        "forms",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("code", sa.String(), nullable=False),
        sa.Column("version", sa.String(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("interview_path", sa.String()),
        sa.Column("is_default", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("description", sa.String(), nullable=False, server_default=""),
        sa.Column("priority", sa.Integer(), nullable=False, server_default="1000"),
        sa.Column("is_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.UniqueConstraint("code", "version", name="uq_forms_code_version"),
        sa.UniqueConstraint("interview_path", name="uq_forms_interview_path"),
    )
    op.create_index("uq_forms_default_code", "forms", ["code"], unique=True, sqlite_where=sa.text("is_default = 1"))
    op.create_table(
        "project_assigned_forms",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("project_id", sa.String(), nullable=False),
        sa.Column("form_id", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime()),
        sa.UniqueConstraint("project_id", "form_id", name="uq_project_assigned_forms_project_form"),
        sa.ForeignKeyConstraint(["form_id"], ["forms.id"]),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"]),
    )
    op.create_table(
        "documents",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("file_name", sa.String()),
        sa.Column("file_path", sa.String()),
        sa.Column("created_at", sa.DateTime()),
        sa.Column("project_id", sa.String()),
        sa.Column("form_id", sa.String()),
        sa.Column("title", sa.String()),
        sa.Column("status", sa.String(), nullable=False, server_default="in_progress"),
        sa.Column("updated_at", sa.DateTime()),
        sa.Column("docassemble_session", sa.String()),
        sa.Column("docassemble_secret", sa.String()),
        sa.Column("interview_path", sa.String()),
        sa.Column("locked_by", sa.String()),
        sa.Column("lock_expires_at", sa.DateTime()),
        sa.ForeignKeyConstraint(
            ["project_id", "form_id"],
            ["project_assigned_forms.project_id", "project_assigned_forms.form_id"],
            name="fk_documents_project_assigned_form",
        ),
        sa.CheckConstraint(
            "(project_id IS NULL AND form_id IS NULL) OR (project_id IS NOT NULL AND form_id IS NOT NULL)",
            name="ck_documents_project_and_form_together",
        ),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], name="fk_documents_project_id"),
        sa.UniqueConstraint("project_id", "form_id", name="uq_documents_project_form"),
        sa.ForeignKeyConstraint(["locked_by"], ["users.id"], name="fk_documents_locked_by_users"),
    )
    questions = op.create_table(
        "user_profile_questions",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("question", sa.String(), nullable=False),
        sa.Column("question_type", sa.String(), nullable=False, server_default="text"),
        sa.Column("choices", sa.JSON()),
        sa.Column("is_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("section", sa.String(), nullable=False, server_default="Organization Profile"),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("help_text", sa.String(), nullable=False, server_default=""),
        sa.Column("show_when", sa.JSON()),
        sa.Column("subsection", sa.String(), nullable=False, server_default=""),
        sa.CheckConstraint(
            "question_type IN ('text', 'textarea', 'date', 'checkbox', 'select', 'multiselect', 'heading')",
            name="ck_user_profile_questions_question_type",
        ),
    )
    fields = op.create_table(
        "user_profile_question_fields",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("question_id", sa.String(), nullable=False),
        sa.Column("form_id", sa.String(), nullable=False),
        sa.Column("field_name", sa.String(), nullable=False),
        sa.Column("applies_when", sa.JSON(none_as_null=True)),
        sa.Column("value_map", sa.JSON(none_as_null=True)),
        sa.Column("answer_template", sa.String()),
        sa.UniqueConstraint("form_id", "field_name", "question_id", name="uq_user_profile_question_fields_form_field"),
        sa.ForeignKeyConstraint(["question_id"], ["user_profile_questions.id"]),
        sa.ForeignKeyConstraint(["form_id"], ["forms.id"]),
    )
    op.create_table(
        "project_profile_answers",
        sa.Column("project_id", sa.String(), sa.ForeignKey("projects.id"), primary_key=True),
        sa.Column("question_id", sa.String(), sa.ForeignKey("user_profile_questions.id"), primary_key=True),
        sa.Column("answer", sa.String()),
        sa.Column("updated_at", sa.DateTime()),
    )

    path = Path(__file__).resolve().parents[1] / "release_reference.json"
    with path.open(encoding="utf-8") as source:
        reference = json.load(source)
    for table in (forms, questions, fields):
        op.bulk_insert(table, reference[table.name])


def downgrade() -> None:
    op.drop_table("project_profile_answers")
    op.drop_table("user_profile_question_fields")
    op.drop_table("user_profile_questions")
    op.drop_table("documents")
    op.drop_table("project_assigned_forms")
    op.drop_table("forms")
    op.drop_table("project_members")
    op.drop_table("interview_sessions")
    op.drop_table("projects")
    op.drop_table("users")
