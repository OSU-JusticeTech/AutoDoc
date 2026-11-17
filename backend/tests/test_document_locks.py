from collections.abc import Callable
from datetime import timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.interview_tokens import token_for_interview
from app.routers import project_forms as project_form_routes
from models import Document, Form, ProjectAssignedForm, utcnow


@pytest.fixture
def setup(
    client: TestClient,
    sessions: sessionmaker,
    make_user: Callable[..., dict[str, str]],
    monkeypatch: pytest.MonkeyPatch,
) -> dict[str, Any]:
    alice = make_user("alice")
    bob = make_user("bob")
    project_id = client.post("/api/projects", headers=alice, json={"name": "A"}).json()["id"]
    assert client.post(
        f"/api/projects/{project_id}/members", headers=alice, json={"username": "bob"}
    ).status_code == 200
    with sessions() as db:
        db.add(Form(id="mock-v1", code="mock", version="v1", name="Mock", interview_path="mock.yml"))
        db.add(ProjectAssignedForm(project_id=project_id, form_id="mock-v1"))
        db.add(Document(
            project_id=project_id, form_id="mock-v1", title="Mock",
            interview_path="mock.yml", docassemble_session="s1", docassemble_secret="x",
        ))
        db.commit()
        doc_id = db.query(Document.id).scalar()

    question = {"questionName": "q1", "fields": []}
    monkeypatch.setattr(project_form_routes, "current_question", lambda *a: question)
    monkeypatch.setattr(project_form_routes, "current_variables", lambda *a: {})
    monkeypatch.setattr(project_form_routes, "post_session", lambda *a, **k: question)

    def answer(headers: dict[str, str]) -> int:
        with sessions() as db:
            doc = db.get(Document, doc_id)
            token = token_for_interview(
                doc.id, project_id, "mock-v1", doc.updated_at.isoformat(), "mock.yml", "s1", "x"
            )
        return client.post(
            f"/api/projects/{project_id}/forms/mock-v1/interview/answer",
            headers=headers,
            json={"variables": {}, "interview_token": token},
        ).status_code

    def expire() -> None:
        with sessions() as db:
            db.get(Document, doc_id).lock_expires_at = utcnow() - timedelta(seconds=1)
            db.commit()

    return {
        "alice": alice,
        "bob": bob,
        "lock": f"/api/projects/{project_id}/documents/{doc_id}/lock",
        "answer": answer,
        "expire": expire,
        "doc_id": doc_id,
    }


def test_contention(client: TestClient, sessions: sessionmaker, setup: dict[str, Any]) -> None:
    alice, bob, lock = setup["alice"], setup["bob"], setup["lock"]
    with sessions() as db:
        revision = db.get(Document, setup["doc_id"]).updated_at

    acquired = client.post(lock, headers=alice)
    assert acquired.status_code == 200
    assert acquired.json()["locked_by_name"] == "alice"
    with sessions() as db:
        # Locking must not bump the interview token revision.
        assert db.get(Document, setup["doc_id"]).updated_at == revision

    denied = client.post(lock, headers=bob)
    assert denied.status_code == 423
    assert denied.json()["detail"] == "alice is editing this document"
    assert client.put(lock, headers=bob).status_code == 423
    assert client.delete(lock, headers=bob).status_code == 204  # no-op, alice still holds it
    assert setup["answer"](bob) == 423
    assert setup["answer"](alice) == 200
    assert client.put(lock, headers=alice).status_code == 200
    assert client.post(lock, headers=alice).status_code == 200  # re-acquire is idempotent


def test_expiry(client: TestClient, setup: dict[str, Any]) -> None:
    alice, bob, lock = setup["alice"], setup["bob"], setup["lock"]
    assert client.post(lock, headers=alice).status_code == 200
    setup["expire"]()

    # Expired but not reclaimed: alice can still submit and refresh, bob still can't submit.
    assert setup["answer"](alice) == 200
    assert setup["answer"](bob) == 423
    assert client.put(lock, headers=alice).status_code == 200
    setup["expire"]()

    assert client.post(lock, headers=bob).status_code == 200
    assert setup["answer"](alice) == 423
    assert client.put(lock, headers=alice).status_code == 423
    assert setup["answer"](bob) == 200


def test_release(client: TestClient, setup: dict[str, Any]) -> None:
    alice, bob, lock = setup["alice"], setup["bob"], setup["lock"]
    assert client.post(lock, headers=alice).status_code == 200
    assert client.delete(lock, headers=alice).status_code == 204
    assert client.put(lock, headers=alice).status_code == 409

    acquired = client.post(lock, headers=bob)
    assert acquired.status_code == 200
    assert acquired.json()["locked_by_name"] == "bob"
    assert setup["answer"](alice) == 423
