"""API routes for AI explanations."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select  # pyright: ignore[reportMissingImports]
from sqlalchemy.orm import (  # pyright: ignore[reportMissingImports]
    Session,
    selectinload,
)

from app.core.config import settings
from app.core.database import get_db
from app.models.db_models import Issue
from app.schemas.review import AIExplanationResponse
from app.services.ai_explainer import (
    AIExplainerError,
    generate_ai_explanation,
)


router = APIRouter(
    prefix="/api/v1/issues",
    tags=["AI Explanations"],
)


@router.post(
    "/{issue_id}/explain",
    response_model=AIExplanationResponse,
)
def explain_issue(
    issue_id: int,
    db: Session = Depends(get_db),
):
    """Generate and save AI explanation for an issue."""

    stmt = (
        select(Issue)
        .where(Issue.id == issue_id)
        .options(selectinload(Issue.review))
    )

    issue = db.scalar(stmt)

    if issue is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Issue {issue_id} not found.",
        )

    # Return existing explanation
    if issue.ai_explanation:
        return AIExplanationResponse(
            issue_id=issue.id,
            ai_explanation=issue.ai_explanation,
            model=settings.llm_model,
            cached=True,
        )

    try:
        explanation = generate_ai_explanation(
            source_code=issue.review.source_code,
            filename=issue.review.filename,
            rule=issue.rule,
            severity=issue.severity,
            line=issue.line,
            message=issue.message,
        )

    except AIExplainerError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail=exc.message,
        ) from exc

    issue.ai_explanation = explanation

    db.commit()
    db.refresh(issue)

    return AIExplanationResponse(
        issue_id=issue.id,
        ai_explanation=issue.ai_explanation,
        model=settings.llm_model,
        cached=False,
    )
