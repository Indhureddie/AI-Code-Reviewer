"""Main entry point for the AI-Assisted Code Review Platform API."""

from fastapi import FastAPI
from app.api.health import router as health_router
from app.api.review import router as review_router
from app.core.config import settings

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Automates the first stage of software code review using static analysis and AI explanations.",
    debug=settings.debug,
)

# Register API route modules
app.include_router(health_router)
app.include_router(review_router)


@app.get("/", tags=["Root"])
def read_root() -> dict[str, str]:
    """Welcome endpoint pointing developers to the health check and API docs."""
    return {
        "message": f"Welcome to {settings.app_name}!",
        "docs": "/docs",
        "health": "/health",
        "review": "/api/v1/review",
    }