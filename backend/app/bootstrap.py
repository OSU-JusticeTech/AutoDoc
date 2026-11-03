from app.auth import hash_password
from app.config import (
    AUTODOC_ADMIN_NAME,
    AUTODOC_ADMIN_PASSWORD,
    AUTODOC_ADMIN_USERNAME,
    AUTODOC_STAGE_USERS,
)
from app.db import SessionLocal
from models import User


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

        if admin.password_hash is None and AUTODOC_ADMIN_PASSWORD:
            admin.password_hash = hash_password(AUTODOC_ADMIN_PASSWORD)

        db.commit()
        db.refresh(admin)
        return admin


def main() -> None:
    bootstrap_admin()


if __name__ == "__main__":
    main()
