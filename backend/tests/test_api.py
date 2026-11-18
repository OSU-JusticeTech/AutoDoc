from collections.abc import Callable
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.routers import project_forms as project_form_routes
from models import (
    Document,
    Form,
    ProjectAssignedForm,
    ProjectProfileAnswer,
    User,
    UserProfileQuestion,
    UserProfileQuestionField,
)


def test_user_identity_update_is_isolated(
    client: TestClient, make_user: Callable[[str, bool], dict[str, str]]
) -> None:
    alice = make_user("alice")
    bob = make_user("bob")

    alice_id = client.get("/api/users/me", headers=alice).json()["id"]
    assert UUID(alice_id).version == 4
    assert client.get("/api/users/me").status_code == 401
    assert client.patch(
        "/api/users/me", headers=alice, json={"name": "Alice B", "email": "alice-b@osu.edu"}
    ).status_code == 200

    updated = client.get("/api/users/me", headers=alice).json()
    other = client.get("/api/users/me", headers=bob).json()
    assert updated["id"] == alice_id
    assert updated["name"] == "Alice B"
    assert updated["email"] == "alice-b@osu.edu"
    assert other["name"] == "bob"
    assert other["email"] == "bob@osu.edu"


def test_project_visibility_and_invites(
    client: TestClient,
    make_user: Callable[[str, bool], dict[str, str]],
) -> None:
    alice = make_user("alice")
    bob = make_user("bob")
    carol = make_user("carol")

    project = client.post("/api/projects", headers=alice, json={"name": "Recipient A"}).json()
    url = f"/api/projects/{project['id']}"
    assert UUID(project["id"]).version == 4

    assert client.get("/api/projects", headers=bob).json() == []
    assert client.get(url, headers=bob).status_code == 404
    assert client.get(f"{url}/documents", headers=bob).status_code == 404

    invite = {"username": "bob"}
    assert client.post(f"{url}/members", headers=bob, json=invite).status_code == 404
    assert client.post(f"{url}/members", headers=alice, json={"username": "missing"}).status_code == 404
    assert client.post(f"{url}/members", headers=alice, json={"username": " "}).status_code == 422
    assert client.post(f"{url}/members", headers=alice, json=invite).status_code == 200
    assert client.post(f"{url}/members", headers=alice, json=invite).status_code == 200
    assert len(client.get(url, headers=bob).json()["members"]) == 2
    assert client.post(f"{url}/members", headers=bob, json={"username": " carol "}).status_code == 200
    assert client.get(url, headers=carol).status_code == 200
    assert [row["id"] for row in client.get("/api/projects", headers=carol).json()] == [project["id"]]

    admin = make_user("admin", is_admin=True)
    assert client.get(url, headers=admin).status_code == 200
    guest = make_user("guest")
    assert client.post(f"{url}/members", headers=admin, json={"username": "guest"}).status_code == 200
    assert client.get(url, headers=guest).status_code == 200


def test_project_documents_are_isolated_and_export_protected(
    client: TestClient,
    sessions: sessionmaker,
    make_user: Callable[[str, bool], dict[str, str]],
) -> None:
    alice = make_user("alice")
    bob = make_user("bob")
    project_a = client.post("/api/projects", headers=alice, json={"name": "A"}).json()["id"]
    project_b = client.post("/api/projects", headers=bob, json={"name": "B"}).json()["id"]
    with sessions() as db:
        db.add(Form(id="532b-v1", code="532b", version="v1", name="Articles", interview_path="532b.yml"))
        db.add(ProjectAssignedForm(project_id=project_a, form_id="532b-v1"))
        db.add(Document(project_id=project_a, form_id="532b-v1", title="Draft"))
        db.commit()
        document_id = db.query(Document.id).filter(Document.project_id == project_a).scalar()

    forms = client.get(f"/api/projects/{project_a}/forms", headers=alice).json()
    assert forms[0]["form_id"] == "532b-v1"
    assert forms[0]["document"]["id"] == document_id
    url = f"/api/projects/{project_a}/documents"
    assert [document["id"] for document in client.get(url, headers=alice).json()] == [document_id]
    assert client.get(f"{url}/{document_id}", headers=bob).status_code == 404
    assert client.get(f"/api/projects/{project_b}/documents/{document_id}", headers=bob).status_code == 404

    assert client.post(f"{url}/{document_id}/lock", headers=alice).status_code == 200

    patched = client.patch(f"{url}/{document_id}", headers=alice, json={"title": "Ready"})
    assert patched.status_code == 200
    assert patched.json()["title"] == "Ready"
    assert client.patch(f"{url}/{document_id}", headers=alice, json={"status": "exported"}).status_code == 200
    assert client.patch(f"{url}/{document_id}", headers=alice, json={"title": "Late edit"}).status_code == 409
    assert client.get(f"{url}/{document_id}", headers=alice).json()["title"] == "Ready"


