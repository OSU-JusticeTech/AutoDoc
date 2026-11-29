from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.auth import get_accessible_project, get_current_user, get_project
from app.db import get_db
from app.project_cleanup import finish_requested_cleanup, start_cleanup
from app.routers.project_documents import serialized_document_operation
from app.routers.users import Name, UserOut
from models import Document, Form, Project, ProjectAssignedForm, ProjectProfileAnswer, User, UserProfileQuestion

router = APIRouter(prefix="/api/projects", tags=["projects"])


class ProjectCreate(BaseModel):
    name: Name


class MemberInvite(BaseModel):
    username: Name


class ProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    owner_id: str
    created_at: datetime | None
    last_activity_at: datetime
    expires_at: datetime | None
    deactivated_at: datetime | None
    cleanup_action: str | None
    members: list[UserOut]


@router.post("", response_model=ProjectOut, status_code=201)
def create_project(
    body: ProjectCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Project:
    """New project owned by the caller. Gets a blank answer row for every enabled
    questionnaire question and an assignment for each default form."""
    enabled_questions = db.query(UserProfileQuestion).filter(UserProfileQuestion.is_enabled.is_(True)).all()
    project = Project(name=body.name, owner_id=user.id, members=[user])
    db.add(project)
    db.flush()
    for question in enabled_questions:
        db.add(ProjectProfileAnswer(project_id=project.id, question_id=question.id, answer=None))
    default_forms = db.query(Form).filter(
        Form.is_default.is_(True), Form.is_enabled.is_(True)
    ).order_by(Form.priority, Form.id).all()
    for form in default_forms:
        db.add(ProjectAssignedForm(project_id=project.id, form_id=form.id))
    db.commit()
    return project


@router.get("", response_model=list[ProjectOut])
def list_projects(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Project]:
    """The caller's projects. Admins see all of them."""
    query = db.query(Project)
    if not user.is_admin:
        query = query.filter(Project.members.any(User.id == user.id))
    return query.order_by(Project.created_at.desc(), Project.id).all()


@router.get("/{project_id}", response_model=ProjectOut)
def read_project(project: Project = Depends(get_accessible_project)) -> Project:
    """One project with its members."""
    return project


@router.post("/{project_id}/members", response_model=ProjectOut)
def invite_member(
    body: MemberInvite,
    project: Project = Depends(get_project),
    db: Session = Depends(get_db),
) -> Project:
    """Add an existing account to the project by username. Any member can do
    this, there is no owner check."""
    with serialized_document_operation(db):
        invited = db.query(User).filter(User.username == body.username).first()
        if invited is None:
            raise HTTPException(status_code=404, detail="No account with that username")
        if invited not in project.members:
            project.members.append(invited)
    return project


def managed_project(db: Session, project_id: str, user: User) -> Project:
    if user.is_disabled or user.must_reset_password:
        raise HTTPException(status_code=401, detail="Not signed in")
    project = get_accessible_project(project_id, user, db)
    if not user.is_admin and project.owner_id != user.id:
        raise HTTPException(status_code=403, detail="Only the project owner or an administrator can do this.")
    return project


@router.delete("/{project_id}/members/{user_id}", response_model=ProjectOut)
def remove_member(
    project_id: str, user_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> Project:
    with serialized_document_operation(db):
        project = managed_project(db, project_id, user)
        member = db.get(User, user_id)
        if member is None or member not in project.members:
            raise HTTPException(status_code=404, detail="Project member not found.")
        if member.id == project.owner_id or member.is_admin:
            raise HTTPException(status_code=409, detail="Owner and administrator access cannot be removed.")
        project.members.remove(member)
        db.query(Document).filter_by(project_id=project_id, locked_by=user_id).update(
            {Document.locked_by: None, Document.lock_expires_at: None}
        )
    return project


@router.post("/{project_id}/deactivate", response_model=ProjectOut)
def deactivate_project(
    project_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> Project:
    with serialized_document_operation(db):
        project = managed_project(db, project_id, user)
        if project.cleanup_action == "delete":
            raise HTTPException(status_code=409, detail="This project is being deleted.")
        start_cleanup(db, project, "deactivate")
    finish_requested_cleanup(db, project_id)
    return get_accessible_project(project_id, user, db)


@router.delete("/{project_id}", status_code=204)
def delete_project(
    project_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> Response:
    with serialized_document_operation(db):
        start_cleanup(db, managed_project(db, project_id, user), "delete")
    finish_requested_cleanup(db, project_id)
    return Response(status_code=204)
