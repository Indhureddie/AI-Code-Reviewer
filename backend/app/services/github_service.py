"""GitHub REST API integration for repository inspection, PR analysis, and comments."""

from urllib.parse import quote
import httpx
from app.core.config import settings
from app.schemas.github import (
    GitHubFileReviewResult,
    GitHubPullRequestSummary,
    GitHubRepoInfo,
)

GITHUB_API_BASE = "https://api.github.com"
GITHUB_API_VERSION = "2022-11-28"
PLACEHOLDER_TOKENS = {"", "your_github_token_here", "github_pat_your_real_token_here"}


class GitHubServiceError(Exception):
    """Raised when a GitHub API request fails or authentication is missing."""

    def __init__(self, message: str, status_code: int = 502) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def ensure_github_token_configured() -> str:
    """Return the configured GitHub token or raise 503 if missing."""
    token = settings.github_token.strip()
    if token.lower() in PLACEHOLDER_TOKENS:
        raise GitHubServiceError(
            "GITHUB_TOKEN is not configured in .env. Add a Personal Access Token and restart the backend.",
            status_code=503,
        )
    return token


def _build_headers(require_auth: bool = False, raw: bool = False) -> dict[str, str]:
    """Build standard GitHub API headers."""
    headers = {
        "Accept": "application/vnd.github.raw+json" if raw else "application/vnd.github+json",
        "X-GitHub-Api-Version": GITHUB_API_VERSION,
        "User-Agent": "ai-assisted-code-review-platform",
    }
    token = settings.github_token.strip()
    if require_auth:
        headers["Authorization"] = f"Bearer {ensure_github_token_configured()}"
    elif token.lower() not in PLACEHOLDER_TOKENS:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def _handle_github_response_error(response: httpx.Response, context: str) -> None:
    """Convert non-2xx GitHub HTTP errors into clear API messages."""
    if response.status_code < 400:
        return
    if response.status_code == 404:
        raise GitHubServiceError(f"{context} not found on GitHub.", status_code=404)
    if response.status_code == 401:
        raise GitHubServiceError(
            "Invalid or expired GITHUB_TOKEN. Update your token in .env.",
            status_code=502,
        )
    if response.status_code == 403:
        if response.headers.get("X-RateLimit-Remaining") == "0":
            raise GitHubServiceError(
                "GitHub API rate limit reached. Add GITHUB_TOKEN in .env or wait and retry.",
                status_code=429,
            )
        raise GitHubServiceError(
            "GitHub denied permission. Check that your token has Contents (read) and Pull requests (read/write).",
            status_code=403,
        )
    raise GitHubServiceError(
        f"GitHub API error (HTTP {response.status_code}) while fetching {context}.",
        status_code=502,
    )


def _request(
    method: str,
    path: str,
    context: str,
    *,
    require_auth: bool = False,
    raw: bool = False,
    params: dict | None = None,
    json_body: dict | None = None,
) -> httpx.Response:
    """Execute a GitHub REST API request with consistent timeout and error handling."""
    url = f"{GITHUB_API_BASE}{path}"
    headers = _build_headers(require_auth=require_auth, raw=raw)
    try:
        response = httpx.request(
            method,
            url,
            headers=headers,
            params=params,
            json=json_body,
            timeout=settings.github_timeout_seconds,
        )
    except httpx.TimeoutException as exc:
        raise GitHubServiceError(
            "GitHub API request timed out. Please try again.",
            status_code=504,
        ) from exc
    except httpx.HTTPError as exc:
        raise GitHubServiceError(
            f"Could not reach GitHub API: {exc.__class__.__name__}",
            status_code=502,
        ) from exc

    _handle_github_response_error(response, context=context)
    return response


def fetch_repository(owner: str, repo: str) -> GitHubRepoInfo:
    """Verify connection and return basic metadata for a GitHub repository."""
    data = _request("GET", f"/repos/{owner}/{repo}", f"repository '{owner}/{repo}'").json()
    return GitHubRepoInfo(
        full_name=data["full_name"],
        description=data.get("description"),
        default_branch=data["default_branch"],
        html_url=data["html_url"],
        private=bool(data.get("private", False)),
        language=data.get("language"),
    )


