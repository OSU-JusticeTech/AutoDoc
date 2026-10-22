from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b2d6f193e057"
down_revision: Union[str, Sequence[str], None] = "a1c5f082d946"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


_NAMING_CONVENTION = {
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
}


def upgrade() -> None:
    bind = op.get_bind()
    needed_document_rows = bind.execute(
        sa.text("SELECT id FROM needed_documents ORDER BY id LIMIT 10")
    ).scalars().all()
    document_references = bind.execute(
        sa.text(
            "SELECT id, needed_document_id FROM documents "
            "WHERE needed_document_id IS NOT NULL ORDER BY id LIMIT 10"
        )
    ).all()
    if needed_document_rows or document_references:
        problems = []
        if needed_document_rows:
            problems.append(
                "needed_documents contains legacy rows (ids): "
                f"{', '.join(str(row) for row in needed_document_rows)}"
            )
        if document_references:
            problems.append(
                "documents retain legacy needed_document_id references "
                "(document_id, needed_document_id): "
                f"{', '.join(str(tuple(row)) for row in document_references)}"
            )
        raise RuntimeError(
            "Cannot remove legacy needed_documents data. Export or migrate existing data "
            "before upgrading:\n- "
            + "\n- ".join(problems)
        )

    with op.batch_alter_table(
        "documents", recreate="always", naming_convention=_NAMING_CONVENTION
    ) as batch_op:
        batch_op.drop_constraint(
            "fk_documents_needed_document_id_needed_documents", type_="foreignkey"
        )
        batch_op.drop_column("needed_document_id")
    op.drop_table("needed_documents")


def downgrade() -> None:
    raise RuntimeError(
        "Cannot restore needed_documents because removed legacy data cannot be reconstructed."
    )
