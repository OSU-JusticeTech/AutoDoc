from alembic import op
import sqlalchemy as sa


revision = "2d781e6fa903"
down_revision = "8ae1c927fd30"
branch_labels = None
depends_on = None


INTERVIEWS = {
    "ss-4-v1": "docassemble.playground1:SS-4-v1.yml",
    "1023-v1": "docassemble.playground1:1023-ez-v1.yml",
}


def upgrade() -> None:
    forms = sa.table("forms", sa.column("id", sa.String()), sa.column("interview_path", sa.String()))
    for form_id, interview_path in INTERVIEWS.items():
        op.get_bind().execute(forms.update().where(forms.c.id == form_id).values(interview_path=interview_path))


def downgrade() -> None:
    forms = sa.table("forms", sa.column("id", sa.String()), sa.column("interview_path", sa.String()))
    op.get_bind().execute(forms.update().where(forms.c.id.in_(INTERVIEWS)).values(interview_path=None))
