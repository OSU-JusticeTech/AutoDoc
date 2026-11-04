from database import SessionLocal
from models import User

db = SessionLocal()

try:
    for name, email, is_admin in (
        ("Test User", "test@example.com", False),
        ("Test Admin", "admin@example.com", True),
    ):
        if db.query(User).filter(User.email == email).first() is None:
            db.add(User(name=name, email=email, is_admin=is_admin))
    db.commit()
finally:
    db.close()
