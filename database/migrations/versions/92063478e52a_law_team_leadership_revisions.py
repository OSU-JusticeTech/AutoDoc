"""Law team revisions 1-4: related entities, structured leadership, SS-4 line 11."""
from alembic import op
import sqlalchemy as sa


revision = "92063478e52a"
down_revision = "8e9f0a1b2c34"
branch_labels = None
depends_on = None


QUESTION_TYPES = "'text', 'textarea', 'date', 'checkbox', 'select', 'multiselect', 'heading'"
REMOVED_QUESTION_IDS = (
    "principal_officer_name",
    "director_1_name",
    "director_2_name",
    "director_3_name",
    "director_4_name",
    "director_5_name",
    "business_started_or_acquired_date",
)
# Order matches each officer row on Form 1023-EZ line 8.
PERSON_FIELDS = (
    ("first_name", "First name"),
    ("last_name", "Last name"),
    ("title", "Title"),
    ("street_address", "Street address"),
    ("city", "City"),
    ("state", "State"),
    ("zip_code", "Zip code + 4"),
)
FIRST_LEADERSHIP_SORT_ORDER = 3
FIRST_REMAINING_SORT_ORDER = 9
FORM_1023_FIRST_OFFICER_FIELD = 14
DIRECTORS_HELP = (
    "Only list four directors here even if the organization has more directors. "
    "When determining which directors to list, prioritize the treasurer, chairperson, "
    "and any directors who are substantial contributors."
)
RELATED_ENTITY_HELP = (
    "Does the other entity share any directors, physical spaces, etc. with the nonprofit? "
    "Relationships with other entities, especially for-profit entities, may pose challenges "
    "for nonprofits. For example, a nonprofit may not obtain tax exempt status if it shares "
    "multiple directors with a for-profit entity."
)


def question(
    question_id: str,
    text: str,
    question_type: str = "text",
    subsection: str = "Leadership",
    help_text: str = "",
) -> dict[str, str]:
    return {
        "id": question_id,
        "question": text,
        "question_type": question_type,
        "subsection": subsection,
        "help_text": help_text,
    }


def new_questions() -> list[dict[str, str]]:
    rows = [question("principal_officer_heading", "Who is the organization's principal officer?", "heading")]
    rows += [question(f"principal_officer_{key}", label) for key, label in PERSON_FIELDS]
    rows.append(question("directors_heading", "Who are the organization's directors?", "heading", help_text=DIRECTORS_HELP))
    for number in range(1, 5):
        rows.append(question(f"director_{number}_heading", f"Director {number}", "heading"))
        rows += [question(f"director_{number}_{key}", label) for key, label in PERSON_FIELDS]
    rows.append(question(
        "has_related_entity",
        "Is there any other entity related to the nonprofit?",
        "checkbox",
        "Related Entities",
        RELATED_ENTITY_HELP,
    ))
    return rows


def form_1023_mappings() -> list[dict[str, str]]:
    prefixes = ["principal_officer"] + [f"director_{number}" for number in range(1, 5)]
    return [
        {
            "question_id": f"{prefix}_{key}",
            "form_id": "1023-v1",
            "field_name": f"field{FORM_1023_FIRST_OFFICER_FIELD + officer * len(PERSON_FIELDS) + index}",
        }
        for officer, prefix in enumerate(prefixes)
        for index, (key, _) in enumerate(PERSON_FIELDS)
    ]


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
    finally:
        if foreign_keys_enabled:
            bind.exec_driver_sql("PRAGMA foreign_keys=ON")

    metadata = sa.MetaData()
    questions = sa.Table("user_profile_questions", metadata, autoload_with=bind)
    mappings = sa.Table("user_profile_question_fields", metadata, autoload_with=bind)
    answers = sa.Table("project_profile_answers", metadata, autoload_with=bind)

    for table in (answers, mappings):
        bind.execute(table.delete().where(table.c.question_id.in_(REMOVED_QUESTION_IDS)))
    bind.execute(questions.delete().where(questions.c.id.in_(REMOVED_QUESTION_IDS)))

    rows = new_questions()
    bind.execute(
        questions.update()
        .where(questions.c.sort_order >= FIRST_REMAINING_SORT_ORDER)
        .values(sort_order=questions.c.sort_order
                + FIRST_LEADERSHIP_SORT_ORDER + len(rows) - FIRST_REMAINING_SORT_ORDER)
    )
    bind.execute(questions.insert(), [
        {**row, "section": "User Profile", "sort_order": FIRST_LEADERSHIP_SORT_ORDER + index,
         "choices": None, "show_when": None, "is_enabled": True}
        for index, row in enumerate(rows)
    ])
    bind.execute(sa.text(
        "INSERT INTO project_profile_answers (project_id, question_id, answer, updated_at) "
        "SELECT p.id, q.id, NULL, CURRENT_TIMESTAMP "
        "FROM projects p CROSS JOIN user_profile_questions q "
        "WHERE q.is_enabled = 1 AND NOT EXISTS ("
        "SELECT 1 FROM project_profile_answers a "
        "WHERE a.project_id = p.id AND a.question_id = q.id)"
    ))

    bind.execute(mappings.insert(), form_1023_mappings() + [
        # SS-4 line 11 now uses the date of incorporation.
        {"question_id": "date_legally_formed", "form_id": "ss-4-v1", "field_name": "field17"},
    ])


def downgrade() -> None:
    raise RuntimeError("Cannot restore removed leadership and start-date answers.")
