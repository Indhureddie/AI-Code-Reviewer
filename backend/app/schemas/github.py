"""Pydantic schemas for GitHub repository inspection and PR analysis."""

from pydantic import BaseModel, Field, field_validator
from app.schemas.review import CodeIssue, ReviewSummary


class GitHubRepoInfo(BaseModel):
    """Basic metadata about a connected GitHub repository."""

    full_name: str
    description: str | None = None
    default_branch: str
    html_url: str
    private: bool
    language: str | None = None


class GitHubPullRequestSummary(BaseModel):
    """Summary of a pull request returned from GitHub."""

    number: int
    title: str
    author: str
    state: str
    head_sha: str
    head_ref: str
    base_ref: str
    html_url: str


class GitHubPRAnalyzeRequest(BaseModel):
    """Payload to analyze Python files changed in a GitHub pull request."""

    owner: str = Field(..., min_length=1, max_length=100)
    repo: str = Field(..., min_length=1, max_length=150)
    pull_number: int = Field(..., ge=1)
    post_comment: bool = Field(
        default=False,
        description="If true, posts a Markdown review summary comment onto the PR.",
    )
    project_id: int | None = Field(
        default=None,
        description="Optional local project ID to associate saved reviews with.",
    )
    max_function_lines: int = Field(default=30, ge=5, le=200)
    max_complexity: int = Field(default=10, ge=2, le=50)

    @field_validator("owner", "repo")
    @classmethod
    def clean_segment(cls, value: str) -> str:
        """Trim whitespace and block slashes inside owner/repo fields."""
        cleaned = value.strip()
        if not cleaned or "/" in cleaned:
            raise ValueError("Must be a non-empty GitHub name without '/'.")
        return cleaned


class GitHubFileReviewResult(BaseModel):
    """Analysis result for a single Python file changed in a pull request."""

    filename: str
    status: str
    review_id: int
    summary: ReviewSummary
    issues: list[CodeIssue]


class GitHubPRAnalyzeResponse(BaseModel):
    """Aggregated result for a pull request analysis run."""

    repo: str
    pull_number: int
    pr_title: str
    pr_url: str
    files_analyzed: int
    total_issues: int
    comment_posted: bool
    comment_url: str | None = None
    file_reviews: list[GitHubFileReviewResult]