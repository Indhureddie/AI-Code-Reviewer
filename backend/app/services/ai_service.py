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
You are an expert Python code reviewer.

Explain this issue clearly for a beginner developer.

Issue:
{issue_title}

Description:
{issue_description}

Suggestion:
{suggestion}

Code:
{code_snippet}

Provide:
1. Why this is a problem
2. How to fix it
3. Improved code example if needed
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
