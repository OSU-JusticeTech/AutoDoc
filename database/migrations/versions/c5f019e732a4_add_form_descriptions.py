"""add descriptions to versioned forms

Revision ID: c5f019e732a4
Revises: b759e70b1e95
Create Date: 2026-10-08
"""

from alembic import op
import sqlalchemy as sa

revision = "c5f019e732a4"
down_revision = "b759e70b1e95"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "forms",
        sa.Column("description", sa.String(), nullable=False, server_default=""),
    )

    descriptions = [
        {
            "id": "532b-v1",
            "description": (
                "Form 532B, Initial Articles of Incorporation, is the filing used to legally "
                "create a nonprofit corporation in Ohio. It is filed with the Ohio Secretary "
                "of State and requires basic organizational information, including the "
                "nonprofit’s name, Ohio principal office location, purpose, and incorporator "
                "signature. Because the state purpose defines the purposes for which the "
                "corporation may legally operate and can affect eligibility for federal-tax "
                "exempt status, the purpose provision should be drafted carefully. The "
                "Articles may also include information about initial directors or members, "
                "membership qualifications, governance provisions, dissolution of assets, "
                "and other provisions permitted under Ohio nonprofit law."
            ),
        },
        {
            "id": "mock-v1",
            "description": "Demonstration interview for testing. This is not a legal filing form.",
        },
    ]
    connection = op.get_bind()
    for form in descriptions:
        connection.execute(
            sa.text("UPDATE forms SET description = :description WHERE id = :id"),
            form,
        )


def downgrade() -> None:
    with op.batch_alter_table("forms") as batch_op:
        batch_op.drop_column("description")
