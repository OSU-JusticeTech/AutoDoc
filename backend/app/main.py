from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import documents, forms, health, mock_form, project_documents, projects, test_523b, users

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
app.include_router(mock_form.router)
app.include_router(test_523b.router)
app.include_router(documents.router)
app.include_router(users.router)
app.include_router(projects.router)
app.include_router(project_documents.router)
