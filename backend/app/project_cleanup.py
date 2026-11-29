import logging
from shutil import rmtree

from fastapi import HTTPException
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.config import DOCUMENT_STORAGE_DIR
from app.interview_cleanup import purge_project_sessions
from app.routers.project_documents import serialized_document_operation
from models import Document, PROJECT_RETENTION, Project, ProjectAssignedForm, ProjectProfileAnswer, project_members, utcnow


logger = logging.getLogger(__name__)


def start_cleanup(db: Session, project: Project, action: str) -> None:
    if project.deactivated_at is None:
        project.deactivated_at = utcnow()
        project.cleanup_action = action
        db.query(ProjectProfileAnswer).filter_by(project_id=project.id).delete()
        db.query(Document).filter_by(project_id=project.id).update(
            {Document.locked_by: None, Document.lock_expires_at: None}
        )
    if action == "delete":
        project.cleanup_action = "delete"


def finish_cleanup(db: Session, project_id: str) -> None:
    with serialized_document_operation(db):
        project = db.get(Project, project_id)
        if project is None or not project.cleanup_action:
            return
        for (document_id,) in db.query(Document.id).filter_by(project_id=project_id):
            directory = DOCUMENT_STORAGE_DIR / str(document_id)
            try:
                rmtree(directory)
            except FileNotFoundError:
                pass
        purge_project_sessions(db, project_id)
        db.query(Document).filter_by(project_id=project_id).delete()
        db.query(ProjectAssignedForm).filter_by(project_id=project_id).delete()
        if project.cleanup_action == "delete":
            db.execute(project_members.delete().where(project_members.c.project_id == project_id))
            db.query(Project).filter_by(id=project_id).delete()
        else:
            project.cleanup_action = None


def finish_requested_cleanup(db: Session, project_id: str) -> None:
    try:
        finish_cleanup(db, project_id)
    except (HTTPException, OSError) as exc:
        logger.warning("Cleanup pending for project %s", project_id)
        raise HTTPException(status_code=503, detail="Project access is closed. Cleanup is pending and will retry automatically.") from exc


def clean_expired_projects(db: Session) -> None:
    due = db.query(Project.id).filter(or_(
        Project.cleanup_action.is_not(None),
        Project.deactivated_at.is_(None) & (Project.last_activity_at <= utcnow() - PROJECT_RETENTION),
    )).all()
    for (project_id,) in due:
        try:
            with serialized_document_operation(db):
                project = db.get(Project, project_id)
                if project is None:
                    continue
                if project.deactivated_at is None and project.expires_at <= utcnow():
                    start_cleanup(db, project, "deactivate")
            finish_cleanup(db, project_id)
        except Exception:
            logger.exception("Could not finish cleanup for project %s", project_id)
