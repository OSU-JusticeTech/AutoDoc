from alembic import op
import sqlalchemy as sa


revision = "3a4b5c6d7e8f"
down_revision = "3c4d5e6f7a8b"
branch_labels = None
depends_on = None


INTERVIEW_PATHS = {
    "532b-v1": "docassemble.autodoc:data/questions/532b-v1.yml",
    "ss-4-v1": "docassemble.autodoc:data/questions/SS-4-v1.yml",
    "1023-v1": "docassemble.autodoc:data/questions/1023-ez-v1.yml",
    "charitable-registration-account-v1": "docassemble.autodoc:data/questions/charitable-registration-account-v1.yml",
    "charitable-registration-v1": "docassemble.autodoc:data/questions/charitable-registration-v1.yml",
}


def upgrade() -> None:
    forms = sa.table("forms", sa.column("id", sa.String()), sa.column("interview_path", sa.String()))
    for form_id, interview_path in INTERVIEW_PATHS.items():
        op.get_bind().execute(
            forms.update().where(forms.c.id == form_id).values(interview_path=interview_path)
        )


def downgrade() -> None:
    raise RuntimeError("Cannot restore removed user-specific Playground interview paths safely.")
