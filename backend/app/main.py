"""Main entry point for the AI-Assisted Code Review Platform API."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.health import router as health_router
from app.api.issues import router as issues_router
from app.api.projects import router as projects_router
from app.api.review import router as review_router
from app.api.users import router as users_router
from app.api.github import router as github_router
from app.core.config import settings
from app.core.database import Base, engine
from app.models import db_models  # noqa: F401 - registers ORM models


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Create database tables on startup if they do not exist yet."""
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Automates the first stage of software code review using static "
        "analysis and AI explanations."
    ),
    debug=settings.debug,
    lifespan=lifespan,
)


# Allow React frontend (Vite dev server) to call this API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Register API route modules
app.include_router(health_router)
app.include_router(users_router)
app.include_router(projects_router)
app.include_router(review_router)
app.include_router(issues_router)
app.include_router(github_router)


@app.get("/", tags=["Root"])
def read_root() -> dict[str, str]:
    """Welcome endpoint pointing developers to health and API docs."""
    return {
        "message": f"Welcome to {settings.app_name}!",
        "docs": "/docs",
        "health": "/health",
        "db_health": "/health/db",
        "review": "/api/v1/review",
        "reviews": "/api/v1/reviews",
        "users": "/api/v1/users",
        "projects": "/api/v1/projects",
        "ai_explanations": "/api/v1/issues/{issue_id}/explain",
        "github": "/api/v1/github",
    }
