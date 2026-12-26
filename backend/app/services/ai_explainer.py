"""AI explanation service powered by Google Gemini REST API."""

import httpx

from app.core.config import settings


GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"

PLACEHOLDER_KEYS = {
    "",
    "changeme",
    "replace-me",
    "your-api-key",
    "your_gemini_api_key",
    "your_api_key_here",
    "paste_your_gemini_key_here",
}


class AIExplainerError(Exception):
    """Raised when AI explanation generation fails."""

    def __init__(self, message: str, status_code: int = 500) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def extract_code_snippet(
    source_code: str,
    target_line: int,
    context_lines: int = 10,
) -> str:
    """Extract nearby lines around the detected issue."""

    lines = source_code.splitlines()

    if not lines:
        return ""

    start = max(1, target_line - context_lines)
    end = min(len(lines), target_line + context_lines)

    snippet_lines = []

    for line_number in range(start, end + 1):
        marker = ">" if line_number == target_line else " "
        snippet_lines.append(
            f"{marker}{line_number:5d} | {lines[line_number - 1]}"
        )

    return "\n".join(snippet_lines)


def build_explanation_prompt(
    filename: str,
    rule: str,
    severity: str,
    line: int,
    message: str,
    snippet: str,
) -> str:
    """Build Gemini prompt."""

    return f"""
You are a professional Python code reviewer for a software engineering team.

Analyze the issue and provide concise developer feedback.

Follow this exact format:

## Issue
Briefly describe the problem.

## Impact
Explain why this matters in production code.

## Fix
Explain the recommended fix briefly.

## Suggested Change
Show a small diff or corrected code snippet.

Rules:
- Do not greet the user.
- Do not use motivational phrases.
- Do not write tutorials.
- Keep the response under 250 words.
- Focus on practical code review feedback.

File:
{filename}

Rule:
{rule}

Severity:
{severity}

Line:
{line}

Issue:
{message}

Code:
{snippet}

"""


def generate_ai_explanation(
    source_code: str,
    filename: str,
    rule: str,
    severity: str,
    line: int,
    message: str,
) -> str:
    """Generate explanation using Gemini."""

    api_key = settings.llm_api_key.strip()

    if not api_key or api_key.lower() in PLACEHOLDER_KEYS:
        raise AIExplainerError(
            "LLM_API_KEY is not configured in .env. "
            "Add a Google Gemini API key and restart the backend.",
            status_code=503,
        )

    snippet = extract_code_snippet(
        source_code,
        target_line=line,
    )

    prompt = build_explanation_prompt(
        filename,
        rule,
        severity,
        line,
        message,
        snippet,
    )

    url = (
        f"{GEMINI_API_BASE}/"
        f"{settings.llm_model}:generateContent"
    )

    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": api_key,
    }

    payload = {
        "contents": [
            {
                "parts": [
                    {
                        "text": prompt
                    }
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.3,
            "maxOutputTokens": 450,
        },
    }

    try:
        response = httpx.post(
            url,
            headers=headers,
            json=payload,
            timeout=settings.llm_timeout_seconds,
        )

    except httpx.TimeoutException as exc:
        raise AIExplainerError(
            "AI request timed out.",
            status_code=504,
        ) from exc

    except httpx.HTTPError as exc:
        raise AIExplainerError(
            "Could not reach AI provider.",
            status_code=502,
        ) from exc

    if response.status_code == 429:
        raise AIExplainerError(
            "AI rate limit reached. Wait a few seconds and try again.",
            status_code=429,
        )

    if response.status_code in (401, 403):
        raise AIExplainerError(
            "Invalid or unauthorized LLM_API_KEY.",
            status_code=502,
        )

    if response.status_code >= 400:
        raise AIExplainerError(
            f"Gemini returned HTTP {response.status_code}.",
            status_code=502,
        )

    data = response.json()

    candidates = data.get("candidates", [])

    if not candidates:
        raise AIExplainerError(
            "Gemini returned no explanation."
        )

    parts = candidates[0].get("content", {}).get("parts", [])

    explanation = "\n".join(
        part["text"]
        for part in parts
        if "text" in part
    ).strip()

    if not explanation:
        raise AIExplainerError(
            "Empty AI response."
        )

    return explanation