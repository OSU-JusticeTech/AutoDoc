from unittest.mock import Mock

import pytest
import requests
from fastapi import HTTPException

from app.routers import forms


def response(payload=None, status=200, json_error=None):
    result = Mock(spec=requests.Response)
    result.raise_for_status.side_effect = (
        requests.HTTPError("upstream failure") if status >= 400 else None
    )
    if json_error:
        result.json.side_effect = ValueError("bad JSON")
    else:
        result.json.return_value = payload
    return result


@pytest.mark.parametrize("payload", [{"session": "s1", "secret": "x"}, {"session": "s1"}])
def test_start_session_parses_session(monkeypatch, payload):
    get = Mock(return_value=response(payload))
    monkeypatch.setattr(forms.requests, "get", get)
    result = forms.start_session("formation.yml")
    assert result.session == "s1"
    assert result.secret == payload.get("secret")
    assert get.call_args.kwargs["params"] == {"i": "formation.yml"}
    assert get.call_args.kwargs["timeout"] == 30


@pytest.mark.parametrize("payload", [{}, {"session": 3}, ["unexpected"]])
def test_start_session_rejects_invalid_payload(monkeypatch, payload):
    monkeypatch.setattr(forms.requests, "get", Mock(return_value=response(payload)))
    with pytest.raises(HTTPException) as error:
        forms.start_session("formation.yml")
    assert error.value.status_code == 502


def test_current_question_and_variables_pass_session_identity(monkeypatch):
    get = Mock(side_effect=[response({"questionName": "org"}), response({"org_name": "Example"})])
    monkeypatch.setattr(forms.requests, "get", get)
    assert forms.current_question("form.yml", "session-a", "secret-a")["questionName"] == "org"
    assert forms.current_variables("form.yml", "session-a", "secret-a") == {"org_name": "Example"}
    for call in get.call_args_list:
        assert call.kwargs["params"] == {"i": "form.yml", "session": "session-a", "secret": "secret-a"}
    assert forms.session_params("form.yml", "s", None) == {"i": "form.yml", "session": "s"}


@pytest.mark.parametrize("payload", [None, [], "bad", 17])
def test_current_variables_requires_mapping(monkeypatch, payload):
    monkeypatch.setattr(forms.requests, "get", Mock(return_value=response(payload)))
    with pytest.raises(HTTPException) as error:
        forms.current_variables("form.yml", "session", None)
    assert error.value.status_code == 502


def test_post_session_saves_without_advancing(monkeypatch):
    post = Mock(return_value=response({"questionName": "next"}))
    monkeypatch.setattr(forms.requests, "post", post)
    assert forms.post_session("form.yml", "s", None, {"org": "A"}, question_name="org", event_list=["click"], evaluate_question=False) == {"questionName": "next"}
    body = post.call_args.kwargs["json"]
    assert body == {"i": "form.yml", "session": "s", "variables": {"org": "A"}, "question_name": "org", "event_list": ["click"], "question": 0}


def test_post_session_without_json_does_not_parse_body(monkeypatch):
    result = response()
    result.json.side_effect = AssertionError("JSON should not be parsed")
    monkeypatch.setattr(forms.requests, "post", Mock(return_value=result))
    assert forms.post_session("form.yml", "s", "secret", {}, response_json=False) is None


@pytest.mark.parametrize("method,call", [
    ("get", lambda: forms.start_session("form.yml")),
    ("get", lambda: forms.current_question("form.yml", "s", None)),
    ("get", lambda: forms.current_variables("form.yml", "s", None)),
    ("post", lambda: forms.post_session("form.yml", "s", None, {})),
])
def test_transport_failures_return_502(monkeypatch, method, call):
    monkeypatch.setattr(forms.requests, method, Mock(side_effect=requests.ConnectionError("offline")))
    with pytest.raises(HTTPException) as error:
        call()
    assert error.value.status_code == 502


@pytest.mark.parametrize("bad_response", [response({}, status=503), response(json_error=True)])
def test_docassemble_http_and_json_failures_return_502(bad_response):
    with pytest.raises(HTTPException) as error:
        forms.try_docassemble_json(bad_response)
    assert error.value.status_code == 502
