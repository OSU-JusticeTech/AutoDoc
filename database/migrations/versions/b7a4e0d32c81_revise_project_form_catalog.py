from alembic import op
import sqlalchemy as sa


revision = "b7a4e0d32c81"
down_revision = "a6f3d9c21b70"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("forms", sa.Column("is_enabled", sa.Boolean(), nullable=False, server_default=sa.true()))
    forms = sa.table(
        "forms",
        sa.column("id", sa.String()),
        sa.column("code", sa.String()),
        sa.column("name", sa.String()),
        sa.column("is_default", sa.Boolean()),
        sa.column("is_enabled", sa.Boolean()),
        sa.column("priority", sa.Integer()),
    )
    op.execute(forms.update().where(forms.c.id == "1023-v1").values(
        name="IRS Streamlined Application for Recognition of Exemption Under Section 501(c)(3) (Form 1023-EZ)"
    ))
    op.execute(forms.update().where(forms.c.code == "bylaws").values(is_default=False, is_enabled=False))
    op.execute(forms.update().where(forms.c.id == "charitable-registration-account-v1").values(priority=3))
    op.execute(forms.update().where(forms.c.id == "charitable-registration-v1").values(priority=4))


def downgrade() -> None:
    forms = sa.table(
        "forms",
        sa.column("id", sa.String()),
        sa.column("name", sa.String()),
        sa.column("is_default", sa.Boolean()),
        sa.column("priority", sa.Integer()),
    )
    op.execute(forms.update().where(forms.c.id == "1023-v1").values(
        name="IRS Application for Recognition of Exemption (Form 1023 or Form 1023-EZ)"
    ))
    op.execute(forms.update().where(forms.c.id == "bylaws-v1").values(is_default=True))
    op.execute(forms.update().where(forms.c.id == "charitable-registration-v1").values(priority=3))
    op.execute(forms.update().where(forms.c.id == "charitable-registration-account-v1").values(priority=4))
    op.drop_column("forms", "is_enabled")
