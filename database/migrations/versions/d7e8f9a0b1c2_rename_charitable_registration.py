from alembic import op
import sqlalchemy as sa

revision = "d7e8f9a0b1c2"
down_revision = "b4c5d6e7f8a9"
branch_labels = None
depends_on = None


def upgrade():
    op.execute(sa.text("UPDATE forms SET name = 'Ohio Attorney General Charitable Registration (Registration Questions)' WHERE id = 'charitable-registration-v1'"))


def downgrade():
    raise RuntimeError("This migration cannot be reversed.")
