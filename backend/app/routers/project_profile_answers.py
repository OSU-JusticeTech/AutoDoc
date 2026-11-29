from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.auth import get_project
from app.db import get_db
from app.project_activity import touch_project
from app.routers.project_documents import serialized_document_operation
from app.routers.profile_answer_helpers import normalize_profile_answer
from models import ProfileQuestionType, Project, ProjectProfileAnswer, UserProfileQuestion

router = APIRouter(prefix="/api/projects/{project_id}/profile-answers", tags=["profile answers"])


class ProjectProfileAnswerOut(BaseModel):
    question_id: str
    question: str
    question_type: ProfileQuestionType
    choices: list[str] | None
    is_enabled: bool
    section: str
    subsection: str
    sort_order: int
    help_text: str
    show_when: dict[str, str] | None
    answer: str | None
    updated_at: datetime | None


class ProjectProfileAnswersOut(BaseModel):
    questions: list[ProjectProfileAnswerOut]
    condition_answers: dict[str, str | None]


class ProjectProfileAnswersUpdate(BaseModel):
    answers: dict[str, Any]


def selected_question_rows(
    project: Project,
    section: str,
    db: Session,
) -> list[tuple[ProjectProfileAnswer, UserProfileQuestion]]:
    """A project's answer rows and questions for one section, in display order.
    Disabled questions are included so saved answers are never hidden."""
    query = db.query(ProjectProfileAnswer, UserProfileQuestion)
    query = query.join(UserProfileQuestion, ProjectProfileAnswer.question_id == UserProfileQuestion.id)
    query = query.filter(
        ProjectProfileAnswer.project_id == project.id,
        UserProfileQuestion.section == section,
    )
    return query.order_by(UserProfileQuestion.sort_order, UserProfileQuestion.id).all()


def as_question_out(
    answer: ProjectProfileAnswer,
    question: UserProfileQuestion,
) -> ProjectProfileAnswerOut:
    """One question with its saved answer."""
    return ProjectProfileAnswerOut(
        question_id=question.id,
        question=question.question,
        question_type=question.question_type,
        choices=question.choices,
        is_enabled=question.is_enabled,
        section=question.section,
        subsection=question.subsection,
        sort_order=question.sort_order,
        help_text=question.help_text,
        show_when=question.show_when,
        answer=answer.answer,
        updated_at=answer.updated_at,
    )


def section_answers(
    project: Project,
    section: str,
    db: Session,
) -> ProjectProfileAnswersOut:
    """A section's questions and answers, plus the saved answers that its
    show_when conditions depend on. 404 if the project has no rows for it."""
    rows = selected_question_rows(project, section, db)
    if not rows:
        raise HTTPException(status_code=404, detail="Profile section is not assigned to this project")
    dependency_ids = {
        dependency_id
        for _, question in rows
        for dependency_id in (question.show_when or {})
    }
    condition_answers = {}
    if dependency_ids:
        dependencies = db.query(ProjectProfileAnswer).filter(
            ProjectProfileAnswer.project_id == project.id,
            ProjectProfileAnswer.question_id.in_(dependency_ids),
        ).all()
        condition_answers = {answer.question_id: answer.answer for answer in dependencies}
    return ProjectProfileAnswersOut(
        questions=[as_question_out(answer, question) for answer, question in rows],
        condition_answers=condition_answers,
    )


@router.get("/sections", response_model=list[str])
def list_project_profile_answer_sections(
    project: Project = Depends(get_project),
    db: Session = Depends(get_db),
) -> list[str]:
    """Section names this project has, in display order."""
    query = db.query(
        UserProfileQuestion.section,
        func.min(UserProfileQuestion.sort_order),
    )
    query = query.join(
        ProjectProfileAnswer,
        ProjectProfileAnswer.question_id == UserProfileQuestion.id,
    )
    query = query.filter(ProjectProfileAnswer.project_id == project.id)
    query = query.group_by(UserProfileQuestion.section)
    query = query.order_by(
        func.min(UserProfileQuestion.sort_order),
        UserProfileQuestion.section,
    )
    return [section for section, _ in query.all()]

@router.get("", response_model=ProjectProfileAnswersOut)
def read_project_profile_answers(
    section: str,
    project: Project = Depends(get_project),
    db: Session = Depends(get_db),
) -> ProjectProfileAnswersOut:
    """Read one section."""
    return section_answers(project, section, db)


@router.put("", response_model=ProjectProfileAnswersOut)
def save_project_profile_answers(
    body: ProjectProfileAnswersUpdate,
    section: str,
    project: Project = Depends(get_project),
    db: Session = Depends(get_db),
) -> ProjectProfileAnswersOut:
    """Sparse update of one section: omitted questions stay as they are, and an
    empty value clears the answer. Ids from another section return 404. Nothing
    is saved if any value is invalid."""
    with serialized_document_operation(db):
        return save_section(body, section, project, db)


def save_section(
    body: ProjectProfileAnswersUpdate, section: str, project: Project, db: Session
) -> ProjectProfileAnswersOut:
    rows = selected_question_rows(project, section, db)
    if not rows:
        raise HTTPException(status_code=404, detail="Profile section is not assigned to this project")
    assigned_by_question = {answer.question_id: (answer, question) for answer, question in rows}
    unassigned = sorted(set(body.answers) - set(assigned_by_question))
    if unassigned:
        raise HTTPException(
            status_code=404,
            detail=f"Profile questions are not assigned to this section: {', '.join(unassigned)}",
        )
    normalized = {
        question_id: normalize_profile_answer(
            assigned_by_question[question_id][1].question_type,
            value,
            choices=assigned_by_question[question_id][1].choices,
        )
        for question_id, value in body.answers.items()
    }
    touch_project(db, project.id)
    for question_id, answer in normalized.items():
        assigned_by_question[question_id][0].answer = answer
    db.flush()
    return section_answers(project, section, db)
