set -e
cd "$(dirname "$0")"
docker compose -f AutoDocCompose.yml up -d --build
docker compose -f AutoDocCompose.yml exec -T \
    -w /app/database backend alembic upgrade head
