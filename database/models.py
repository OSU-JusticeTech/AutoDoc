from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Boolean
from sqlalchemy.orm import declarative_base, relationship
from datetime import datetime

Base = declarative_base()

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    needed_documents = relationship("NeededDocument", back_populates="user")

    def __repr__(self):
        return f"<User id={self.id} name={self.name!r} email={self.email!r}>"


class NeededDocument(Base):
    """Describes a document still needs to produce (linked to a YAML template)."""
    __tablename__ = "needed_documents"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    template_name = Column(String, nullable=False)
    status = Column(String, default="pending")
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="needed_documents")

    def __repr__(self):
        return f"<NeededDocument id={self.id} user_id={self.user_id} template={self.template_name!r} status={self.status!r}>"


class Document(Base):
    """Describes a generated/stored, fields come from YAML, not this table."""
    __tablename__ = "documents"
    id = Column(Integer, primary_key=True)
    needed_document_id = Column(Integer, ForeignKey("needed_documents.id"), nullable=False)
    file_name = Column(String, nullable=False)
    file_path = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    needed_document = relationship("NeededDocument")

    def __repr__(self):
        return f"<Document id={self.id} file_name={self.file_name!r}>"


class Project(Base):
    __tablename__ = "projects"
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Project id={self.id} name={self.name!r}>"


class ProjectInvite(Base):
    """Law students with access to a project, public by default for now"""
    __tablename__ = "project_invites"
    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<ProjectInvite project_id={self.project_id} user_id={self.user_id}>"


class Form(Base):
    """A specific version of a legal form/template"""
    __tablename__ = "forms"
    id = Column(Integer, primary_key=True)
    code = Column(String, nullable=False)
    version = Column(Integer, nullable=False)
    yaml_file = Column(String, nullable=False)
    is_default = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Form {self.code} v{self.version} default={self.is_default}>"


class ProjectAssignedForm(Base):
    """Snapshot of which form versions a project is using,
    fixed at project-creation time, so old projects keep old
    form versions even if a new version is released."""
    __tablename__ = "project_assigned_forms"
    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    form_id = Column(Integer, ForeignKey("forms.id"), nullable=False)
    assigned_at = Column(DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<ProjectAssignedForm project_id={self.project_id} form_id={self.form_id}>"
