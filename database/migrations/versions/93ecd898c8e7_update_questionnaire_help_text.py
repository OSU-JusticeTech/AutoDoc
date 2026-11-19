"""Update questionnaire help text.

Revision ID: 93ecd898c8e7
Revises: 6c7d8e9f0a12
"""

from alembic import op
import sqlalchemy as sa

revision = "93ecd898c8e7"
down_revision = "6c7d8e9f0a12"
branch_labels = None
depends_on = None


# question_id: (original help text, updated help text)
HELP_TEXT_CHANGES = {
    'entity_type': (
        '',
        'An NTEE (National Taxonomy of Exempt Entities) code is a three-digit code that generally summarizes an organization’s purpose. Refer to the list of NTEE codes starting on page 23 of the Form 1023-EZ instructions: https://www.irs.gov/pub/irs-pdf/i1023ez.pdf.',
    ),
    'entity_type_other': (
        '',
        'E.g., 501(c)(3) public charity.',
    ),
    'financial_transactions_with_insiders': (
        '',
        'E.g., will the organization rent office space owned by one of the officers?',
    ),
    'fiscal_year_end_month': (
        '',
        'An organization may use a standard calendar year, which ends on the last day of December, or a custom fiscal year, which ends on the last day of another month besides December. When determining which option to use, organizations should consider how the tax/fiscal year affects filing deadlines. Filings are generally due on the 15th day of the fifth month following the end of the tax year.',
    ),
    'statutory_agent_name': (
        'The statutory agent is the person or business who receives legal notices on behalf of the organization. If the statutory agent is a person, that person must be an Ohio resident. If the statutory agent is a business entity, that business entity must have an Ohio business address. Note that this information will be public record when Form 532B is filed.',
        'Who is the statutory agent for Form 532B?\n\nThe statutory agent is the person or business entity designated to receive any process, notice, or demand on behalf of the organization.\n\nIf the statutory agent is a person, that person must be an Ohio resident. If the statutory agent is a business entity, that business entity must have an Ohio business address.',
    ),
    'will_have_employees': (
        '',
        'This does not include contractors.',
    ),
}


def _apply_help_text(index: int) -> None:
    connection = op.get_bind()
    statement = sa.text(
        "UPDATE user_profile_questions "
        "SET help_text = :help_text WHERE id = :question_id"
    )
    for question_id, values in HELP_TEXT_CHANGES.items():
        connection.execute(
            statement,
            {"question_id": question_id, "help_text": values[index]},
        )


def upgrade() -> None:
    _apply_help_text(1)


def downgrade() -> None:
    _apply_help_text(0)