def test_document_profile_answers_use_assigned_mappings(
    client: TestClient,
    sessions: sessionmaker,
    make_user: Callable[[str, bool], dict[str, str]],
) -> None:
    alice = make_user("alice")
    bob = make_user("bob")
    project_a = client.post("/api/projects", headers=alice, json={"name": "A"}).json()["id"]
    project_b = client.post("/api/projects", headers=bob, json={"name": "B"}).json()["id"]
    with sessions() as db:
        db.add(Form(id="mock-v1", code="mock", version="v1", name="Mock", interview_path="mock.yml"))
        db.add(ProjectAssignedForm(project_id=project_a, form_id="mock-v1"))
        db.add(Document(project_id=project_a, form_id="mock-v1", title="Draft"))
        db.add(UserProfileQuestion(id="org_name", question="Name?", question_type="text"))
        db.add(UserProfileQuestion(id="formation_date", question="Formed?", question_type="date"))
        db.add(UserProfileQuestion(id="has_ein", question="Has EIN?", question_type="checkbox"))
        db.add(UserProfileQuestionField(question_id="org_name", form_id="mock-v1", field_name="organizationName"))
        db.add(UserProfileQuestionField(question_id="formation_date", form_id="mock-v1", field_name="formationDate"))
        db.add(UserProfileQuestionField(question_id="has_ein", form_id="mock-v1", field_name="hasEin"))
        db.add(ProjectProfileAnswer(project_id=project_a, question_id="org_name", answer="Helping Hands"))
        db.add(ProjectProfileAnswer(project_id=project_a, question_id="formation_date", answer=None))
        db.add(ProjectProfileAnswer(project_id=project_a, question_id="has_ein", answer=None))
        db.add(ProjectProfileAnswer(project_id=project_b, question_id="org_name", answer="Other Project"))
        db.commit()
        document_id = db.query(Document.id).filter(Document.project_id == project_a).scalar()

    answers_url = f"/api/projects/{project_a}/documents/{document_id}/profile-answers"
    answers = client.get(answers_url, headers=alice)
    assert answers.status_code == 200
    assert {row["question_id"]: row["answer"] for row in answers.json()} == {
        "org_name": "Helping Hands",
        "formation_date": None,
        "has_ein": None,
    }
    assert client.get(answers_url, headers=bob).status_code == 404

    assert client.post(
        f"/api/projects/{project_a}/documents/{document_id}/lock", headers=alice
    ).status_code == 200

    updated = client.put(
        answers_url,
        headers=alice,
        json={"answers": {"org_name": "  Helping Hands  ", "formation_date": "2024-01-05", "has_ein": True}},
    )
    assert updated.status_code == 200
    assert {row["question_id"]: row["answer"] for row in updated.json()} == {
        "org_name": "Helping Hands",
        "formation_date": "2024-01-05",
        "has_ein": "true",
    }
    assert client.put(answers_url, headers=alice, json={"answers": {"formation_date": "01/05/2024"}}).status_code == 422
    assert client.put(answers_url, headers=alice, json={"answers": {"missing": "X"}}).status_code == 404


