from datetime import datetime
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.auth import get_project
from app.db import get_db
from app.routers.users import Name
from models import Document, Project

# get_project on every route means only project members (and admins) get in.
router = APIRouter(prefix="/api/projects/{project_id}/documents", tags=["documents"])


class DocumentCreate(BaseModel):
    form_id: Name
    title: Name
    answers: dict[str, Any] = {}


class DocumentUpdate(BaseModel):
    title: Name | None = None
    answers: dict[str, Any] | None = None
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
    doc = Document(project_id=project.id, **body.model_dump())
    db.add(doc)
    db.commit()
    return doc


@router.get("", response_model=list[DocumentOut])
def list_documents(
    project: Project = Depends(get_project),
    db: Session = Depends(get_db),
) -> list[Document]:
    return db.query(Document).filter(Document.project_id == project.id).order_by(Document.id).all()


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
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(doc, field, value)
    db.commit()
    return doc
