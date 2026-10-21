# AutoDoc — Docassemble Developer Guide

## Purpose and architecture

AutoDoc uses Docassemble as an interview/logic and PDF-generation service, not as as tge user interface. Users complete forms in a React frontend styled using Ohio State's UX design system. React exchanges JSON with the FastAPI backend, which holds the Docassemble API key and makes requests to the Docassemble container. Docassemble provides interview questions and returns a completed PDF download URL.

`React (OSU styling) ↔ FastAPI (JSON) ↔ Docassemble (Docker, interview + template)`.

## Prerequisites

- Docker and Docker Compose; Python/backend dependencies; Node/npm for the frontend.
- Working Docassemble server, accessible at `http://localhost:8080` in the local configuration.
- A Docassemble login with access to **Playground** and an API key configured for the backend.
- A YAML interview file. For a fillable-PDF interview, a PDF with existing, readable AcroForm fields. 

## 1. Start Docassemble and complete first-time setup

From the repository root, start the server:

```bash
docker compose -f docassemble-compose.yml up -d
```

Open **http://localhost:8080** in your browser. This is the developer-facing Docassemble web interface.

### 1.1 Sign in as the initial administrator

When a **new, empty Docassemble database** is initialized, Docassemble creates an administrator account.

| Field | Initial default |
|---|---|
| Email (login) | `admin@example.com` |
| Password | `password` |

Navigate to the sign-in page  and use those credentials. 

### 1.2 Generate an API key for FastAPI

1. Sign in to Docassemble using an administrator or developer account.
2. Open your user profile → API keys.
3. Create a new API key for the AutoDoc backend and securely copy its value.
4. Use an account and API permissions appropriate to the operations the backend needs.

### 1.3 Put the API key in `backend/.env`

Edit the backend's local environment file:

```dotenv
DOCASSEMBLE_URL=http://localhost:8080
DOCASSEMBLE_API_KEY=PASTE_YOUR_NEW_API_KEY_HERE
```

### 1.4 Confirm the server is ready

- Open `http://localhost:8080` and sign in.
- The administrator has access to **Playground**.
- `backend/.env` has a valid `DOCASSEMBLE_API_KEY` and Docassemble URL.
- Both the backend and Docassemble are running before you test AutoDoc's form workflow.

## 2. Prepare a PDF template *before* connecting it to the interview

For a PDF-based document, obtain the proper blank form, such as `required_forms/532b-v1.pdf`. Verify it is a fillable PDF with identifiable field names. The repository includes `pdf_field_finder.py`, which uses `pypdf.PdfReader(...).get_fields()` to print PDF form fields; its current path is hard-coded to `required_forms/532b-v1.pdf`.

```bash
pip install pypdf
python pdf_field_finder.py
```

Record which PDF field name corresponds to each user-facing question. Map them in YAML's `attachment.fields` block. If the source form lacks fillable fields, first create them using an appropriate PDF editing tool or use an alternative Docassemble-supported templating approach; Docassemble cannot reliably infer blank spaces in a flattened scan.

## 3. Create or import an interview in Playground

1. Sign in to Docassemble and open Playground.
2. In the interview YAML editor, create a new interview or use the **Upload** option to import `docassemble/mock-v1.yml` (simple starter) or `docassemble/532b-v1.yml` (real fillable-PDF example).
3. For Form 532B, open Playground's **Templates** folder and upload **`required_forms/532b-v1.pdf`** as `532b-v1.pdf`. It must match the YAML key `pdf template file: 532b-v1.pdf`. The mock interview uses inline Markdown content and does not need a separate PDF template.
4. Save the YAML and use Playground's Save and Run function to test the interview directly.
5. Confirm every question is asked, required/optional values work, choices map to expected PDF values, and the PDF downloads and displays correctly.

## 4. How an interview is structured

The Form 532B implementation in `docassemble/532b-v1.yml` contains three main YAML documents, separated by `---`:

- `metadata`: human-readable interview title.
- `attachment`: the output document, filename, `valid formats: [pdf]`, `pdftk: True`, `pdf template file`, and mappings from PDF fields to variables (for example `"...corpName[0]": ${ field12 }`).
- `question` and `fields`: question labels, variable names, options, and required flags. These let the backend retrieve questions as JSON for React to render.
- A final `mandatory: True` code block uses `json_response()` to return `final: True` and `downloadUrl` from `generated_document.pdf.url_for(temporary=True, seconds=300, attachment=True)`.

## 5. Register the interview in AutoDoc

The database's `forms` table maps AutoDoc's form ID to its Docassemble interview path. The existing migration seeds:

| AutoDoc form ID | Docassemble path | Purpose |
|---|---|---|
| `mock-v1` | `docassemble.playground1:mock-v1.yml` | Sample interview |
| `532b-v1` | `docassemble.playground1:532b-v1.yml` | Form 532B |

## 6. How JSON travels through the application

1. React requests `GET /api/forms/{form_id}/question` from FastAPI.
2. FastAPI looks up `forms.interview_path`, calls Docassemble `GET /api/session/new` with `i=<interview_path>`, then `GET /api/session/question` with `i`, `session`, and optional `secret`.
3. FastAPI returns `{ "formId": "...", "session": "...", "secret": "...", "question": { ... } }` to React.
4. React renders the returned question fields using the OSU UX-styled components.
5. React submits JSON to FastAPI's `POST /api/forms/{form_id}/answer`:

```json
{
  "session": "SESSION_RETURNED_FROM_START",
  "secret": "SECRET_IF_PROVIDED",
  "variables": { "name": "Example User", "email": "example@example.org", "number": "555-0100", "organizationName": "Example Nonprofit" }
}
```

6. FastAPI forwards the answers via an authenticated `POST /api/session` request to Docassemble, supplying the interview path, session identifier, and variables. FastAPI's endpoint also accepts optional `questionName` and `eventList`, but the current React submission shown in `FormPage.jsx` does not supply them; complex interviews or Docassemble event diversions may need this added.
7. Docassemble evaluates the interview. When finished, `json_response()` returns `final: true` and `downloadUrl`. React shows the download link. The current links are temporary.

