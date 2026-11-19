from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import urlsplit

import requests
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.auth import get_current_user, get_project
from app.config import DOCASSEMBLE_URL
from app.db import get_db
from app.document_files import document_file, queue_document_file_removal, safe_filename, store_document_pdf
from app.interview_tokens import InterviewToken, read_interview_token, token_for_interview
from app.routers.forms import (
    DOCASSEMBLE_HEADERS,
    current_question,
    current_variables,
    post_session,
    start_session,
)
from app.routers.profile_mapping_helpers import resolved_profile_mapping_answers
from app.routers.project_documents import (
    DocumentOut,
    ProfileAnswerOut,
    acquire_edit_lock,
    require_edit_lock,
    serialized_document_operation,
)
from models import Document, Form, Project, ProjectAssignedForm, User, utcnow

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


def form_out(form: Form) -> FormOut:
    """Form as returned to the client. is_available means it has an interview."""
    return FormOut(
        id=form.id,
        code=form.code,
        version=form.version,
        name=form.name,
        description=form.description,
        interview_path=form.interview_path,
        is_available=form.interview_path is not None,
        is_default=form.is_default,
    )


@router.get("", response_model=list[ProjectAssignedFormOut])
def list_project_forms(
    project: Project = Depends(get_project),
    db: Session = Depends(get_db),
) -> list[ProjectAssignedFormOut]:
    """Forms assigned to the project, each with its document if one exists."""
    assigned_forms = (
        db.query(ProjectAssignedForm, Form)
        .join(Form, ProjectAssignedForm.form_id == Form.id)
        .filter(ProjectAssignedForm.project_id == project.id, Form.is_enabled.is_(True))
        .order_by(Form.priority, Form.id)
        .all()
    )
    documents_by_form = {
        document.form_id: document
        for document in db.query(Document).filter(Document.project_id == project.id)
    }
    return [
        ProjectAssignedFormOut(
            id=assignment.id,
            project_id=assignment.project_id,
            form_id=assignment.form_id,
            created_at=assignment.created_at,
            form=form_out(form),
            document=documents_by_form.get(assignment.form_id),
        )
        for assignment, form in assigned_forms
    ]


@router.get("/{form_id}", response_model=ProjectAssignedFormOut)
def read_project_form(
    form_id: str,
    project: Project = Depends(get_project),
    db: Session = Depends(get_db),
) -> ProjectAssignedFormOut:
    assignment = db.query(ProjectAssignedForm).filter(
        ProjectAssignedForm.project_id == project.id,
        ProjectAssignedForm.form_id == form_id,
    ).first()

    if assignment is None:
        raise HTTPException(status_code=404, detail="Assigned form not found")

    form = db.get(Form, assignment.form_id)
    document = form_document(project.id, form_id, db)
    return ProjectAssignedFormOut(
        id=assignment.id,
        project_id=assignment.project_id,
        form_id=assignment.form_id,
        created_at=assignment.created_at,
        form=form_out(form),
        document=document,
    )


def mapped_profile_answers(
    project: Project,
    form_id: str,
    db: Session,
) -> list[ProfileAnswerOut]:
    """Questionnaire answers translated to this form's Docassemble variables,
    for the Autofill buttons."""
    rows = resolved_profile_mapping_answers(project.id, form_id, db)
    return [
        ProfileAnswerOut(
            question_id=question.id,
            question=question.question,
            question_type=question.question_type,
            choices=question.choices,
            is_enabled=question.is_enabled,
            field_name=field.field_name,
            answer=mapped_answer,
        )
        for field, question, _, mapped_answer in rows
    ]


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
    interview_token: str


class InterviewAnswer(InterviewSave):
    questionName: str | None = None
    eventList: list[Any] | None = None


def assigned_form(
    form_id: str,
    project: Project,
    db: Session,
    require_interview: bool = True,
) -> Form:
    """The Form, if assigned to the project. 404 if not assigned; 409 if it has
    no interview and require_interview is set."""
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
    """The one document for this project and form, or None."""
    return db.query(Document).filter(
        Document.project_id == project_id,
        Document.form_id == form_id,
    ).first()


