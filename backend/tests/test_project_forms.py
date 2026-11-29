"""Project form interview API tests; Docassemble is mocked and never contacted."""
from collections.abc import Callable
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import requests
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app import interview_cleanup
from app.routers import project_forms as routes
from models import Document, Form, InterviewSession, ProjectAssignedForm


@pytest.fixture
def interview_setup(client: TestClient, sessions: sessionmaker, make_user: Callable):
    alice = make_user("forms_alice")
    bob = make_user("forms_bob")
    project_id = client.post("/api/projects", headers=alice, json={"name": "Helping / Hands"}).json()["id"]
    with sessions() as db:
        db.add(Form(id="test-v1", code="test", version="v1", name="Articles", interview_path="test.yml"))
        db.add(ProjectAssignedForm(project_id=project_id, form_id="test-v1"))
        db.commit()
    return {
        "alice": alice,
        "bob": bob,
        "project_id": project_id,
        "base": f"/api/projects/{project_id}/forms/test-v1",
    }


@pytest.fixture
def docassemble_stub(monkeypatch: pytest.MonkeyPatch):
    """A fake interview service that lets the API run without network calls."""
    question = {"questionName": "org", "fields": [{"variable_name": "org_name", "datatype": "text"}]}
    values = {"org_name": "Existing"}
    start = Mock(return_value=SimpleNamespace(session="session-1", secret="secret-1"))
    current = Mock(side_effect=lambda *args: question)
    variables = Mock(side_effect=lambda *args: values)
    post = Mock(side_effect=lambda *args, **kwargs: question)
    monkeypatch.setattr(routes, "start_session", start)
    monkeypatch.setattr(routes, "current_question", current)
    monkeypatch.setattr(routes, "current_variables", variables)
    monkeypatch.setattr(routes, "post_session", post)
    delete = Mock()
    monkeypatch.setattr(interview_cleanup, "delete_session", delete)
    return {"start": start, "question": question, "values": values, "post": post, "delete": delete}


def test_form_details_require_assignment_and_project_access(client, interview_setup):
    base = interview_setup["base"]
    alice, bob = interview_setup["alice"], interview_setup["bob"]
    assert client.get(base, headers=alice).status_code == 200
    assert client.get(base, headers=bob).status_code == 404
    assert client.get(base).status_code == 401
    assert client.get(base.replace("test-v1", "missing"), headers=alice).status_code == 404
    assert client.get(f"{base}/profile-answers", headers=alice).status_code == 200
    assert client.get(f"{base}/profile-answers", headers=bob).status_code == 404


def test_open_interview_starts_new_session_without_saving_it(client, sessions, interview_setup, docassemble_stub):
    base, alice = interview_setup["base"], interview_setup["alice"]
    result = client.post(f"{base}/interview", headers=alice)
    assert result.status_code == 200, result.text
    data = result.json()
    assert data["saved_session"] is False
    assert data["question"]["questionName"] == "org"
    assert data["values"] == {"org_name": "Existing"}
    assert data["interview_token"]
    docassemble_stub["start"].assert_called_once_with("test.yml")
    with sessions() as db:
        doc = db.get(Document, data["document_id"])
        assert doc.project_id == interview_setup["project_id"]
        assert doc.docassemble_session is None
        tracked = db.query(InterviewSession).filter_by(project_id=doc.project_id, form_id=doc.form_id).one()
        assert (tracked.interview_path, tracked.session_id) == ("test.yml", "session-1")


def test_save_draft_persists_session_and_rejects_stale_token(client, sessions, interview_setup, docassemble_stub):
    base, alice = interview_setup["base"], interview_setup["alice"]
    original = client.post(f"{base}/interview", headers=alice).json()
    body = {"variables": {"org_name": "Draft value"}, "interview_token": original["interview_token"]}
    saved = client.put(f"{base}/interview", headers=alice, json=body)
    assert saved.status_code == 200, saved.text
    assert saved.json()["saved_session"] is True
    assert saved.json()["interview_token"] != original["interview_token"]
    kwargs = docassemble_stub["post"].call_args.kwargs
    assert kwargs["evaluate_question"] is False
    assert kwargs["response_json"] is False
    assert kwargs == {"evaluate_question": False, "response_json": False}
    posted = docassemble_stub["post"].call_args.args[3]
    assert posted[routes.INTERVIEW_DRAFT_VARIABLE] == {
        "question_name": "org", "variables": {"org_name": "Draft value"}
    }
    with sessions() as db:
        doc = db.get(Document, original["document_id"])
        assert doc.docassemble_session == "session-1"
        assert doc.docassemble_secret == "secret-1"
    assert client.put(f"{base}/interview", headers=alice, json=body).status_code == 409
    assert client.post(f"{base}/interview", headers=alice).json()["saved_session"] is True
    docassemble_stub["start"].assert_called_once()


def test_interview_mutations_require_matching_user_and_token(client, interview_setup, docassemble_stub):
    base, alice, bob = interview_setup["base"], interview_setup["alice"], interview_setup["bob"]
    opened = client.post(f"{base}/interview", headers=alice).json()
    body = {"variables": {"org_name": "X"}, "interview_token": opened["interview_token"]}
    assert client.put(f"{base}/interview", headers=bob, json=body).status_code == 404
    assert client.post(f"{base}/interview/answer", headers=bob, json=body).status_code == 404
    assert client.put(f"{base}/interview", headers=alice, json={**body, "interview_token": "invalid"}).status_code == 409
    assert client.post(f"{base}/interview/answer", headers=alice, json={**body, "interview_token": "invalid"}).status_code == 409


