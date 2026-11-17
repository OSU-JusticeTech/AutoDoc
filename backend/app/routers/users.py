from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, StringConstraints, AfterValidator
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import DEVELOPMENT_USER_EMAIL, get_current_user, get_token_user
from app.db import get_db
from models import User

router = APIRouter(prefix="/api/users", tags=["users"])

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Email = Annotated[
    str,
    StringConstraints(strip_whitespace=True, to_lower=True, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"),
]


def check_password_bytes(value: str) -> str:
    # bcrypt only reads 72 bytes, and non-ASCII characters take more than one.
    if len(value.encode()) > 72:
        raise ValueError("Password is too long")
    return value


Password = Annotated[
    str,
    StringConstraints(min_length=12, max_length=72),
    AfterValidator(check_password_bytes),
]




class UserUpdate(BaseModel):
    name: Name | None = None
    email: Email | None = None


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    username: str | None
    email: str | None
    is_admin: bool
    must_reset_password: bool
    created_at: datetime | None


def save_user(db: Session, user: User) -> User:
    """Commit a user. 409 if the email is already taken."""
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        raise HTTPException(status_code=409, detail="That email already has an account") from exc
    return user




@router.get("/me", response_model=UserOut)
def get_me(user: User = Depends(get_token_user)) -> User:
    """The caller's account. Uses get_token_user so an account with a temporary
    password can still read its own must_reset_password."""
    return user


@router.patch("/me", response_model=UserOut)
def update_me(
    body: UserUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> User:
    """Change the caller's name or email. The shared dev identity can't change
    its email."""
    if user.email == DEVELOPMENT_USER_EMAIL:
        if body.email is not None and body.email != DEVELOPMENT_USER_EMAIL:
            raise HTTPException(status_code=409, detail="The shared development identity cannot change email")
    if body.name is not None:
        user.name = body.name
    if body.email is not None:
        user.email = body.email
    return save_user(db, user)
