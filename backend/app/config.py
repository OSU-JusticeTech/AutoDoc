import os
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None

ENV_PATH = Path(__file__).resolve().parents[1] / ".env"
if ENV_PATH.exists() and load_dotenv is not None:
    load_dotenv(ENV_PATH)

DOCASSEMBLE_URL = os.environ.get("DOCASSEMBLE_URL", "http://localhost:8080")
DOCASSEMBLE_API_KEY = os.environ.get("DOCASSEMBLE_API_KEY", "")

# this is a mock example, this should be replaced with a db query
# the db should store this information, but for now we will just hardcode
FORM_INTERVIEWS = {
    "mock": "docassemble.playground1:mock.yml",
    "523b": os.environ.get(
        "DOCASSEMBLE_523B_INTERVIEW",
        "docassemble.playground1:test_523b.yml",
    ),
}