def test_answer_interview_passes_question_and_clears_draft(client, interview_setup, docassemble_stub):
    base, alice = interview_setup["base"], interview_setup["alice"]
    opened = client.post(f"{base}/interview", headers=alice).json()
    result = client.post(f"{base}/interview/answer", headers=alice, json={
        "interview_token": opened["interview_token"],
        "variables": {"org_name": "New"},
        "questionName": "org",
        "eventList": ["continue"],
    })
    assert result.status_code == 200, result.text
    assert result.json()["saved_session"] is False
    args, kwargs = docassemble_stub["post"].call_args
    assert args[3] == {"org_name": "New", routes.INTERVIEW_DRAFT_VARIABLE: None}
    assert kwargs == {"question_name": "org", "event_list": ["continue"]}


def test_reset_interview_invalidates_previous_token(client, interview_setup, docassemble_stub):
    base, alice = interview_setup["base"], interview_setup["alice"]
    opened = client.post(f"{base}/interview", headers=alice).json()
    saved = client.put(f"{base}/interview", headers=alice, json={
        "variables": {"org_name": "Draft"}, "interview_token": opened["interview_token"]
    }).json()
    docassemble_stub["start"].return_value = SimpleNamespace(session="session-2", secret="secret-2")
    reset = client.delete(f"{base}/interview", headers=alice)
    assert reset.status_code == 200, reset.text
    assert reset.json()["saved_session"] is False
    assert client.put(f"{base}/interview", headers=alice, json={
        "variables": {}, "interview_token": saved["interview_token"]
    }).status_code == 409
    assert docassemble_stub["start"].call_count == 2
    docassemble_stub["delete"].assert_called_once_with("test.yml", "session-1")


def test_exported_document_cannot_be_modified(client, sessions, interview_setup, docassemble_stub):
    base, alice = interview_setup["base"], interview_setup["alice"]
    opened = client.post(f"{base}/interview", headers=alice).json()
    with sessions() as db:
        doc = db.get(Document, opened["document_id"])
        doc.status = "exported"
        db.commit()
    body = {"variables": {}, "interview_token": opened["interview_token"]}
    assert client.post(f"{base}/interview", headers=alice).status_code == 409
    assert client.put(f"{base}/interview", headers=alice, json=body).status_code == 409
    assert client.post(f"{base}/interview/answer", headers=alice, json=body).status_code == 409
    assert client.delete(f"{base}/interview", headers=alice).status_code == 409


@pytest.mark.parametrize("question,status", [
    ({"final": True, "downloadUrl": "https://evil.example/file.pdf"}, 502),
    ({"final": True, "downloadUrl": "http://docassemble.evil.example/file.pdf"}, 502),
    ({"final": True, "downloadUrl": None}, 502),
])
def test_completion_rejects_unsafe_url(client, interview_setup, docassemble_stub, monkeypatch, question, status):
    base, alice = interview_setup["base"], interview_setup["alice"]
    opened = client.post(f"{base}/interview", headers=alice).json()
    monkeypatch.setattr(routes, "current_question", lambda *args: question)
    unexpected_get = Mock(side_effect=AssertionError("must not download untrusted URL"))
    monkeypatch.setattr(routes.requests, "get", unexpected_get)
    resp = client.post(f"{base}/interview/answer", headers=alice, json={"variables": {}, "interview_token": opened["interview_token"]})
    assert resp.status_code == status, resp.text
    unexpected_get.assert_not_called()


def test_completion_saves_pdf_for_bundle(client, sessions, interview_setup, docassemble_stub, monkeypatch, tmp_path):
    from io import BytesIO
    from zipfile import ZipFile
    from app import document_files
    monkeypatch.setattr(document_files, "DOCUMENT_STORAGE_DIR", tmp_path)
    content = document_files.REVIEW_PDF.read_bytes()
    base, alice = interview_setup["base"], interview_setup["alice"]
    opened = client.post(f"{base}/interview", headers=alice).json()
    url = f"{routes.DOCASSEMBLE_URL}/files/42.pdf"
    monkeypatch.setattr(routes, "current_question", lambda *args: {"final": True, "downloadUrl": url})
    response = Mock(status_code=200, content=content)
    response.raise_for_status.return_value = None
    fake_get = Mock(return_value=response)
    monkeypatch.setattr(routes.requests, "get", fake_get)
    result = client.post(f"{base}/interview/answer", headers=alice, json={"variables": {}, "interview_token": opened["interview_token"]})
    assert result.status_code == 200, result.text
    assert result.json()["saved_session"] is True
    with sessions() as db:
        document = db.get(Document, opened["document_id"])
        assert document.status == "completed"
        assert document_files.document_file(document).read_bytes() == content
        project_id = document.project_id
        filename = document.file_name
    bundle = client.get(f"/api/projects/{project_id}/documents/bundle", headers=alice)
    assert bundle.status_code == 200, bundle.text
    with ZipFile(BytesIO(bundle.content)) as archive:
        assert set(archive.namelist()) == {filename, "review-information.pdf"}
        assert archive.read(filename) == content
    assert fake_get.call_args.kwargs["allow_redirects"] is False
