from io import BytesIO
import logging
import os
from pathlib import Path
import re
from tempfile import NamedTemporaryFile

from fastapi import HTTPException
from pypdf import PdfReader
from sqlalchemy.orm import Session

from app.config import DOCUMENT_STORAGE_DIR
from models import Document


logger = logging.getLogger(__name__)
REVIEW_PDF = Path(__file__).parent / "assets" / "review-information.pdf"


def safe_filename(value: str, fallback: str) -> str:
    value = re.sub(r'[<>:"/\\|?*\x00-\x1f\x7f]', "_", value).strip().rstrip(". ")
    return value or fallback


def validate_pdf(content: bytes) -> None:
    try:
        reader = PdfReader(BytesIO(content))
        if reader.is_encrypted or not reader.pages:
            raise ValueError("PDF is encrypted or empty")
    except Exception as exc:
        raise HTTPException(status_code=502, detail="The generated document is not a readable PDF.") from exc


def document_file(document: Document) -> Path:
    if not document.file_path:
        raise HTTPException(status_code=409, detail="The saved document is missing. Open the form to generate it again.")
    root = DOCUMENT_STORAGE_DIR.resolve()
    path = (root / document.file_path).resolve()
    if path.parent != root / str(document.id) or path.suffix != ".pdf":
        raise HTTPException(status_code=409, detail="The saved document location is invalid.")
    return path


def queue_document_file_removal(db: Session, document: Document) -> None:
    if document.file_path:
        db.info.setdefault("old_document_files", []).append(document_file(document))


def store_document_pdf(db: Session, document: Document, content: bytes) -> str:
    validate_pdf(content)
    root = DOCUMENT_STORAGE_DIR.resolve()
    directory = root / str(document.id)
    path = None
    try:
        directory.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=directory, suffix=".pdf", delete=False) as saved:
            path = Path(saved.name)
            db.info.setdefault("new_document_files", []).append(path)
            saved.write(content)
            saved.flush()
            os.fsync(saved.fileno())
    except OSError as exc:
        raise HTTPException(status_code=500, detail="Could not save the generated document.") from exc
    queue_document_file_removal(db, document)
    return str(path.relative_to(root))


def finish_document_files(db: Session, committed: bool) -> None:
    new_files = db.info.pop("new_document_files", [])
    old_files = db.info.pop("old_document_files", [])
    for path in old_files if committed else new_files:
        try:
            path.unlink(missing_ok=True)
        except OSError:
            logger.exception("Could not remove unused document PDF: %s", path)
