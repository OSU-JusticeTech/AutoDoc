
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from uuid import UUID

import pytest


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


@pytest.mark.parametrize(
    ("starting_revision", "existing_id", "expected_assignment_count"),
    [
        ("e8c7a619f042", 1, 1),
        ("d8e3b7f1a259", "2600b863-15a5-4273-bd4d-20482fe1f50c", 8),
    ],
)
def test_questionnaire_migration_preserves_project_and_answers(
    tmp_path: Path,
    starting_revision: str,
    existing_id: int | str,
    expected_assignment_count: int,
) -> None:
    path = tmp_path / f"{starting_revision}.db"
    migrate(path, starting_revision)
    with sqlite3.connect(path) as db:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute(
            "INSERT INTO users(id,name,email,is_admin) VALUES(?,?,?,0)",
            (existing_id, "Owner", "owner@example.com"),
        )
        db.execute(
            "INSERT INTO projects(id,name,owner_id) VALUES(?,?,?)",
            (existing_id, "Existing project", existing_id),
        )
        db.execute(
            "INSERT INTO project_members(project_id,user_id) VALUES(?,?)",
            (existing_id, existing_id),
        )
        db.execute(
            "INSERT INTO needed_documents(id,user_id,template_name,status) VALUES(1,?,'template','pending')",
            (existing_id,),
        )
        db.execute(
            "INSERT INTO project_assigned_forms(project_id,form_id) VALUES(?,'532b-v1')",
            (existing_id,),
        )
        db.execute(
            "INSERT INTO documents(project_id,form_id,title,answers,status) VALUES(?,'532b-v1','Existing draft','{}','in_progress')",
            (existing_id,),
        )
        db.execute(
            "INSERT INTO user_profile_questions(id,question,question_type,is_enabled) VALUES('existing','Existing question','text',1)"
        )
        db.execute(
            "INSERT INTO project_profile_answers(project_id,question_id,answer) VALUES(?,'existing','Keep me')",
            (existing_id,),
        )
    migrate(path, "head")
    migrate(path, "head")
    with sqlite3.connect(path) as db:
        user_id, project_id = db.execute(
            "SELECT users.id, projects.id FROM users "
            "JOIN projects ON projects.owner_id = users.id "
            "WHERE users.email = 'owner@example.com'"
        ).fetchone()
        assert UUID(user_id).version == 4
        assert UUID(project_id).version == 4
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
        assert db.execute("SELECT owner_id FROM projects").fetchall() == [(user_id,)]
        assert db.execute("SELECT user_id FROM project_members").fetchall() == [(user_id,)]
        assert db.execute("SELECT project_id FROM project_members").fetchall() == [(project_id,)]
        assert db.execute("SELECT user_id FROM needed_documents").fetchall() == [(user_id,)]
        assert db.execute("SELECT project_id FROM documents").fetchall() == [(project_id,)]
        assert db.execute("SELECT title FROM documents").fetchall() == [("Existing draft",)]
        assert db.execute(
            "SELECT project_id FROM project_profile_answers"
        ).fetchall() == [(project_id,)]
        assert db.execute("SELECT answer FROM project_profile_answers").fetchall() == [("Keep me",)]
        assert db.execute(
            "SELECT question_type FROM user_profile_questions WHERE id='date_legally_formed'"
        ).fetchone() == ("date",)
        assert db.execute(
            "SELECT choices FROM user_profile_questions WHERE id='has_ein'"
        ).fetchone() == ('["Yes", "No"]',)
        assert db.execute(
            "SELECT interview_path FROM forms WHERE id='ss-4-v1'"
        ).fetchone() == (None,)
        assert db.execute(
            "SELECT COUNT(*) FROM project_assigned_forms WHERE project_id=?", (project_id,)
        ).fetchone() == (expected_assignment_count,)
        assert db.execute("SELECT COUNT(*) FROM user_profile_questions").fetchone() == (61,)
