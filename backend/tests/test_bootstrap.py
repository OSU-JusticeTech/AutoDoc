import pytest

from app import bootstrap
from models import User


@pytest.fixture
def bootstrap_config(monkeypatch, sessions):
    monkeypatch.setattr(bootstrap, "SessionLocal", sessions)
    monkeypatch.setattr(bootstrap, "AUTODOC_ADMIN_USERNAME", "admin")
    monkeypatch.setattr(bootstrap, "AUTODOC_ADMIN_NAME", "Administrator")
    monkeypatch.setattr(bootstrap, "AUTODOC_ADMIN_PASSWORD", "test-admin-password")
    monkeypatch.setattr(bootstrap, "AUTODOC_STAGE_USERS", [
        {"username": "eblc.one", "name": "Student One", "password": "test-password-one"},
        {"username": "eblc.two", "name": "Student Two", "password": "test-password-two"},
    ])


def test_bootstrap_creates_admin_and_stage_users(sessions, bootstrap_config):
    admin = bootstrap.bootstrap_admin()
    assert admin.username == "admin"
    assert admin.is_admin is True
    with sessions() as db:
        users = {u.username: u for u in db.query(User).all()}
        assert set(users) == {"admin", "eblc.one", "eblc.two"}
        assert all(u.password_hash for u in users.values())
        assert users["eblc.one"].is_admin is False


def test_bootstrap_is_idempotent(sessions, bootstrap_config):
    bootstrap.bootstrap_admin()
    bootstrap.bootstrap_admin()
    with sessions() as db:
        assert db.query(User).count() == 3


def test_bootstrap_promotes_existing_admin_username(sessions, bootstrap_config):
    with sessions() as db:
        db.add(User(username="admin", name="Old Admin", is_admin=False))
        db.commit()
    bootstrap.bootstrap_admin()
    with sessions() as db:
        user = db.query(User).filter_by(username="admin").one()
        assert user.is_admin is True
        assert user.password_hash is not None


def test_bootstrap_refuses_staging_username_owned_by_admin(sessions, bootstrap_config):
    with sessions() as db:
        db.add(User(username="eblc.one", name="Someone", is_admin=True))
        db.commit()
    with pytest.raises(RuntimeError, match="belongs to an admin"):
        bootstrap.bootstrap_admin()


def test_bootstrap_refuses_missing_admin_configuration(monkeypatch, bootstrap_config):
    monkeypatch.setattr(bootstrap, "AUTODOC_ADMIN_USERNAME", "")
    with pytest.raises(RuntimeError, match="required"):
        bootstrap.bootstrap_admin()