def has_saved_interview(document: Document) -> bool:
    return document.docassemble_session is not None and document.interview_path is not None


def document_interview(document: Document) -> tuple[str, str, str | None]:
    """(interview_path, session, secret) saved on the document. 409 if none."""
    if not has_saved_interview(document):
        raise HTTPException(status_code=409, detail="Document interview session is missing")
    return document.interview_path, document.docassemble_session, document.docassemble_secret


def document_revision(document: Document) -> str:
    """The document's updated_at as text. Interview tokens carry it, so any
    change to the document invalidates tokens issued before it."""
    if document.updated_at is None:
        raise HTTPException(status_code=409, detail="Document interview session is missing")
    return document.updated_at.isoformat()


def next_document_revision(previous: datetime | None) -> datetime:
    """The current time, or one microsecond after previous if the clock hasn't
    moved, so revisions always increase."""
    current = utcnow()
    if previous is not None and current <= previous:
        return previous + timedelta(microseconds=1)
    return current


def get_or_create_document(project: Project, form: Form, db: Session) -> Document:
    """The project's document for a form, created on first use. Safe if two
    requests create it at once."""
    document = form_document(project.id, form.id, db)
    if document is not None:
        return document

    document = Document(project_id=project.id, form_id=form.id, title=form.name)
    db.add(document)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        document = form_document(project.id, form.id, db)
        if document is not None:
            return document
        raise HTTPException(status_code=500, detail="Could not create document interview")
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail="Could not create document interview") from exc
    db.refresh(document)
    return document



def advance_document_revision(
    db: Session,
    document: Document,
    changes: dict[str, Any],
) -> datetime:
    """Apply changes and move the revision forward. The UPDATE only matches if
    updated_at is unchanged since it was read, so a concurrent change makes it
    fail with 409 instead of overwriting."""
    previous = document.updated_at
    revised_at = next_document_revision(previous)
    statement = (
        update(Document)
        .where(
            Document.id == document.id,
            Document.project_id == document.project_id,
            Document.form_id == document.form_id,
            Document.status != "exported",
            Document.updated_at == previous,
        )
        .values(updated_at=revised_at, **changes)
    )
    try:
        result = db.execute(statement)
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=500, detail="Could not save document progress") from exc
    if result.rowcount != 1:
        if document.status == "exported":
            raise HTTPException(status_code=409, detail="Document has already been exported")
        raise HTTPException(status_code=409, detail="Document interview session is missing")
    db.refresh(document)
    return document.updated_at


def clear_document_interview(db: Session, document: Document) -> None:
    """Forget the saved Docassemble session and file info and return the
    document to in_progress with a new revision. Not allowed once exported."""
    queue_document_file_removal(db, document)
    revised_at = next_document_revision(document.updated_at)
    statement = (
        update(Document)
        .where(
            Document.id == document.id,
            Document.project_id == document.project_id,
            Document.form_id == document.form_id,
            Document.status != "exported",
        )
        .values(
            docassemble_session=None,
            docassemble_secret=None,
            interview_path=None,
            file_name=None,
            file_path=None,
            status="in_progress",
            updated_at=revised_at,
        )
    )
    try:
        result = db.execute(statement)
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=500, detail="Could not reset document interview") from exc
    if result.rowcount != 1:
        if document.status == "exported":
            raise HTTPException(status_code=409, detail="Document has already been exported")
        raise HTTPException(status_code=409, detail="Document interview session is missing")
    db.refresh(document)

def token_document_interview(
    value: str,
    document: Document,
    project: Project,
    form_id: str,
) -> tuple[InterviewToken, bool]:
    """Check an interview token against the document: same ids, same revision,
    same session. Returns the token and whether the session is saved. 409 on any
    mismatch."""
    token = read_interview_token(value)
    if (
        token is None
        or token.document_id != document.id
        or token.project_id != project.id
        or token.form_id != form_id
        or token.revision != document_revision(document)
    ):
        raise HTTPException(status_code=409, detail="Document interview session is missing")

    saved_session = has_saved_interview(document)
    if saved_session:
        interview, session, secret = document_interview(document)
        if (
            token.interview_path != interview
            or token.session != session
            or token.secret != secret
        ):
            raise HTTPException(status_code=409, detail="Document interview session is missing")
    elif (
        document.docassemble_session is not None
        or document.docassemble_secret is not None
        or document.interview_path is not None
    ):
        raise HTTPException(status_code=409, detail="Document interview session is missing")
    return token, saved_session


