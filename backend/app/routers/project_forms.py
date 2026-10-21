from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.auth import get_project
from app.db import get_db
from app.routers.project_documents import DocumentOut
from models import Document, Form, Project, ProjectAssignedForm

router = APIRouter(prefix="/api/projects/{project_id}/forms", tags=["project forms"])


class FormOut(BaseModel):
    id: str
    code: str
    version: str
    name: str
    description: str
    interview_path: str | None
    is_available: bool
    is_default: bool


class ProjectAssignedFormOut(BaseModel):
    id: int
    project_id: str
    form_id: str
    created_at: datetime | None
    form: FormOut
    document: DocumentOut | None


@router.get("", response_model=list[ProjectAssignedFormOut])
def list_project_forms(
    project: Project = Depends(get_project),
    db: Session = Depends(get_db),
) -> list[ProjectAssignedFormOut]:
    query = db.query(ProjectAssignedForm, Form)
    query = query.join(Form, ProjectAssignedForm.form_id == Form.id)
    query = query.filter(ProjectAssignedForm.project_id == project.id)
    query = query.order_by(ProjectAssignedForm.id)
    assigned_forms = query.all()

    document_query = db.query(Document)
    document_query = document_query.filter(Document.project_id == project.id)
    documents = document_query.all()

    documents_by_form = {}
    for document in documents:
        documents_by_form[document.form_id] = document

    results = []
    for assignment, form in assigned_forms:
        document = documents_by_form.get(assignment.form_id)
        form_details = FormOut(
            id=form.id,
            code=form.code,
            version=form.version,
            name=form.name,
            description=form.description,
            interview_path=form.interview_path,
            is_available=form.interview_path is not None,
            is_default=form.is_default,
        )
        result = ProjectAssignedFormOut(
            id=assignment.id,
            project_id=assignment.project_id,
            form_id=assignment.form_id,
            created_at=assignment.created_at,
            form=form_details,
            document=document,
        )
        results.append(result)
    return results


@router.get("/{form_id}", response_model=ProjectAssignedFormOut)
def read_project_form(
    form_id: str,
    project: Project = Depends(get_project),
    db: Session = Depends(get_db),
) -> ProjectAssignedFormOut:
    query = db.query(ProjectAssignedForm)
    query = query.filter(ProjectAssignedForm.project_id == project.id)
    query = query.filter(ProjectAssignedForm.form_id == form_id)
    assignment = query.first()

    if assignment is None:
        raise HTTPException(status_code=404, detail="Assigned form not found")

    form = db.get(Form, assignment.form_id)
    document_query = db.query(Document)
    document_query = document_query.filter(Document.project_id == project.id)
    document_query = document_query.filter(Document.form_id == form_id)
    document = document_query.first()

    form_details = FormOut(
        id=form.id,
        code=form.code,
        version=form.version,
        name=form.name,
        description=form.description,
        interview_path=form.interview_path,
        is_available=form.interview_path is not None,
        is_default=form.is_default,
    )
    result = ProjectAssignedFormOut(
        id=assignment.id,
        project_id=assignment.project_id,
        form_id=assignment.form_id,
        created_at=assignment.created_at,
        form=form_details,
        document=document,
    )
    return result
