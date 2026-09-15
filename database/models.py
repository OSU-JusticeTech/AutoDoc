from sqlalchemy import Column, Integer, String, ForeignKey, DateTime
from sqlalchemy.orm import declarative_base, relationship
from datetime import datetime

from sqlalchemy import Enum
status = Column(Enum("pending", "in_progress", "completed", name="doc_status"), default="pending")

Base = declarative_base()

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    needed_documents = relationship("NeededDocument", back_populates="user")

class NeededDocument(Base):
    """Describes a document still needs to produce (linked to a YAML template)."""
    __tablename__ = "needed_documents"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    template_name = Column(String, nullable=False)
    status = Column(String, default="pending")
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="needed_documents")

class Document(Base):
    """Describes a generated/stored, fields come from YAML, not this table."""
    __tablename__ = "documents"
    id = Column(Integer, primary_key=True)
    needed_document_id = Column(Integer, ForeignKey("needed_documents.id"), nullable=False)
    file_name = Column(String, nullable=False)
    file_path = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    needed_document = relationship("NeededDocument")

    