import hashlib
import json
import os
import shutil
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


PACKAGE_NAME = "docassemble.autodoc"
PACKAGE_DIRECTORY = "docassemble-autodoc"
INTERVIEW_FILES = (
    "532b-v1.yml",
    "SS-4-v1.yml",
    "1023-ez-v1.yml",
    "charitable-registration-v1.yml",
    "charitable-registration-account-v1.yml",
)
TEMPLATE_FILES = (
    "532b-v1.pdf",
    "ss4-v1.pdf",
    "1023-ez-v1.pdf",
)


def required_environment(name: str) -> str:
    value = os.environ.get(name, "")
    if not value:
        raise RuntimeError(f"{name} is required")
    return value

def admin_api_key() -> str:
    value = required_environment("DA_ADMIN_API_KEY")
    if len(value) != 32:
        raise RuntimeError("DA_ADMIN_API_KEY must be exactly 32 characters")
    return value



def request(url: str, method: str = "GET", data: bytes | None = None, content_type: str | None = None):
    headers = {"X-API-Key": admin_api_key()}
    if content_type:
        headers["Content-Type"] = content_type
    return urllib.request.urlopen(
        urllib.request.Request(url, data=data, headers=headers, method=method), timeout=30
    )


def response_json(url: str) -> object:
    with request(url) as response:
        return json.loads(response.read().decode("utf-8"))


def wait_for_api(base_url: str) -> None:
    deadline = time.monotonic() + 900
    while time.monotonic() < deadline:
        try:
            response_json(f"{base_url}/api/list")
            return
        except urllib.error.HTTPError as error:
            if error.code in (401, 403):
                raise RuntimeError("DA_ADMIN_API_KEY is not authorized for Docassemble") from error
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
            pass
        time.sleep(5)
    raise RuntimeError("Docassemble API did not become ready within 15 minutes")


def source_version() -> str:
    digest = hashlib.sha256()
    for directory, names in ((Path("/app/interviews"), INTERVIEW_FILES), (Path("/app/templates"), TEMPLATE_FILES)):
        for name in names:
            path = directory / name
            if not path.is_file():
                raise RuntimeError(f"Required provisioner source is missing: {path}")
            digest.update(name.encode("utf-8"))
            digest.update(path.read_bytes())
    return f"1.0.1+{digest.hexdigest()[:12]}"


def build_package(version: str) -> Path:
    workspace = Path(tempfile.mkdtemp())
    package_root = workspace / PACKAGE_DIRECTORY
    questions = package_root / "docassemble" / "autodoc" / "data" / "questions"
    templates = package_root / "docassemble" / "autodoc" / "data" / "templates"
    questions.mkdir(parents=True)
    templates.mkdir(parents=True)
    (package_root / "docassemble" / "autodoc" / "__init__.py").write_text("", encoding="utf-8")
    for name in INTERVIEW_FILES:
        shutil.copy2(Path("/app/interviews") / name, questions / name)
    for name in TEMPLATE_FILES:
        shutil.copy2(Path("/app/templates") / name, templates / name)
    (package_root / "setup.py").write_text(
        f"NAME = {PACKAGE_NAME!r}\n"
        f"VERSION = {version!r}\n"
        "from setuptools import find_namespace_packages, setup\n"
        "setup(\n"
        "    name=NAME,\n"
        "    version=VERSION,\n"
        "    packages=find_namespace_packages(include=['docassemble.*']),\n"
        "    include_package_data=True,\n"
        "    package_data={'docassemble.autodoc': ['data/questions/*.yml', 'data/templates/*.pdf']},\n"
        ")\n",
        encoding="utf-8",
    )
    archive = workspace / f"{PACKAGE_DIRECTORY}.zip"
    shutil.make_archive(str(archive.with_suffix("")), "zip", workspace, PACKAGE_DIRECTORY)
    return archive


