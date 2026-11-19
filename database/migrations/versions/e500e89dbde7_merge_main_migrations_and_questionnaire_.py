"""merge main migrations and questionnaire help text

Revision ID: e500e89dbde7
Revises: 8e9f0a1b2c34, 93ecd898c8e7
Create Date: 2026-11-17 23:18:57.665896

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e500e89dbde7'
down_revision: Union[str, Sequence[str], None] = ('8e9f0a1b2c34', '93ecd898c8e7')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
