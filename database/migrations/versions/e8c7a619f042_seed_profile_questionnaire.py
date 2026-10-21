
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from alembic import op
import sqlalchemy as sa

revision = "e8c7a619f042"
down_revision = "d6e4b2a80931"
branch_labels = None
depends_on = None


def _snapshot() -> dict[str, Any]:
    path = Path(__file__).resolve().parents[2] / "questionnaire_v1.json"
    return json.loads(path.read_text(encoding="utf-8"))


def upgrade() -> None:
    bind = op.get_bind()
    metadata = sa.MetaData()
    questions = sa.Table("user_profile_questions", metadata, autoload_with=bind)
    forms = sa.Table("forms", metadata, autoload_with=bind)
    projects = sa.Table("projects", metadata, autoload_with=bind)
    assignments = sa.Table("project_assigned_forms", metadata, autoload_with=bind)
    snapshot = _snapshot()

    existing_questions = set(bind.execute(sa.select(questions.c.id)).scalars())
    for question in snapshot["questions"]:
        if question["id"] not in existing_questions:
            values = {key: value for key, value in question.items() if key != "source_row"}
            bind.execute(questions.insert().values(**values, is_enabled=True))

    existing_forms = set(bind.execute(sa.select(forms.c.id)).scalars())
    for form in snapshot["forms"]:
        if form["id"] not in existing_forms:
            bind.execute(forms.insert().values(**form))

    existing_assignments = set(
        bind.execute(sa.select(assignments.c.project_id, assignments.c.form_id)).all()
    )
    created_at = datetime.now(UTC).replace(tzinfo=None)
    for project_id in bind.execute(sa.select(projects.c.id)).scalars():
        for form in snapshot["forms"]:
            if (project_id, form["id"]) not in existing_assignments:
                bind.execute(assignments.insert().values(
                    project_id=project_id, form_id=form["id"], created_at=created_at,
                ))


def downgrade() -> None:
    bind = op.get_bind()
    metadata = sa.MetaData()
    questions = sa.Table("user_profile_questions", metadata, autoload_with=bind)
    forms = sa.Table("forms", metadata, autoload_with=bind)
    answers = sa.Table("project_profile_answers", metadata, autoload_with=bind)
    mappings = sa.Table("user_profile_question_fields", metadata, autoload_with=bind)
    documents = sa.Table("documents", metadata, autoload_with=bind)
    assignments = sa.Table("project_assigned_forms", metadata, autoload_with=bind)
    snapshot = _snapshot()
    question_ids = [question["id"] for question in snapshot["questions"]]
    form_ids = [form["id"] for form in snapshot["forms"]]
    has_answers = bind.execute(
        sa.select(answers.c.question_id).where(answers.c.question_id.in_(question_ids)).limit(1)
    ).first()
    has_mappings = bind.execute(
        sa.select(mappings.c.id).where(sa.or_(
            mappings.c.question_id.in_(question_ids), mappings.c.form_id.in_(form_ids),
        )).limit(1)
    ).first()
    has_documents = bind.execute(
        sa.select(documents.c.id).where(documents.c.form_id.in_(form_ids)).limit(1)
    ).first()
    if has_answers or has_mappings or has_documents:
        raise RuntimeError(
            "Cannot remove questionnaire seed data while answers, field mappings, or "
            "documents reference it. Export and explicitly remove that data before downgrading."
        )
    bind.execute(assignments.delete().where(assignments.c.form_id.in_(form_ids)))
    bind.execute(forms.delete().where(forms.c.id.in_(form_ids)))
    bind.execute(questions.delete().where(questions.c.id.in_(question_ids)))
