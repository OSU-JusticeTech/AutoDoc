from alembic import op
import sqlalchemy as sa


revision = "a6f3d9c21b70"
down_revision = ("92063478e52a", "e500e89dbde7")
branch_labels = None
depends_on = None


AGENT_HELP = (
    "The statutory agent is the person or business who receives legal notices on behalf of the organization. "
    "If the statutory agent is a person, that person must be an Ohio resident. "
    "If the statutory agent is a business entity, that business entity must have an Ohio business address. "
    "Note that this information will be public record when Form 532B is filed."
)
NTEE_HELP = (
    "An NTEE (National Taxonomy of Exempt Entities) code is a three-digit code that generally summarizes "
    "an organization’s purpose. Refer to the list of NTEE codes starting on page 23 of the Form 1023-EZ "
    "instructions: https://www.irs.gov/pub/irs-pdf/i1023ez.pdf."
)
EMPLOYEE_QUESTIONS = (
    "will_have_employees",
    "agricultural_employee_count",
    "household_employee_count",
    "other_employee_count",
    "files_form_944_annually",
    "first_wages_or_annuities_paid_date",
)


def upgrade() -> None:
    questions = sa.table(
        "user_profile_questions",
        sa.column("id", sa.String()),
        sa.column("help_text", sa.Text()),
        sa.column("subsection", sa.String()),
    )
    help_text = {
        "statutory_agent_name": AGENT_HELP,
        "statutory_agent_address": "",
        "statutory_agent_city": "",
        "statutory_agent_zip_code": "",
        "entity_type": "",
        "purpose_classification": NTEE_HELP,
    }
    for question_id, text in help_text.items():
        op.execute(questions.update().where(questions.c.id == question_id).values(help_text=text))
    op.execute(
        questions.update().where(questions.c.id.in_(EMPLOYEE_QUESTIONS)).values(subsection="Employees")
    )


def downgrade() -> None:
    raise RuntimeError("Cannot undo the reviewed questionnaire revisions.")
