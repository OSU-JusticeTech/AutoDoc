from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.auth import get_project
from app.db import get_db
from app.routers.profile_answer_helpers import normalize_profile_answer
from models import Project, ProjectProfileAnswer, UserProfileQuestion

# get_project on every route means only project members (and admins) get in.
router = APIRouter(prefix="/api/projects/{project_id}/profile-answers", tags=["profile answers"])


class ProjectProfileAnswerOut(BaseModel):
    question_id: str
    question: str
    question_type: str
    choices: list[str] | None
    is_enabled: bool
    section: str
    sort_order: int
    help_text: str
    show_when: dict[str, str] | None
    answer: str | None
    updated_at: datetime | None


class ProjectProfileAnswersUpdate(BaseModel):
    # question_id -> raw value, normalized by the question's type before storing.
    answers: dict[str, Any]


def list_project_answers(project: Project, db: Session) -> list[ProjectProfileAnswerOut]:
    query = db.query(ProjectProfileAnswer, UserProfileQuestion)
    query = query.join(UserProfileQuestion, ProjectProfileAnswer.question_id == UserProfileQuestion.id)
    query = query.filter(ProjectProfileAnswer.project_id == project.id)
    query = query.order_by(UserProfileQuestion.sort_order, UserProfileQuestion.section, UserProfileQuestion.id)
    return [
        ProjectProfileAnswerOut(
            question_id=question.id,
            question=question.question,
            question_type=question.question_type,
            choices=question.choices,
            is_enabled=question.is_enabled,
            section=question.section,
            sort_order=question.sort_order,
            help_text=question.help_text,
            show_when=question.show_when,
            answer=answer.answer,
            updated_at=answer.updated_at,
        )
        for answer, question in query.all()
    ]


@router.get("", response_model=list[ProjectProfileAnswerOut])
def read_project_profile_answers(
    project: Project = Depends(get_project),
    db: Session = Depends(get_db),
) -> list[ProjectProfileAnswerOut]:
    return list_project_answers(project, db)


@router.put("", response_model=list[ProjectProfileAnswerOut])
def save_project_profile_answers(
    body: ProjectProfileAnswersUpdate,
    project: Project = Depends(get_project),
    db: Session = Depends(get_db),
) -> list[ProjectProfileAnswerOut]:
    assigned = db.query(ProjectProfileAnswer).filter(
        ProjectProfileAnswer.project_id == project.id,
        ProjectProfileAnswer.question_id.in_(body.answers),
    ).all()
    assigned_by_question = {row.question_id: row for row in assigned}
    unassigned = sorted(set(body.answers) - set(assigned_by_question))
    if unassigned:
        raise HTTPException(
            status_code=404,
            detail=f"Profile questions are not assigned to this project: {', '.join(unassigned)}",
        )

    questions = db.query(UserProfileQuestion).filter(UserProfileQuestion.id.in_(body.answers)).all()
    questions_by_id = {question.id: question for question in questions}
    normalized = {
        question_id: normalize_profile_answer(
            questions_by_id[question_id].question_type,
            value,
            choices=questions_by_id[question_id].choices,
        )
        for question_id, value in body.answers.items()
    }
    for question_id, answer in normalized.items():
        assigned_by_question[question_id].answer = answer

    db.commit()
    return list_project_answers(project, db)