def download_filename(form: Form, project: Project) -> str:
    """Download name: form, project and today's date."""
    form_name = safe_filename(form.name, "document")
    project_name = safe_filename(project.name, "project")
    generated_on = datetime.now(UTC).date().isoformat()
    return f"{form_name} - {project_name} - {generated_on}.pdf"


def docassemble_download_url(question: Any) -> str:
    """The PDF URL from the final question. It must be on the configured
    Docassemble origin, because the backend fetches it with the API key. 409 if
    the interview isn't finished."""
    if not isinstance(question, Mapping) or not question.get("final"):
        raise HTTPException(status_code=409, detail="Document is not ready for download")
    download_url = question.get("downloadUrl")
    if not isinstance(download_url, str):
        raise HTTPException(status_code=502, detail="Unexpected response from Docassemble")
    try:
        requested_url = urlsplit(download_url)
        configured_url = urlsplit(DOCASSEMBLE_URL)
        requested_origin = (
            requested_url.scheme.lower(),
            requested_url.hostname,
            (
                requested_url.port
                if requested_url.port is not None
                else 443 if requested_url.scheme.lower() == "https" else 80
            ),
        )
        configured_origin = (
            configured_url.scheme.lower(),
            configured_url.hostname,
            (
                configured_url.port
                if configured_url.port is not None
                else 443 if configured_url.scheme.lower() == "https" else 80
            ),
        )
    except ValueError as exc:
        raise HTTPException(status_code=502, detail="Unexpected response from Docassemble") from exc
    if (
        not requested_url.scheme
        or not requested_url.netloc
        or requested_url.username is not None
        or requested_url.password is not None
        or requested_origin != configured_origin
    ):
        raise HTTPException(status_code=502, detail="Unexpected response from Docassemble")
    return download_url


def checkbox_variables(
    question: Any,
    variables: dict[str, Any],
) -> dict[str, Any]:
    """Convert the frontend's {label: true} checkbox selections into the DADict
    structure Docassemble expects."""
    if not isinstance(question, Mapping):
        raise HTTPException(status_code=502, detail="Unexpected response from Docassemble")
    posted_variables = dict(variables)
    fields = question.get("fields")
    if not isinstance(fields, list):
        return posted_variables
    for field in fields:
        if (
            not isinstance(field, Mapping)
            or str(field.get("datatype", "")).lower() != "checkboxes"
        ):
            continue
        variable = field.get("variable_name")
        selection = variables.get(variable) if isinstance(variable, str) else None
        if not isinstance(selection, Mapping):
            continue
        choices = field.get("choices")
        if not isinstance(choices, list):
            continue
        elements = {}
        for choice in choices:
            if isinstance(choice, Mapping) and choice.get("variable_name"):
                elements[choice["label"]] = bool(selection.get(choice["label"]))
        posted_variables[variable] = {
            "_class": "docassemble.base.util.DADict",
            "instanceName": variable,
            "elements": elements,
            "gathered": True,
            "auto_gather": True,
            "ask_number": False,
            "ask_object_type": False,
            "complete_attribute": None,
            "minimum_number": None,
            "object_type": None,
            "object_type_parameters": {},
            "revisit": True,
        }
    return posted_variables


