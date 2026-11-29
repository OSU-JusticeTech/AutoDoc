from fastapi import HTTPException
from sqlalchemy import delete, exists, select, tuple_, union_all
from sqlalchemy.orm import Session

from app.routers.forms import delete_session
from models import Document, InterviewSession


def purge_project_sessions(db: Session, project_id: str, form_id: str | None = None) -> None:
    if not project_id:
        raise ValueError("Project ID is required to purge interview sessions")
    references = union_all(
        select(InterviewSession.project_id, InterviewSession.form_id,
               InterviewSession.interview_path, InterviewSession.session_id),
        select(Document.project_id, Document.form_id, Document.interview_path,
               Document.docassemble_session).where(Document.docassemble_session.is_not(None)),
    ).subquery()
    ref = references.c
    scope = ref.project_id.is_not_distinct_from(project_id)
    tracked = delete(InterviewSession).where(InterviewSession.project_id == project_id)
    if form_id is not None:
        scope = scope & ref.form_id.is_not_distinct_from(form_id)
        tracked = tracked.where(InterviewSession.form_id == form_id)
    identities = select(ref.interview_path, ref.session_id).where(scope).distinct()
    shared = exists().where(~scope, tuple_(ref.interview_path, ref.session_id).in_(identities))
    if db.scalar(select(shared)):
        raise HTTPException(status_code=409, detail="The interview session has conflicting ownership records.")
    for interview, session in db.execute(identities):
        delete_session(interview, session)
    db.execute(tracked)
