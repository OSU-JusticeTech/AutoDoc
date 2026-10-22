from datetime import date
from typing import Any

from fastapi import HTTPException
from sqlalchemy.orm import Session

from models import ProjectProfileAnswer, UserProfileQuestion


def normalize_profile_answer(
    question_type: str,
    value: Any,
    choices: list[str] | None = None,
) -> str | None:
    if value is None or (isinstance(value, str) and value.strip() == ""):
        return None
    if question_type == "checkbox":
        if isinstance(value, str):
            return "false" if value.strip().lower() in {"false", "0", "no"} else "true"
        return "true" if value else "false"
    if question_type == "date":
        if isinstance(value, str):
            try:
                return date.fromisoformat(value).isoformat()
            except ValueError:
                pass
        raise HTTPException(status_code=422, detail="Date must be in YYYY-MM-DD format")
    normalized = str(value).strip()
    if question_type == "select" and (choices is None or normalized not in choices):
        raise HTTPException(status_code=422, detail="Answer must be one of the configured choices")
    return normalized


def answer_is_visible(question: UserProfileQuestion, answers: dict[str, str | None]) -> bool:
    if not question.show_when:
        return True
    return all(answers.get(question_id) == value for question_id, value in question.show_when.items())


def project_answer_values(project_id: str, db: Session) -> dict[str, str | None]:
    rows = db.query(ProjectProfileAnswer).filter(ProjectProfileAnswer.project_id == project_id).all()
    return {row.question_id: row.answer for row in rows}
