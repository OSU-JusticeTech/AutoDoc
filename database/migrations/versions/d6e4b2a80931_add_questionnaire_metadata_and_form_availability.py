from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d6e4b2a80931"
down_revision: Union[str, Sequence[str], None] = ("c5f019e732a4", "a7d2e5c91b43")
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _alter_form_interview_path(nullable: bool) -> None:
    bind = op.get_bind()
    foreign_keys_enabled = False
    if bind.dialect.name == "sqlite":
        foreign_keys_enabled = bool(bind.exec_driver_sql("PRAGMA foreign_keys").scalar())
        if foreign_keys_enabled:
            bind.exec_driver_sql("PRAGMA defer_foreign_keys=ON")
            bind.exec_driver_sql("PRAGMA foreign_keys=OFF")

    try:
        with op.batch_alter_table("forms", recreate="always") as batch_op:
            batch_op.alter_column(
                "interview_path",
                existing_type=sa.String(),
                nullable=nullable,
            )
    finally:
        if foreign_keys_enabled:
            bind.exec_driver_sql("PRAGMA foreign_keys=ON")


def _reject_unavailable_forms_on_downgrade() -> None:
    bind = op.get_bind()
    unavailable_forms = bind.execute(
        sa.text("SELECT id FROM forms WHERE interview_path IS NULL ORDER BY id")
    ).scalars().all()
    if unavailable_forms:
        form_ids = ", ".join(unavailable_forms)
        raise RuntimeError(
            "Cannot downgrade while forms have no interview path: " + form_ids
        )


def upgrade() -> None:
    with op.batch_alter_table("user_profile_questions") as batch_op:
        batch_op.add_column(
            sa.Column(
                "section",
                sa.String(),
                nullable=False,
                server_default="Organization Profile",
            )
        )
        batch_op.add_column(
            sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0")
        )
        batch_op.add_column(
            sa.Column("help_text", sa.String(), nullable=False, server_default="")
        )
        batch_op.add_column(sa.Column("show_when", sa.JSON(), nullable=True))

    _alter_form_interview_path(nullable=True)


def downgrade() -> None:
    _reject_unavailable_forms_on_downgrade()
    _alter_form_interview_path(nullable=False)

    with op.batch_alter_table("user_profile_questions") as batch_op:
        batch_op.drop_column("show_when")
        batch_op.drop_column("help_text")
        batch_op.drop_column("sort_order")
        batch_op.drop_column("section")
