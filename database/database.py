import os
from sqlite3 import Connection

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

# Absolute default so the backend (run from backend/) and alembic/seed (run
# from database/) hit the same file.
database_folder = os.path.dirname(os.path.abspath(__file__))
default_database_path = os.path.join(database_folder, "autodoc.db")
DATABASE_URL = os.environ.get("DATABASE_URL", f"sqlite:///{default_database_path}")

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False, "timeout": 120})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


@event.listens_for(engine, "connect")
def enable_foreign_keys(connection: Connection, connection_record: object) -> None:
    cursor = connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()
