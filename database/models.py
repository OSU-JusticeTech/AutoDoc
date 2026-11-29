from datetime import UTC, datetime, timedelta
from typing import Literal, get_args
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    JSON,
    String,
    Table,
    UniqueConstraint,
    false,
    true,
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


def utcnow() -> datetime:
    """Current UTC time, naive, which is how the DateTime columns store it."""
    current_time = datetime.now(UTC)
    return current_time.replace(tzinfo=None)


def new_guid() -> str:
    """Users and projects get random GUID ids so they can't be guessed or counted."""
    return str(uuid4())


# Which students can see which project. The owner is a member too.
project_members = Table(
    "project_members",
    Base.metadata,
    Column("project_id", ForeignKey("projects.id"), primary_key=True),
    Column("user_id", ForeignKey("users.id"), primary_key=True),
)


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=new_guid)
    name = Column(String, nullable=False)
    username = Column(String, unique=True, nullable=True)
    email = Column(String, unique=True, nullable=True)
    password_hash = Column(String, nullable=True)
    # Admins can see every project. Set in the database, never through the API.
    is_admin = Column(Boolean, nullable=False, default=False, server_default=false())
    must_reset_password = Column(Boolean, nullable=False, default=False, server_default=false())
    is_disabled = Column(Boolean, nullable=False, default=False, server_default=false())
    token_version = Column(Integer, nullable=False, default=0, server_default="0")
    created_at = Column(DateTime, default=utcnow)


PROJECT_RETENTION = timedelta(days=30)


class Project(Base):
    """One service recipient's work, visible only to its members."""
    __tablename__ = "projects"
    id = Column(String, primary_key=True, default=new_guid)
    name = Column(String, nullable=False)
    owner_id = Column(String, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=utcnow)
    last_activity_at = Column(DateTime, nullable=False, default=utcnow)
    deactivated_at = Column(DateTime)
    cleanup_action = Column(String)

    members = relationship("User", secondary=project_members, order_by="User.id")
    documents = relationship("Document", back_populates="project")
    assigned_forms = relationship("ProjectAssignedForm", back_populates="project")

    @property
    def expires_at(self) -> datetime | None:
        if self.deactivated_at is not None:
            return None
        return self.last_activity_at + PROJECT_RETENTION


class Form(Base):
    """An immutable, versioned Docassemble interview definition."""
    __tablename__ = "forms"

    id = Column(String, primary_key=True)
    code = Column(String, nullable=False)
    version = Column(String, nullable=False)
    name = Column(String, nullable=False)
    description = Column(String, nullable=False, default="", server_default="")
    interview_path = Column(String, nullable=True)
    is_default = Column(Boolean, nullable=False, default=False, server_default=false())
    is_enabled = Column(Boolean, nullable=False, default=True, server_default=true())
    priority = Column(Integer, nullable=False, default=1000, server_default="1000")

    __table_args__ = (
        UniqueConstraint("code", "version", name="uq_forms_code_version"),
        UniqueConstraint("interview_path", name="uq_forms_interview_path"),
        Index(
            "uq_forms_default_code",
            "code",
            unique=True,
            sqlite_where=is_default.is_(True),
            postgresql_where=is_default.is_(True),
        ),
    )


class ProjectAssignedForm(Base):
    """A form version selected for one project at project creation time."""
    __tablename__ = "project_assigned_forms"
    __table_args__ = (
        UniqueConstraint(
            "project_id",
            "form_id",
            name="uq_project_assigned_forms_project_form",
        ),
    )

    id = Column(Integer, primary_key=True)
    project_id = Column(String, ForeignKey("projects.id"), nullable=False)
    form_id = Column(String, ForeignKey("forms.id"), nullable=False)
    created_at = Column(DateTime, default=utcnow)

    project = relationship("Project", back_populates="assigned_forms")
    form = relationship("Form")


class InterviewSession(Base):
    __tablename__ = "interview_sessions"
    __table_args__ = (UniqueConstraint("interview_path", "session_id"),)

    id = Column(Integer, primary_key=True)
    project_id = Column(String, ForeignKey("projects.id"), nullable=False, index=True)
    form_id = Column(String, nullable=False)
    interview_path = Column(String, nullable=False)
    session_id = Column(String, nullable=False)


