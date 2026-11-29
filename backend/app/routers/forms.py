from collections.abc import Mapping
from typing import Any

import requests
from fastapi import HTTPException
from pydantic import BaseModel, Field, ValidationError

from app.config import DOCASSEMBLE_API_KEY, DOCASSEMBLE_URL


class DocassembleSession(BaseModel):
    session: str = Field(min_length=1)
    secret: str | None = None


DOCASSEMBLE_HEADERS = {"X-API-Key": DOCASSEMBLE_API_KEY}


def try_docassemble_json(response: requests.Response) -> Any:
    """Parse a Docassemble response. 502 on an HTTP error or invalid JSON."""
    try:
        response.raise_for_status()
        return response.json()
    except requests.RequestException as exc:
        raise HTTPException(status_code=502, detail="Could not reach Docassemble") from exc
    except ValueError as exc:
        raise HTTPException(status_code=502, detail="Unexpected response from Docassemble") from exc


def start_session(interview: str) -> DocassembleSession:
    """Start a new Docassemble session. 502 if it can't be reached or answers
    badly."""
    try:
        response = requests.get(
            f"{DOCASSEMBLE_URL}/api/session/new",
            headers=DOCASSEMBLE_HEADERS,
            params={"i": interview},
            timeout=30,
            allow_redirects=False,
        )
    except requests.RequestException as exc:
        raise HTTPException(status_code=502, detail="Could not reach Docassemble") from exc

    try:
        return DocassembleSession.model_validate(try_docassemble_json(response))
    except ValidationError as exc:
        raise HTTPException(status_code=502, detail="Unexpected response from Docassemble") from exc


def delete_session(interview: str, session: str) -> None:
    if not interview or not session:
        raise HTTPException(status_code=502, detail="Incomplete Docassemble session identity")
    try:
        response = requests.delete(
            f"{DOCASSEMBLE_URL}/api/interviews",
            headers=DOCASSEMBLE_HEADERS,
            params={"i": interview, "session": session},
            timeout=30,
            allow_redirects=False,
        )
    except requests.RequestException as exc:
        raise HTTPException(status_code=502, detail="Could not delete Docassemble session") from exc
    if response.status_code != 204:
        raise HTTPException(status_code=502, detail="Could not delete Docassemble session")


def session_params(interview: str, session: str, secret: str | None) -> dict[str, Any]:
    """Query parameters that identify a Docassemble session."""
    params: dict[str, Any] = {"i": interview, "session": session}
    if secret is not None:
        params["secret"] = secret
    return params


def current_question(interview: str, session: str, secret: str | None) -> Any:
    """The question a session is currently on."""
    try:
        response = requests.get(
            f"{DOCASSEMBLE_URL}/api/session/question",
            headers=DOCASSEMBLE_HEADERS,
            params=session_params(interview, session, secret),
            timeout=30,
        )
    except requests.RequestException as exc:
        raise HTTPException(status_code=502, detail="Could not reach Docassemble") from exc

    return try_docassemble_json(response)


def current_variables(interview: str, session: str, secret: str | None) -> dict[str, Any]:
    """Every variable saved in a session."""
    try:
        response = requests.get(
            f"{DOCASSEMBLE_URL}/api/session",
            headers=DOCASSEMBLE_HEADERS,
            params=session_params(interview, session, secret),
            timeout=30,
        )
    except requests.RequestException as exc:
        raise HTTPException(status_code=502, detail="Could not reach Docassemble") from exc

    values = try_docassemble_json(response)
    if not isinstance(values, Mapping):
        raise HTTPException(status_code=502, detail="Unexpected response from Docassemble")
    return dict(values)


def post_session(
    interview: str,
    session: str,
    secret: str | None,
    variables: dict[str, Any],
    question_name: str | None = None,
    event_list: list[Any] | None = None,
    evaluate_question: bool = True,
    response_json: bool = True,
) -> Any:
    """Send variables to a session. With evaluate_question=False they are saved
    without advancing."""
    body = session_params(interview, session, secret)
    body["variables"] = variables
    if question_name is not None:
        body["question_name"] = question_name
    if event_list is not None:
        body["event_list"] = event_list
    if not evaluate_question:
        body["question"] = 0
    try:
        response = requests.post(
            f"{DOCASSEMBLE_URL}/api/session",
            headers=DOCASSEMBLE_HEADERS,
            json=body,
            timeout=30,
        )
    except requests.RequestException as exc:
        raise HTTPException(status_code=502, detail="Could not reach Docassemble") from exc

    if response_json:
        return try_docassemble_json(response)
    try:
        response.raise_for_status()
    except requests.RequestException as exc:
        raise HTTPException(status_code=502, detail="Could not reach Docassemble") from exc