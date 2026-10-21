from datetime import UTC, datetime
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
    email = Column(String, unique=True, nullable=False)
    # Admins can see every project. Set in the database, never through the API.
    is_admin = Column(Boolean, nullable=False, default=False, server_default=false())
    created_at = Column(DateTime, default=utcnow)

    needed_documents = relationship("NeededDocument", back_populates="user")

class Project(Base):
    """One service recipient's work, visible only to its members."""
    __tablename__ = "projects"
    id = Column(String, primary_key=True, default=new_guid)
    name = Column(String, nullable=False)
    owner_id = Column(String, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=utcnow)

    members = relationship("User", secondary=project_members, order_by="User.id")
    documents = relationship("Document", back_populates="project")
    assigned_forms = relationship("ProjectAssignedForm", back_populates="project")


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

class NeededDocument(Base):
    """Describes a document still needs to produce (linked to a YAML template)."""
    __tablename__ = "needed_documents"
    id = Column(Integer, primary_key=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    template_name = Column(String, nullable=False)
    status = Column(String, default="pending")
    created_at = Column(DateTime, default=utcnow)

    user = relationship("User", back_populates="needed_documents")

class Document(Base):
    """Describes a generated/stored, fields come from YAML, not this table."""
    __tablename__ = "documents"
    id = Column(Integer, primary_key=True)
    needed_document_id = Column(Integer, ForeignKey("needed_documents.id"))
    # Set once a file has actually been generated.
    file_name = Column(String)
    file_path = Column(String)
    project_id = Column(String, ForeignKey("projects.id"))
    form_id = Column(String)
    title = Column(String)
    # The Docassemble variables answered so far.
    answers = Column(JSON)
    status = Column(String, nullable=False, default="in_progress", server_default="in_progress")
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)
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


    needed_document = relationship("NeededDocument")
    project = relationship("Project", back_populates="documents")


# Kept in sync with the ProfileQuestionType literal in
# app/routers/project_documents.py and with FormPage.jsx's FieldInput kinds.
PROFILE_QUESTION_TYPES = ("text", "textarea", "date", "checkbox", "select")


class UserProfileQuestion(Base):
    """A reusable question about the service recipient, keyed by a stable ID."""
    __tablename__ = "user_profile_questions"
    __table_args__ = (
        CheckConstraint(
            "question_type IN ('text', 'textarea', 'date', 'checkbox', 'select')",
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
    help_text = Column(String, nullable=False, default="", server_default="")
    show_when = Column(JSON, nullable=True)
    # Disabled questions are hidden from forms, but answers already saved are kept and returned.
    is_enabled = Column(Boolean, nullable=False, default=True, server_default=true())


class UserProfileQuestionField(Base):
    """Which Docassemble variable on a form a user profile question fills in."""
    __tablename__ = "user_profile_question_fields"
    __table_args__ = (
        UniqueConstraint("form_id", "field_name", name="uq_user_profile_question_fields_form_field"),
    )

    id = Column(Integer, primary_key=True)
    question_id = Column(String, ForeignKey("user_profile_questions.id"), nullable=False)
    form_id = Column(String, ForeignKey("forms.id"), nullable=False)
    # The Docassemble variable name, as written in the interview YAML.
    field_name = Column(String, nullable=False)

    question = relationship("UserProfileQuestion")


class ProjectProfileAnswer(Base):
    """One project's answer to a user profile question."""
    __tablename__ = "project_profile_answers"

    project_id = Column(String, ForeignKey("projects.id"), primary_key=True)
    question_id = Column(String, ForeignKey("user_profile_questions.id"), primary_key=True)
    answer = Column(String, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)
