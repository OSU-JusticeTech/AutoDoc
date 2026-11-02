FROM python:3.12-slim

WORKDIR /app

COPY backend/requirements.txt /tmp/backend-requirements.txt
COPY database/requirements.txt /tmp/database-requirements.txt

RUN pip install --no-cache-dir \
    -r /tmp/backend-requirements.txt \
    -r /tmp/database-requirements.txt

COPY backend/app /app/backend/app
COPY backend/entrypoint.sh /app/backend/entrypoint.sh
COPY database/alembic.ini /app/database/alembic.ini
COPY database/database.py /app/database/database.py
COPY database/models.py /app/database/models.py
COPY database/migrations /app/database/migrations
COPY database/*.json /app/database/

RUN chmod +x /app/backend/entrypoint.sh && mkdir -p /data

WORKDIR /app/backend

ENV PYTHONPATH=/app/backend:/app/database

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD ["python", "-c", "from urllib.request import urlopen; urlopen('http://127.0.0.1:8000/api/health', timeout=3)"]

ENTRYPOINT ["/app/backend/entrypoint.sh"]
