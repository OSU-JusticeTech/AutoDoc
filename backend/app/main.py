from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import (
    documents,
    forms,
    health,
    profile_questions,
    project_documents,
    project_forms,
    project_profile_answers,
    projects,
    users,
)

app = FastAPI(title="AutoDoc Backend")

# Vite dev server. Add the deployed frontend URL here when there is one.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(forms.router)
app.include_router(documents.router)
app.include_router(users.router)
app.include_router(profile_questions.router)
app.include_router(projects.router)
app.include_router(project_documents.router)
app.include_router(project_forms.router)
app.include_router(project_profile_answers.router)
