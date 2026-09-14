from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import health
from app.routers import mock_form

app = FastAPI(title="AutoDoc Backend")

# ponytail: frontend framework/port isn't chosen yet, so allow any origin for
# now. Lock this down to the real frontend URL once frontend/ exists.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(mock_form.router)
