from datetime import date, datetime
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import get_project
from app.db import get_db
from app.routers.users import Name
from models import (
    Document,
    Project,
    ProjectAssignedForm,
    ProjectProfileAnswer,
    UserProfileQuestion,
    UserProfileQuestionField,
)

# get_project on every route means only project members (and admins) get in.
router = APIRouter(prefix="/api/projects/{project_id}/documents", tags=["documents"])


class DocumentCreate(BaseModel):
    form_id: Name
    title: Name
    answers: dict[str, Any] = Field(default_factory=dict)


class DocumentUpdate(BaseModel):
    title: Name | None = None
    answers: dict[str, Any] = Field(default_factory=dict)
    status: Literal["in_progress", "exported"] | None = None


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    form_id: str
    title: str
    answers: dict[str, Any]
    status: str
    created_at: datetime | None
    updated_at: datetime | None


# Matches models.PROFILE_QUESTION_TYPES and FormPage.jsx's FieldInput kinds.
ProfileQuestionType = Literal["text", "textarea", "date", "checkbox", "select"]


class ProfileAnswerOut(BaseModel):
    question_id: str
    question: str
    question_type: ProfileQuestionType
    # Only set when question_type is "select".
    choices: list[str] | None
    field_name: str
    # None until the project has answered this user profile question.
    answer: str | None


class ProfileAnswersUpdate(BaseModel):
    # question_id -> raw value from the form (a bool for checkbox, "YYYY-MM-DD" for
    # date, the picked option for select, otherwise free text).
    answers: dict[str, Any]


def normalize_profile_answer(question_type: str, value: Any) -> str:
    """Every answer is stored as text, in one consistent format per question type."""
    if question_type == "checkbox":
        return "true" if value else "false"

    if question_type == "date":
        if isinstance(value, str):
            try:
                return date.fromisoformat(value).isoformat()
            except ValueError:
                pass
        raise HTTPException(status_code=422, detail="Date must be in YYYY-MM-DD format")

    if value is None or (isinstance(value, str) and value.strip() == ""):
        raise HTTPException(status_code=422, detail="Answer cannot be empty")

    # ponytail: select values aren't checked against the question's choices,
    # add validation here if a client could send one we don't offer.
    return str(value).strip()


def get_profile_answer_rows(
    doc: Document, db: Session
) -> list[tuple[UserProfileQuestionField, UserProfileQuestion, ProjectProfileAnswer | None]]:
    query = db.query(UserProfileQuestionField, UserProfileQuestion, ProjectProfileAnswer)
    query = query.join(
        UserProfileQuestion, UserProfileQuestionField.question_id == UserProfileQuestion.id
    )
    query = query.outerjoin(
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


@router.post("", response_model=DocumentOut, status_code=201)
def create_document(
    body: DocumentCreate,
    project: Project = Depends(get_project),
    db: Session = Depends(get_db),
) -> Document:
    assignment = (
        db.query(ProjectAssignedForm)
        .filter(
            ProjectAssignedForm.project_id == project.id,
            ProjectAssignedForm.form_id == body.form_id,
        )
        .first()
    )
    if assignment is None:
        raise HTTPException(status_code=404, detail="Form is not assigned to this project")
    doc = Document(
        project_id=project.id,
        form_id=body.form_id,
        title=body.title,
        answers=body.answers,
    )
    db.add(doc)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="A draft already exists for this form") from exc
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
    rows = get_profile_answer_rows(doc, db)

    for field, question, answer in rows:
        if question.id not in body.answers:
            continue
        normalized = normalize_profile_answer(question.question_type, body.answers[question.id])
        if answer is None:
            answer = ProjectProfileAnswer(project_id=doc.project_id, question_id=question.id)
            db.add(answer)
        answer.answer = normalized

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
    
    # only replace answers when the request actually includes that field
    if "answers" in body.model_fields_set:
        doc.answers = body.answers
    
    if body.status is not None:
        doc.status = body.status
    
    db.commit()
    return doc
