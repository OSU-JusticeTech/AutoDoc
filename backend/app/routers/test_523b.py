from typing import Any

import requests
from fastapi import APIRouter, Body

from app.config import DOCASSEMBLE_API_KEY, DOCASSEMBLE_URL, FORM_INTERVIEWS

router = APIRouter(prefix="/api")


DOCASSEMBLE_INTERVIEW = FORM_INTERVIEWS["523b"]


@router.post("/test-523b")
def receive_523b_form(form: dict[str, Any] = Body(...)):

    headers = {
        "X-API-Key": DOCASSEMBLE_API_KEY
    }

    # Start a new Docassemble session
    session_response = requests.get(
        f"{DOCASSEMBLE_URL}/api/session/new",
        headers=headers,
        params={
            "i": DOCASSEMBLE_INTERVIEW
        }
    )

    session_response.raise_for_status()

    session_data = session_response.json()

    print("Docassemble session:")
    print(session_data)

    print("Sending variables:")
    print(form)

    # Pass flat JSON directly into Docassemble
    body = {
        "i": DOCASSEMBLE_INTERVIEW,
        "session": session_data["session"],
        "variables": form
    }

    if session_data.get("secret"):
        body["secret"] = session_data["secret"]

    docassemble_response = requests.post(
        f"{DOCASSEMBLE_URL}/api/session",
        headers=headers,
        json=body
    )

    docassemble_response.raise_for_status()

    result = docassemble_response.json()

    print("Docassemble response:")
    print(result)

    return result