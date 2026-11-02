import base64
import hashlib
import secrets

from app.config import (
    AUTODOC_ADMIN_NAME,
    AUTODOC_ADMIN_PASSWORD,
    AUTODOC_ADMIN_USERNAME,
    AUTODOC_STAGE_USERS,
)
from app.db import SessionLocal
from models import User


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    password_hash = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=16384,
        r=8,
        p=1,
        dklen=32,
    )
    encoded_salt = base64.urlsafe_b64encode(salt).decode("ascii")
    encoded_hash = base64.urlsafe_b64encode(password_hash).decode("ascii")
    return f"scrypt$16384$8$1${encoded_salt}${encoded_hash}"


def bootstrap_admin() -> User:
    if not AUTODOC_ADMIN_USERNAME or not AUTODOC_ADMIN_NAME:
        raise RuntimeError("AUTODOC_ADMIN_USERNAME and AUTODOC_ADMIN_NAME are required")

    usernames = [
        AUTODOC_ADMIN_USERNAME,
        *(user["username"] for user in AUTODOC_STAGE_USERS),
    ]
    with SessionLocal() as db:
        existing_users = db.query(User).filter(User.username.in_(usernames)).all()
        users_by_username = {user.username: user for user in existing_users}

        for stage_user in AUTODOC_STAGE_USERS:
            existing_user = users_by_username.get(stage_user["username"])
            if existing_user is not None and existing_user.is_admin:
                raise RuntimeError(f"Stage username {stage_user['username']} belongs to an admin")

        admin = users_by_username.get(AUTODOC_ADMIN_USERNAME)
        if admin is None:
            admin = User(
                name=AUTODOC_ADMIN_NAME,
                username=AUTODOC_ADMIN_USERNAME,
                password_hash=(
                    hash_password(AUTODOC_ADMIN_PASSWORD) if AUTODOC_ADMIN_PASSWORD else None
                ),
                is_admin=True,
            )
            db.add(admin)
        elif not admin.is_admin:
            admin.is_admin = True

        for stage_user in AUTODOC_STAGE_USERS:
            if stage_user["username"] not in users_by_username:
                db.add(
                    User(
                        name=stage_user["name"],
                        username=stage_user["username"],
                        password_hash=hash_password(stage_user["password"]),
                        is_admin=False,
                    )
                )

        db.commit()
        db.refresh(admin)
        return admin


def main() -> None:
    bootstrap_admin()


if __name__ == "__main__":
    main()
