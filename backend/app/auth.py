import secrets
from datetime import UTC, datetime, timedelta

import bcrypt
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import AUTODOC_DEV_MODE, JWT_EXPIRE_MINUTES, JWT_SECRET
from app.db import get_db
from app.project_activity import require_active_project
from models import Project, User

DEVELOPMENT_USER_EMAIL = "development@autodoc.invalid"

bearer = HTTPBearer(auto_error=False)


def get_development_user(db: Session) -> User:
    """The shared identity used when AUTODOC_DEV_MODE is on and no token is sent.
    Created on first use."""
    user = db.query(User).filter(User.email == DEVELOPMENT_USER_EMAIL).first()
    if user is None:
        user = User(name="Development workspace", email=DEVELOPMENT_USER_EMAIL)
        db.add(user)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            user = db.query(User).filter(User.email == DEVELOPMENT_USER_EMAIL).one()
    return user


def password_bytes(password: str) -> bytes:
    """Encode a password for bcrypt. bcrypt reads only 72 bytes, so longer
    passwords are rejected rather than silently truncated."""
    encoded = password.encode()
    if len(encoded) > 72:
        raise ValueError("Password must be at most 72 UTF-8 bytes")
    return encoded


def hash_password(password: str) -> str:
    """bcrypt hash of a password, with a frest random salt."""
    return bcrypt.hashpw(password_bytes(password), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str | None) -> bool:
    """True if the password matches. False for no hash, an overlong password,
    or a hash that isn't bcrypt."""
    if not password_hash:
        return False
    try:
        encoded = password_bytes(password)
        return bcrypt.checkpw(encoded, password_hash.encode())
    except ValueError:
        return False


def new_username(db: Session) -> str:
    prefix = "eblc.student."
    highest_number = 0
    for (username,) in db.query(User.username).filter(User.username.startswith(prefix)):
        suffix = username[len(prefix):]
        if suffix.isascii() and suffix.isdigit():
            highest_number = max(highest_number, int(suffix))
    return f"{prefix}{highest_number + 1}"


def new_temporary_password() -> str:
    """Random one-time password, shown to the admin once and never stored."""
    return secrets.token_urlsafe(12)


def create_token(user: User) -> str:
    """Signed JWT holding the user id (sub), their token_version (ver) and an
    expiry. Role and flags are not in it, they are read from the database.
    503 if JWT_SECRET is not set."""
    if not JWT_SECRET:
        raise HTTPException(status_code=503, detail="Sign-in is not configured")
    now = datetime.now(UTC)
    claims = {
        "sub": user.id,
        "ver": user.token_version,
        "iat": now,
        "exp": now + timedelta(minutes=JWT_EXPIRE_MINUTES),
    }
    return jwt.encode(claims, JWT_SECRET, algorithm="HS256")


def read_claims(credentials: HTTPAuthorizationCredentials | None) -> dict:
    """Verify the token's signature and expiry. 401 if missing or invalid."""
    if credentials is None or not JWT_SECRET:
        raise HTTPException(status_code=401, detail="Not signed in")
    try:
        return jwt.decode(credentials.credentials, JWT_SECRET, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Not signed in")


def get_token_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    """The signed-in user. The token's version must equal users.token_version
    and the account must not be disabled, so password changes, resets and
    disabling revoke older tokens. A pending password reset is allowed, so this
    is what change-password and refresh use."""
    claims = read_claims(credentials)
    user_id = claims.get("sub")
    version = claims.get("ver")
    user = db.get(User, user_id) if user_id else None
    if user is None or user.is_disabled or type(version) is not int or version != user.token_version:
        raise HTTPException(status_code=401, detail="Not signed in")
    return user


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    """get_token_user plus a 403 while the account still has a temporary
    password. With AUTODOC_DEV_MODE and no token, returns the shared dev user."""
    if credentials is None and AUTODOC_DEV_MODE:
        return get_development_user(db)
    user = get_token_user(credentials, db)
    if user.must_reset_password:
        raise HTTPException(status_code=403, detail="Password reset required")
    return user


def get_admin(user: User = Depends(get_token_user)) -> User:
    """An admin without a pending password reset. 403 otherwise."""
    if user.must_reset_password:
        raise HTTPException(status_code=403, detail="Password reset required")
    if not user.is_admin:
        raise HTTPException(status_code=403, detail="Admin only")
    return user


def get_accessible_project(
    project_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Project:
    """The project, if the user is a member or an admin. Non-members get 404 so 
    they can't tell the project exists."""
    project = db.get(Project, project_id)
    # 404 rather than 403 so non-members can't tell the project exists.
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    if not user.is_admin and user not in project.members:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


def get_project(
    project_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Project:
    project = get_accessible_project(project_id, user, db)
    require_active_project(project)
    db.info["project_access"] = (project.id, user.id, user.token_version)
    return project


def recheck_project_access(db: Session) -> None:
    access = db.info.get("project_access")
    if access is None:
        return
    project_id, user_id, version = access
    user = db.get(User, user_id)
    if user is None or user.is_disabled or user.token_version != version or user.must_reset_password:
        raise HTTPException(status_code=401, detail="Not signed in")
    require_active_project(get_accessible_project(project_id, user, db))
