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
from models import Project, User

DEVELOPMENT_USER_EMAIL = "development@autodoc.invalid"

bearer = HTTPBearer(auto_error=False)


def get_development_user(db: Session) -> User:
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
    encoded = password.encode()
    if len(encoded) > 72:
        raise ValueError("Password must be at most 72 UTF-8 bytes")
    return encoded


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password_bytes(password), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str | None) -> bool:
    if not password_hash:
        return False
    try:
        encoded = password_bytes(password)
        return bcrypt.checkpw(encoded, password_hash.encode())
    except ValueError:
        return False


def new_username() -> str:
    return "user-" + secrets.token_hex(6)


def new_temporary_password() -> str:
    return secrets.token_urlsafe(12)


def create_token(user: User) -> str:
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
    if credentials is None and AUTODOC_DEV_MODE:
        return get_development_user(db)
    user = get_token_user(credentials, db)
    if user.must_reset_password:
        raise HTTPException(status_code=403, detail="Password reset required")
    return user


def get_admin(user: User = Depends(get_token_user)) -> User:
    if user.must_reset_password:
        raise HTTPException(status_code=403, detail="Password reset required")
    if not user.is_admin:
        raise HTTPException(status_code=403, detail="Admin only")
    return user


def get_project(
    project_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Project:
    project = db.get(Project, project_id)
    # 404 rather than 403 so non-members can't tell the project exists.
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    if not user.is_admin and user not in project.members:
        raise HTTPException(status_code=404, detail="Project not found")
    return project
