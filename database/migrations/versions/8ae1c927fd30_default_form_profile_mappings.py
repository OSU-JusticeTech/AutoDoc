import json
from pathlib import Path

from alembic import op
import sqlalchemy as sa


revision = "8ae1c927fd30"
down_revision = "a0b1c2d3e4f5"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("user_profile_question_fields", sa.Column("value_map", sa.JSON(), nullable=True))
    op.add_column("user_profile_question_fields", sa.Column("answer_template", sa.String(), nullable=True))

    path = Path(__file__).resolve().parents[2] / "profile_field_mappings_v2.json"
    rows = json.loads(path.read_text(encoding="utf-8"))["mappings"]
    bind = op.get_bind()
    mappings = sa.Table("user_profile_question_fields", sa.MetaData(), autoload_with=bind)
    form_ids = sorted({row["form_id"] for row in rows})
    bind.execute(mappings.delete().where(mappings.c.form_id.in_(form_ids)))
    for row in rows:
        bind.execute(mappings.insert().values(**row))


def downgrade() -> None:
    raise RuntimeError("Cannot remove the finalized questionnaire mappings.")
