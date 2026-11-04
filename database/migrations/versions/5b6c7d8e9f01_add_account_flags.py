import sqlalchemy as sa
from alembic import op

revision = "5b6c7d8e9f01"
down_revision = "3a4b5c6d7e8f"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("users") as batch:
        batch.add_column(sa.Column("must_reset_password", sa.Boolean(),
                         nullable=False, server_default=sa.false()))
        batch.add_column(sa.Column("is_disabled", sa.Boolean(),
                         nullable=False, server_default=sa.false()))


def downgrade():
    with op.batch_alter_table("users") as batch:
        batch.drop_column("is_disabled")
        batch.drop_column("must_reset_password")
        