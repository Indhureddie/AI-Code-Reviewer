"""Integration tests for FastAPI HTTP endpoints using an isolated test database."""

from collections.abc import Generator
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool
from app.core.database import Base, get_db
from app.main import app

TEST_ENGINE = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=TEST_ENGINE)

SAMPLE_BUGGY_CODE = (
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
)


def _override_get_db() -> Generator[Session, None, None]:
    """Provide a fresh isolated database session for each test request."""
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(autouse=True)
def reset_test_database() -> Generator[None, None, None]:
    """Recreate clean tables before every test so tests never interfere with each other."""
    app.dependency_overrides[get_db] = _override_get_db
    Base.metadata.drop_all(bind=TEST_ENGINE)
    Base.metadata.create_all(bind=TEST_ENGINE)
    yield
    app.dependency_overrides.clear()


client = TestClient(app)


def test_root_endpoint() -> None:
    """Root endpoint should return API welcome info and useful links."""
    response = client.get("/")

    assert response.status_code == 200
    data = response.json()
    assert data["health"] == "/health"
    assert data["review"] == "/api/v1/review"
    assert data["reviews"] == "/api/v1/reviews"


def test_health_endpoint() -> None:
    """Health check endpoint should report ok status."""
    response = client.get("/health")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "timestamp" in data


def test_review_endpoint_saves_and_returns_issues() -> None:
    """POST /api/v1/review should persist the review and return DB IDs with issues."""
    payload = {
        "code": SAMPLE_BUGGY_CODE,
        "filename": "example.py",
        "max_function_lines": 30,
        "max_complexity": 4,
    }
    response = client.post("/api/v1/review", json=payload)

    assert response.status_code == 200
    data = response.json()
    assert isinstance(data["review_id"], int)
    assert data["created_at"] is not None
    assert data["filename"] == "example.py"
    assert data["summary"]["total_issues"] == 3
    assert data["summary"]["medium"] == 1
    assert data["summary"]["low"] == 2
    assert [issue["rule"] for issue in data["issues"]] == [
        "unused_import",
        "high_complexity",
        "missing_docstring",
    ]
    assert all(isinstance(issue["id"], int) for issue in data["issues"])
    assert all(issue["ai_explanation"] is None for issue in data["issues"])


def test_review_endpoint_rejects_blank_code() -> None:
    """Whitespace-only code submissions must fail Pydantic validation (HTTP 422)."""
    response = client.post("/api/v1/review", json={"code": "   \n  "})
    assert response.status_code == 422


def test_review_endpoint_rejects_unknown_project() -> None:
    """Submitting a review for a nonexistent project_id should return 404."""
    response = client.post(
        "/api/v1/review",
        json={"code": "x = 1\n", "project_id": 999},
    )
    assert response.status_code == 404


def test_review_history_detail_and_delete() -> None:
    """Saved reviews should appear in history, return full detail, and delete cleanly."""
    created = client.post(
        "/api/v1/review",
        json={"code": SAMPLE_BUGGY_CODE, "filename": "history.py", "max_complexity": 4},
    ).json()
    review_id = created["review_id"]

    history = client.get("/api/v1/reviews")
    assert history.status_code == 200
    items = history.json()
    assert len(items) == 1
    assert items[0]["review_id"] == review_id
    assert items[0]["filename"] == "history.py"

    detail = client.get(f"/api/v1/reviews/{review_id}")
    assert detail.status_code == 200
    detail_data = detail.json()
    assert detail_data["source_code"] == SAMPLE_BUGGY_CODE
    assert len(detail_data["issues"]) == 3

    deleted = client.delete(f"/api/v1/reviews/{review_id}")
    assert deleted.status_code == 204
    assert client.get(f"/api/v1/reviews/{review_id}").status_code == 404


def test_create_user_and_duplicate_email_conflict() -> None:
    """Users can be created and duplicate emails return HTTP 409."""
    first = client.post(
        "/api/v1/users",
        json={"name": "Asha", "email": "Asha@Example.com"},
    )
    assert first.status_code == 201
    assert first.json()["email"] == "asha@example.com"

    duplicate = client.post(
        "/api/v1/users",
        json={"name": "Asha Again", "email": "asha@example.com"},
    )
    assert duplicate.status_code == 409

    users = client.get("/api/v1/users")
    assert users.status_code == 200
    assert len(users.json()) == 1


def test_create_project_requires_existing_user() -> None:
    """Creating a project for a missing user_id should return 404."""
    response = client.post(
        "/api/v1/projects",
        json={"user_id": 42, "name": "Demo Repo"},
    )
    assert response.status_code == 404


def test_project_reviews_and_preserve_history_on_delete() -> None:
    """Reviews linked to a project survive project deletion with project_id set to null."""
    user = client.post(
        "/api/v1/users",
        json={"name": "Rohan", "email": "rohan@example.com"},
    ).json()
    project = client.post(
        "/api/v1/projects",
        json={"user_id": user["id"], "name": "Billing Service"},
    ).json()

    review = client.post(
        "/api/v1/review",
        json={"code": "import os\n", "filename": "bill.py", "project_id": project["id"]},
    ).json()
    assert review["project_id"] == project["id"]

    filtered = client.get(f"/api/v1/reviews?project_id={project['id']}")
    assert filtered.status_code == 200
    assert len(filtered.json()) == 1

    deleted = client.delete(f"/api/v1/projects/{project['id']}")
    assert deleted.status_code == 204

    preserved = client.get(f"/api/v1/reviews/{review['review_id']}")
    assert preserved.status_code == 200
    assert preserved.json()["project_id"] is None