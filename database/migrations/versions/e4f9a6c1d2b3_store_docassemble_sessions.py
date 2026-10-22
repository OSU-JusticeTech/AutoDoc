"""store Docassemble sessions on documents

Revision ID: e4f9a6c1d2b3
Revises: c3e7a204f168
"""

from alembic import op
import sqlalchemy as sa


revision = "e4f9a6c1d2b3"
down_revision = "c3e7a204f168"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    metadata = sa.MetaData()
    documents = sa.Table("documents", metadata, autoload_with=bind)
    rows = bind.execute(sa.select(documents.c.id, documents.c.answers)).all()
    populated = [
        document_id
        for document_id, answers in rows
        if answers is not None and answers != {} and answers != "{}"
    ]
    if populated:
        document_ids = ", ".join(str(document_id) for document_id in populated)
        raise RuntimeError(
            "Cannot remove populated document answers; migrate documents first: " + document_ids
        )

    with op.batch_alter_table("documents") as batch:
        batch.add_column(sa.Column("docassemble_session", sa.String(), nullable=True))
        batch.add_column(sa.Column("docassemble_secret", sa.String(), nullable=True))
        batch.add_column(sa.Column("interview_path", sa.String(), nullable=True))
        batch.drop_column("answers")


def downgrade():
    raise RuntimeError("Cannot restore removed document answers.")
