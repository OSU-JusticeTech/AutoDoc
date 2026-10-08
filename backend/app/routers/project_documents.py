from datetime import datetime
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import get_project
from app.db import get_db
from app.routers.users import Name
from models import Document, Project, ProjectAssignedForm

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
