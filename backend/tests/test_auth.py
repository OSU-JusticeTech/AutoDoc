from datetime import UTC, datetime, timedelta

import jwt

from app import auth
from models import Project, User


def test_admin_creates_temporary_account_and_password_change_unlocks_it(client, make_user) -> None:
    admin = make_user("admin", is_admin=True)
    student = make_user("student")

    assert client.post("/api/admin/users", headers=student).status_code == 403

    created = client.post("/api/admin/users", headers=admin)
    assert created.status_code == 201
    credentials = created.json()
    login = client.post(
        "/api/auth/login",
        json={"username": credentials["username"], "password": credentials["temporary_password"]},
    )
    assert login.status_code == 200
    temporary_token = {"Authorization": f"Bearer {login.json()['token']}"}
    assert client.get("/api/users/me", headers=temporary_token).status_code == 200
    assert client.post("/api/projects", headers=temporary_token, json={"name": "Blocked"}).status_code == 403

    changed = client.post(
        "/api/auth/change-password",
        headers=temporary_token,
        json={"new_password": "permanent-password"},
    )
    assert changed.status_code == 200
    permanent_token = {"Authorization": f"Bearer {changed.json()['token']}"}
    assert client.get("/api/users/me", headers=temporary_token).status_code == 401
    assert client.post("/api/projects", headers=permanent_token, json={"name": "Allowed"}).status_code == 201
    assert client.post("/api/auth/login", json={
        "username": credentials["username"], "password": credentials["temporary_password"],
    }).status_code == 401
    assert client.post("/api/auth/login", json={
        "username": credentials["username"], "password": "permanent-password",
    }).status_code == 200


def test_admin_reset_revokes_existing_tokens_including_auth_actions(client, make_user) -> None:
    admin = make_user("admin", is_admin=True)
    member = make_user("member")
    member_id = client.get("/api/users/me", headers=member).json()["id"]

    reset = client.post(f"/api/admin/users/{member_id}/reset-password", headers=admin)
    assert reset.status_code == 200
    assert client.post(
        "/api/auth/change-password", headers=member, json={"new_password": "another-password"}
    ).status_code == 401
    assert client.post("/api/auth/refresh", headers=member).status_code == 401
    assert client.get("/api/users/me", headers=member).status_code == 401


def test_disabling_and_reenabling_never_restores_old_token(client, make_user) -> None:
    admin = make_user("admin", is_admin=True)
    member = make_user("member")
    member_id = client.get("/api/users/me", headers=member).json()["id"]

    assert client.patch(f"/api/admin/users/{member_id}", headers=admin, json={"is_disabled": True}).status_code == 200
    assert client.get("/api/users/me", headers=member).status_code == 401
    assert client.post("/api/auth/login", json={
        "username": "member", "password": "test-password-123",
    }).status_code == 401
    assert client.patch(f"/api/admin/users/{member_id}", headers=admin, json={"is_disabled": False}).status_code == 200
    assert client.get("/api/users/me", headers=member).status_code == 401
    assert client.post("/api/auth/login", json={
        "username": "member", "password": "test-password-123",
    }).status_code == 200


def test_invalid_expired_and_tampered_tokens_are_rejected(client, make_user) -> None:
    user = make_user("member")
    user_id = client.get("/api/users/me", headers=user).json()["id"]
    expired = jwt.encode(
        {"sub": user_id, "ver": 0, "exp": datetime.now(UTC) - timedelta(seconds=1)},
        auth.JWT_SECRET,
        algorithm="HS256",
    )
    wrong_signature = jwt.encode(
        {"sub": user_id, "ver": 0, "exp": datetime.now(UTC) + timedelta(minutes=1)},
        "different-signing-key-at-least-32-characters",
        algorithm="HS256",
    )
    header, payload, signature = user["Authorization"].removeprefix("Bearer ").split(".")
    tampered = f"{header}.{payload}.{('a' if signature[0] != 'a' else 'b')}{signature[1:]}"

    assert client.get("/api/users/me", headers={"Authorization": f"Bearer {wrong_signature}"}).status_code == 401
    assert client.get("/api/users/me", headers={"Authorization": f"Bearer {expired}"}).status_code == 401
    assert client.get("/api/users/me", headers={"Authorization": f"Bearer {tampered}"}).status_code == 401


def test_login_rejects_wrong_password_and_overlong_utf8_password(client, make_user) -> None:
    user = make_user("member")
    exact_limit = "é" * 36
    changed = client.post(
        "/api/auth/change-password", headers=user, json={"new_password": exact_limit}
    )
    assert changed.status_code == 200
    assert client.post(
        "/api/auth/login", json={"username": "member", "password": exact_limit}
    ).status_code == 200
    assert client.post(
        "/api/auth/login", json={"username": "member", "password": "wrong-password"}
    ).status_code == 401
    assert client.post(
        "/api/auth/login", json={"username": "member", "password": "é" * 37}
    ).status_code == 401


def test_current_database_membership_applies_to_same_token(client, sessions, make_user) -> None:
    owner = make_user("owner")
    member = make_user("member")
    project = client.post("/api/projects", headers=owner, json={"name": "Shared"}).json()
    project_url = f"/api/projects/{project['id']}"
    member_id = client.get("/api/users/me", headers=member).json()["id"]

    assert client.get(project_url, headers=member).status_code == 404
    with sessions() as db:
        shared_project = db.get(Project, project["id"])
        shared_project.members.append(db.get(User, member_id))
        db.commit()
    assert client.get(project_url, headers=member).status_code == 200
    created = client.post("/api/projects", headers=member, json={"name": "Member project"})
    assert created.status_code == 201
    assert client.get(f"/api/projects/{created.json()['id']}", headers=member).status_code == 200

    with sessions() as db:
        shared_project = db.get(Project, project["id"])
        shared_project.members.remove(db.get(User, member_id))
        db.commit()
    assert client.get(project_url, headers=member).status_code == 404


def test_account_directory_is_admin_only(client, make_user) -> None:
    admin = make_user("admin", is_admin=True)
    student = make_user("student")

    assert client.get("/api/admin/users").status_code == 401
    assert client.get("/api/admin/users", headers=student).status_code == 403

    response = client.get("/api/admin/users", headers=admin)
    assert response.status_code == 200
    assert {account["username"] for account in response.json()} == {"admin", "student"}
