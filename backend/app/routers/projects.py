from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.auth import get_current_user, get_project
from app.db import get_db
from app.routers.users import Name, UserOut
from models import Form, Project, ProjectAssignedForm, ProjectProfileAnswer, User, UserProfileQuestion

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
def read_project(project: Project = Depends(get_project)) -> Project:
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
    invited = db.query(User).filter(User.username == body.username).first()
    if invited is None:
        raise HTTPException(status_code=404, detail="No account with that username")
    if invited not in project.members:
        project.members.append(invited)
        db.commit()
    return project
