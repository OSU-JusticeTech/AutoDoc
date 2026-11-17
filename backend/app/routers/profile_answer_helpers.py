import json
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
    """Turn a submitted value into the text stored for its question type: checkboxes
    as "true"/"false", dates as YYYY-MM-DD, multiselect as a JSON list in choice
    order. Empty means clear (None). 422 if it doesn't fit the type or choices."""
    if value is None or (
        isinstance(value, str) and value.strip() == "" and question_type != "multiselect"
    ):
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

    if question_type == "multiselect":
        if not isinstance(value, list) or any(not isinstance(option, str) for option in value):
            raise HTTPException(status_code=422, detail="Multiselect answer must be an array of choices")
        if len(value) != len(set(value)):
            raise HTTPException(status_code=422, detail="Multiselect answer cannot contain duplicate choices")
        if choices is None or any(option not in choices for option in value):
            raise HTTPException(status_code=422, detail="Answer must use configured choices")
        return (
            json.dumps(
                [option for option in choices if option in value],
                separators=(",", ":"),
            )
            if value
            else None
        )

    normalized = str(value).strip()
    if question_type == "select" and (choices is None or normalized not in choices):
        raise HTTPException(status_code=422, detail="Answer must be one of the configured choices")

    return normalized


def conditions_match(
    conditions: dict[str, str] | None,
    answers: dict[str, str | None],
) -> bool:
    """True if every condition holds, counting a multiselect answer as matching
    when it contains the expected value."""
    if not conditions:
        return True
    for question_id, expected_answer in conditions.items():
        answer = answers.get(question_id)
        if answer == expected_answer:
            continue

        try:
            selected_answers = json.loads(answer or "")
        except (TypeError, json.JSONDecodeError):
            selected_answers = None
        if isinstance(selected_answers, list) and expected_answer in selected_answers:
            continue

        return False

    return True


def answer_is_visible(question: UserProfileQuestion, answers: dict[str, str | None]) -> bool:
    """Whether the question's show_when conditions are met."""
    return conditions_match(question.show_when, answers)


def project_answer_values(project_id: str, db: Session) -> dict[str, str | None]:
    """All of a project's saved answers as {question_id: answer}."""
    rows = db.query(ProjectProfileAnswer).filter(ProjectProfileAnswer.project_id == project_id).all()
    return {row.question_id: row.answer for row in rows}
