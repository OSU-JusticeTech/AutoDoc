#!/bin/sh
set -eu

alembic -c /app/database/alembic.ini upgrade head
python -m app.bootstrap
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
