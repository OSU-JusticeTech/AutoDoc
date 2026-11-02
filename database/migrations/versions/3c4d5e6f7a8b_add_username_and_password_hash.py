from alembic import op
import sqlalchemy as sa


revision = "3c4d5e6f7a8b"
down_revision = "2d781e6fa903"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(sa.Column("username", sa.String(), nullable=True))
        batch_op.add_column(sa.Column("password_hash", sa.String(), nullable=True))
        batch_op.alter_column("email", existing_type=sa.String(), nullable=True)
        batch_op.create_unique_constraint("uq_users_username", ["username"])


def downgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_constraint("uq_users_username", type_="unique")
        batch_op.drop_column("password_hash")
        batch_op.drop_column("username")
        batch_op.alter_column("email", existing_type=sa.String(), nullable=False)
