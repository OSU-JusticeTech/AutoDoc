import os
import requests

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/api")

# eventually move to a .env
DOCASSEMBLE_URL = "http://localhost:8080"
DOCASSEMBLE_API_KEY = ""  # Replace with your actual API key
DOCASSEMBLE_INTERVIEW = "docassemble.playground1:mock.yml"

class MockFormData(BaseModel):
    name: str
    email: str
    number: str
    organizationName: str


@router.post("/mock-form")
def receive_mock_form(form: MockFormData):
    # Send the form data to Docassemble
    headers = {
        "X-API-Key": DOCASSEMBLE_API_KEY
    }

    # Start a new session with Docassemble
    session_response = requests.get(
        f"{DOCASSEMBLE_URL}/api/session/new",
        headers=headers,
        params={
            "i": DOCASSEMBLE_INTERVIEW
        }
    )

    # Check if the session creation was successful
    session_response.raise_for_status()

    session_data = session_response.json()

    print("Docassemble session:")
    print(session_data)

    # Create the request body for the Docassemble API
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

    # Include the session secret if Docassemble returned one
    if session_data.get("secret"):
        body["secret"] = session_data["secret"]

    # Send the form variables to the Docassemble session
    docassemble_response = requests.post(
        f"{DOCASSEMBLE_URL}/api/session",
        headers=headers,
        json=body
    )

    # Raise an error if Docassemble returned a failed HTTP status
    docassemble_response.raise_for_status()

    result = docassemble_response.json()

    print("Docassemble response:")
    print(result)

    return result