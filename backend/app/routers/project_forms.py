from collections.abc import Mapping
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.auth import get_project
from app.db import get_db
from app.routers.forms import current_question, current_variables, post_session, start_session
from app.routers.profile_answer_helpers import answer_is_visible, project_answer_values
from app.routers.project_documents import DocumentOut, ProfileAnswerOut
from models import (
    Document,
    Form,
    Project,
    ProjectAssignedForm,
    ProjectProfileAnswer,
    UserProfileQuestion,
    UserProfileQuestionField,
    utcnow,
)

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

def mapped_profile_answers(
    project: Project,
    form_id: str,
    db: Session,
) -> list[ProfileAnswerOut]:
    query = db.query(UserProfileQuestionField, UserProfileQuestion, ProjectProfileAnswer)
    query = query.join(UserProfileQuestion, UserProfileQuestionField.question_id == UserProfileQuestion.id)
    query = query.join(
        ProjectProfileAnswer,
        (ProjectProfileAnswer.question_id == UserProfileQuestion.id)
        & (ProjectProfileAnswer.project_id == project.id),
    )
    query = query.filter(UserProfileQuestionField.form_id == form_id)
    query = query.order_by(UserProfileQuestionField.id)
    rows = query.all()
    answers = project_answer_values(project.id, db)

    results = []
    for field, question, answer in rows:
        effective_answer = answer.answer
        if question.id == "filing_contact_email":
            if answers.get("filing_uses_organization_contact") == "Yes":
                effective_answer = answers.get("organization_email")
            elif answers.get("filing_uses_organization_contact") != "No":
                effective_answer = None
        elif question.id == "filing_contact_phone":
            if answers.get("filing_uses_organization_contact") == "Yes":
                effective_answer = answers.get("organization_phone")
            elif answers.get("filing_uses_organization_contact") != "No":
                effective_answer = None
        elif not answer_is_visible(question, answers):
            effective_answer = None
        results.append(
            ProfileAnswerOut(
                question_id=question.id,
                question=question.question,
                question_type=question.question_type,
                choices=question.choices,
                is_enabled=question.is_enabled,
                field_name=field.field_name,
                answer=effective_answer,
            )
        )
    return results


@router.get("/{form_id}/profile-answers", response_model=list[ProfileAnswerOut])
def read_form_profile_answers(
    form_id: str,
    project: Project = Depends(get_project),
    db: Session = Depends(get_db),
) -> list[ProfileAnswerOut]:
    assignment = db.query(ProjectAssignedForm).filter(
        ProjectAssignedForm.project_id == project.id,
        ProjectAssignedForm.form_id == form_id,
    ).first()
    if assignment is None:
        raise HTTPException(status_code=404, detail="Assigned form not found")
    return mapped_profile_answers(project, form_id, db)

INTERVIEW_DRAFT_VARIABLE = "__autodoc_current_screen_draft"


class InterviewSave(BaseModel):
    variables: dict[str, Any]


class InterviewAnswer(InterviewSave):
    questionName: str | None = None
    eventList: list[Any] | None = None


def assigned_form(
    form_id: str,
    project: Project,
    db: Session,
    require_interview: bool = True,
) -> Form:
    assignment = db.query(ProjectAssignedForm).filter(
        ProjectAssignedForm.project_id == project.id,
        ProjectAssignedForm.form_id == form_id,
    ).first()
    if assignment is None:
        raise HTTPException(status_code=404, detail="Assigned form not found")
    form = db.get(Form, form_id)
    if form is None:
        raise HTTPException(status_code=404, detail="Assigned form not found")
    if require_interview and form.interview_path is None:
        raise HTTPException(status_code=409, detail="This form's interview is not available")
    return form


def form_document(project_id: str, form_id: str, db: Session) -> Document | None:
    return db.query(Document).filter(
        Document.project_id == project_id,
        Document.form_id == form_id,
    ).first()


def document_interview(document: Document) -> tuple[str, str, str | None]:
    if not document.docassemble_session or not document.interview_path:
        raise HTTPException(status_code=409, detail="Document interview session is missing")
    return document.interview_path, document.docassemble_session, document.docassemble_secret


def commit_document(db: Session, document: Document) -> None:
    document.updated_at = utcnow()
    try:
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail="Could not save document progress") from exc
    db.refresh(document)


