"""Pydantic schemas defining request and response formats for code reviews."""

from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field, field_validator


class Severity(str, Enum):
    """Severity level assigned to each detected issue."""

    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class ReviewRequest(BaseModel):
    """Payload sent by a developer to analyze Python source code."""

    code: str = Field(
        ...,
        min_length=1,
        max_length=50_000,
        description="Python source code to analyze.",
    )
    filename: str = Field(
        default="snippet.py",
        max_length=255,
        description="Optional filename shown in the review report.",
    )
    project_id: int | None = Field(
        default=None,
        description="Optional project ID to link this review to.",
    )
    max_function_lines: int = Field(
        default=30,
        ge=5,
        le=200,
        description="Flag functions longer than this many lines.",
    )
    max_complexity: int = Field(
        default=10,
        ge=2,
        le=50,
        description=(
            "Flag functions whose cyclomatic complexity exceeds this value."
        ),
    )

    @field_validator("code")
    @classmethod
    def code_must_not_be_blank(cls, value: str) -> str:
        """Reject whitespace-only submissions."""
        if not value.strip():
            raise ValueError("Code cannot be empty or whitespace only.")
        return value


class CodeIssue(BaseModel):
    """A single issue detected by the static analyzer."""

    id: int | None = None
    rule: str
    severity: Severity
    line: int
    column: int | None = None
    message: str
    suggestion: str
    ai_explanation: str | None = None


class ReviewSummary(BaseModel):
    """High-level statistics for a completed code review."""

    total_issues: int
    high: int
    medium: int
    low: int
    lines_of_code: int
    functions_analyzed: int


class ReviewResponse(BaseModel):
    """Full response returned by POST /api/v1/review."""

    review_id: int | None = None
    project_id: int | None = None
    created_at: datetime | None = None
    filename: str
    language: str = "python"
    summary: ReviewSummary
    issues: list[CodeIssue]


class ReviewHistoryItem(BaseModel):
    """Compact summary row returned in GET /api/v1/reviews."""

    review_id: int
    project_id: int | None = None
    filename: str
    language: str
    summary: ReviewSummary
    created_at: datetime


class ReviewDetailResponse(BaseModel):
    """Detailed saved review including source code and detected issues."""

    review_id: int
    project_id: int | None = None
    filename: str
    language: str
    source_code: str
    summary: ReviewSummary
    issues: list[CodeIssue]
    created_at: datetime


class AIExplanationResponse(BaseModel):
    """Response returned when generating or loading an AI explanation."""

    issue_id: int
    ai_explanation: str
    model: str
    cached: bool
