from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from typing import Any, Iterator, Literal
from io import BytesIO
from urllib.parse import quote
from zipfile import ZipFile, ZIP_DEFLATED

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict
from sqlalchemy import ColumnElement, or_, update
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.auth import get_current_user, get_project, recheck_project_access
from app.db import get_db
from app.document_files import REVIEW_PDF, document_file, finish_document_files, safe_filename, validate_pdf
from app.project_activity import touch_project
from app.routers.profile_answer_helpers import normalize_profile_answer, project_answer_values
from app.routers.profile_mapping_helpers import (
    profile_mapping_rows,
    resolve_profile_mapping_rows,
    resolved_profile_mapping_answers,
)
from app.routers.users import Name
from models import (
    Document,
    Form,
    ProfileQuestionType,
    Project,
    User,
    UserProfileQuestion,
    UserProfileQuestionField,
    utcnow,
)


router = APIRouter(prefix="/api/projects/{project_id}/documents", tags=["documents"])

LOCK_TIMEOUT = timedelta(minutes=30)


class LockOut(BaseModel):
    locked_by: str | None
    locked_by_name: str | None
    expires_at: datetime | None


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

def to_profile_answer_out(
    field: UserProfileQuestionField,
    question: UserProfileQuestion,
    answer: str | None,
) -> ProfileAnswerOut:
    """One autofill value: the question, the Docassemble variable it fills, and
    the answer already mapped for that variable."""
    return ProfileAnswerOut(
        question_id=question.id,
        question=question.question,
        question_type=question.question_type,
        choices=question.choices,
        is_enabled=question.is_enabled,
        field_name=field.field_name,
        answer=answer,
    )


def get_document(
    doc_id: int,
    project: Project = Depends(get_project),
    db: Session = Depends(get_db),
) -> Document:
    """The document, if it belongs to this project. 404 otherwise."""
    doc = db.get(Document, doc_id)
    if doc is None or doc.project_id != project.id:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


def lock_out(doc: Document) -> LockOut:
    holder = doc.lock_holder
    return LockOut(
        locked_by=doc.locked_by,
        locked_by_name=holder.name if holder else None,
        expires_at=doc.lock_expires_at,
    )


def locked_error(doc: Document) -> HTTPException:
    name = doc.lock_holder.name if doc.lock_holder else "Another user"
    return HTTPException(status_code=423, detail=f"{name} is editing this document")


def require_edit_lock(doc: Document, user: User) -> None:
    if doc.locked_by is None:
        raise HTTPException(status_code=423, detail="You do not hold the edit lock")
    if doc.locked_by != user.id:
        raise locked_error(doc)


@contextmanager
def serialized_document_operation(db: Session) -> Iterator[None]:
    db.rollback()
    try:
        db.connection().exec_driver_sql("BEGIN IMMEDIATE")
    except OperationalError as exc:
        db.rollback()
        raise HTTPException(status_code=503, detail="Could not acquire document edit lock") from exc
    try:
        recheck_project_access(db)
        yield
        db.commit()
    except BaseException:
        finish_document_files(db, False)
        db.rollback()
        raise
    else:
        finish_document_files(db, True)


def set_lock(
    db: Session,
    doc: Document,
    holder_id: str | None,
    expires_at: datetime | None,
    condition: ColumnElement[bool],
) -> bool:
    result = db.execute(
        update(Document)
        .where(Document.id == doc.id, condition)
        .values(locked_by=holder_id, lock_expires_at=expires_at, updated_at=Document.updated_at)
    )
    db.refresh(doc)
    return result.rowcount == 1

def acquire_edit_lock(db: Session, doc: Document, user: User) -> None:
    now = utcnow()
    available = or_(
        Document.locked_by.is_(None),
        Document.locked_by == user.id,
        Document.lock_expires_at <= now,
    )
    if not set_lock(db, doc, user.id, now + LOCK_TIMEOUT, available):
        raise locked_error(doc)