def interview_values(question: Any, session_values: dict[str, Any]) -> dict[str, Any]:
    """Values to refill the current screen: the saved draft for this question if
    there is one, otherwise the session's variables. Checkbox dicts are turned
    back into selections and dates are cut to YYYY-MM-DD."""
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
        if str(field.get("datatype", "")).lower() == "checkboxes" and isinstance(value, Mapping):
            if value.get("_class") == "docassemble.base.util.DADict":
                value = value["elements"]
            choices = field.get("choices")
            if isinstance(choices, list):
                selected_values = {}
                for choice in choices:
                    if not isinstance(choice, Mapping):
                        continue
                    label = choice.get("label")
                    if isinstance(label, str) and value.get(label):
                        selected_values[label] = True
                values[variable] = selected_values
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
    """Docassemble's internal name for the current question, or None."""
    if not isinstance(question, Mapping):
        raise HTTPException(status_code=502, detail="Unexpected response from Docassemble")
    question_name = question.get("questionName")
    return question_name if isinstance(question_name, str) else None


def save_completed_document(
    db: Session,
    document: Document,
    question: dict[str, Any],
    interview: str,
    session: str,
    secret: str | None,
) -> None:
    if document.status == "completed" and document.file_path and document_file(document).is_file():
        return
    download_url = docassemble_download_url(question)
    try:
        response = requests.get(download_url, headers=DOCASSEMBLE_HEADERS, timeout=30, allow_redirects=False)
        response.raise_for_status()
    except requests.RequestException as exc:
        raise HTTPException(status_code=502, detail="Could not retrieve the generated PDF. Please try again.") from exc
    if not 200 <= response.status_code < 300:
        raise HTTPException(status_code=502, detail="Unexpected response from Docassemble")
    file_path = store_document_pdf(db, document, response.content)
    form = db.get(Form, document.form_id)
    advance_document_revision(db, document, {
        "file_path": file_path,
        "file_name": download_filename(form, document.project),
        "status": "completed",
        "docassemble_session": session,
        "docassemble_secret": secret,
        "interview_path": interview,
    })


def interview_response(
    db: Session,
    document: Document,
    interview: str,
    session: str,
    secret: str | None,
    saved_session: bool,
) -> dict[str, Any]:
    """Current question, field values and a fresh interview token. saved_session
    says whether the session is stored on the document."""
    question = current_question(interview, session, secret)
    values = interview_values(question, current_variables(interview, session, secret))
    if question.get("final"):
        save_completed_document(db, document, question, interview, session, secret)
        saved_session = True
    return {
        "document_id": document.id,
        "question": question,
        "updated_at": document.updated_at,
        "values": values,
        "interview_token": token_for_interview(
            document.id,
            document.project_id,
            document.form_id,
            document_revision(document),
            interview,
            session,
            secret,
        ),
        "saved_session": saved_session,
    }


