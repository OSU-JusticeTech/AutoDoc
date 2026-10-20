from typing import Any

import requests
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ValidationError
from sqlalchemy.orm import Session

from app.config import DOCASSEMBLE_API_KEY, DOCASSEMBLE_URL
from app.db import get_db
from models import Form

router = APIRouter(prefix="/api/forms", tags=["forms"])

# This is the shape FormPage posts back.
class FormAnswer(BaseModel):
    session: str
    secret: str | None = None
    variables: dict[str, Any]
    questionName: str | None = None
    eventList: list[Any] | None = None

class DocassembleSession(BaseModel):
    session: str
    secret: str | None = None

DOCASSEMBLE_HEADERS = {"X-API-Key": DOCASSEMBLE_API_KEY}

def get_interview_form(form_id: str, db: Session) -> str:
    form = db.get(Form, form_id)
    if form is None:
        raise HTTPException(status_code=404, detail="This form does not exist")
    if form.interview_path is None:
        raise HTTPException(status_code=409, detail="This form's interview is not available")
    return form.interview_path


def try_docassemble_json(response: requests.Response) -> Any:
    try:
        response.raise_for_status()
        return response.json()
    except requests.RequestException as exc:
        raise HTTPException(status_code=502, detail="Could not reach Docassemble") from exc
    except ValueError as exc:
        raise HTTPException(status_code=502, detail="Unexpected response from Docassemble") from exc

def start_session(interview: str) -> DocassembleSession:
    try:
        response = requests.get(
            f"{DOCASSEMBLE_URL}/api/session/new",
            headers=DOCASSEMBLE_HEADERS,
            params={"i": interview},
            timeout=30,
        )
    except requests.RequestException as exc:
        raise HTTPException(status_code=502, detail="Could not reach Docassemble") from exc

    try:
        return DocassembleSession.model_validate(try_docassemble_json(response))
    except ValidationError as exc:
        raise HTTPException(status_code=502, detail="Unexpected response from Docassemble") from exc

def current_question(interview: str, session: str, secret: str | None) -> Any:
    params: dict[str, Any] = {"i": interview, "session": session}
    if secret is not None:
        params["secret"] = secret

    try:
        response = requests.get(
            f"{DOCASSEMBLE_URL}/api/session/question",
            headers=DOCASSEMBLE_HEADERS,
            params=params,
            timeout=30,
        )
    except requests.RequestException as exc:
        raise HTTPException(status_code=502, detail="Could not reach Docassemble") from exc

    return try_docassemble_json(response)

@router.get("/{form_id}/question")
def get_form(form_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    interview = get_interview_form(form_id, db)
    session_data = start_session(interview)
    question = current_question(interview, session_data.session, session_data.secret)

    return {
        "formId": form_id,
        "session": session_data.session,
        "secret": session_data.secret,
        "question": question,
    }

@router.post("/{form_id}/answer")
def post_form(
    form_id: str,
    answer: FormAnswer,
    db: Session = Depends(get_db),
) -> Any:
    interview = get_interview_form(form_id, db)
    body: dict[str, Any] = {
        "i": interview,
        "session": answer.session,
        "variables": answer.variables,
    }

    if answer.secret is not None:
        body["secret"] = answer.secret

    if answer.questionName is not None:
        body["question_name"] = answer.questionName

    if answer.eventList is not None:
        body["event_list"] = answer.eventList

    try:
        response = requests.post(
            f"{DOCASSEMBLE_URL}/api/session",
            headers=DOCASSEMBLE_HEADERS,
            json=body,
            timeout=30,
        )
    except requests.RequestException as exc:
        raise HTTPException(status_code=502, detail="Could not reach Docassemble") from exc

    return try_docassemble_json(response)