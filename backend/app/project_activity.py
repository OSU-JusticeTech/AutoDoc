from fastapi import HTTPException
from sqlalchemy.orm import Session

from models import Project, utcnow


def require_active_project(project: Project) -> None:
    if project.deactivated_at is not None or project.expires_at <= utcnow():
        raise HTTPException(status_code=410, detail="This project is no longer active.")


def touch_project(db: Session, project_id: str) -> None:
    project = db.get(Project, project_id)
    require_active_project(project)
    project.last_activity_at = utcnow()
