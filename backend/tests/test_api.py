from collections.abc import Iterator
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import get_db
from app.routers import forms as form_routes
from app.main import app
from models import (
    Base,
    Form,
    ProjectAssignedForm,
    ProjectProfileAnswer,
    User,
    UserProfileQuestion,
    UserProfileQuestionField,
)


@pytest.fixture
def sessions() -> sessionmaker:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine, autoflush=False)


@pytest.fixture
def client(sessions: sessionmaker) -> Iterator[TestClient]:
    def override_get_db() -> Iterator[Session]:
        with sessions() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


def make_user(client: TestClient, name: str) -> dict[str, str]:
    """Creates an account and returns the header that acts as that user."""
    response = client.post("/api/users", json={"name": name, "email": f"{name}@osu.edu"})
    assert response.status_code == 201
    return {"X-User-Id": str(response.json()["id"])}


def test_user_accounts(client: TestClient) -> None:
    alice = make_user(client, "alice")

    duplicate = client.post("/api/users", json={"name": "Other", "email": "ALICE@osu.edu"})
    assert duplicate.status_code == 409
    assert client.post("/api/users", json={"name": "Bad", "email": "nope"}).status_code == 422

    # ids are random GUIDs, not sequential numbers
    assert UUID(alice["X-User-Id"]).version == 4

    assert client.get("/api/users/me").status_code == 401
    assert client.get("/api/users/me", headers={"X-User-Id": "999"}).status_code == 401
    assert client.get("/api/users/me", headers=alice).json()["email"] == "alice@osu.edu"

    updated = client.patch("/api/users/me", headers=alice, json={"name": "Alice B"})
    assert updated.json()["name"] == "Alice B"
    assert updated.json()["email"] == "alice@osu.edu"
    # is_admin is not settable through the API
    promoted = client.patch("/api/users/me", headers=alice, json={"is_admin": True})
    assert promoted.json()["is_admin"] is False


def test_project_visibility_and_invites(client: TestClient, sessions: sessionmaker) -> None:
    alice = make_user(client, "alice")
    bob = make_user(client, "bob")
    carol = make_user(client, "carol")

    project = client.post("/api/projects", headers=alice, json={"name": "Recipient A"}).json()
    url = f"/api/projects/{project['id']}"
    assert UUID(project["id"]).version == 4
    assert [m["email"] for m in project["members"]] == ["alice@osu.edu"]

    # non-members can't see the project or learn it exists
    assert client.get("/api/projects", headers=bob).json() == []
    assert client.get(url, headers=bob).status_code == 404
    assert client.get(f"{url}/documents", headers=bob).status_code == 404

    # only the owner invites, and only existing accounts
    invite = {"email": "bob@osu.edu"}
    assert client.post(f"{url}/members", headers=bob, json=invite).status_code == 404
    assert client.post(f"{url}/members", headers=alice, json={"email": "x@osu.edu"}).status_code == 404
    assert client.post(f"{url}/members", headers=alice, json=invite).status_code == 200
    assert client.post(f"{url}/members", headers=alice, json=invite).status_code == 200  # idempotent

    assert len(client.get(url, headers=bob).json()["members"]) == 2
    assert len(client.get("/api/projects", headers=bob).json()) == 1
    carol_invite = {"email": "carol@osu.edu"}
    assert client.post(f"{url}/members", headers=bob, json=carol_invite).status_code == 403
    assert client.get(url, headers=carol).status_code == 404

    # admins see every project
    with sessions() as db:
        db.get(User, carol["X-User-Id"]).is_admin = True
        db.commit()
    assert client.get(url, headers=carol).status_code == 200
    assert len(client.get("/api/projects", headers=carol).json()) == 1


