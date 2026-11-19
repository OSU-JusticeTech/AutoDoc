import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from uuid import UUID

import pytest


DATABASE_DIR = Path(__file__).resolve().parents[2] / "database"


def migrate(path: Path, revision: str) -> None:
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", revision],
        cwd=DATABASE_DIR,
        env={**os.environ, "DATABASE_URL": f"sqlite:///{path.as_posix()}"},
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize(
    ("starting_revision", "existing_id"),
    [
        ("e8c7a619f042", 1),
        ("d8e3b7f1a259", "2600b863-15a5-4273-bd4d-20482fe1f50c"),
    ],
)
def test_questionnaire_migration_preserves_project_and_answers(
    tmp_path: Path,
    starting_revision: str,
    existing_id: int | str,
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
        assert db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='needed_documents'"
        ).fetchall() == []
        assert db.execute("SELECT project_id FROM documents").fetchall() == [(project_id,)]
        assert db.execute("SELECT title FROM documents").fetchall() == [("Existing draft",)]
        assert db.execute(
            "SELECT project_id, answer FROM project_profile_answers WHERE question_id='existing'"
        ).fetchall() == [(project_id, "Keep me")]
        assert db.execute(
            "SELECT form_id FROM project_assigned_forms WHERE project_id=? AND form_id='532b-v1'",
            (project_id,),
        ).fetchall() == [("532b-v1",)]
        assert db.execute(
            "SELECT must_reset_password, is_disabled, token_version FROM users WHERE id=?",
            (user_id,),
        ).fetchone() == (0, 0, 0)


def test_migration_refuses_to_discard_legacy_documents(tmp_path: Path) -> None:
    path = tmp_path / "legacy.db"
    migrate(path, "a1c5f082d946")
    with sqlite3.connect(path) as db:
        db.execute(
            "INSERT INTO users(id,name,email,is_admin) VALUES('owner','Owner','owner@example.com',0)"
        )
        db.execute(
            "INSERT INTO needed_documents(id,user_id,template_name,status) "
            "VALUES(1,'owner','template','pending')"
        )
    with pytest.raises(AssertionError):
        migrate(path, "b2d6f193e057")
    with sqlite3.connect(path) as db:
        assert db.execute(
            "SELECT id,user_id,template_name,status FROM needed_documents"
        ).fetchall() == [(1, "owner", "template", "pending")]
        assert db.execute("SELECT version_num FROM alembic_version").fetchall() == [("a1c5f082d946",)]


def test_law_team_revisions_restructure_leadership(tmp_path: Path) -> None:
    path = tmp_path / "leadership.db"
    migrate(path, "6c7d8e9f0a12")
    with sqlite3.connect(path) as db:
        db.execute("INSERT INTO users(id,name,email,is_admin) VALUES('owner','Owner','owner@example.com',0)")
        db.execute("INSERT INTO projects(id,name,owner_id) VALUES('project','Existing project','owner')")
        db.execute(
            "INSERT INTO project_profile_answers(project_id,question_id,answer) "
            "SELECT 'project', id, NULL FROM user_profile_questions WHERE is_enabled = 1"
        )
    migrate(path, "head")
    with sqlite3.connect(path) as db:
        assert db.execute(
            "SELECT count(*) FROM user_profile_questions WHERE id IN "
            "('principal_officer_name','director_5_name','business_started_or_acquired_date')"
        ).fetchone() == (0,)
        fields = dict(db.execute(
            "SELECT field_name, question_id FROM user_profile_question_fields WHERE form_id='1023-v1'"
        ).fetchall())
        assert fields["field14"] == "principal_officer_first_name"
        assert fields["field20"] == "principal_officer_zip_code"
        assert fields["field21"] == "director_1_first_name"
        assert fields["field48"] == "director_4_zip_code"
        assert db.execute(
            "SELECT question_id FROM user_profile_question_fields WHERE form_id='ss-4-v1' AND field_name='field17'"
        ).fetchall() == [("date_legally_formed",)]
        assert db.execute(
            "SELECT count(*) FROM project_profile_answers WHERE project_id='project' AND question_id='has_related_entity'"
        ).fetchone() == (1,)
        order = [row[0] for row in db.execute(
            "SELECT id FROM user_profile_questions WHERE section='User Profile' ORDER BY sort_order"
        )]
        assert order.index("trade_names") < order.index("principal_officer_heading")
        assert order.index("director_4_zip_code") < order.index("has_related_entity") < order.index("date_legally_formed")
