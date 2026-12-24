"""Pydantic schemas for users and projects."""

from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field, field_validator


class UserCreate(BaseModel):
    """Payload to create a new developer user."""

    name: str = Field(..., min_length=1, max_length=120)
    email: str = Field(..., min_length=3, max_length=255)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        """Trim surrounding whitespace and reject blank names."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Name cannot be blank.")
        return cleaned

    @field_validator("email")
    @classmethod
    def validate_and_normalize_email(cls, value: str) -> str:
        """Perform basic email validation and normalize to lowercase."""
        cleaned = value.strip().lower()
        if "@" not in cleaned or "." not in cleaned.split("@")[-1]:
            raise ValueError("Please provide a valid email address.")
        return cleaned


class UserResponse(BaseModel):
    """User record returned by the API."""

    id: int
    name: str
    email: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ProjectCreate(BaseModel):
    """Payload to create a new project owned by a user."""

    user_id: int
    name: str = Field(..., min_length=1, max_length=150)
    description: str | None = None
    repo_url: str | None = Field(default=None, max_length=500)

    @field_validator("name")
    @classmethod
    def strip_project_name(cls, value: str) -> str:
        """Trim surrounding whitespace and reject blank project names."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Project name cannot be blank.")
        return cleaned


class ProjectResponse(BaseModel):
    """Project record returned by the API."""

    id: int
    user_id: int
    name: str
    description: str | None = None
    repo_url: str | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)