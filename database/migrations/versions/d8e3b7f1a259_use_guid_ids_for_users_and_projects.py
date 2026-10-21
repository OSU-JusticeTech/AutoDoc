"""use GUID ids for users and projects

Revision ID: d8e3b7f1a259
Revises: a7d2e5c91b43
Create Date: 2026-10-20 12:00:00.000000

"""
from typing import Sequence, Union
from uuid import uuid4

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "d8e3b7f1a259"
down_revision: Union[str, Sequence[str], None] = "a7d2e5c91b43"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# Every column holding a user or project id: (table, columns).
_ID_COLUMNS = [
    ("users", ["id"]),
    ("projects", ["id", "owner_id"]),
    ("project_members", ["project_id", "user_id"]),
    ("needed_documents", ["user_id"]),
    ("documents", ["project_id"]),
    ("project_assigned_forms", ["project_id"]),
    ("project_profile_answers", ["project_id"]),
]

# The id of each parent table, and the columns that point at it.
_REFERENCES = {
    "users": [("projects", "owner_id"), ("project_members", "user_id"), ("needed_documents", "user_id")],
    "projects": [
        ("project_members", "project_id"),
        ("documents", "project_id"),
        ("project_assigned_forms", "project_id"),
        ("project_profile_answers", "project_id"),
    ],
}


def _retype(from_type: sa.types.TypeEngine, to_type: sa.types.TypeEngine) -> None:
    # batch mode: SQLite can't change a column's type in place. The copy casts the values.
    for table, columns in _ID_COLUMNS:
        with op.batch_alter_table(table, recreate="always") as batch_op:
            for column in columns:
                batch_op.alter_column(column, existing_type=from_type, type_=to_type)


def _replace_ids(bind: sa.Connection, parent: str, new_id) -> None:
    """Gives every parent row a new id and repoints the rows that reference it."""
    old_ids = [row[0] for row in bind.execute(sa.text(f"SELECT id FROM {parent} ORDER BY created_at, id"))]
    for old_id in old_ids:
        params = {"old": old_id, "new": new_id()}
        bind.execute(sa.text(f"UPDATE {parent} SET id = :new WHERE id = :old"), params)
        for table, column in _REFERENCES[parent]:
            bind.execute(sa.text(f"UPDATE {table} SET {column} = :new WHERE {column} = :old"), params)


def upgrade() -> None:
    """Existing rows keep their data and get a fresh GUID each."""
    bind = op.get_bind()
    _retype(sa.Integer(), sa.String())
    for parent in _REFERENCES:
        _replace_ids(bind, parent, lambda: str(uuid4()))


def downgrade() -> None:
    """GUIDs can't be restored, so rows are renumbered 1, 2, 3... by creation order."""
    bind = op.get_bind()
    for parent in _REFERENCES:
        counter = iter(range(1, 10**9))
        _replace_ids(bind, parent, lambda: str(next(counter)))
    _retype(sa.String(), sa.Integer())
