from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.db import get_db
from models import NeededDocument

router = APIRouter(prefix="/api/needed-documents")


class NeededDocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    template_name: str
    status: str | None
    created_at: datetime | None


# ponytail: no auth yet, so this returns every user's documents. Filter by the
# logged-in user once login exists.
@router.get("", response_model=list[NeededDocumentOut])
def list_needed_documents(db: Session = Depends(get_db)):
    return db.query(NeededDocument).order_by(NeededDocument.id).all()


@router.get("/{doc_id}", response_model=NeededDocumentOut)
def get_needed_document(doc_id: int, db: Session = Depends(get_db)):
    doc = db.get(NeededDocument, doc_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc
