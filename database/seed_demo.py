import json
import sys
from datetime import date
from pathlib import Path
from typing import Any

from database import SessionLocal
from models import (
    Form,
    Project,
    ProjectAssignedForm,
    ProjectProfileAnswer,
    User,
    UserProfileQuestion,
)

PROJECT_NAME = "Students for Literacy"
LEGACY_PROJECT_NAME = "Example Project"
DEVELOPMENT_USER_EMAIL = "development@autodoc.invalid"


def load_demo_answers() -> tuple[str, dict[str, Any], Any]:
    path = Path(__file__).with_name("demo_profile_answers.json")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise ValueError(f"Demo answer file not found: {path}") from error
    except json.JSONDecodeError as error:
        raise ValueError(f"Demo answer file is not valid JSON: {error}") from error

    if not isinstance(payload, dict):
        raise ValueError("Demo answer file must contain an object")
    project_name = payload.get("project_name")
    answers = payload.get("answers")
    if not isinstance(project_name, str) or not project_name.strip():
        raise ValueError("Demo answer file must contain a non-empty project_name")
    if not isinstance(answers, dict) or not all(isinstance(key, str) for key in answers):
        raise ValueError("Demo answer file must contain an answers object keyed by question ID")
    return project_name.strip(), answers, payload.get("unmapped_fields")


def normalize_answer(question: UserProfileQuestion, value: Any) -> str | None:
    if value is None:
        return None
    if question.question_type in {"text", "textarea"}:
        if not isinstance(value, str):
            raise ValueError(f"Answer for {question.id} must be text")
        return value.strip() or None
    if question.question_type == "date":
        if not isinstance(value, str):
            raise ValueError(f"Answer for {question.id} must be a YYYY-MM-DD date")
        try:
            return date.fromisoformat(value).isoformat()
        except ValueError as error:
            raise ValueError(f"Answer for {question.id} must be a YYYY-MM-DD date") from error
    if question.question_type == "checkbox":
        if not isinstance(value, bool):
            raise ValueError(f"Answer for {question.id} must be true or false")
        return "true" if value else "false"
    if question.question_type == "select":
        if not isinstance(value, str) or value not in (question.choices or []):
            raise ValueError(f"Answer for {question.id} must be one of its configured choices")
        return value
    if question.question_type == "multiselect":
        if not isinstance(value, list) or any(not isinstance(option, str) for option in value):
            raise ValueError(f"Answer for {question.id} must be an array of configured choices")
        if len(value) != len(set(value)) or any(option not in (question.choices or []) for option in value):
            raise ValueError(f"Answer for {question.id} must use distinct configured choices")
        if not value:
            return None
        return json.dumps([option for option in question.choices if option in value], separators=(",", ":"))
    raise ValueError(f"Question {question.id} has unsupported type {question.question_type!r}")


def validated_answers(db: Any, answers: dict[str, Any]) -> dict[str, str | None]:
    questions = db.query(UserProfileQuestion).filter(UserProfileQuestion.id.in_(answers)).all() if answers else []
    questions_by_id = {question.id: question for question in questions}
    unknown_ids = sorted(set(answers) - set(questions_by_id))
    if unknown_ids:
        raise ValueError(f"Demo answer file contains unknown question IDs: {', '.join(unknown_ids)}")
    return {question_id: normalize_answer(questions_by_id[question_id], answers[question_id]) for question_id in sorted(answers)}


def manual_data_count(unmapped_fields: Any) -> int:
    if unmapped_fields is None:
        return 0
    if isinstance(unmapped_fields, dict):
        return len(unmapped_fields)
    if isinstance(unmapped_fields, list):
        return len(unmapped_fields)
    raise ValueError("unmapped_fields must be an object or array when provided")


def seed_demo() -> None:
    project_name, raw_answers, unmapped_fields = load_demo_answers()
    if project_name != PROJECT_NAME:
        raise ValueError(f"Demo project_name must be {PROJECT_NAME!r}")

    db = SessionLocal()
    try:
        answers = validated_answers(db, raw_answers)
        unmapped_count = manual_data_count(unmapped_fields)
        development_user = db.query(User).filter(User.email == DEVELOPMENT_USER_EMAIL).one_or_none()
        if development_user is None:
            development_user = User(name="Development workspace", email=DEVELOPMENT_USER_EMAIL)
            db.add(development_user)
            db.flush()

        project = (
            db.query(Project)
            .filter(Project.owner_id == development_user.id, Project.name == PROJECT_NAME)
            .one_or_none()
        )
        created_project = False
        renamed_project = False
        if project is None:
            project = (
                db.query(Project)
                .filter(Project.owner_id == development_user.id, Project.name == LEGACY_PROJECT_NAME)
                .one_or_none()
            )
            if project is None:
                project = Project(name=PROJECT_NAME, owner_id=development_user.id, members=[development_user])
                db.add(project)
                db.flush()
                created_project = True
            else:
                project.name = PROJECT_NAME
                renamed_project = True

        if development_user not in project.members:
            project.members.append(development_user)

        enabled_questions = db.query(UserProfileQuestion).filter(UserProfileQuestion.is_enabled.is_(True)).all()
        existing_answers = {
            answer.question_id: answer
            for answer in db.query(ProjectProfileAnswer).filter(ProjectProfileAnswer.project_id == project.id).all()
        }
        added_questions = 0
        for question in enabled_questions:
            if question.id not in existing_answers:
                answer = ProjectProfileAnswer(project_id=project.id, question_id=question.id, answer=None)
                existing_answers[question.id] = answer
                db.add(answer)
                added_questions += 1
        updated_answers = 0
        for question_id, answer in answers.items():
            existing = existing_answers.get(question_id)
            if existing is None:
                db.add(ProjectProfileAnswer(project_id=project.id, question_id=question_id, answer=answer))
            else:
                existing.answer = answer
            updated_answers += 1

        assigned_form_ids = {
            form_id
            for (form_id,) in db.query(ProjectAssignedForm.form_id)
            .filter(ProjectAssignedForm.project_id == project.id)
            .all()
        }
        default_forms = db.query(Form).filter(Form.is_default.is_(True)).all()
        added_forms = 0
        for form in default_forms:
            if form.id not in assigned_form_ids:
                db.add(ProjectAssignedForm(project_id=project.id, form_id=form.id))
                added_forms += 1

        db.commit()
        status = "created" if created_project else "renamed" if renamed_project else "reused"
        print(f"Demo project {status}; {added_forms} default forms assigned; {added_questions} enabled questions assigned; {updated_answers} supplied answers restored.")
        if unmapped_count:
            print(f"{unmapped_count} supplied data item(s) require manual entry because they are not represented by profile questions.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    try:
        seed_demo()
    except ValueError as error:
        print(f"Demo seed failed: {error}", file=sys.stderr)
        raise SystemExit(1)
