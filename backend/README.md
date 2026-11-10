# AutoDoc Backend

FastAPI controller layer. Reads from the `database/` SQLAlchemy models.
Will also orchestrate a separately-running Docassemble server (interviews,
document generation) — not wired up yet.

## Run locally

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Needs a seeded database — run `python seed.py` from `database/` — otherwise
the endpoints below return an empty list.

## Verify

```bash
curl http://localhost:8000/api/health
# {"status":"ok"}

curl http://localhost:8000/api/needed-documents
# [{"id":1,"template_name":"articles_of_incorporation.yaml","status":"pending","created_at":"..."}]

curl http://localhost:8000/api/needed-documents/1
# {"id":1,"template_name":"articles_of_incorporation.yaml","status":"pending","created_at":"..."}
```

## Accounts, projects, and project documents

Needs the latest schema: run `alembic upgrade head` from `database/`.

There is no sign-in yet. Every endpoint below except `POST /api/users` takes
an `X-User-Id` header holding the caller's user id (a GUID, as are project ids). This is a placeholder and
**not security** (anyone can send any id); real sign-in replaces
`get_current_user` in `app/auth.py`.

| Method | Path | What it does |
|---|---|---|
| POST | `/api/users` | Create an account from `{name, email}`. 409 if the email is taken. |
| GET | `/api/users/me` | The caller's account. |
| PATCH | `/api/users/me` | Update the caller's `name` and/or `email`. |
| GET | `/api/projects/{id}/profile-answers` | Every profile answer the project has saved, with its question, `question_type`, `choices` and `is_enabled`. Includes answers to disabled questions. |
| PUT | `/api/projects/{id}/profile-answers` | Create or update answers from `{answers: {question_id: value}}`, normalized by `question_type` (422 if a value doesn't fit; 404 for an unknown question id; nothing is saved if any value fails). Returns the same shape as the GET. |
| GET | `/api/profile-questions` | The enabled user profile questions (`id`, `question`, `question_type`, `choices`). Disabled ones are omitted. |
| POST | `/api/projects` | Create a project from `{name}` (one per service recipient). The caller becomes its owner. |
| GET | `/api/projects` | Projects the caller is a member of. |
| GET | `/api/projects/{id}` | One project with its members. |
| POST | `/api/projects/{id}/members` | Owner adds a student by `{email}`. The student must already have an account. |
| POST | `/api/projects/{id}/documents` | Save a document from `{form_id, title, answers}`. |
| GET | `/api/projects/{id}/documents` | The project's documents. |
| GET | `/api/projects/{id}/documents/{doc_id}` | One document. |
| PATCH | `/api/projects/{id}/documents/{doc_id}` | Update `title`, `answers`, and/or `status`. |
| GET | `/api/projects/{id}/documents/{doc_id}/profile-answers` | The user profile questions mapped to the document's form, each with its `question_type` (`text`, `textarea`, `date`, `checkbox`, or `select`), `choices` (only for `select`), `is_enabled`, Docassemble `field_name`, and the project's `answer` (`null` if unanswered). Disabled questions (`is_enabled: false`) are still returned with any saved answer. |
| PUT | `/api/projects/{id}/documents/{doc_id}/profile-answers` | Save answers from `{answers: {question_id: value}}`. Each value is normalized to text based on the question's `question_type` (e.g. a checkbox becomes `"true"`/`"false"`, a date becomes `YYYY-MM-DD`) before it's stored. 422 if a value doesn't fit its type. Returns the same shape as the GET. |

Access rules:

- A project and its documents return 404 to anyone who is not a member, so
  non-members can't tell the project exists.
- Admins (`users.is_admin`) can see every project. The flag is set in the
  database or `seed.py`, never through the API.
- A document's `status` is `in_progress` or `exported`. Once it is `exported`
  it can no longer be changed (409).

```bash
curl -X POST localhost:8000/api/users -H 'Content-Type: application/json' \
  -d '{"name":"Alice","email":"alice@osu.edu"}'
# {"id":"b1f0c6de-3b0e-4f6e-9c53-0d7a1f4e2a11","name":"Alice","email":"alice@osu.edu","is_admin":false,"created_at":"..."}

curl -X POST localhost:8000/api/projects -H 'X-User-Id: b1f0c6de-3b0e-4f6e-9c53-0d7a1f4e2a11' -H 'Content-Type: application/json' \
  -d '{"name":"Recipient A"}'
```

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

## Test

```bash
python -m pytest
```

## Organization questionnaire

Run `python -m alembic upgrade head` from `database/`. The migration merges
the project UI and profile-question migration branches and seeds 60 input
fields covering all 20 topics in the workbook's **Updated User Profile
Questionna** worksheet. `database/questionnaire_v1.json` retains the source
rows and original document crosswalk; the outdated worksheet is not imported.
Legal form descriptions are verbatim from commit `a46ccc1`; the shared
1023/1023-EZ/eligibility and charitable-registration descriptions apply to
their respective catalog entries.

User and project IDs are GUID strings. `alembic upgrade head` joins the GUID
and questionnaire migration branches and converts existing IDs while preserving
their references. Back up the database before upgrading. Old numeric project
URLs must be replaced with links from the project list; downgrading renumbers
IDs rather than restoring the old values.

Open a project and choose **Organization questionnaire**. Answers are scoped
to the service-recipient project, not the signed-in student's personal profile.
The view supports partial saves, conditional fields, and clearing saved values.
Hidden saved answers remain stored; only visible changed fields are submitted.
The view derives unsaved changes by comparing current and saved values, and
groups questions in the order returned by the catalog endpoint.
No questionnaire answers are copied into Docassemble interviews yet, and this
preview does not determine tax-exemption eligibility.

- `GET /api/profile-questions` returns enabled questions with `section`,
  `sort_order`, `help_text`, and optional `show_when` conditions.
- `PUT /api/projects/{id}/profile-answers` is a sparse update. A `null` value
  deletes that answer; omitted keys stay unchanged. Invalid selections or dates
  reject the whole update. Disabled questions cannot receive new values.
- Seven additional form catalog entries are assigned to existing projects and
  included in defaults for new projects. Their `interview_path` is null;
  assigned-form responses expose `is_available: false`. Interview requests
  return 409 without contacting Docassemble. These are catalog/assignment
  records, not fabricated generated documents.

For local headerless UI use, set `AUTODOC_DEV_MODE=true` before starting Uvicorn.
This shares one development identity and is not production authentication.
Use `http://localhost:5173` for the configured development CORS origin.
