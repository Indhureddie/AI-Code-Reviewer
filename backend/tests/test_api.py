"""Integration tests for FastAPI HTTP endpoints."""

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_root_endpoint() -> None:
    """Root endpoint should return API welcome info and useful links."""
    response = client.get("/")

    assert response.status_code == 200
    data = response.json()
    assert data["health"] == "/health"
    assert data["review"] == "/api/v1/review"


def test_health_endpoint() -> None:
    """Health check endpoint should report ok status."""
    response = client.get("/health")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "timestamp" in data


def test_review_endpoint_returns_issues() -> None:
    """POST /api/v1/review should return structured issues and summary counts."""
    payload = {
        "code": (
            "import os\n"
            "import json\n\n"
            "def check_data(items):\n"
            "    data = json.loads(items)\n"
            "    total = 0\n"
            "    for item in data:\n"
            "        if item > 0 and item < 100:\n"
            "            if item % 2 == 0 or item % 3 == 0:\n"
            "                total += item\n"
            "    return total"
        ),
        "filename": "example.py",
        "max_function_lines": 30,
        "max_complexity": 4,
    }
    response = client.post("/api/v1/review", json=payload)

    assert response.status_code == 200
    data = response.json()
    assert data["filename"] == "example.py"
    assert data["summary"]["total_issues"] == 3
    assert data["summary"]["medium"] == 1
    assert data["summary"]["low"] == 2
    assert [issue["rule"] for issue in data["issues"]] == [
        "unused_import",
        "high_complexity",
        "missing_docstring",
    ]


def test_review_endpoint_rejects_blank_code() -> None:
    """Whitespace-only code submissions must fail Pydantic validation (HTTP 422)."""
    response = client.post("/api/v1/review", json={"code": "   \n  "})

    assert response.status_code == 422