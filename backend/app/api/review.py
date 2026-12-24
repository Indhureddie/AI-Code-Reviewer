"""API routes for submitting code and receiving static analysis reviews."""

from fastapi import APIRouter
from app.schemas.review import ReviewRequest, ReviewResponse
from app.services.analyzer import analyze_python_code

router = APIRouter(prefix="/api/v1", tags=["Code Review"])


@router.post("/review", response_model=ReviewResponse)
def review_code(payload: ReviewRequest) -> ReviewResponse:
    """Analyze submitted Python code and return detected issues with line numbers."""
    return analyze_python_code(
        code=payload.code,
        filename=payload.filename,
        max_function_lines=payload.max_function_lines,
        max_complexity=payload.max_complexity,
    )