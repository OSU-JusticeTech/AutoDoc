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
