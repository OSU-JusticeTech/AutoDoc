from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.auth import get_project
from app.db import get_db
from app.routers.project_documents import ProfileQuestionType, normalize_profile_answer
from models import Project, ProjectProfileAnswer, UserProfileQuestion

# get_project on every route means only project members (and admins) get in.
router = APIRouter(prefix="/api/projects/{project_id}/profile-answers", tags=["profile answers"])


class ProjectProfileAnswerOut(BaseModel):
    question_id: str
    question: str
    question_type: ProfileQuestionType
    choices: list[str] | None
    is_enabled: bool
    answer: str
    updated_at: datetime | None


class ProjectProfileAnswersUpdate(BaseModel):
    # question_id -> raw value, normalized by the question's type before storing.
    answers: dict[str, Any]


def list_project_answers(project: Project, db: Session) -> list[ProjectProfileAnswerOut]:
    query = db.query(ProjectProfileAnswer, UserProfileQuestion)
    query = query.join(UserProfileQuestion, ProjectProfileAnswer.question_id == UserProfileQuestion.id)
    query = query.filter(ProjectProfileAnswer.project_id == project.id)
    query = query.order_by(UserProfileQuestion.id)

    results = []
    # Disabled questions are included: saved answers are never hidden.
    for answer, question in query.all():
        result = ProjectProfileAnswerOut(
            question_id=question.id,
            question=question.question,
            question_type=question.question_type,
            choices=question.choices,
            is_enabled=question.is_enabled,
            answer=answer.answer,
            updated_at=answer.updated_at,
        )
        results.append(result)
    return results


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
    questions = db.query(UserProfileQuestion).filter(UserProfileQuestion.id.in_(body.answers)).all()
    questions_by_id = {question.id: question for question in questions}
    unknown = sorted(set(body.answers) - set(questions_by_id))
    if unknown:
        raise HTTPException(status_code=404, detail=f"Unknown profile questions: {', '.join(unknown)}")

    normalized: dict[str, str | None] = {}
    for question_id, value in body.answers.items():
        question = questions_by_id[question_id]
        if value is None:
            normalized[question_id] = None
            continue
        if not question.is_enabled:
            raise HTTPException(status_code=422, detail="Disabled profile questions cannot be updated")
        normalized[question_id] = normalize_profile_answer(
            question.question_type,
            value,
            choices=question.choices,
        )

    existing = db.query(ProjectProfileAnswer).filter(
        ProjectProfileAnswer.project_id == project.id,
        ProjectProfileAnswer.question_id.in_(normalized),
    )
    existing_by_question = {row.question_id: row for row in existing}
    for question_id, text in normalized.items():
        row = existing_by_question.get(question_id)
        if text is None:
            if row is not None:
                db.delete(row)
            continue
        if row is None:
            row = ProjectProfileAnswer(project_id=project.id, question_id=question_id)
            db.add(row)
        row.answer = text

    db.commit()
    return list_project_answers(project, db)
