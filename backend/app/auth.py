from fastapi import Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.db import get_db
from models import Project, User


# ponytail: placeholder identity, NOT security. The caller just claims an id in
# the X-User-Id header and anyone can claim any id. Replace the body of this
# function with real sign-in (session/token) before real client data goes in;
# every router goes through here, so nothing else has to change.
def get_current_user(
    x_user_id: int | None = Header(default=None),
    db: Session = Depends(get_db),
) -> User:
    user = db.get(User, x_user_id) if x_user_id is not None else None
    if user is None:
        raise HTTPException(status_code=401, detail="Not signed in")
    return user


def get_project(
    project_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Project:
    project = db.get(Project, project_id)
    # 404 rather than 403 so non-members can't tell the project exists.
    if project is None or not (user.is_admin or user in project.members):
        raise HTTPException(status_code=404, detail="Project not found")
    return project