def list_pull_requests(
    owner: str,
    repo: str,
    state: str = "open",
) -> list[GitHubPullRequestSummary]:
    """List pull requests for a repository."""
    data = _request(
        "GET",
        f"/repos/{owner}/{repo}/pulls",
        f"pull requests for '{owner}/{repo}'",
        params={"state": state, "per_page": 20},
    ).json()

    return [
        GitHubPullRequestSummary(
            number=item["number"],
            title=item["title"],
            author=item["user"]["login"],
            state=item["state"],
            head_sha=item["head"]["sha"],
            head_ref=item["head"]["ref"],
            base_ref=item["base"]["ref"],
            html_url=item["html_url"],
        )
        for item in data
    ]


def fetch_pull_request(owner: str, repo: str, pull_number: int) -> GitHubPullRequestSummary:
    """Fetch metadata for one pull request."""
    item = _request(
        "GET",
        f"/repos/{owner}/{repo}/pulls/{pull_number}",
        f"PR #{pull_number} in '{owner}/{repo}'",
    ).json()
    return GitHubPullRequestSummary(
        number=item["number"],
        title=item["title"],
        author=item["user"]["login"],
        state=item["state"],
        head_sha=item["head"]["sha"],
        head_ref=item["head"]["ref"],
        base_ref=item["base"]["ref"],
        html_url=item["html_url"],
    )


def list_pull_request_files(owner: str, repo: str, pull_number: int) -> list[dict]:
    """Return changed file metadata for a pull request."""
    return _request(
        "GET",
        f"/repos/{owner}/{repo}/pulls/{pull_number}/files",
        f"files in PR #{pull_number}",
        params={"per_page": 30},
    ).json()


def fetch_file_content(owner: str, repo: str, filepath: str, ref: str) -> str:
    """Download the raw text content of a file at a specific commit SHA."""
    safe_path = quote(filepath, safe="/")
    response = _request(
        "GET",
        f"/repos/{owner}/{repo}/contents/{safe_path}",
        f"file '{filepath}'",
        raw=True,
        params={"ref": ref},
    )
    return response.text


def post_pr_comment(owner: str, repo: str, pull_number: int, body: str) -> str:
    """Post a Markdown review summary comment to a GitHub PR and return its URL."""
    data = _request(
        "POST",
        f"/repos/{owner}/{repo}/issues/{pull_number}/comments",
        f"comment on PR #{pull_number}",
        require_auth=True,
        json_body={"body": body},
    ).json()
    return data["html_url"]


def _escape_cell(text: str) -> str:
    """Keep Markdown table cells on a single line."""
    return text.replace("|", "\\|").replace("\n", " ").strip()


def format_pr_review_markdown(
    pr_title: str,
    file_reviews: list[GitHubFileReviewResult],
) -> str:
    """Format static analysis results into a clean GitHub PR Markdown comment."""
    total_issues = sum(item.summary.total_issues for item in file_reviews)
    high = sum(item.summary.high for item in file_reviews)
    medium = sum(item.summary.medium for item in file_reviews)
    low = sum(item.summary.low for item in file_reviews)

    lines = [
        "## AI-Assisted Code Review Report",
        f"**PR:** {_escape_cell(pr_title)}",
        f"**Python files analyzed:** {len(file_reviews)} | "
        f"**Total issues:** {total_issues} (High: {high}, Medium: {medium}, Low: {low})",
        "",
    ]

    if total_issues == 0:
        lines.append("No static analysis issues detected. Clean code!")
        return "\n".join(lines)

    lines.extend(
        [
            "| File | Line | Severity | Rule | Finding | Suggestion |",
            "| :--- | :---: | :---: | :--- | :--- | :--- |",
        ]
    )

    row_count = 0
    max_rows = 40
    for file_review in file_reviews:
        for issue in file_review.issues:
            if row_count >= max_rows:
                break
            lines.append(
                f"| `{file_review.filename}` | {issue.line} | **{issue.severity.value.upper()}** "
                f"| `{issue.rule}` | {_escape_cell(issue.message)} "
                f"| {_escape_cell(issue.suggestion)} |"
            )
            row_count += 1

    if total_issues > max_rows:
        lines.append("")
        lines.append(
            f"*Showing first {max_rows} of {total_issues} issues. Open the dashboard for the full report.*"
        )

    lines.append("")
    lines.append("*Generated by AI-Assisted Code Review Platform.*")
    return "\n".join(lines)