FROM python:3.12-slim

WORKDIR /app

COPY backend/requirements.txt /tmp/backend-requirements.txt
COPY database/requirements.txt /tmp/database-requirements.txt

RUN pip install --no-cache-dir \
    -r /tmp/backend-requirements.txt \
    -r /tmp/database-requirements.txt

COPY backend/app/ /app/backend/app/
COPY backend/tests/ /app/backend/tests/
COPY database/ /app/database/

WORKDIR /app/backend

ENV PYTHONPATH=/app/backend:/app/database

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
