# AutoDoc Backend

This is the FastAPI backend for AutoDoc. It handles accounts, projects, saved
questionnaire answers, and the interviews that generate the filled-out forms.
The code is in `backend/app`. The database models and migrations are in
`database/`, and the backend imports them directly.

The backend does not generate documents on its own. Docassemble runs the
interviews and fills in the PDFs. The browser never talks to Docassemble. It
only talks to the backend, which holds the Docassemble API key and passes
requests along. The code that talks to Docassemble is in
`app/routers/forms.py`. That file has no routes of its own.

## Run locally

```bash
cd database
python -m alembic upgrade head
cd ../backend
python -m app.bootstrap
python -m uvicorn app.main:app --reload
```

The backend reads its settings from environment variables. If python-dotenv is
installed, it also loads a `backend/.env` file.

## Environment variables

- `INTERVIEW_TOKEN_KEY`: A Fernet key used to encrypt interview tokens. The app
  will not start without a valid one.
- `JWT_SECRET`: The key used to sign login tokens. It must be at least 32
  characters in release mode.
- `JWT_EXPIRE_MINUTES`: How long a login token lasts. The default is 30.
- `DOCASSEMBLE_URL` and `DOCASSEMBLE_API_KEY`: Where Docassemble is and the key
  used to call it.
- `AUTODOC_ADMIN_USERNAME`, `AUTODOC_ADMIN_NAME`, `AUTODOC_ADMIN_PASSWORD`: The
  admin account that `app.bootstrap` creates. The password can be at most 72
  bytes.
- `AUTODOC_RELEASE_MODE`: Either `release` or `release-stage`. Release mode
  requires a real `JWT_SECRET`.
- `AUTODOC_STAGE_USERS`: A JSON list of shared accounts with a username, name
  and password. It is only used in `release-stage`.
- `AUTODOC_DEV_MODE`: If true, a request with no token is treated as one shared
  development user. Only use this locally.

## Accounts and sign-in

Accounts are created by an admin. The backend gives each new account a random
username and a temporary password, and the admin sees the password once when
the account is made. Passwords are hashed with bcrypt. Bcrypt only uses the
first 72 bytes, so passwords longer than that are rejected.

A user signs in at `POST /api/auth/login` and gets a token (a JWT) back. The
token holds the user's id, a version number and an expiry time. It is sent with
each request as `Authorization: Bearer <token>`. Whether the user is an admin,
disabled or needs a password reset is looked up in the database on every
request, so the token does not hold any of that.

An account with a temporary password can read its own account, change its
password and refresh its token. Everything else returns 403 "Password reset
required" until the password is changed. Changing a password, resetting it as
an admin, and disabling or enabling an account each add one to the user's
`token_version`. A token only works if its version matches the user's current
one.

A failed login always returns the same 401 message, whether the username does
not exist, the password is wrong or the account is disabled.

## Who can see what

Admins can see every project. Everyone else only sees the projects they are a
member of, and other projects return 404. Members can add other accounts to a
project by username.

## API reference

- Health: `GET /api/health`
- Sign-in: `POST /api/auth/login`, `POST /api/auth/change-password`,
  `POST /api/auth/refresh`
- Admin:
  - `POST /api/admin/users` creates an account
  - `POST /api/admin/users/{id}/reset-password`
  - `GET /api/admin/users`
  - `PATCH /api/admin/users/{id}` with `{"is_disabled": true}`
- Current user: `GET /api/users/me`, `PATCH /api/users/me`
- Projects:
  - `POST /api/projects`
  - `GET /api/projects`
  - `GET /api/projects/{id}`
  - `POST /api/projects/{id}/members` with `{"username": "..."}`
- Questionnaire:
  - `GET /api/profile-questions`
  - `GET /api/projects/{id}/profile-answers/sections`
  - `GET` and `PUT /api/projects/{id}/profile-answers?section=...`
- Forms:
  - `GET /api/projects/{id}/forms`
  - `GET /api/projects/{id}/forms/{form_id}`
  - `GET /api/projects/{id}/forms/{form_id}/profile-answers`
