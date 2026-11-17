from alembic import op
import sqlalchemy as sa


revision = "8e9f0a1b2c34"
down_revision = "7d8e9f0a1b23"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("forms", sa.Column("priority", sa.Integer(), nullable=False, server_default="1000"))
    forms = sa.table("forms", sa.column("id", sa.String()), sa.column("priority", sa.Integer()))
    form_ids = (
        "532b-v1",
        "ss-4-v1",
        "1023-v1",
        "charitable-registration-v1",
        "charitable-registration-account-v1",
        "bylaws-v1",
    )
    for priority, form_id in enumerate(form_ids):
        op.execute(forms.update().where(forms.c.id == form_id).values(priority=priority))


def downgrade() -> None:
    op.drop_column("forms", "priority")
