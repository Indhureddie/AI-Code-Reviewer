"""Gemini AI service for generating code review explanations."""

import os
from pathlib import Path

from google import genai


def _load_env_file() -> None:
    """Load GEMINI_API_KEY from a local .env file.

    This loader does not require extra dependencies.
    """
    env_path = Path(__file__).resolve().parents[3] / ".env"

    if not env_path.is_file():
        return

    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()

        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")

        if key and key not in os.environ:
            os.environ[key] = value


_load_env_file()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("GEMINI_API_KEY is missing from environment variables")


client = genai.Client(api_key=api_key)


def generate_ai_explanation(
    issue_title: str,
    issue_description: str,
    suggestion: str,
    code_snippet: str,
) -> str:
    """
    Generate an AI explanation for a code review issue.
    """

    prompt = f"""
You are a professional Python code reviewer for a software engineering team.

Analyze the issue and provide a concise code review response.

Follow this exact format:

## Issue
Briefly describe the problem.

## Impact
Explain why this matters in production code. Keep it to 1-2 sentences.

## Fix
Explain the recommended fix briefly.

## Suggested Change
Show a small code diff or corrected code snippet if applicable.

Rules:
- Do not greet the user.
- Do not use motivational phrases.
- Do not write long tutorials.
- Keep the response under 250 words.
- Focus on practical developer feedback.

Issue:
{issue_title}

Description:
{issue_description}

Suggestion:
{suggestion}

Code:
{code_snippet}
"""

    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
        )

        if response.text:
            return response.text

        return "AI explanation was not generated. Please try again."

    except Exception as error:
        print(f"Gemini API error: {error}")

        return (
            "AI explanation is temporarily unavailable. "
            "The issue was detected successfully, but Gemini could not "
            "respond."
        )