- Interview, all under `/api/projects/{id}/forms/{form_id}`:
  - `POST`, `PUT` and `DELETE /interview`
  - `POST /interview/answer`
  - `POST /interview/download`
- Documents:
  - `GET /api/projects/{id}/documents`
  - `GET` and `PATCH /api/projects/{id}/documents/{doc_id}`
  - `GET` and `PUT /api/projects/{id}/documents/{doc_id}/profile-answers`
- Document edit lock: see below.

The interactive docs are at `/docs` while the server is running.

## How an interview works

Each project has at most one document per form, and each document has one
Docassemble session. When a user opens a form, the backend starts a session, or
resumes the saved one, and returns the current question. The session is not
saved on the document until the first save.

Every interview response includes an interview token. The token is encrypted,
so the browser can't read or change it. It holds the document, project, form,
Docassemble session and a revision, which is the document's `updated_at`. The
backend checks the token against the document on every request. If anything
has changed, it returns 409. For example, an old browser tab will get a 409
instead of overwriting newer answers.

Saving stores the answers on the current screen as a draft inside Docassemble
without moving to the next question. Answering submits the screen and returns
the next one. Resetting throws away the saved progress and starts a new
session. When the interview is finished, the download endpoint gets the PDF from
Docassemble and sends it to the browser. It only downloads from the configured
Docassemble address, because the request carries the API key. Once a document
is marked `exported`, it can no longer be changed.

## Questionnaire and autofill

The questionnaire collects information about a service recipient once, so it
doesn't have to be typed into every form. The questions are in
`user_profile_questions` and are split into sections. The answers belong to a
project and are stored as text. The format depends on the question type: dates
are `YYYY-MM-DD`, checkboxes are `"true"` or `"false"`, and multiselect answers
are a JSON list.

Questions can have a `show_when` condition, which depends on another answer.
When the frontend loads a section, the response includes `condition_answers`,
which are the saved answers those conditions need. Saving a section only
changes the questions that are sent. An empty value clears an answer, and one
invalid value means nothing is saved.

Autofill uses the `user_profile_question_fields` table. Each row connects a
question to a Docassemble variable on a specific form. A row can have
`applies_when` (only use this source in some cases), `value_map` (translate the
answer), or `answer_template` (build the value from several answers). Only one
source can feed a variable at a time. If more than one applies, the backend
returns a 409 configuration error.

## Database and migrations

The models are in `database/models.py` and the migrations are in
`database/migrations/versions`. Run `python -m alembic upgrade head` from the
`database` folder to bring a database up to date. SQLite is used by default.
`DATABASE_URL` can point somewhere else.

## Document edit lock

Each document has one Docassemble session, so only one student edits it at a
time. The lock lasts 30 minutes from the last acquire or refresh.

| Method | Path | Result |
|---|---|---|
| POST | `/api/projects/{id}/documents/{doc_id}/lock` | Acquire. 200 if the document is free, already yours, or the holder's lock has expired. 423 if someone else holds an unexpired lock. |
| PUT | `/api/projects/{id}/documents/{doc_id}/lock` | Refresh (heartbeat) for another 30 minutes. 200 while you hold it, even after expiry. 423 if someone else took it. 409 if nobody holds it (call acquire). |
| DELETE | `/api/projects/{id}/documents/{doc_id}/lock` | Release. Always 204, and a no-op if you don't hold it. |

A 200 returns `{locked_by, locked_by_name, expires_at}` (`expires_at` is naive UTC).
A 423 returns `{"detail": "<name> is editing this document"}`, which can be shown as-is.

`PUT /interview`, `POST /interview/answer` and `DELETE /interview` under
`/api/projects/{id}/forms/{form_id}` return the same 423 while another user
holds the lock. When it expires, the holder can keep submitting until someone
else acquires it. A document that nobody has locked accepts submissions.

Frontend flow: acquire when the form page opens, refresh about every 10
minutes, and release on leave. On a 423, show the detail and make the form
read-only.
