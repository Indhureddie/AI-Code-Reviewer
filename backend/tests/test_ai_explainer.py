"""Unit and integration tests for the AI explanation service and endpoint."""

from collections.abc import Generator
import httpx
import pytest  # type: ignore
from fastapi.testclient import TestClient
from sqlalchemy import create_engine  # type: ignore[import-not-found]
from sqlalchemy.orm import (  # type: ignore[import-not-found]
    Session,
    sessionmaker,
)
from sqlalchemy.pool import StaticPool  # type: ignore[import-not-found]
from app.core.config import settings
from app.core.database import Base, get_db
from app.main import app
from app.services.ai_explainer import extract_code_snippet

TEST_ENGINE = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=TEST_ENGINE,
)


def _override_get_db() -> Generator[Session, None, None]:
    """Provide an isolated SQLite session per request."""
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(autouse=True)
def reset_db() -> Generator[None, None, None]:
    """Recreate empty tables before every test."""
    app.dependency_overrides[get_db] = _override_get_db
    Base.metadata.drop_all(bind=TEST_ENGINE)
    Base.metadata.create_all(bind=TEST_ENGINE)
    yield
    app.dependency_overrides.clear()


client = TestClient(app)


def _create_sample_issue_id() -> int:
    """Save a review and return the ID of its first detected issue."""
    response = client.post(
        "/api/v1/review",
        json={"code": "import os\n\nx = 1\n", "filename": "demo.py"},
    )
    assert response.status_code == 200
    return response.json()["issues"][0]["id"]


def test_extract_code_snippet_marks_target_line() -> None:
    """Snippet helper should prefix the flagged line with '>'."""
    code = "a = 1\nb = 2\nc = 3\n"
    snippet = extract_code_snippet(code, target_line=2, context_lines=1)

    assert ">    2 | b = 2" in snippet
    assert "     1 | a = 1" in snippet
    assert "     3 | c = 3" in snippet


def test_explain_issue_requires_api_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Missing key should return HTTP 503 with a clear configuration message.

    """
    monkeypatch.setattr(settings, "llm_api_key", "")
    issue_id = _create_sample_issue_id()

    response = client.post(f"/api/v1/issues/{issue_id}/explain")
    assert response.status_code == 503
    assert "LLM_API_KEY" in response.json()["detail"]


def test_explain_issue_saves_caches_and_regenerates(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Check caching and forced regeneration of Gemini explanations."""
    monkeypatch.setattr(settings, "llm_api_key", "fake-test-key")
    call_count = 0

    def fake_post(
        url: str,
        headers: dict,
        json: dict,
        timeout: float,
    ) -> httpx.Response:
        nonlocal call_count
        call_count += 1
        assert headers["x-goog-api-key"] == "fake-test-key"
        return httpx.Response(
            status_code=200,
            json={
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {
                                    "text": (
                                        f"Mock explanation #{call_count}: "
                                        "remove unused import."
                                    )
                                }
                            ]
                        }
                    }
                ]
            },
        )

    monkeypatch.setattr(httpx, "post", fake_post)
    issue_id = _create_sample_issue_id()

    first = client.post(f"/api/v1/issues/{issue_id}/explain")
    assert first.status_code == 200
    assert first.json()["cached"] is False
    assert "#1" in first.json()["ai_explanation"]
    assert call_count == 1

    # Second call reads from DB without calling Gemini again.
    second = client.post(f"/api/v1/issues/{issue_id}/explain")
    assert second.status_code == 200
    assert second.json()["cached"] is True
    assert "#1" in second.json()["ai_explanation"]
    assert call_count == 1

    # force=true calls Gemini again and overwrites the cached text.
    forced = client.post(f"/api/v1/issues/{issue_id}/explain?force=true")
    assert forced.status_code == 200
    assert forced.json()["cached"] is False
    assert "#2" in forced.json()["ai_explanation"]
    assert call_count == 2


def test_explain_unknown_issue_returns_404() -> None:
    """Requesting an explanation for a missing issue should return 404."""
    response = client.post("/api/v1/issues/9999/explain")
    assert response.status_code == 404