def test_profile_questions_list_only_enabled_questions(
    client: TestClient,
    sessions: sessionmaker,
    make_user: Callable[[str, bool], dict[str, str]],
) -> None:
    alice = make_user("alice")
    with sessions() as db:
        db.add(UserProfileQuestion(id="org_name", question="Name?", question_type="text"))
        db.add(UserProfileQuestion(id="entity_type", question="Entity?", question_type="select", choices=["Trust"], section="Entity"))
        db.add(UserProfileQuestion(id="retired", question="Old?", is_enabled=False))
        db.commit()

    assert client.get("/api/profile-questions").status_code == 401
    response = client.get("/api/profile-questions", headers=alice)
    assert response.status_code == 200
    assert {question["id"] for question in response.json()} == {"org_name", "entity_type"}
    assert next(question for question in response.json() if question["id"] == "entity_type")["choices"] == ["Trust"]


def test_section_profile_answers_validate_and_clear_disabled_memberships(
    client: TestClient,
    sessions: sessionmaker,
    make_user: Callable[[str, bool], dict[str, str]],
) -> None:
    alice = make_user("alice")
    bob = make_user("bob")
    project_a = client.post("/api/projects", headers=alice, json={"name": "A"}).json()["id"]
    project_b = client.post("/api/projects", headers=bob, json={"name": "B"}).json()["id"]
    with sessions() as db:
        db.add(UserProfileQuestion(id="org_name", question="Name?", question_type="text", section="Organization"))
        db.add(UserProfileQuestion(id="formed", question="Formed?", question_type="date", section="Organization"))
        db.add(UserProfileQuestion(id="entity_type", question="Entity?", question_type="select", choices=["Corporation", "Trust"], section="Organization"))
        for project_id in (project_a, project_b):
            for question_id in ("org_name", "formed", "entity_type"):
                db.add(ProjectProfileAnswer(project_id=project_id, question_id=question_id, answer=None))
        db.commit()

    url = f"/api/projects/{project_a}/profile-answers?section=Organization"
    other_url = f"/api/projects/{project_b}/profile-answers?section=Organization"
    assert client.get(f"/api/projects/{project_a}/profile-answers/sections", headers=alice).json() == ["Organization"]
    saved = client.put(
        url,
        headers=alice,
        json={"answers": {"org_name": " Hands ", "formed": "2024-02-03", "entity_type": "Trust"}},
    )
    assert saved.status_code == 200
    assert {row["question_id"]: row["answer"] for row in saved.json()["questions"]} == {
        "entity_type": "Trust",
        "formed": "2024-02-03",
        "org_name": "Hands",
    }
    assert client.put(other_url, headers=bob, json={"answers": {"org_name": "Other Project"}}).status_code == 200
    assert client.put(url, headers=alice, json={"answers": {"entity_type": "LLC"}}).status_code == 422
    assert client.put(url, headers=alice, json={"answers": {"missing": "X"}}).status_code == 404

    with sessions() as db:
        db.get(UserProfileQuestion, "org_name").is_enabled = False
        db.commit()
    cleared = client.put(url, headers=alice, json={"answers": {"org_name": None}})
    assert cleared.status_code == 200
    assert next(row for row in cleared.json()["questions"] if row["question_id"] == "org_name")["answer"] is None
    assert client.get(url, headers=bob).status_code == 404
    assert next(row for row in client.get(other_url, headers=bob).json()["questions"] if row["question_id"] == "org_name")["answer"] == "Other Project"


def test_unavailable_project_form_interview_does_not_start_session(
    client: TestClient,
    sessions: sessionmaker,
    make_user: Callable[[str, bool], dict[str, str]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    alice = make_user("alice")
    project_id = client.post("/api/projects", headers=alice, json={"name": "A"}).json()["id"]
    with sessions() as db:
        db.add(Form(id="unavailable-v1", code="unavailable", version="v1", name="Unavailable", interview_path=None))
        db.add(ProjectAssignedForm(project_id=project_id, form_id="unavailable-v1"))
        db.commit()

    def unexpected_start(*args: object, **kwargs: object) -> None:
        raise AssertionError("interview session should not start")

    monkeypatch.setattr(project_form_routes, "start_session", unexpected_start)
    response = client.post(
        f"/api/projects/{project_id}/forms/unavailable-v1/interview", headers=alice
    )
    assert response.status_code == 409
