"""add projects, project members, admin flag, project documents

Revision ID: 4b1e7c2a9f30
Revises: 9d4bfd093730
Create Date: 2026-10-01 11:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '4b1e7c2a9f30'
down_revision: Union[str, Sequence[str], None] = '9d4bfd093730'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('users', sa.Column('is_admin', sa.Boolean(), server_default=sa.false(), nullable=False))
    op.create_table('projects',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(), nullable=False),
    sa.Column('owner_id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['owner_id'], ['users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('project_members',
    sa.Column('project_id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['project_id'], ['projects.id'], ),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
    sa.PrimaryKeyConstraint('project_id', 'user_id')
    )
    # batch mode: SQLite can't alter nullability or add a foreign key in place.
    with op.batch_alter_table('documents') as batch_op:
        batch_op.alter_column('needed_document_id', existing_type=sa.Integer(), nullable=True)
        batch_op.alter_column('file_name', existing_type=sa.String(), nullable=True)
        batch_op.alter_column('file_path', existing_type=sa.String(), nullable=True)
        batch_op.add_column(sa.Column('project_id', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('form_id', sa.String(), nullable=True))
        batch_op.add_column(sa.Column('title', sa.String(), nullable=True))
        batch_op.add_column(sa.Column('answers', sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column('status', sa.String(), server_default='in_progress', nullable=False))
        batch_op.add_column(sa.Column('updated_at', sa.DateTime(), nullable=True))
        batch_op.create_foreign_key('fk_documents_project_id', 'projects', ['project_id'], ['id'])


def downgrade() -> None:
    """Downgrade schema."""
    # Documents saved under a project have no file or needed_document, so they
    # can't exist in the old schema.
    op.execute("DELETE FROM documents WHERE needed_document_id IS NULL")
    with op.batch_alter_table('documents') as batch_op:
        batch_op.drop_constraint('fk_documents_project_id', type_='foreignkey')
        batch_op.drop_column('updated_at')
        batch_op.drop_column('status')
        batch_op.drop_column('answers')
        batch_op.drop_column('title')
        batch_op.drop_column('form_id')
        batch_op.drop_column('project_id')
        batch_op.alter_column('file_path', existing_type=sa.String(), nullable=False)
        batch_op.alter_column('file_name', existing_type=sa.String(), nullable=False)
        batch_op.alter_column('needed_document_id', existing_type=sa.Integer(), nullable=False)
    op.drop_table('project_members')
    op.drop_table('projects')
    op.drop_column('users', 'is_admin')
