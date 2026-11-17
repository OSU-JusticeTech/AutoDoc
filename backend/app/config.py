import json
import os
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None

ENV_PATH = Path(__file__).resolve().parents[1] / ".env"
if ENV_PATH.exists() and load_dotenv is not None:
    load_dotenv(ENV_PATH)

DOCASSEMBLE_URL = os.environ.get("DOCASSEMBLE_URL", "http://localhost:8080")
DOCASSEMBLE_API_KEY = os.environ.get("DOCASSEMBLE_API_KEY", "")
INTERVIEW_TOKEN_KEY = os.environ.get("INTERVIEW_TOKEN_KEY", "")
DOCUMENT_STORAGE_DIR = Path(os.environ.get("DOCUMENT_STORAGE_DIR", str(Path(__file__).resolve().parents[2] / "database" / "documents")))


def is_enabled(value: str) -> bool:
    return value.strip().lower() in ("1", "true")


def get_stage_users() -> list[dict[str, str]]:
    try:
        values = json.loads(os.environ.get("AUTODOC_STAGE_USERS", "[]"))
    except json.JSONDecodeError as error:
        raise RuntimeError("AUTODOC_STAGE_USERS must be a JSON array") from error
    if not isinstance(values, list):
        raise RuntimeError("AUTODOC_STAGE_USERS must be a JSON array")

    users = []
    usernames = set()
    for value in values:
        if not isinstance(value, dict) or set(value) != {"username", "name", "password"}:
            raise RuntimeError("Each AUTODOC_STAGE_USERS entry must contain username, name, and password")
        username = value["username"]
        name = value["name"]
        password = value["password"]
        if not isinstance(username, str) or not username.strip():
            raise RuntimeError("Each stage username must be nonempty")
        if not isinstance(name, str) or not name.strip():
            raise RuntimeError("Each stage user name must be nonempty")
        if not isinstance(password, str) or not password:
            raise RuntimeError("Each stage user password must be nonempty")
        if len(password.encode()) > 72:
            raise RuntimeError("Each stage user password must be at most 72 UTF-8 bytes")
        username = username.strip()
        if username in usernames:
            raise RuntimeError("Stage usernames must be unique")
        usernames.add(username)
        users.append({"username": username, "name": name.strip(), "password": password})
    return users


AUTODOC_ADMIN_USERNAME = os.environ.get("AUTODOC_ADMIN_USERNAME", "").strip()
AUTODOC_ADMIN_NAME = os.environ.get("AUTODOC_ADMIN_NAME", "").strip()
AUTODOC_ADMIN_PASSWORD = os.environ.get("AUTODOC_ADMIN_PASSWORD", "")

if len(AUTODOC_ADMIN_PASSWORD.encode()) > 72:
    raise RuntimeError("AUTODOC_ADMIN_PASSWORD must be at most 72 UTF-8 bytes")
AUTODOC_RELEASE_MODE = os.environ.get("AUTODOC_RELEASE_MODE", "").strip()
AUTODOC_DEV_MODE = is_enabled(os.environ.get("AUTODOC_DEV_MODE", ""))

if AUTODOC_RELEASE_MODE not in ("", "release-stage", "release"):
    raise RuntimeError("AUTODOC_RELEASE_MODE must be release-stage or release")

AUTODOC_RELEASE_STAGE = AUTODOC_RELEASE_MODE == "release-stage"

if AUTODOC_RELEASE_STAGE:
    if not AUTODOC_ADMIN_USERNAME or not AUTODOC_ADMIN_NAME:
        raise RuntimeError("release-stage requires AUTODOC_ADMIN_USERNAME and AUTODOC_ADMIN_NAME")
    AUTODOC_STAGE_USERS = get_stage_users()
    if not AUTODOC_STAGE_USERS:
        raise RuntimeError("release-stage requires AUTODOC_STAGE_USERS")
    if any(user["username"] == AUTODOC_ADMIN_USERNAME for user in AUTODOC_STAGE_USERS):
        raise RuntimeError("Stage usernames cannot match AUTODOC_ADMIN_USERNAME")
else:
    AUTODOC_STAGE_USERS = []

JWT_SECRET = os.environ.get("JWT_SECRET", "")
JWT_EXPIRE_MINUTES = int(os.environ.get("JWT_EXPIRE_MINUTES", "30"))
# Release modes need a real signing key; local runs without one just can't sign in.
if AUTODOC_RELEASE_MODE and len(JWT_SECRET) < 32:
    raise RuntimeError("JWT_SECRET must be set to at least 32 characters")
