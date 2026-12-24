"""Gemini AI service for generating code review explanations."""

import os

from dotenv import load_dotenv
from google import genai


load_dotenv()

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

    response = client.models.generate_content(
        model="gemini-3.8-flash",
        contents=prompt,
    )

    return response.text