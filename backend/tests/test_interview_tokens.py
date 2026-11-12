import json

import pytest

from app import interview_tokens as tokens


@pytest.fixture
def token_payload():
    return {
        "document_id": 17,
        "project_id": "project-1",
        "form_id": "form-1",
        "revision": "rev-1",
        "interview_path": "example.yml",
        "session": "session-1",
        "secret": "session-secret",
    }


def test_interview_token_round_trip(token_payload):
    token = tokens.token_for_interview(**token_payload)
    assert tokens.read_interview_token(token) == tokens.InterviewToken(**token_payload)
    assert "session-secret" not in token


def test_interview_token_optional_secret(token_payload):
    token_payload["secret"] = None
    token = tokens.token_for_interview(**token_payload)
    assert tokens.read_interview_token(token).secret is None


@pytest.mark.parametrize("invalid", ["", "not-a-fernet-token", "é", "a" * 200])
def test_invalid_tokens_are_rejected(invalid):
    assert tokens.read_interview_token(invalid) is None


def test_tampered_token_is_rejected(token_payload):
    encrypted = tokens.token_for_interview(**token_payload)
    altered = encrypted[:-2] + ("AB" if encrypted[-2:] != "AB" else "CD")
    assert tokens.read_interview_token(altered) is None


@pytest.mark.parametrize("field,bad_value", [
    ("document_id", "17"), ("project_id", 3), ("form_id", None),
    ("revision", 0), ("interview_path", []), ("session", None), ("secret", 1),
])
def test_decrypted_payload_types_are_checked(token_payload, field, bad_value):
    token_payload[field] = bad_value
    encrypted = tokens.TOKEN_CIPHER.encrypt(json.dumps(token_payload).encode()).decode()
    assert tokens.read_interview_token(encrypted) is None


@pytest.mark.parametrize("payload", [[], "string", None, {"document_id": 1}])
def test_decrypted_payload_shape_is_checked(payload):
    encrypted = tokens.TOKEN_CIPHER.encrypt(json.dumps(payload).encode()).decode()
    assert tokens.read_interview_token(encrypted) is None
