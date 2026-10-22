from datetime import datetime
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.auth import get_project
from app.db import get_db
from app.routers.profile_answer_helpers import normalize_profile_answer
from app.routers.users import Name
from models import (
    Document,
    Project,
    ProjectProfileAnswer,
    UserProfileQuestion,
    UserProfileQuestionField,
)


router = APIRouter(prefix="/api/projects/{project_id}/documents", tags=["documents"])


class DocumentUpdate(BaseModel):
    title: Name | None = None
    status: Literal["in_progress", "exported"] | None = None


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: str
    form_id: str
    title: str
    status: str
    created_at: datetime | None
    updated_at: datetime | None

ProfileQuestionType = Literal["text", "textarea", "date", "checkbox", "select"]


class ProfileAnswerOut(BaseModel):
    question_id: str
    question: str
    question_type: ProfileQuestionType
    choices: list[str] | None
    is_enabled: bool
    field_name: str
    answer: str | None


class ProfileAnswersUpdate(BaseModel):
    answers: dict[str, Any]


def get_profile_answer_rows(
    doc: Document, db: Session
) -> list[tuple[UserProfileQuestionField, UserProfileQuestion, ProjectProfileAnswer]]:
    query = db.query(UserProfileQuestionField, UserProfileQuestion, ProjectProfileAnswer)
    query = query.join(
        UserProfileQuestion, UserProfileQuestionField.question_id == UserProfileQuestion.id
    )
    query = query.join(
        ProjectProfileAnswer,
        (ProjectProfileAnswer.question_id == UserProfileQuestion.id)
        & (ProjectProfileAnswer.project_id == doc.project_id),
    )
    query = query.filter(UserProfileQuestionField.form_id == doc.form_id)
    query = query.order_by(UserProfileQuestionField.id)
    return query.all()


def to_profile_answer_out(
    field: UserProfileQuestionField, question: UserProfileQuestion, answer: ProjectProfileAnswer | None
) -> ProfileAnswerOut:
    return ProfileAnswerOut(
        question_id=question.id,
        question=question.question,
        question_type=question.question_type,
        choices=question.choices,
        is_enabled=question.is_enabled,
        field_name=field.field_name,
        answer=answer.answer if answer is not None else None,
    )


def get_document(
    doc_id: int,
    project: Project = Depends(get_project),
    db: Session = Depends(get_db),
) -> Document:
    doc = db.get(Document, doc_id)
    if doc is None or doc.project_id != project.id:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc




@router.get("", response_model=list[DocumentOut])
def list_documents(
    form_id: str | None = None,
    project: Project = Depends(get_project),
    db: Session = Depends(get_db),
) -> list[Document]:
    query = db.query(Document).filter(Document.project_id == project.id)
    if form_id is not None:
        query = query.filter(Document.form_id == form_id)
    return query.order_by(Document.id).all()


@router.get("/{doc_id}", response_model=DocumentOut)
def read_document(doc: Document = Depends(get_document)) -> Document:
    return doc


@router.get("/{doc_id}/profile-answers", response_model=list[ProfileAnswerOut])
def list_profile_answers(
    doc: Document = Depends(get_document),
    db: Session = Depends(get_db),
) -> list[ProfileAnswerOut]:
    rows = get_profile_answer_rows(doc, db)
    return [to_profile_answer_out(field, question, answer) for field, question, answer in rows]


@router.put("/{doc_id}/profile-answers", response_model=list[ProfileAnswerOut])
def update_profile_answers(
    body: ProfileAnswersUpdate,
    doc: Document = Depends(get_document),
    db: Session = Depends(get_db),
) -> list[ProfileAnswerOut]:
    if doc.status == "exported":
        raise HTTPException(status_code=409, detail="Document has already been exported")

    rows = get_profile_answer_rows(doc, db)
    mapped_questions = {question.id: question for _, question, _ in rows}
    unmapped = sorted(set(body.answers) - set(mapped_questions))
    if unmapped:
        raise HTTPException(
            status_code=404,
            detail=f"Profile questions are not mapped to this form: {', '.join(unmapped)}",
        )

    normalized = {
        question_id: normalize_profile_answer(
            mapped_questions[question_id].question_type,
            value,
            choices=mapped_questions[question_id].choices,
        )
        for question_id, value in body.answers.items()
    }
    answers_by_question = {answer.question_id: answer for _, _, answer in rows}
    for question_id, answer in normalized.items():
        answers_by_question[question_id].answer = answer

    db.commit()
    rows = get_profile_answer_rows(doc, db)
    return [to_profile_answer_out(field, question, answer) for field, question, answer in rows]


@router.patch("/{doc_id}", response_model=DocumentOut)
def update_document(
    body: DocumentUpdate,
    doc: Document = Depends(get_document),
    db: Session = Depends(get_db),
) -> Document:
    # Once a document leaves the tool it's out, so an exported one is frozen.
    if doc.status == "exported":
        raise HTTPException(status_code=409, detail="Document has already been exported")
    if body.title is not None:
        doc.title = body.title
    if body.status is not None:
        doc.status = body.status
    db.commit()
    return doc
