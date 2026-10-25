from alembic import op
import sqlalchemy as sa

revision = "c6d7e8f9a0b1"
down_revision = "f7b9d0e1c3a4"
branch_labels = None
depends_on = None


def upgrade():
    op.execute(sa.text("UPDATE forms SET name = 'Ohio Attorney General Charitable Registration (Registration Questions)' WHERE id = 'charitable-registration-v1'"))


def downgrade():
    raise RuntimeError("This migration cannot be reversed.")
