# AutoDoc Backend

FastAPI controller layer. Will orchestrate a separately-running Docassemble
server (interviews, document generation) — not wired up yet.

## Run locally

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

## Verify

```bash
curl http://localhost:8000/api/health
# {"status":"ok"}
```
