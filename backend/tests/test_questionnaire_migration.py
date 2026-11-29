import os
from pathlib import Path
import sqlite3
import subprocess
import sys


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


def test_retention_upgrade_preserves_project_and_answers(tmp_path: Path) -> None:
    path = tmp_path / "existing.db"
    user_id = "5a59a56f-17fd-48cc-9477-923add72207e"
    project_id = "2600b863-15a5-4273-bd4d-20482fe1f50c"
    migrate(path, "b7a4e0d32c81")
    with sqlite3.connect(path) as db:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute(
            "INSERT INTO users(id,name,email,is_admin) VALUES(?,?,?,0)",
            (user_id, "Owner", "owner@example.com"),
        )
        db.execute(
            "INSERT INTO projects(id,name,owner_id) VALUES(?,?,?)",
            (project_id, "Existing project", user_id),
        )
        db.execute(
            "INSERT INTO project_members(project_id,user_id) VALUES(?,?)",
            (project_id, user_id),
        )
        db.execute(
            "INSERT INTO project_assigned_forms(project_id,form_id) VALUES(?,'532b-v1')",
            (project_id,),
        )
        db.execute(
            "INSERT INTO documents(project_id,form_id,title,status) VALUES(?,'532b-v1','Existing draft','in_progress')",
            (project_id,),
        )
        db.executemany(
            "INSERT INTO project_profile_answers(project_id,question_id,answer) VALUES(?,?,?)",
            [
                (project_id, "date_legally_formed", "2025-05-01"),
                (project_id, "entity_type", "Chuch or church-controlled organization"),
            ],
        )
    migrate(path, "head")
    migrate(path, "head")
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT version_num FROM alembic_version").fetchall() == [("c8b5f1e43d92",)]
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
        assert db.execute(
            "SELECT id, owner_id, last_activity_at IS NOT NULL, deactivated_at, cleanup_action FROM projects"
        ).fetchall() == [(project_id, user_id, 1, None, None)]
        assert db.execute("SELECT project_id, user_id FROM project_members").fetchall() == [(project_id, user_id)]
        assert db.execute("SELECT project_id, title FROM documents").fetchall() == [(project_id, "Existing draft")]
        assert db.execute("SELECT COUNT(*) FROM interview_sessions").fetchone() == (0,)
        assert db.execute(
            "SELECT question_id, answer FROM project_profile_answers WHERE project_id=? ORDER BY question_id",
            (project_id,),
        ).fetchall() == [
            ("date_legally_formed", "2025-05-01"),
            ("entity_type", "Church or church-controlled organization"),
        ]
        assert db.execute(
            "SELECT form_id FROM project_assigned_forms WHERE project_id=? AND form_id='532b-v1'",
            (project_id,),
        ).fetchall() == [("532b-v1",)]
        assert db.execute(
            "SELECT must_reset_password, is_disabled, token_version FROM users WHERE id=?",
            (user_id,),
        ).fetchone() == (0, 0, 0)


def test_fresh_baseline_contains_questionnaire_without_demo_projects(tmp_path: Path) -> None:
    path = tmp_path / "fresh.db"
    migrate(path, "b7a4e0d32c81")
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT version_num FROM alembic_version").fetchall() == [("b7a4e0d32c81",)]
        assert db.execute("SELECT count(*) FROM projects").fetchone() == (0,)
        assert db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name IN ('needed_documents','interview_sessions')"
        ).fetchall() == []
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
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
            "SELECT is_default, is_enabled FROM forms WHERE code='bylaws'"
        ).fetchall() == [(0, 0)]
        order = [row[0] for row in db.execute(
            "SELECT id FROM user_profile_questions WHERE section='User Profile' ORDER BY sort_order"
        )]
        assert order.index("trade_names") < order.index("principal_officer_heading")
        assert order.index("director_4_zip_code") < order.index("has_related_entity") < order.index("date_legally_formed")
