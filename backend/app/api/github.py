"""API routes for connecting GitHub repositories and analyzing pull requests."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.db_models import Issue, Project, Review
from app.schemas.github import (
    GitHubFileReviewResult,
    GitHubPRAnalyzeRequest,
    GitHubPRAnalyzeResponse,
    GitHubPullRequestSummary,
    GitHubRepoInfo,
)
from app.schemas.review import CodeIssue, ReviewSummary, Severity
from app.services.analyzer import analyze_python_code
from app.services.ai_explainer import (
    AIExplainerError,
    generate_ai_explanation,
)
from app.services.github_service import (
    GitHubServiceError,
    ensure_github_token_configured,
    fetch_file_content,
    fetch_pull_request,
    fetch_repository,
    format_pr_review_markdown,
    list_pull_request_files,
    list_pull_requests,
    post_pr_comment,
)

router = APIRouter(prefix="/api/v1/github", tags=["GitHub Integration"])

MAX_PY_FILES_PER_PR = 10


@router.get("/repos/{owner}/{repo}", response_model=GitHubRepoInfo)
def connect_repository(owner: str, repo: str) -> GitHubRepoInfo:
    """Verify access to a GitHub repository and return its metadata."""
    try:
        return fetch_repository(owner, repo)
    except GitHubServiceError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail=exc.message,
        ) from exc


@router.get(
    "/repos/{owner}/{repo}/pulls",
    response_model=list[GitHubPullRequestSummary],
)
def get_repository_pulls(
    owner: str,
    repo: str,
    state: str = Query(default="open", pattern="^(open|closed|all)$"),
) -> list[GitHubPullRequestSummary]:
    """List pull requests for a GitHub repository."""
    try:
        return list_pull_requests(owner, repo, state=state)
    except GitHubServiceError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail=exc.message,
        ) from exc


@router.post("/analyze-pr", response_model=GitHubPRAnalyzeResponse)
def analyze_pull_request(
    payload: GitHubPRAnalyzeRequest,
    db: Session = Depends(get_db),
) -> GitHubPRAnalyzeResponse:
    """Fetch changed Python files, analyze, save, and return review results."""

    if payload.project_id is not None and db.get(Project, payload.project_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project {payload.project_id} not found.",
        )

    try:
        if payload.post_comment:
            ensure_github_token_configured()

        pr = fetch_pull_request(
            payload.owner,
            payload.repo,
            payload.pull_number,
        )

        changed_files = list_pull_request_files(
            payload.owner,
            payload.repo,
            payload.pull_number,
        )

        python_files = [
            file_info
            for file_info in changed_files
            if file_info.get("filename", "").endswith(".py")
            and file_info.get("status") != "removed"
        ][:MAX_PY_FILES_PER_PR]

        file_reviews: list[GitHubFileReviewResult] = []
        review_rows: list[tuple[dict, Review]] = []

        for file_info in python_files:
            filename = file_info["filename"]

            source_code = fetch_file_content(
                payload.owner,
                payload.repo,
                filename,
                ref=pr.head_sha,
            )

            analysis = analyze_python_code(
                code=source_code,
                filename=filename,
                max_function_lines=payload.max_function_lines,
                max_complexity=payload.max_complexity,
            )

            row = Review(
                project_id=payload.project_id,
                filename=f"PR#{payload.pull_number}:{filename}",
                language="python",
                source_code=source_code,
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

            db.add(row)
            review_rows.append((file_info, row))

        db.commit()

        # Generate AI explanations after issues are saved.
        for _, row in review_rows:
            db.refresh(row)

            for issue in row.issues:
                if issue.ai_explanation:
                    continue

                try:
                    issue.ai_explanation = generate_ai_explanation(
                        source_code=row.source_code,
                        filename=row.filename,
                        rule=issue.rule,
                        severity=issue.severity,
                        line=issue.line,
                        message=issue.message,
                    )

                except AIExplainerError:
                    # Keep review available even if AI explanation fails.
                    issue.ai_explanation = (
                        "AI explanation could not be generated currently."
                    )

        db.commit()

        for file_info, row in review_rows:
            db.refresh(row)

            sorted_issues = sorted(
                row.issues,
                key=lambda item: (item.line, item.rule),
            )

            file_reviews.append(
                GitHubFileReviewResult(
                    filename=file_info["filename"],
                    status=file_info.get("status", "modified"),
                    review_id=row.id,
                    summary=ReviewSummary(
                        total_issues=row.total_issues,
                        high=row.high_count,
                        medium=row.medium_count,
                        low=row.low_count,
                        lines_of_code=row.lines_of_code,
                        functions_analyzed=row.functions_analyzed,
                    ),
                    issues=[
                        CodeIssue(
                            id=item.id,
                            rule=item.rule,
                            severity=Severity(item.severity),
                            line=item.line,
                            column=item.column,
                            message=item.message,
                            suggestion=item.suggestion,
                            ai_explanation=item.ai_explanation,
                        )
                        for item in sorted_issues
                    ],
                )
            )

        comment_posted = False
        comment_url: str | None = None

        if payload.post_comment and file_reviews:
            markdown_body = format_pr_review_markdown(
                pr.title,
                file_reviews,
            )

            comment_url = post_pr_comment(
                payload.owner,
                payload.repo,
                payload.pull_number,
                markdown_body,
            )

            comment_posted = True

        return GitHubPRAnalyzeResponse(
            repo=f"{payload.owner}/{payload.repo}",
            pull_number=payload.pull_number,
            pr_title=pr.title,
            pr_url=pr.html_url,
            files_analyzed=len(file_reviews),
            total_issues=sum(
                item.summary.total_issues
                for item in file_reviews
            ),
            comment_posted=comment_posted,
            comment_url=comment_url,
            file_reviews=file_reviews,
        )

    except GitHubServiceError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail=exc.message,
        ) from exc