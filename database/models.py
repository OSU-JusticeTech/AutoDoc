from sqlalchemy import Boolean, Column, Integer, JSON, String, ForeignKey, DateTime, Table, false
from sqlalchemy.orm import declarative_base, relationship
from datetime import UTC, datetime

from sqlalchemy import Enum
status = Column(Enum("pending", "in_progress", "completed", name="doc_status"), default="pending")

Base = declarative_base()


def utcnow() -> datetime:
    """Current UTC time, naive, which is how the DateTime columns store it."""
    return datetime.now(UTC).replace(tzinfo=None)


# Which students can see which project. The owner is a member too.
project_members = Table(
    "project_members",
    Base.metadata,
    Column("project_id", ForeignKey("projects.id"), primary_key=True),
    Column("user_id", ForeignKey("users.id"), primary_key=True),
)

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False)
    # Admins can see every project. Set in the database, never through the API.
    is_admin = Column(Boolean, nullable=False, default=False, server_default=false())
    created_at = Column(DateTime, default=utcnow)

    needed_documents = relationship("NeededDocument", back_populates="user")

class Project(Base):
    """One service recipient's work, visible only to its members."""
    __tablename__ = "projects"
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=utcnow)

    members = relationship("User", secondary=project_members, order_by="User.id")
    documents = relationship("Document", back_populates="project")

class NeededDocument(Base):
    """Describes a document still needs to produce (linked to a YAML template)."""
    __tablename__ = "needed_documents"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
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
    project_id = Column(Integer, ForeignKey("projects.id"))
    form_id = Column(String)
    title = Column(String)
    # The Docassemble variables answered so far.
    answers = Column(JSON)
    status = Column(String, nullable=False, default="in_progress", server_default="in_progress")
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    needed_document = relationship("NeededDocument")
    project = relationship("Project", back_populates="documents")
