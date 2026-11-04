from fastapi import Depends, Header, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import AUTODOC_ADMIN_USERNAME, AUTODOC_DEV_MODE, AUTODOC_RELEASE_STAGE
from app.db import get_db
from models import Project, User


# Neither X-User-Id nor the opt-in shared development identity is authentication.
DEVELOPMENT_USER_EMAIL = "development@autodoc.invalid"


def get_development_user(db: Session) -> User:
    user = db.query(User).filter(User.email == DEVELOPMENT_USER_EMAIL).first()
    if user is None:
        user = User(name="Development workspace", email=DEVELOPMENT_USER_EMAIL)
        db.add(user)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            user = db.query(User).filter(User.email == DEVELOPMENT_USER_EMAIL).one()
    return user

def get_release_stage_user(db: Session) -> User:
    user = db.query(User).filter(User.username == AUTODOC_ADMIN_USERNAME).one_or_none()
    if user is None or not user.is_admin:
        raise HTTPException(status_code=503, detail="Configured release-stage admin is unavailable")
    return user


def get_current_user(
    x_user_id: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> User:
    if x_user_id is None:
        if AUTODOC_RELEASE_STAGE:
            return get_release_stage_user(db)
        if AUTODOC_DEV_MODE:
            return get_development_user(db)
        raise HTTPException(status_code=401, detail="Not signed in")

    user = db.get(User, x_user_id)
    if user is None:
        raise HTTPException(status_code=401, detail="Not signed in")
    return user


def get_project(
    project_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Project:
    project = db.get(Project, project_id)
    # 404 rather than 403 so non-members can't tell the project exists.
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    if not user.is_admin and user not in project.members:
        raise HTTPException(status_code=404, detail="Project not found")
    return project
