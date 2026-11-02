FROM python:3.13-alpine

WORKDIR /app

COPY docassemble-provisioner/provision.py /app/provision.py
COPY docassemble-provisioner/credentials.py /app/credentials.py
COPY docassemble /app/interviews
COPY required_forms /app/templates

ENTRYPOINT ["python", "/app/provision.py"]