def test_project_documents(client: TestClient, sessions: sessionmaker) -> None:
    alice = make_user(client, "alice")
    bob = make_user(client, "bob")
    project_a = client.post("/api/projects", headers=alice, json={"name": "A"}).json()["id"]
    project_b = client.post("/api/projects", headers=bob, json={"name": "B"}).json()["id"]
    with sessions() as db:
        db.add(
            Form(
                id="532b-v1",
                code="532b",
                version="v1",
                name="Articles",
                interview_path="docassemble.playground1:532b-v1.yml",
            )
        )
        db.add(ProjectAssignedForm(project_id=project_a, form_id="532b-v1"))
        db.commit()
    url = f"/api/projects/{project_a}/documents"

    created = client.post(
        url, headers=alice, json={"form_id": "532b-v1", "title": "Draft", "answers": {"name": "X"}}
    )
    assert created.status_code == 201
    doc = created.json()
    assert doc["status"] == "in_progress"
    assert [d["id"] for d in client.get(url, headers=alice).json()] == [doc["id"]]

    # another project's member can't reach it, even through their own project's URL
    assert client.get(f"{url}/{doc['id']}", headers=bob).status_code == 404
    assert client.get(f"/api/projects/{project_b}/documents/{doc['id']}", headers=bob).status_code == 404
    assert client.get(f"/api/projects/{project_b}/documents", headers=bob).json() == []

    patched = client.patch(f"{url}/{doc['id']}", headers=alice, json={"answers": {"name": "Y"}})
    assert patched.json()["answers"] == {"name": "Y"}
    assert patched.json()["title"] == "Draft"

    exported = client.patch(f"{url}/{doc['id']}", headers=alice, json={"status": "exported"})
    assert exported.json()["status"] == "exported"
    # once exported it's out of the tool: no more edits
    locked = client.patch(f"{url}/{doc['id']}", headers=alice, json={"title": "Late edit"})
    assert locked.status_code == 409
    assert client.get(f"{url}/{doc['id']}", headers=alice).json()["title"] == "Draft"



def test_profile_answers_for_document(client: TestClient, sessions: sessionmaker) -> None:
    alice = make_user(client, "alice")
    bob = make_user(client, "bob")
    project_a = client.post("/api/projects", headers=alice, json={"name": "A"}).json()["id"]
    project_b = client.post("/api/projects", headers=alice, json={"name": "B"}).json()["id"]

    with sessions() as db:
        for form_id in ("mock-v1", "other-v1"):
            db.add(Form(id=form_id, code=form_id, version="v1", name=form_id, interview_path=form_id))
        db.add(ProjectAssignedForm(project_id=project_a, form_id="mock-v1"))
        db.add(UserProfileQuestion(id="org_name", question="What is the organization's name?", question_type="text"))
        db.add(
            UserProfileQuestion(
                id="contact_email", question="What is the contact email?", question_type="text"
            )
        )
        db.add(
            UserProfileQuestion(
                id="formation_date",
                question="When was the organization formed?",
                question_type="date",
            )
        )
        db.add(
            UserProfileQuestion(
                id="has_ein",
                question="Does the organization already have an EIN?",
                question_type="checkbox",
            )
        )
        db.add(
            UserProfileQuestion(
                id="entity_type",
                question="What type of entity is the organization?",
                question_type="select",
                choices=["Corporation", "Unincorporated association", "Trust"],
            )
        )
        db.add(UserProfileQuestion(id="unmapped", question="Not on the mock form"))
        db.add(UserProfileQuestionField(question_id="org_name", form_id="mock-v1", field_name="organizationName"))
        db.add(UserProfileQuestionField(question_id="contact_email", form_id="mock-v1", field_name="email"))
        db.add(UserProfileQuestionField(question_id="formation_date", form_id="mock-v1", field_name="formationDate"))
        db.add(UserProfileQuestionField(question_id="has_ein", form_id="mock-v1", field_name="hasEin"))
        db.add(UserProfileQuestionField(question_id="entity_type", form_id="mock-v1", field_name="entityType"))
        db.add(UserProfileQuestionField(question_id="unmapped", form_id="other-v1", field_name="other"))
        db.add(ProjectProfileAnswer(project_id=project_a, question_id="org_name", answer="Helping Hands"))
        # another project's answer must not leak into project A
        db.add(ProjectProfileAnswer(project_id=project_b, question_id="contact_email", answer="b@osu.edu"))
        db.commit()

    url = f"/api/projects/{project_a}/documents"
    doc = client.post(url, headers=alice, json={"form_id": "mock-v1", "title": "Draft"}).json()

    answers = client.get(f"{url}/{doc['id']}/profile-answers", headers=alice)
    assert answers.status_code == 200
    assert answers.json() == [
        {
            "question_id": "org_name",
            "question": "What is the organization's name?",
            "question_type": "text",
            "choices": None,
            "is_enabled": True,
            "field_name": "organizationName",
            "answer": "Helping Hands",
        },
        {
            "question_id": "contact_email",
            "question": "What is the contact email?",
            "question_type": "text",
            "choices": None,
            "is_enabled": True,
            "field_name": "email",
            "answer": None,
        },
        {
            "question_id": "formation_date",
            "question": "When was the organization formed?",
            "question_type": "date",
            "choices": None,
            "is_enabled": True,
            "field_name": "formationDate",
            "answer": None,
        },
        {
            "question_id": "has_ein",
            "question": "Does the organization already have an EIN?",
            "question_type": "checkbox",
            "choices": None,
            "is_enabled": True,
            "field_name": "hasEin",
            "answer": None,
        },
        {
            "question_id": "entity_type",
            "question": "What type of entity is the organization?",
            "question_type": "select",
            "choices": ["Corporation", "Unincorporated association", "Trust"],
            "is_enabled": True,
            "field_name": "entityType",
            "answer": None,
        },
    ]

    assert client.get(f"{url}/{doc['id']}/profile-answers", headers=bob).status_code == 404


