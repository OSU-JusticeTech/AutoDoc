
# AutoDoc

AutoDoc is a nonprofit formation tool developed for The Ohio State University's Entrepreneurial Business Law Clinic (EBLC) as part of the JusticeTech capstone project. It helps users generate Ohio nonprofit formation documents through guided questionnaires.

## Setup and Startup

### Windows

Clone the repository:

```bash
git clone https://github.com/jumping-spoon-29/AutoDoc.git
cd AutoDoc
```

Run the setup script to install dependencies and initialize the database:

```powershell
.\setup.ps1
```

Start the application:

```powershell
.\start.ps1
```

### Docker

To run the application using Docker Compose, create a `.env.docker` file using `.env.docker.example` as a reference.

```bash
docker compose --env-file .env.docker -f AutoDocCompose.yml up -d --build
```

## Frontend

React app in `frontend/` (Vite).

```bash
cd frontend
npm install
npm run dev
```

Frontend runs at `http://localhost:`8088

## Backend

Python FastAPI application in `backend/`.

Install dependencies:

```bash
cd backend
pip install -r requirements.txt
```

Start the backend from the `backend/` directory:

```bash
uvicorn app.main:app --reload
```

Backend runs at `http://localhost:8000`.

API health check: `http://localhost:8000/api/health`.

## Database

SQLite database using SQLAlchemy models and Alembic migrations.

### Setup

```bash
cd database
pip install -r requirements.txt
alembic upgrade head
python seed.py
```

## Docassemble

Docassemble is used to generate nonprofit formation documents through guided interviews and PDF templates.

Interview files are located in `docassemble/`, with provisioning scripts in `docassemble-provisioner/`.

Docassemble can be started through the Docker Compose configuration or the Windows startup script.

Default local address: `http://localhost:8080`.

Open [http://localhost:8080](http://localhost:8080) and navigate to Docassemble. Once it has started up sign in using

```bash
admin@example.com
password
```

Then create an API key and insert it into your .env



## Deployment

AutoDoc is deployed on AWS EC2 using Docker Compose. Docker images are published to GitHub Container Registry.

### CI/CD

GitHub Actions automatically builds and publishes Docker images and deploys the application after successful pushes to `main`.

Pull requests to `main` trigger checks but do not automatically deploy.

The deployment configuration is defined in:

- `AutoDocCompose.yml`
- `AutoDocCompose.release.yml`
- `.github/workflows/ci-cd.yml`

## Additional Documentation

- [Frontend README](frontend/README.md)
- [Backend README](backend/README.md)