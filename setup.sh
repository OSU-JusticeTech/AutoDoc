#!/usr/bin/env bash
# macOS/Linux equivalent of setup.ps1 + start.ps1. Usage: ./setup.sh [--demo]
# Installs, seeds, then runs frontend + backend until Ctrl+C (docassemble keeps running in Docker).
set -euo pipefail

root="$(cd "$(dirname "$0")" && pwd)"

node_version="$(node --version | sed 's/^v//')"
if [ "$(printf '%s\n22.12.0\n' "$node_version" | sort -V | head -n1)" != "22.12.0" ]; then
  echo "Node.js 22.12.0 or later is required. Found $node_version." >&2
  exit 1
fi

python3 -m pip install -r "$root/backend/requirements.txt"
python3 -m pip install -r "$root/database/requirements.txt"

(cd "$root/frontend" && npm ci)

cd "$root/database"
python3 -m alembic -c alembic.ini upgrade head
python3 seed.py
if [ "${1:-}" = "--demo" ]; then
  python3 seed_demo.py
fi
cd "$root"

docker compose -f docassemble-compose.yml up -d

trap 'kill 0' EXIT
(cd frontend && npm run dev) &
(cd backend && AUTODOC_DEV_MODE=true python3 -m uvicorn app.main:app --reload) &
wait
