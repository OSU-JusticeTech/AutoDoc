import sqlalchemy as sa
from alembic import op


revision = "7d8e9f0a1b23"
down_revision = "6c7d8e9f0a12"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("documents") as batch_op:
        batch_op.add_column(sa.Column("locked_by", sa.String(), nullable=True))
        batch_op.add_column(sa.Column("lock_expires_at", sa.DateTime(), nullable=True))
        batch_op.create_foreign_key("fk_documents_locked_by_users", "users", ["locked_by"], ["id"])


def downgrade() -> None:
    with op.batch_alter_table("documents") as batch_op:
        batch_op.drop_constraint("fk_documents_locked_by_users", type_="foreignkey")
        batch_op.drop_column("lock_expires_at")
        batch_op.drop_column("locked_by")
