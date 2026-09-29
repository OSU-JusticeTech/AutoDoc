import sys
from pathlib import Path

# database/ is a sibling folder of flat modules, not an installed package.
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "database"))

from database import SessionLocal  # noqa: E402
import models  # noqa: E402,F401


def get_db():
    with SessionLocal() as db:
        yield db