@router.post("/{doc_id}/lock", response_model=LockOut)
def acquire_lock(
    doc: Document = Depends(get_document),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LockOut:
    with serialized_document_operation(db):
        db.refresh(doc)
        acquire_edit_lock(db, doc, user)
        return lock_out(doc)


@router.put("/{doc_id}/lock", response_model=LockOut)
def refresh_lock(
    doc: Document = Depends(get_document),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LockOut:
    with serialized_document_operation(db):
        db.refresh(doc)
        if not set_lock(db, doc, user.id, utcnow() + LOCK_TIMEOUT, Document.locked_by == user.id):
            if doc.locked_by is None:
                raise HTTPException(status_code=409, detail="You do not hold the edit lock")
            raise locked_error(doc)
        return lock_out(doc)


@router.delete("/{doc_id}/lock", status_code=204)
def release_lock(
    doc: Document = Depends(get_document),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    with serialized_document_operation(db):
        db.refresh(doc)
        set_lock(db, doc, None, None, Document.locked_by == user.id)
        return Response(status_code=204)


@router.get("", response_model=list[DocumentOut])
def list_documents(
    form_id: str | None = None,
    project: Project = Depends(get_project),
    db: Session = Depends(get_db),
) -> list[Document]:
    """The project's documents, optionally for one form."""
    query = db.query(Document).filter(Document.project_id == project.id)
    if form_id is not None:
        query = query.filter(Document.form_id == form_id)
    return query.order_by(Document.id).all()


@router.get("/bundle")
def download_bundle(
    project: Project = Depends(get_project),
    db: Session = Depends(get_db),
) -> Response:
    with serialized_document_operation(db):
        documents = db.query(Document).join(Form, Form.id == Document.form_id).filter(
            Form.is_enabled.is_(True),
            Document.project_id == project.id,
            Document.status == "completed",
        ).order_by(Document.id).all()
        if not documents:
            raise HTTPException(status_code=409, detail="There are no completed documents to download.")
        archive = BytesIO()
        used_names = {"review-information.pdf"}
        try:
            with ZipFile(archive, "w", compression=ZIP_DEFLATED) as bundle:
                for document in documents:
                    content = document_file(document).read_bytes()
                    validate_pdf(content)
                    filename = safe_filename(document.file_name or "", f"document-{document.id}.pdf")
                    if filename in used_names:
                        filename = f"{filename.removesuffix('.pdf')} - {document.id}.pdf"
                    used_names.add(filename)
                    bundle.writestr(filename, content)
                review = REVIEW_PDF.read_bytes()
                validate_pdf(review)
                bundle.writestr("review-information.pdf", review)
        except OSError as exc:
            raise HTTPException(status_code=409, detail="A saved PDF is unavailable. Open the completed forms to regenerate it, then try again.") from exc
        filename = f"{safe_filename(project.name, 'project')} - {datetime.now(UTC).date().isoformat()}.zip"
        return Response(
            content=archive.getvalue(),
            media_type="application/zip",
            headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}"},
        )


@router.get("/{doc_id}/download")
def download_document(
    doc_id: int,
    project: Project = Depends(get_project),
    db: Session = Depends(get_db),
) -> Response:
    with serialized_document_operation(db):
        document = get_document(doc_id, project, db)
        if document.status != "completed":
            raise HTTPException(status_code=409, detail="Complete the form before generating this document.")
        try:
            content = document_file(document).read_bytes()
        except OSError as exc:
            raise HTTPException(status_code=409, detail="The saved PDF is unavailable. Open the form to regenerate it.") from exc
        validate_pdf(content)
        form = db.get(Form, document.form_id)
        filename = (
            f"{safe_filename(form.name, 'document')} - "
            f"{safe_filename(project.name, 'project')} - {datetime.now(UTC).date().isoformat()}.pdf"
        )
        return Response(
            content=content,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}"},
        )


@router.get("/{doc_id}", response_model=DocumentOut)
def read_document(doc: Document = Depends(get_document)) -> Document:
    return doc


@router.get("/{doc_id}/profile-answers", response_model=list[ProfileAnswerOut])
def list_profile_answers(
    doc: Document = Depends(get_document),
    db: Session = Depends(get_db),
) -> list[ProfileAnswerOut]:
    rows = resolved_profile_mapping_answers(doc.project_id, doc.form_id, db)
    return [
        to_profile_answer_out(field, question, answer)
        for field, question, _, answer in rows
    ]


@router.put("/{doc_id}/profile-answers", response_model=list[ProfileAnswerOut])
def update_profile_answers(
    body: ProfileAnswersUpdate,
    doc: Document = Depends(get_document),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ProfileAnswerOut]:
    """Save questionnaire answers through a form's mapping. Every id must be
    mapped to this form and applicable under the answers as they would be after
    the update (404 if not). Nothing is saved if any value is invalid."""
    with serialized_document_operation(db):
        db.refresh(doc)
        if doc.status == "exported":
            raise HTTPException(status_code=409, detail="Document has already been exported")
        require_edit_lock(doc, user)

        all_rows = profile_mapping_rows(doc.project_id, doc.form_id, db)
        mapped_questions = {question.id: question for _, question, _ in all_rows}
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
        prospective_answers = project_answer_values(doc.project_id, db)
        prospective_answers.update(normalized)
        rows = resolve_profile_mapping_rows(all_rows, prospective_answers)
        applicable_question_ids = {question.id for _, question, _ in rows}
        inactive = sorted(set(normalized) - applicable_question_ids)
        if inactive:
            raise HTTPException(
                status_code=404,
                detail=(
                    "Profile questions are not mapped to this form under the current conditions: "
                    + ", ".join(inactive)
                ),
            )

        answers_by_question = {answer.question_id: answer for _, _, answer in all_rows}
        touch_project(db, doc.project_id)
        for question_id, answer in normalized.items():
            answers_by_question[question_id].answer = answer

        rows = resolved_profile_mapping_answers(doc.project_id, doc.form_id, db)
        return [
            to_profile_answer_out(field, question, answer)
            for field, question, _, answer in rows
        ]


@router.patch("/{doc_id}", response_model=DocumentOut)
def update_document(
    body: DocumentUpdate,
    doc: Document = Depends(get_document),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Document:
    with serialized_document_operation(db):
        db.refresh(doc)
        if doc.status == "exported":
            raise HTTPException(status_code=409, detail="Document has already been exported")
        require_edit_lock(doc, user)
        if body.title is not None:
            doc.title = body.title
        if body.status is not None:
            doc.status = body.status
        return doc
