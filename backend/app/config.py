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
INTERVIEW_TOKEN_KEY = os.environ.get("INTERVIEW_TOKEN_KEY", "")

# Opt-in only: every headerless request shares one local development identity.
development_mode_setting = os.environ.get("AUTODOC_DEV_MODE", "").lower()
AUTODOC_DEV_MODE = development_mode_setting in ("1", "true")
