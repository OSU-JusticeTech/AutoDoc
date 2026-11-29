from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import get_admin, hash_password, new_temporary_password, new_username
from app.db import get_db
from models import Document, Project, User, project_members

router = APIRouter(prefix="/api/admin", tags=["admin"], dependencies=[Depends(get_admin)])


class TemporaryCredentials(BaseModel):
    id: str
    username: str
    temporary_password: str


class ProjectRef(BaseModel):
    id: str
    name: str


class AdminUserOut(BaseModel):
    id: str
    username: str | None
    must_reset_password: bool
    is_disabled: bool
    projects: list[ProjectRef]


class DisableUpdate(BaseModel):
    is_disabled: bool


def admin_user_out(user: User, db: Session) -> AdminUserOut:
    """One account as the admin view sees it, with its projects."""
    rows = (
        db.query(Project.id, Project.name)
        .join(project_members, Project.id == project_members.c.project_id)
        .filter(project_members.c.user_id == user.id)
        .all()
    )
    return AdminUserOut(
        id=user.id,
        username=user.username,
        must_reset_password=user.must_reset_password,
        is_disabled=user.is_disabled,
        projects=[ProjectRef(id=project_id, name=name) for project_id, name in rows],
    )


@router.post("/users", response_model=TemporaryCredentials, status_code=201)
def create_account(db: Session = Depends(get_db)) -> TemporaryCredentials:
    username = new_username(db)
    password = new_temporary_password()
    user = User(
        name=username,
        username=username,
        password_hash=hash_password(password),
        must_reset_password=True,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Could not create the account, try again") from exc
    return TemporaryCredentials(id=user.id, username=username, temporary_password=password)


@router.post("/users/{user_id}/reset-password", response_model=TemporaryCredentials)
def reset_password(user_id: str, db: Session = Depends(get_db)) -> TemporaryCredentials:
    """New temporary password for an existing login account. Puts it back in the
    must-reset state and revokes its tokens."""
    user = db.get(User, user_id)
    if user is None or user.username is None:
        raise HTTPException(status_code=404, detail="User not found")
    password = new_temporary_password()
    user.password_hash = hash_password(password)
    user.must_reset_password = True
    user.token_version += 1
    db.commit()
    return TemporaryCredentials(id=user.id, username=user.username, temporary_password=password)


@router.get("/users", response_model=list[AdminUserOut])
def list_users(db: Session = Depends(get_db)) -> list[AdminUserOut]:
    """Every user with their projects and account flags."""
    memberships = (
        db.query(project_members.c.user_id, Project.id, Project.name)
        .join(Project, Project.id == project_members.c.project_id)
        .all()
    )
    projects_by_user: dict[str, list[ProjectRef]] = {}
    for user_id, project_id, project_name in memberships:
        projects_by_user.setdefault(user_id, []).append(ProjectRef(id=project_id, name=project_name))
    users = db.query(User).order_by(User.created_at).all()
    return [
        AdminUserOut(
            id=user.id,
            username=user.username,
            must_reset_password=user.must_reset_password,
            is_disabled=user.is_disabled,
            projects=projects_by_user.get(user.id, []),
        )
        for user in users
    ]

@router.patch("/users/{user_id}", response_model=AdminUserOut)
def set_disabled(
    user_id: str,
    body: DisableUpdate,
    admin: User = Depends(get_admin),
    db: Session = Depends(get_db),
) -> AdminUserOut:
    """Disable or re-enable an account. Changing the state revokes its tokens.
    An admin can't disable their own account."""
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    if user.id == admin.id:
        raise HTTPException(status_code=409, detail="You cannot disable your own account")
    if user.is_disabled != body.is_disabled:
        user.is_disabled = body.is_disabled
        user.token_version += 1
        if body.is_disabled:
            db.query(Document).filter_by(locked_by=user.id).update(
                {Document.locked_by: None, Document.lock_expires_at: None}
            )
        db.commit()
    return admin_user_out(user, db)
