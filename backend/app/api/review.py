"""API routes for running code reviews and managing review history."""

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select  # pyright: ignore[reportMissingImports]
from sqlalchemy.orm import (  # pyright: ignore[reportMissingImports]
    Session,
    selectinload,
)

from app.core.database import get_db
from app.models.db_models import Issue, Project, Review
from app.schemas.review import (
    CodeIssue,
    ReviewDetailResponse,
    ReviewHistoryItem,
    ReviewRequest,
    ReviewResponse,
    ReviewSummary,
    Severity,
)
from app.services.analyzer import analyze_python_code
from app.services.ai_service import generate_ai_explanation


router = APIRouter(prefix="/api/v1", tags=["Code Review"])


def _to_summary(review: Review) -> ReviewSummary:
    """Convert a Review database row into a ReviewSummary schema."""
    return ReviewSummary(
        total_issues=review.total_issues,
        high=review.high_count,
        medium=review.medium_count,
        low=review.low_count,
        lines_of_code=review.lines_of_code,
        functions_analyzed=review.functions_analyzed,
    )


def _to_code_issue(issue: Issue) -> CodeIssue:
    """Convert an Issue database row into a CodeIssue schema."""
    return CodeIssue(
        id=issue.id,
        rule=issue.rule,
        severity=Severity(issue.severity),
        line=issue.line,
        column=issue.column,
        message=issue.message,
        suggestion=issue.suggestion,
        ai_explanation=issue.ai_explanation,
    )


@router.post("/review", response_model=ReviewResponse)
def review_code(
    payload: ReviewRequest,
    db: Session = Depends(get_db),
) -> ReviewResponse:
    """Analyze Python code, save it and its issues, and return the report."""

    if payload.project_id is not None:
        project = db.get(Project, payload.project_id)
        if project is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Project {payload.project_id} not found.",
            )

    analysis = analyze_python_code(
        code=payload.code,
        filename=payload.filename,
        max_function_lines=payload.max_function_lines,
        max_complexity=payload.max_complexity,
    )

    review_row = Review(
        project_id=payload.project_id,
        filename=analysis.filename,
        language=analysis.language,
        source_code=payload.code,
        lines_of_code=analysis.summary.lines_of_code,
        functions_analyzed=analysis.summary.functions_analyzed,
        total_issues=analysis.summary.total_issues,
        high_count=analysis.summary.high,
        medium_count=analysis.summary.medium,
        low_count=analysis.summary.low,
        issues=[
            Issue(
                rule=item.rule,
                severity=item.severity.value,
                line=item.line,
                column=item.column,
                message=item.message,
                suggestion=item.suggestion,
            )
            for item in analysis.issues
        ],
    )

    db.add(review_row)
    db.commit()
    db.refresh(review_row)

    sorted_issues = sorted(
        review_row.issues,
        key=lambda item: (item.line, item.rule),
    )

    return ReviewResponse(
        review_id=review_row.id,
        project_id=review_row.project_id,
        created_at=review_row.created_at,
        filename=review_row.filename,
        language=review_row.language,
        summary=_to_summary(review_row),
        issues=[_to_code_issue(item) for item in sorted_issues],
    )


@router.post("/issues/{issue_id}/explain")
def explain_issue(
    issue_id: int,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    """Generate and save an AI explanation for a detected issue."""

    issue = db.get(Issue, issue_id)

    if issue is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Issue {issue_id} not found.",
        )

    review = issue.review

    explanation = generate_ai_explanation(
        issue_title=issue.rule,
        issue_description=issue.message,
        suggestion=issue.suggestion,
        code_snippet=review.source_code[:4000] if review else "",
    )

    issue.ai_explanation = explanation

    db.commit()
    db.refresh(issue)

    return {
        "issue_id": str(issue.id),
        "ai_explanation": explanation,
    }


@router.get("/reviews", response_model=list[ReviewHistoryItem])
def list_reviews(
    project_id: int | None = Query(
        default=None,
        description="Filter reviews by project ID."),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[ReviewHistoryItem]:
    """Return past code reviews ordered from newest to oldest."""

    stmt = (
        select(Review)
        .order_by(Review.created_at.desc(), Review.id.desc())
        .limit(limit)
    )

    if project_id is not None:
        stmt = stmt.where(Review.project_id == project_id)

    reviews = db.scalars(stmt).all()

    return [
        ReviewHistoryItem(
            review_id=row.id,
            project_id=row.project_id,
            filename=row.filename,
            language=row.language,
            summary=_to_summary(row),
            created_at=row.created_at,
        )
        for row in reviews
    ]


@router.get("/reviews/{review_id}", response_model=ReviewDetailResponse)
def get_review(
    review_id: int,
    db: Session = Depends(get_db),
) -> ReviewDetailResponse:
    """Return full details of one saved review."""

    stmt = (
        select(Review)
        .where(Review.id == review_id)
        .options(selectinload(Review.issues))
    )

    review = db.scalar(stmt)

    if review is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Review {review_id} not found.",
        )

    sorted_issues = sorted(
        review.issues,
        key=lambda item: (item.line, item.rule),
    )

    return ReviewDetailResponse(
        review_id=review.id,
        project_id=review.project_id,
        filename=review.filename,
        language=review.language,
        source_code=review.source_code,
        summary=_to_summary(review),
        issues=[_to_code_issue(item) for item in sorted_issues],
        created_at=review.created_at,
    )


@router.delete("/reviews/{review_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_review(
    review_id: int,
    db: Session = Depends(get_db),
) -> Response:
    """Delete a saved review and its issues."""

    review = db.get(Review, review_id)

    if review is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Review {review_id} not found.",
        )

    db.delete(review)
    db.commit()

    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("/reviews")
def clear_reviews(db: Session = Depends(get_db)):
    db.query(Review).delete()
    db.commit()

    return {"message": "All reviews cleared"}
