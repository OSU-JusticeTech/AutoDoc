import sys
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

with patch.dict("os.environ", {
    "DATABASE_URL": "sqlite://",
    "AUTODOC_RELEASE_MODE": "",
    "AUTODOC_DEV_MODE": "false",
    "AUTODOC_ADMIN_PASSWORD": "",
    "JWT_SECRET": "autodoc-test-signing-key-not-for-deployment",
    "INTERVIEW_TOKEN_KEY": "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=",
}):
    from app import auth
    from app.db import get_db
    from app.main import app
    from models import Base, User


@pytest.fixture
def sessions():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    yield sessionmaker(bind=engine, autoflush=False)
    engine.dispose()


@pytest.fixture
def client(sessions, monkeypatch):
    monkeypatch.setattr(auth, "AUTODOC_DEV_MODE", False)
    monkeypatch.setattr(auth, "JWT_SECRET", "autodoc-test-signing-key-not-for-deployment")

    def override_get_db():
        with sessions() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()


@pytest.fixture
def make_user(client, sessions):
    def create_user(name, is_admin=False):
        with sessions() as db:
            db.add(User(
                name=name,
                username=name,
                email=f"{name}@osu.edu",
                password_hash=auth.hash_password("test-password-123"),
                is_admin=is_admin,
            ))
            db.commit()
        response = client.post("/api/auth/login", json={
            "username": name,
            "password": "test-password-123",
        })
        assert response.status_code == 200, response.text
        return {"Authorization": f"Bearer {response.json()['token']}"}

    return create_user
