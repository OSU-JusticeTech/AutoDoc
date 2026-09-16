import os
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv
from fastapi import APIRouter, Body


ENV_PATH = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(ENV_PATH)

router = APIRouter(prefix="/api")

DOCASSEMBLE_URL = os.getenv("DOCASSEMBLE_URL")
DOCASSEMBLE_API_KEY = os.getenv("DOCASSEMBLE_API_KEY")
DOCASSEMBLE_INTERVIEW = os.getenv("DOCASSEMBLE_523B_INTERVIEW")

if not DOCASSEMBLE_URL or not DOCASSEMBLE_API_KEY or not DOCASSEMBLE_INTERVIEW:
    raise ValueError(
        "Missing required environment variables for Docassemble configuration."
    )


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