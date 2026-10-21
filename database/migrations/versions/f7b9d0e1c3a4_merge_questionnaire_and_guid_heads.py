from typing import Sequence, Union


revision: str = "f7b9d0e1c3a4"
down_revision: Union[str, Sequence[str], None] = ("e8c7a619f042", "d8e3b7f1a259")
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