@router.post("/{form_id}/interview")
def open_interview(
    form_id: str,
    project: Project = Depends(get_project),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Resume the saved session, or start a new one that is not stored until the
    first save. 409 if the document is exported."""
    form = assigned_form(form_id, project, db, require_interview=False)
    document = form_document(project.id, form_id, db)
    if document is None:
        if form.interview_path is None:
            raise HTTPException(status_code=409, detail="This form's interview is not available")
        document = get_or_create_document(project, form, db)

    with serialized_document_operation(db):
        db.refresh(document)
        if document.status == "exported":
            raise HTTPException(status_code=409, detail="Document has already been exported")
        acquire_edit_lock(db, document, user)
        if has_saved_interview(document):
            interview, session, secret = document_interview(document)
            return interview_response(db, document, interview, session, secret, True)
        if form.interview_path is None:
            raise HTTPException(status_code=409, detail="This form's interview is not available")
        session_data = start_session(form.interview_path)
        return interview_response(
            db,
            document,
            form.interview_path,
            session_data.session,
            session_data.secret,
            False,
        )


@router.put("/{form_id}/interview")
def save_interview(
    form_id: str,
    body: InterviewSave,
    project: Project = Depends(get_project),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Store unsent answers on the current screen as a draft in Docassemble
    without advancing, then save the session on the document. Needs the edit
    lock."""
    assigned_form(form_id, project, db, require_interview=False)
    document = form_document(project.id, form_id, db)
    if document is None:
        raise HTTPException(status_code=409, detail="Document interview session is missing")

    with serialized_document_operation(db):
        db.refresh(document)
        if document.status == "exported":
            raise HTTPException(status_code=409, detail="Document has already been exported")
        require_edit_lock(document, user)
        token, _ = token_document_interview(body.interview_token, document, project, form_id)
        question = current_question(token.interview_path, token.session, token.secret)
        if question.get("final"):
            return interview_response(db, document, token.interview_path, token.session, token.secret, True)
        draft = {
            "question_name": interview_question_name(question),
            "variables": body.variables,
        }
        post_session(
            token.interview_path,
            token.session,
            token.secret,
            {INTERVIEW_DRAFT_VARIABLE: draft},
            evaluate_question=False,
            response_json=False,
        )
        queue_document_file_removal(db, document)
        updated_at = advance_document_revision(
            db,
            document,
            {
                "docassemble_session": token.session,
                "docassemble_secret": token.secret,
                "interview_path": token.interview_path,
                "file_name": None,
                "file_path": None,
                "status": "in_progress",
            },
        )
        return {
            "updated_at": updated_at,
            "interview_token": token_for_interview(
                document.id,
                document.project_id,
                document.form_id,
                document_revision(document),
                token.interview_path,
                token.session,
                token.secret,
            ),
            "saved_session": True,
        }


@router.post("/{form_id}/interview/answer")
def answer_interview(
    form_id: str,
    body: InterviewAnswer,
    project: Project = Depends(get_project),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Submit the current screen and return the next question. Needs the edit
    lock."""
    assigned_form(form_id, project, db, require_interview=False)
    document = form_document(project.id, form_id, db)
    if document is None:
        raise HTTPException(status_code=409, detail="Document interview session is missing")

    with serialized_document_operation(db):
        db.refresh(document)
        if document.status == "exported":
            raise HTTPException(status_code=409, detail="Document has already been exported")
        require_edit_lock(document, user)
        token, saved_session = token_document_interview(
            body.interview_token,
            document,
            project,
            form_id,
        )
        current_question_response = current_question(
            token.interview_path,
            token.session,
            token.secret,
        )
        if current_question_response.get("final"):
            question = current_question_response
        else:
            question = post_session(
                token.interview_path,
                token.session,
                token.secret,
                {
                    **checkbox_variables(current_question_response, body.variables),
                    INTERVIEW_DRAFT_VARIABLE: None,
                },
                question_name=body.questionName,
                event_list=body.eventList,
            )
        values = interview_values(
            question,
            current_variables(token.interview_path, token.session, token.secret),
        )
        if question.get("final"):
            save_completed_document(db, document, question, token.interview_path, token.session, token.secret)
            saved_session = True
        elif saved_session:
            queue_document_file_removal(db, document)
            advance_document_revision(db, document, {
                "file_name": None,
                "file_path": None,
                "status": "in_progress",
            })
        return {
            "question": question,
            "updated_at": document.updated_at,
            "values": values,
            "interview_token": token_for_interview(
                document.id,
                document.project_id,
                document.form_id,
                document_revision(document),
                token.interview_path,
                token.session,
                token.secret,
            ),
            "saved_session": saved_session,
        }


@router.delete("/{form_id}/interview")
def reset_interview(
    form_id: str,
    project: Project = Depends(get_project),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Discard saved progress and start a new session. Needs the edit lock."""
    form = assigned_form(form_id, project, db, require_interview=False)
    document = form_document(project.id, form_id, db)
    created = document is None
    if document is None:
        if form.interview_path is None:
            raise HTTPException(status_code=409, detail="This form's interview is not available")
        document = get_or_create_document(project, form, db)

    with serialized_document_operation(db):
        db.refresh(document)
        if document.status == "exported":
            raise HTTPException(status_code=409, detail="Document has already been exported")
        if created:
            acquire_edit_lock(db, document, user)
        else:
            require_edit_lock(document, user)
        if form.interview_path is None:
            raise HTTPException(status_code=409, detail="This form's interview is not available")
        clear_document_interview(db, document)
        session_data = start_session(form.interview_path)
        return interview_response(
            db,
            document,
            form.interview_path,
            session_data.session,
            session_data.secret,
            False,
        )
