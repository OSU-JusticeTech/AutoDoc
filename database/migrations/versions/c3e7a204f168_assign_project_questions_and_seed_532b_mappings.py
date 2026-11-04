from alembic import op
import sqlalchemy as sa


revision = "c3e7a204f168"
down_revision = "b2d6f193e057"
branch_labels = None
depends_on = None


MAPPINGS = {
    "field1": "filing_contact_name",
    "field2": "filing_contact_email",
    "field8": "filing_contact_phone",
    "field12": "organization_legal_name",
    "field14": "principal_city",
    "field15": "principal_county",
    "field17": "legal_exempt_purpose",
    "field18": "organization_legal_name",
    "field28": "organization_legal_name",
}


def upgrade():
    bind = op.get_bind()
    metadata = sa.MetaData()
    questions = sa.Table("user_profile_questions", metadata, autoload_with=bind)
    mappings = sa.Table("user_profile_question_fields", metadata, autoload_with=bind)
    forms = sa.Table("forms", metadata, autoload_with=bind)
    question_ids = set(bind.execute(sa.select(questions.c.id)).scalars())
    missing = sorted(set(MAPPINGS.values()) - question_ids)
    if missing:
        raise RuntimeError("Missing 532B profile questions: " + ", ".join(missing))
    if bind.execute(sa.select(forms.c.id).where(forms.c.id == "532b-v1")).first() is None:
        raise RuntimeError("Missing form: 532b-v1")

    existing_mappings = dict(bind.execute(
        sa.select(mappings.c.field_name, mappings.c.question_id)
        .where(mappings.c.form_id == "532b-v1")
    ).all())
    for field_name, question_id in MAPPINGS.items():
        existing_question = existing_mappings.get(field_name)
        if existing_question is not None and existing_question != question_id:
            raise RuntimeError("Conflicting 532B profile mapping: " + field_name)

    with op.batch_alter_table("project_profile_answers") as batch:
        batch.alter_column("answer", existing_type=sa.String(), nullable=True)

    bind.execute(sa.text(
        "INSERT INTO project_profile_answers (project_id, question_id, answer, updated_at) "
        "SELECT p.id, q.id, NULL, CURRENT_TIMESTAMP "
        "FROM projects p CROSS JOIN user_profile_questions q "
        "WHERE q.is_enabled = 1 AND NOT EXISTS ("
        "SELECT 1 FROM project_profile_answers a "
        "WHERE a.project_id = p.id AND a.question_id = q.id)"
    ))

    for field_name, question_id in MAPPINGS.items():
        if field_name not in existing_mappings:
            bind.execute(mappings.insert().values(
                question_id=question_id, form_id="532b-v1", field_name=field_name,
            ))


def downgrade():
    raise RuntimeError("Cannot downgrade without removing project question assignments.")