def test_update_profile_answers_normalizes_by_type(client: TestClient, sessions: sessionmaker) -> None:
    alice = make_user(client, "alice")
    project_id = client.post("/api/projects", headers=alice, json={"name": "A"}).json()["id"]

    with sessions() as db:
        db.add(Form(id="mock-v1", code="mock-v1", version="v1", name="mock-v1", interview_path="mock-v1"))
        db.add(ProjectAssignedForm(project_id=project_id, form_id="mock-v1"))
        db.add(UserProfileQuestion(id="org_name", question="Name?", question_type="text"))
        db.add(UserProfileQuestion(id="formation_date", question="Formed when?", question_type="date"))
        db.add(UserProfileQuestion(id="has_ein", question="Has EIN?", question_type="checkbox"))
        db.add(UserProfileQuestionField(question_id="org_name", form_id="mock-v1", field_name="organizationName"))
        db.add(UserProfileQuestionField(question_id="formation_date", form_id="mock-v1", field_name="formationDate"))
        db.add(UserProfileQuestionField(question_id="has_ein", form_id="mock-v1", field_name="hasEin"))
        db.commit()

    url = f"/api/projects/{project_id}/documents"
    doc = client.post(url, headers=alice, json={"form_id": "mock-v1", "title": "Draft"}).json()
    answers_url = f"{url}/{doc['id']}/profile-answers"

    updated = client.put(
        answers_url,
        headers=alice,
        json={"answers": {"org_name": "  Helping Hands  ", "formation_date": "2024-01-05", "has_ein": True}},
    )
    assert updated.status_code == 200
    by_question = {row["question_id"]: row["answer"] for row in updated.json()}
    assert by_question == {
        "org_name": "Helping Hands",
        "formation_date": "2024-01-05",
        "has_ein": "true",
    }

    # re-fetching shows the same normalized values
    assert client.get(answers_url, headers=alice).json() == updated.json()

    # disabling a question hides nothing: its saved answer is still returned
    with sessions() as db:
        db.get(UserProfileQuestion, "org_name").is_enabled = False
        db.commit()
    after_disable = client.get(answers_url, headers=alice).json()
    org_row = next(row for row in after_disable if row["question_id"] == "org_name")
    assert org_row["is_enabled"] is False
    assert org_row["answer"] == "Helping Hands"

    # a malformed date is rejected and leaves the prior answer untouched
    bad_date = client.put(answers_url, headers=alice, json={"answers": {"formation_date": "01/05/2024"}})
    assert bad_date.status_code == 422
    unchanged = client.get(answers_url, headers=alice).json()
    assert next(row["answer"] for row in unchanged if row["question_id"] == "formation_date") == "2024-01-05"


def test_list_profile_questions_skips_disabled(client: TestClient, sessions: sessionmaker) -> None:
    alice = make_user(client, "alice")
    with sessions() as db:
        db.add(UserProfileQuestion(id="org_name", question="Name?", question_type="text"))
        db.add(
            UserProfileQuestion(
                id="entity_type",
                question="Entity?",
                question_type="select",
                choices=["Trust"],
                section="Organization Profile",
                sort_order=1,
                help_text="Select the legal entity type.",
                show_when={"has_ein": "No"},
            )
        )
        db.add(UserProfileQuestion(id="retired", question="Old?", is_enabled=False))
        db.commit()

    assert client.get("/api/profile-questions").status_code == 401
    response = client.get("/api/profile-questions", headers=alice)
    assert response.status_code == 200
    assert response.json() == [
        {
            "id": "org_name",
            "question": "Name?",
            "question_type": "text",
            "choices": None,
            "section": "Organization Profile",
            "sort_order": 0,
            "help_text": "",
            "show_when": None,
        },
        {
            "id": "entity_type",
            "question": "Entity?",
            "question_type": "select",
            "choices": ["Trust"],
            "section": "Organization Profile",
            "sort_order": 1,
            "help_text": "Select the legal entity type.",
            "show_when": {"has_ein": "No"},
        },
    ]


