import json
from pathlib import Path
from typing import Any

from alembic import op
import sqlalchemy as sa


revision = "f0b1c2d3e4f5"
down_revision = "e4f9a6c1d2b3"
branch_labels = None
depends_on = None


QUESTION_TYPES = "'text', 'textarea', 'date', 'checkbox', 'select', 'multiselect'"


def load_questionnaire() -> dict[str, Any]:
    path = Path(__file__).resolve().parents[2] / "questionnaire_sections_v1.json"
    return json.loads(path.read_text(encoding="utf-8"))


def upgrade() -> None:
    bind = op.get_bind()
    foreign_keys_enabled = False
    if bind.dialect.name == "sqlite":
        foreign_keys_enabled = bool(bind.exec_driver_sql("PRAGMA foreign_keys").scalar())
        if foreign_keys_enabled:
            bind.exec_driver_sql("PRAGMA defer_foreign_keys=ON")
            bind.exec_driver_sql("PRAGMA foreign_keys=OFF")
    try:
        with op.batch_alter_table("user_profile_questions", recreate="always") as batch:
            batch.drop_constraint("ck_user_profile_questions_question_type", type_="check")
            batch.create_check_constraint(
                "ck_user_profile_questions_question_type",
                f"question_type IN ({QUESTION_TYPES})",
            )
            batch.add_column(
                sa.Column("subsection", sa.String(), nullable=False, server_default=sa.text("''"))
            )
    finally:
        if foreign_keys_enabled:
            bind.exec_driver_sql("PRAGMA foreign_keys=ON")

    metadata = sa.MetaData()
    questions = sa.Table("user_profile_questions", metadata, autoload_with=bind)
    mappings = sa.Table("user_profile_question_fields", metadata, autoload_with=bind)
    questionnaire = load_questionnaire()
    questionnaire_questions = questionnaire["questions"]
    questionnaire_ids = {question["id"] for question in questionnaire_questions}

    bind.execute(questions.update().values(subsection=questions.c.section))

    existing_ids = set(bind.execute(sa.select(questions.c.id)).scalars())
    for question in questionnaire_questions:
        values = {
            "id": question["id"],
            "question": question["question"],
            "question_type": question["question_type"],
            "choices": question["choices"],
            "section": question["section"],
            "subsection": question["subsection"],
            "sort_order": question["sort_order"],
            "help_text": question["help_text"],
            "show_when": question["show_when"],
            "is_enabled": question["is_enabled"],
        }
        if question["id"] in existing_ids:
            bind.execute(questions.update().where(questions.c.id == question["id"]).values(**values))
        else:
            bind.execute(questions.insert().values(**values))

    if existing_ids - questionnaire_ids:
        bind.execute(
            questions.update()
            .where(questions.c.id.in_(existing_ids - questionnaire_ids))
            .values(is_enabled=False)
        )

    bind.execute(mappings.delete().where(mappings.c.form_id == "532b-v1"))
    for mapping in questionnaire["mappings"]:
        if mapping["form_id"] != "532b-v1":
            raise RuntimeError("Questionnaire section catalog contains a non-532B mapping")
        bind.execute(mappings.insert().values(
            question_id=mapping["question_id"],
            form_id=mapping["form_id"],
            field_name=mapping["field_name"],
        ))


def downgrade() -> None:
    raise RuntimeError("Cannot downgrade the sectioned questionnaire migration.")
