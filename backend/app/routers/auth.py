from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.auth import (
    create_token,
    get_token_user,
    hash_password,
    verify_password,
)
from app.db import get_db
from app.routers.users import Password
from models import User

router = APIRouter(prefix="/api/auth", tags=["auth"])


class Login(BaseModel):
    username: str
    password: str


class PasswordChange(BaseModel):
    new_password: Password


class TokenOut(BaseModel):
    token: str
    must_reset: bool


def token_out(user: User) -> TokenOut:
    """A fresh token plus must_reset, which tells the frontend to show the 
    change-password screen."""
    return TokenOut(token=create_token(user), must_reset=user.must_reset_password)


@router.post("/login", response_model=TokenOut)
def login(body: Login, db: Session = Depends(get_db)) -> TokenOut:
    """Check username and password. Unknown user, disabled account and wrong
    password all return the same 401 so usernames can't be probed."""
    user = db.query(User).filter(User.username == body.username).first()
    if user is None or user.is_disabled or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid username or password")
    return token_out(user)


@router.post("/change-password", response_model=TokenOut)
def change_password(
    body: PasswordChange,
    user: User = Depends(get_token_user),
    db: Session = Depends(get_db),
) -> TokenOut:
    """Set a permanent password, clear the reset flag and bump token_version.
    Older tokens stop working; the response carries a new one."""
    user.password_hash = hash_password(body.new_password)
    user.must_reset_password = False
    user.token_version += 1
    db.commit()
    return token_out(user)


@router.post("/refresh", response_model=TokenOut)
def refresh(user: User = Depends(get_token_user)) -> TokenOut:
    """A new token with a fresh expiry for an already valid one."""
    return token_out(user)
