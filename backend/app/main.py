import asyncio
from contextlib import asynccontextmanager, contextmanager
import logging
from threading import Event, Thread

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.db import get_db
from app.project_cleanup import clean_expired_projects
from app.routers import (
    admin,
    auth,
    health,
    profile_questions,
    project_documents,
    project_forms,
    project_profile_answers,
    projects,
    users,
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    stop = Event()
    database = contextmanager(app.dependency_overrides.get(get_db, get_db))

    def sweep():
        while not stop.is_set():
            try:
                with database() as db:
                    clean_expired_projects(db)
            except Exception:
                logging.exception("Project retention sweep failed")
            stop.wait(60)

    worker = Thread(target=sweep, name="project-retention", daemon=True)
    worker.start()
    try:
        yield
    finally:
        stop.set()
        await asyncio.to_thread(worker.join)


app = FastAPI(title="AutoDoc Backend", lifespan=lifespan)

# Vite dev server. Add the deployed frontend URL here when there is one.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition"],
)

app.include_router(health.router)
app.include_router(users.router)
app.include_router(profile_questions.router)
app.include_router(projects.router)
app.include_router(project_documents.router)
app.include_router(project_forms.router)
app.include_router(project_profile_answers.router)
app.include_router(auth.router)
app.include_router(admin.router)
