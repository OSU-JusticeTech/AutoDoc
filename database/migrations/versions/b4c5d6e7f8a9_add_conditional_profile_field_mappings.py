from alembic import op
import sqlalchemy as sa


revision = "b4c5d6e7f8a9"
down_revision = "a2b3c4d5e6f7"
branch_labels = None
depends_on = None


EXISTING_MAPPING_CONDITIONS = (
    ("principal_city", "field14", {"mailing_same_as_principal": "No"}),
    ("principal_county", "field15", {"mailing_same_as_principal": "No"}),
    (
        "statutory_agent_attention",
        "field3",
        {"return_documents_recipient_type": "Return to statutory agent"},
    ),
    (
        "recipient_name",
        "field1",
        {"return_documents_recipient_type": "Return to another recipient"},
    ),
    (
        "recipient_email",
        "field2",
        {"return_documents_recipient_type": "Return to another recipient"},
    ),
    (
        "recipient_street_address",
        "field4",
        {"return_documents_recipient_type": "Return to another recipient"},
    ),
    (
        "recipient_city",
        "field5",
        {"return_documents_recipient_type": "Return to another recipient"},
    ),
    (
        "recipient_zip_code",
        "field6",
        {"return_documents_recipient_type": "Return to another recipient"},
    ),
    (
        "recipient_phone",
        "field8",
        {"return_documents_recipient_type": "Return to another recipient"},
    ),
)


ALTERNATIVE_MAPPINGS = (
    ("common_address_city", "field14", {"mailing_same_as_principal": "Yes"}),
    ("common_address_county", "field15", {"mailing_same_as_principal": "Yes"}),
    (
        "statutory_agent_name",
        "field1",
        {"return_documents_recipient_type": "Return to statutory agent"},
    ),
    (
        "statutory_agent_email",
        "field2",
        {"return_documents_recipient_type": "Return to statutory agent"},
    ),
    (
        "statutory_agent_address",
        "field4",
        {"return_documents_recipient_type": "Return to statutory agent"},
    ),
    (
        "statutory_agent_city",
        "field5",
        {"return_documents_recipient_type": "Return to statutory agent"},
    ),
    (
        "statutory_agent_zip_code",
        "field6",
        {"return_documents_recipient_type": "Return to statutory agent"},
    ),
    (
        "statutory_agent_phone_number",
        "field8",
        {"return_documents_recipient_type": "Return to statutory agent"},
    ),
)


def upgrade() -> None:
    with op.batch_alter_table("user_profile_question_fields", recreate="always") as batch:
        batch.add_column(sa.Column("applies_when", sa.JSON(), nullable=True))
        batch.drop_constraint(
            "uq_user_profile_question_fields_form_field", type_="unique"
        )
        batch.create_unique_constraint(
            "uq_user_profile_question_fields_form_field",
            ["form_id", "field_name", "question_id"],
        )

    bind = op.get_bind()
    metadata = sa.MetaData()
    mappings = sa.Table("user_profile_question_fields", metadata, autoload_with=bind)
    for question_id, field_name, applies_when in EXISTING_MAPPING_CONDITIONS:
        result = bind.execute(
            mappings.update()
            .where(mappings.c.form_id == "532b-v1")
            .where(mappings.c.question_id == question_id)
            .where(mappings.c.field_name == field_name)
            .values(applies_when=applies_when)
        )
        if result.rowcount != 1:
            raise RuntimeError(
                "Missing expected conditional profile mapping: "
                f"532b-v1/{field_name}/{question_id}"
            )

    bind.execute(
        mappings.insert(),
        [
            {
                "question_id": question_id,
                "form_id": "532b-v1",
                "field_name": field_name,
                "applies_when": applies_when,
            }
            for question_id, field_name, applies_when in ALTERNATIVE_MAPPINGS
        ],
    )


def downgrade() -> None:
    raise RuntimeError("Cannot remove conditional profile field mappings.")
