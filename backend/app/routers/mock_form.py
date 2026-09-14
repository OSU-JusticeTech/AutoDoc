import os
import requests

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/api")
DOCASSEMBLE_URL = "http://localhost:8080"
DOCASSEMBLE_API_KEY = "b4rOiayeFYbIizLKdnoemJPG2Br8vqR0"
DOCASSEMBLE_INTERVIEW = "docassemble.playground1:mock.yml"

class MockFormData(BaseModel):
    name: str
    email: str
    number: str
    organizationName: str


@router.post("/mock-form")
def receive_mock_form(form: MockFormData):
    headers = {
        "X-API-Key": DOCASSEMBLE_API_KEY
    }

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

    body = {
        "i": DOCASSEMBLE_INTERVIEW,
        "session": session_data["session"],
        "variables": {
            "name": form.name,
            "email": form.email,
            "number": form.number,
            "organizationName": form.organizationName,
        }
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