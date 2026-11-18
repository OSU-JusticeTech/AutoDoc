from string import Formatter

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.routers.profile_answer_helpers import (
    answer_is_visible,
    conditions_match,
    project_answer_values,
)
from models import ProjectProfileAnswer, UserProfileQuestion, UserProfileQuestionField

_TEMPLATE_FORMATTER = Formatter()


ProfileMappingRow = tuple[UserProfileQuestionField, UserProfileQuestion, ProjectProfileAnswer]

ResolvedProfileMappingRow = tuple[
    UserProfileQuestionField,
    UserProfileQuestion,
    ProjectProfileAnswer,
    str | None,
]


def profile_mapping_rows(
    project_id: str,
    form_id: str,
    db: Session,
) -> list[ProfileMappingRow]:
    """A form's variable mappings joined with the project's answer rows. A question
    the project has no row for is skipped."""
    query = db.query(UserProfileQuestionField, UserProfileQuestion, ProjectProfileAnswer)
    query = query.join(UserProfileQuestion, UserProfileQuestionField.question_id == UserProfileQuestion.id)
    query = query.join(
        ProjectProfileAnswer,
        (ProjectProfileAnswer.question_id == UserProfileQuestion.id)
        & (ProjectProfileAnswer.project_id == project_id),
    )
    query = query.filter(UserProfileQuestionField.form_id == form_id)
    return query.order_by(UserProfileQuestionField.id).all()


def profile_questions_by_id(db: Session) -> dict[str, UserProfileQuestion]:
    """All questions keyed by id, used to fill answer templates."""
    questions = db.query(UserProfileQuestion).all()
    return {question.id: question for question in questions}


def resolve_profile_mapping_rows(
    rows: list[ProfileMappingRow],
    answers: dict[str, str | None],
) -> list[ProfileMappingRow]:
    """Keep mappings whose question is visible and whose applies_when holds.
    At most one source may feed a variable, more than one is a 409
    configuration error."""
    applicable_by_field: dict[str, list[ProfileMappingRow]] = {}
    for row in rows:
        field, question, _ = row
        if not answer_is_visible(question, answers):
            continue
        if not conditions_match(field.applies_when, answers):
            continue
        applicable_by_field.setdefault(field.field_name, []).append(row)

    resolved_rows = []
    for field_name, applicable_rows in applicable_by_field.items():
        if len(applicable_rows) > 1:
            source_ids = ", ".join(row[1].id for row in applicable_rows)
            raise HTTPException(
                status_code=409,
                detail=(
                    "Profile mapping configuration error: multiple applicable sources "
                    f"for field '{field_name}': {source_ids}"
                ),
            )
        resolved_rows.append(applicable_rows[0])
    return resolved_rows


def mapped_profile_answer_value(
    field: UserProfileQuestionField,
    source_answer: str | None,
    answers: dict[str, str | None],
    questions_by_id: dict[str, UserProfileQuestion],
) -> str | None:
    """The value for a variable: built from answer_template (placeholders are
    question ids), looked up in value_map, or the answer itself. None if a
    template needs a missing or hidden answer, or value_map has no entry."""
    if field.answer_template is not None:
        template_values: dict[str, str] = {}
        try:
            for _, question_id, format_spec, conversion in _TEMPLATE_FORMATTER.parse(
                field.answer_template
            ):
                if question_id is None:
                    continue
                if format_spec or conversion:
                    return None
                question = questions_by_id.get(question_id)
                answer = answers.get(question_id)
                if (
                    question is None
                    or not answer_is_visible(question, answers)
                    or answer is None
                    or not answer.strip()
                ):
                    return None
                template_values[question_id] = answer
        except ValueError:
            return None
        try:
            return field.answer_template.format_map(template_values)
        except (KeyError, ValueError):
            return None

    if field.value_map is not None:
        if not isinstance(field.value_map, dict):
            return None
        mapped_answer = field.value_map.get(source_answer)
        return mapped_answer if isinstance(mapped_answer, str) else None

    return source_answer


def resolved_profile_mapping_answers(
    project_id: str,
    form_id: str,
    db: Session,
) -> list[ResolvedProfileMappingRow]:
    """Mappings that apply to this project and form, with their final values."""
    answers = project_answer_values(project_id, db)
    rows = resolve_profile_mapping_rows(profile_mapping_rows(project_id, form_id, db), answers)
    questions_by_id = (
        profile_questions_by_id(db)
        if any(field.answer_template is not None for field, _, _ in rows)
        else {}
    )
    return [
        (
            field,
            question,
            answer,
            mapped_profile_answer_value(field, answer.answer, answers, questions_by_id),
        )
        for field, question, answer in rows
    ]