def interview_values(question: Any, session_values: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(question, Mapping):
        raise HTTPException(status_code=502, detail="Unexpected response from Docassemble")
    draft = session_values.get(INTERVIEW_DRAFT_VARIABLE)
    question_name = question.get("questionName")
    draft_values: Mapping[str, Any] = {}
    if (
        isinstance(draft, Mapping)
        and draft.get("question_name") == question_name
        and isinstance(draft.get("variables"), Mapping)
    ):
        draft_values = draft["variables"]

    values: dict[str, Any] = {}
    fields = question.get("fields")
    if not isinstance(fields, list):
        return values
    for field in fields:
        if not isinstance(field, Mapping):
            continue
        variable = field.get("variable_name")
        if not isinstance(variable, str):
            continue
        if variable in draft_values:
            value = draft_values[variable]
        elif variable in session_values:
            value = session_values[variable]
        else:
            continue
        if (
            str(field.get("datatype", "")).lower() == "date"
            and isinstance(value, str)
            and len(value) >= 10
            and value[4:5] == "-"
            and value[7:8] == "-"
        ):
            value = value[:10]
        values[variable] = value
    return values


def interview_question_name(question: Any) -> str | None:
    if not isinstance(question, Mapping):
        raise HTTPException(status_code=502, detail="Unexpected response from Docassemble")
    question_name = question.get("questionName")
    return question_name if isinstance(question_name, str) else None


@router.post("/{form_id}/interview")
def open_interview(
    form_id: str,
    project: Project = Depends(get_project),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    form = assigned_form(form_id, project, db, require_interview=False)
    document = form_document(project.id, form_id, db)
    if document is None:
        if form.interview_path is None:
            raise HTTPException(status_code=409, detail="This form's interview is not available")
        session_data = start_session(form.interview_path)
        document = Document(
            project_id=project.id,
            form_id=form_id,
            title=form.name,
            docassemble_session=session_data.session,
            docassemble_secret=session_data.secret,
            interview_path=form.interview_path,
        )
        db.add(document)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            document = form_document(project.id, form_id, db)
            if document is None:
                raise
        except SQLAlchemyError as exc:
            db.rollback()
            raise HTTPException(status_code=500, detail="Could not create document interview") from exc
    if document.status == "exported":
        raise HTTPException(status_code=409, detail="Document has already been exported")

    interview, session, secret = document_interview(document)
    question = current_question(interview, session, secret)
    values = interview_values(question, current_variables(interview, session, secret))
    return {
        "document_id": document.id,
        "question": question,
        "updated_at": document.updated_at,
        "values": values,
    }


@router.put("/{form_id}/interview")
def save_interview(
    form_id: str,
    body: InterviewSave,
    project: Project = Depends(get_project),
    db: Session = Depends(get_db),
) -> dict[str, datetime | None]:
    assigned_form(form_id, project, db, require_interview=False)
    document = form_document(project.id, form_id, db)
    if document is None:
        raise HTTPException(status_code=409, detail="Document interview session is missing")
    if document.status == "exported":
        raise HTTPException(status_code=409, detail="Document has already been exported")

    interview, session, secret = document_interview(document)
    question = current_question(interview, session, secret)
    draft = {
        "question_name": interview_question_name(question),
        "variables": body.variables,
    }
    post_session(
        interview,
        session,
        secret,
        {INTERVIEW_DRAFT_VARIABLE: draft},
        evaluate_question=False,
        response_json=False,
    )
    commit_document(db, document)
    return {"updated_at": document.updated_at}


@router.post("/{form_id}/interview/answer")
def answer_interview(
    form_id: str,
    body: InterviewAnswer,
    project: Project = Depends(get_project),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    assigned_form(form_id, project, db, require_interview=False)
    document = form_document(project.id, form_id, db)
    if document is None:
        raise HTTPException(status_code=409, detail="Document interview session is missing")
    if document.status == "exported":
        raise HTTPException(status_code=409, detail="Document has already been exported")

    interview, session, secret = document_interview(document)
    question = post_session(
        interview,
        session,
        secret,
        {**body.variables, INTERVIEW_DRAFT_VARIABLE: None},
        question_name=body.questionName,
        event_list=body.eventList,
    )
    values = interview_values(question, current_variables(interview, session, secret))
    commit_document(db, document)
    return {
        "question": question,
        "updated_at": document.updated_at,
        "values": values,
    }