def encode_multipart(path: Path) -> tuple[bytes, str]:
    boundary = f"----autodoc{hashlib.sha256(path.read_bytes()).hexdigest()[:24]}"
    body = bytearray()
    body.extend(f"--{boundary}\r\n".encode("ascii"))
    body.extend(
        f'Content-Disposition: form-data; name="zip"; filename="{path.name}"\r\n'.encode("utf-8")
    )
    body.extend(b"Content-Type: application/zip\r\n\r\n")
    body.extend(path.read_bytes())
    body.extend(f"\r\n--{boundary}--\r\n".encode("ascii"))
    return bytes(body), f"multipart/form-data; boundary={boundary}"


def normalized_name(name: object) -> str:
    return str(name).lower().replace(".", "-").replace("_", "-")


def package_is_current(base_url: str, version: str) -> bool:
    packages = response_json(f"{base_url}/api/package")
    if not isinstance(packages, list):
        raise RuntimeError("Docassemble returned an invalid package list")
    package_name = normalized_name(PACKAGE_NAME)
    return any(
        isinstance(package, dict)
        and normalized_name(package.get("name")) == package_name
        and package.get("version") == version
        for package in packages
    )


def install_package(base_url: str, archive: Path) -> None:
    body, content_type = encode_multipart(archive)
    with request(f"{base_url}/api/package", method="POST", data=body, content_type=content_type) as response:
        result = json.loads(response.read().decode("utf-8"))
    if not isinstance(result, dict) or not isinstance(result.get("task_id"), str):
        raise RuntimeError("Docassemble did not return a package installation task")
    task_id = urllib.parse.quote(result["task_id"], safe="")
    deadline = time.monotonic() + 900
    while time.monotonic() < deadline:
        try:
            status = response_json(f"{base_url}/api/package_update_status?task_id={task_id}")
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError):
            time.sleep(5)
            continue
        if not isinstance(status, dict):
            raise RuntimeError("Docassemble returned an invalid package installation status")
        if status.get("status") == "completed":
            if status.get("ok") is True:
                return
            error_message = status.get("error_message") or status.get("log") or "No error message returned"
            raise RuntimeError(f"Docassemble package installation failed: {error_message}")
        time.sleep(5)
    raise RuntimeError("Docassemble package installation did not complete within 15 minutes")


def verify_interviews(base_url: str) -> None:
    expected = tuple(f"{PACKAGE_NAME}:data/questions/{name}" for name in INTERVIEW_FILES)
    deadline = time.monotonic() + 300
    last_error = ""
    while time.monotonic() < deadline:
        try:
            for interview in expected:
                query = urllib.parse.urlencode({"i": interview})
                session_info = response_json(f"{base_url}/api/session/new?{query}")
                if not isinstance(session_info, dict) or not isinstance(session_info.get("session"), str):
                    raise RuntimeError(f"Docassemble returned an invalid session for {interview}")
                session_parameters = {"i": interview, "session": session_info["session"]}
                if isinstance(session_info.get("secret"), str):
                    session_parameters["secret"] = session_info["secret"]
                try:
                    question_query = urllib.parse.urlencode(session_parameters)
                    question = response_json(
                        f"{base_url}/api/session/question?{question_query}"
                    )
                    if not isinstance(question, dict):
                        raise RuntimeError(f"Docassemble returned an invalid question for {interview}")
                finally:
                    delete_query = urllib.parse.urlencode(
                        {"i": interview, "session": session_info["session"]}
                    )
                    with request(f"{base_url}/api/session?{delete_query}", method="DELETE"):
                        pass
            return
        except urllib.error.HTTPError as error:
            if error.code in (401, 403):
                raise RuntimeError("DA_ADMIN_API_KEY is not authorized for Docassemble") from error
            last_error = f"HTTP {error.code}"
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
            last_error = str(error)
        time.sleep(5)
    raise RuntimeError(f"Docassemble package interviews could not start: {last_error}")


def main() -> None:
    base_url = required_environment("DOCASSEMBLE_URL").rstrip("/")
    admin_api_key()
    wait_for_api(base_url)
    version = source_version()
    if not package_is_current(base_url, version):
        archive = build_package(version)
        try:
            install_package(base_url, archive)
        finally:
            shutil.rmtree(archive.parent)
    verify_interviews(base_url)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(error, file=sys.stderr)
        raise SystemExit(1)
