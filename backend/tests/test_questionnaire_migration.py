
import os
from pathlib import Path
import sqlite3
import subprocess
import sys


DATABASE_DIR = Path(__file__).resolve().parents[2] / "database"


def migrate(path: Path, revision: str) -> None:
    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", revision],
        cwd=DATABASE_DIR,
        env={**os.environ, "DATABASE_URL": f"sqlite:///{path.as_posix()}"},
        check=True,
        capture_output=True,
        text=True,
    )


def test_questionnaire_migration_preserves_project_and_answers(tmp_path: Path) -> None:
    path = tmp_path / "questionnaire.db"
    migrate(path, "a7d2e5c91b43")
    with sqlite3.connect(path) as db:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("INSERT INTO users(id,name,email,is_admin) VALUES(1,'Owner','owner@example.com',0)")
        db.execute("INSERT INTO projects(id,name,owner_id) VALUES(1,'Existing project',1)")
        db.execute("INSERT INTO project_members(project_id,user_id) VALUES(1,1)")
        db.execute("INSERT INTO project_assigned_forms(project_id,form_id) VALUES(1,'532b-v1')")
        db.execute("INSERT INTO documents(project_id,form_id,title,answers,status) VALUES(1,'532b-v1','Existing draft','{}','in_progress')")
        db.execute("INSERT INTO user_profile_questions(id,question,question_type,is_enabled) VALUES('existing','Existing question','text',1)")
        db.execute("INSERT INTO project_profile_answers(project_id,question_id,answer) VALUES(1,'existing','Keep me')")
    migrate(path, "head")
    migrate(path, "head")
    with sqlite3.connect(path) as db:
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
        assert db.execute("SELECT title FROM documents").fetchall() == [("Existing draft",)]
        assert db.execute("SELECT answer FROM project_profile_answers").fetchall() == [("Keep me",)]
        assert db.execute("SELECT question_type FROM user_profile_questions WHERE id='date_legally_formed'").fetchone() == ("date",)
        assert db.execute("SELECT choices FROM user_profile_questions WHERE id='has_ein'").fetchone() == ('["Yes", "No"]',)
        assert db.execute("SELECT interview_path FROM forms WHERE id='ss-4-v1'").fetchone() == (None,)
        assert db.execute("SELECT COUNT(*) FROM project_assigned_forms WHERE project_id=1").fetchone() == (8,)
        assert db.execute("SELECT COUNT(*) FROM user_profile_questions").fetchone() == (61,)