class Document(Base):
    """Describes a generated/stored, fields come from YAML, not this table."""
    __tablename__ = "documents"
    id = Column(Integer, primary_key=True)
    # Set once a file has actually been generated.
    file_name = Column(String)
    file_path = Column(String)
    project_id = Column(String, ForeignKey("projects.id"))
    form_id = Column(String)
    title = Column(String)
    docassemble_session = Column(String)
    docassemble_secret = Column(String)
    interview_path = Column(String)
    status = Column(String, nullable=False, default="in_progress", server_default="in_progress")
    # Edit lock: one user drives the Docassemble session at a time. The holder keeps the
    # lock after expiry until someone else acquires it.
    locked_by = Column(String, ForeignKey("users.id"), nullable=True)
    lock_expires_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    project = relationship("Project", back_populates="documents")
    lock_holder = relationship("User")

    __table_args__ = (
        CheckConstraint(
            "(project_id IS NULL AND form_id IS NULL) OR "
            "(project_id IS NOT NULL AND form_id IS NOT NULL)",
            name="ck_documents_project_and_form_together",
        ),
        ForeignKeyConstraint(
            ["project_id", "form_id"],
            ["project_assigned_forms.project_id", "project_assigned_forms.form_id"],
            name="fk_documents_project_assigned_form",
        ),
        UniqueConstraint(
            "project_id",
            "form_id",
            name="uq_documents_project_form",
        ),
    )


# "heading" is display-only: it shows its question and help text above the questions that follow it.
ProfileQuestionType = Literal["text", "textarea", "date", "checkbox", "select", "multiselect", "heading"]
PROFILE_QUESTION_TYPES = get_args(ProfileQuestionType)


class UserProfileQuestion(Base):
    """A reusable question about the service recipient, keyed by a stable ID."""
    __tablename__ = "user_profile_questions"
    __table_args__ = (
        CheckConstraint(
            "question_type IN (" + ", ".join(repr(question_type) for question_type in PROFILE_QUESTION_TYPES) + ")",
            name="ck_user_profile_questions_question_type",
        ),
    )

    id = Column(String, primary_key=True)
    question = Column(String, nullable=False)
    # How the question is presented and how its answer is normalized before storage.
    question_type = Column(String, nullable=False, default="text", server_default="text")
    # Only used when question_type is "select": a JSON list of option strings.
    choices = Column(JSON, nullable=True)
    section = Column(
        String,
        nullable=False,
        default="Organization Profile",
        server_default="Organization Profile",
    )
    sort_order = Column(Integer, nullable=False, default=0, server_default="0")
    subsection = Column(String, nullable=False, default="", server_default="")
    help_text = Column(String, nullable=False, default="", server_default="")
    show_when = Column(JSON, nullable=True)
    # Disabled questions are hidden from forms, but answers already saved are kept and returned.
    is_enabled = Column(Boolean, nullable=False, default=True, server_default=true())


class UserProfileQuestionField(Base):
    """Which Docassemble variable on a form a user profile question fills in."""
    __tablename__ = "user_profile_question_fields"
    __table_args__ = (
        UniqueConstraint(
            "form_id",
            "field_name",
            "question_id",
            name="uq_user_profile_question_fields_form_field",
        ),
    )

    id = Column(Integer, primary_key=True)
    question_id = Column(String, ForeignKey("user_profile_questions.id"), nullable=False)
    form_id = Column(String, ForeignKey("forms.id"), nullable=False)
    # The Docassemble variable name, as written in the interview YAML.
    field_name = Column(String, nullable=False)
    applies_when = Column(JSON, nullable=True)
    value_map = Column(JSON, nullable=True)
    answer_template = Column(String, nullable=True)
    question = relationship("UserProfileQuestion")


class ProjectProfileAnswer(Base):
    """One project's answer to a user profile question."""
    __tablename__ = "project_profile_answers"

    project_id = Column(String, ForeignKey("projects.id"), primary_key=True)
    question_id = Column(String, ForeignKey("user_profile_questions.id"), primary_key=True)
    answer = Column(String, nullable=True)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)