def test_project_profile_answers(client: TestClient, sessions: sessionmaker) -> None:
    alice = make_user(client, "alice")
    bob = make_user(client, "bob")
    project_a = client.post("/api/projects", headers=alice, json={"name": "A"}).json()["id"]
    project_b = client.post("/api/projects", headers=bob, json={"name": "B"}).json()["id"]
    with sessions() as db:
        db.add(UserProfileQuestion(id="org_name", question="Name?", question_type="text"))
        db.add(UserProfileQuestion(id="formed", question="Formed?", question_type="date"))
        db.add(
            UserProfileQuestion(
                id="entity_type",
                question="Entity?",
                question_type="select",
                choices=["Corporation", "Trust"],
            )
        )
        db.commit()

    url = f"/api/projects/{project_a}/profile-answers"
    other_url = f"/api/projects/{project_b}/profile-answers"
    assert client.get(url, headers=alice).json() == []

    saved = client.put(
        url,
        headers=alice,
        json={
            "answers": {
                "org_name": " Hands ",
                "formed": "2024-02-03",
                "entity_type": "Trust",
            }
        },
    )
    assert saved.status_code == 200
    assert {row["question_id"]: row["answer"] for row in saved.json()} == {
        "entity_type": "Trust",
        "formed": "2024-02-03",
        "org_name": "Hands",
    }
    assert client.put(
        other_url,
        headers=bob,
        json={"answers": {"org_name": "Other Project"}},
    ).status_code == 200

    assert client.put(
        url,
        headers=alice,
        json={"answers": {"org_name": "Changed", "entity_type": "LLC"}},
    ).status_code == 422
    current = {row["question_id"]: row["answer"] for row in client.get(url, headers=alice).json()}
    assert current == {
        "entity_type": "Trust",
        "formed": "2024-02-03",
        "org_name": "Hands",
    }
    assert client.put(url, headers=alice, json={"answers": {"org_name": ""}}).status_code == 422
    assert client.put(url, headers=alice, json={"answers": {"missing": "X"}}).status_code == 404

    cleared = client.put(url, headers=alice, json={"answers": {"formed": None}})
    assert cleared.status_code == 200
    assert {row["question_id"] for row in cleared.json()} == {"entity_type", "org_name"}
    other_rows = client.get(other_url, headers=bob).json()
    assert [(row["question_id"], row["answer"]) for row in other_rows] == [
        ("org_name", "Other Project")
    ]

    with sessions() as db:
        db.get(UserProfileQuestion, "org_name").is_enabled = False
        db.commit()
    rows = client.get(url, headers=alice).json()
    assert [(row["question_id"], row["is_enabled"]) for row in rows] == [
        ("entity_type", True),
        ("org_name", False),
    ]
    assert client.put(url, headers=alice, json={"answers": {"org_name": "Changed"}}).status_code == 422
    assert client.put(url, headers=alice, json={"answers": {"org_name": None}}).status_code == 200
    assert {row["question_id"] for row in client.get(url, headers=alice).json()} == {"entity_type"}

    assert client.get(url, headers=bob).status_code == 404
    assert client.put(url, headers=bob, json={"answers": {"entity_type": "Trust"}}).status_code == 404
    assert client.get(other_url, headers=bob).json()[0]["answer"] == "Other Project"


def test_unavailable_forms_do_not_contact_docassemble(
    client: TestClient,
    sessions: sessionmaker,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    with sessions() as db:
        db.add(
            Form(
                id="unavailable-v1",
                code="unavailable",
                version="v1",
                name="Unavailable form",
                interview_path=None,
            )
        )
        db.commit()

    def unexpected_docassemble_call(*args: object, **kwargs: object) -> None:
        raise AssertionError("Docassemble must not be called for an unavailable form")

    monkeypatch.setattr(form_routes, "start_session", unexpected_docassemble_call)
    assert client.get("/api/forms/unavailable-v1/question").status_code == 409

    monkeypatch.setattr(form_routes.requests, "post", unexpected_docassemble_call)
    response = client.post(
        "/api/forms/unavailable-v1/answer",
        json={"session": "session", "variables": {}},
    )
    assert response.status_code == 409
