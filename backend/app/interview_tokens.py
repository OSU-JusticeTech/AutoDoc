import json
from dataclasses import dataclass

from cryptography.fernet import Fernet, InvalidToken

from app.config import INTERVIEW_TOKEN_KEY

if not INTERVIEW_TOKEN_KEY:
    raise RuntimeError("INTERVIEW_TOKEN_KEY must be set in the backend environment.")

try:
    TOKEN_CIPHER = Fernet(INTERVIEW_TOKEN_KEY.encode())
except ValueError as error:
    raise RuntimeError("INTERVIEW_TOKEN_KEY must be a valid Fernet key.") from error


@dataclass(frozen=True)
class InterviewToken:
    document_id: int
    project_id: str
    form_id: str
    revision: str
    interview_path: str
    session: str
    secret: str | None


def token_for_interview(
    document_id: int,
    project_id: str,
    form_id: str,
    revision: str,
    interview_path: str,
    session: str,
    secret: str | None,
) -> str:
    """Encrypt the document, session and revision into the opaque token the
    frontend sends back with every interview request."""
    payload = {
        "document_id": document_id,
        "project_id": project_id,
        "form_id": form_id,
        "revision": revision,
        "interview_path": interview_path,
        "session": session,
        "secret": secret,
    }
    return TOKEN_CIPHER.encrypt(json.dumps(payload, separators=(",", ":")).encode()).decode()


def read_interview_token(value: str) -> InterviewToken | None:
    """Decrypt and validate a token. Returns None for any invalid one, so callers
    treat all failures alike."""
    try:
        payload = json.loads(TOKEN_CIPHER.decrypt(value.encode()).decode())
    except (InvalidToken, UnicodeError, ValueError, TypeError):
        return None

    if not isinstance(payload, dict):
        return None
    document_id = payload.get("document_id")
    project_id = payload.get("project_id")
    form_id = payload.get("form_id")
    revision = payload.get("revision")
    interview_path = payload.get("interview_path")
    session = payload.get("session")
    secret = payload.get("secret")
    if (
        not isinstance(document_id, int)
        or not isinstance(project_id, str)
        or not isinstance(form_id, str)
        or not isinstance(revision, str)
        or not isinstance(interview_path, str)
        or not isinstance(session, str)
        or (secret is not None and not isinstance(secret, str))
    ):
        return None
    return InterviewToken(
        document_id=document_id,
        project_id=project_id,
        form_id=form_id,
        revision=revision,
        interview_path=interview_path,
        session=session,
        secret=secret,
    )


