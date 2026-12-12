from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.schemas.common import CreatedBy, CreationSource

ProjectStatus = Literal["planning", "active", "on_hold", "completed"]


class ProjectCreate(BaseModel):
    """Payload for creating a new project linked to a client."""

    client_id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=3000)
    status: ProjectStatus = "planning"
    budget: float | None = Field(default=None, ge=0)
    currency: str = Field(default="USD", min_length=3, max_length=3)
    deadline: datetime | None = None

    @field_validator("name", "client_id")
    @classmethod
    def clean_required_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty.")
        return cleaned

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        cleaned = value.strip().upper()
        if len(cleaned) != 3 or not cleaned.isalpha():
            raise ValueError("Currency must be a 3-letter ISO code (e.g., USD).")
        return cleaned

    @field_validator("description")
    @classmethod
    def clean_description(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class ProjectUpdate(BaseModel):
    """Payload for updating an existing project."""

    client_id: str | None = Field(default=None, min_length=1)
    name: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=3000)
    status: ProjectStatus | None = None
    budget: float | None = Field(default=None, ge=0)
    currency: str | None = Field(default=None, min_length=3, max_length=3)
    deadline: datetime | None = None

    @field_validator("name", "client_id")
    @classmethod
    def clean_optional_required(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty.")
        return cleaned

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip().upper()
        if len(cleaned) != 3 or not cleaned.isalpha():
            raise ValueError("Currency must be a 3-letter ISO code (e.g., USD).")
        return cleaned

    @field_validator("description")
    @classmethod
    def clean_description(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class ProjectResponse(BaseModel):
    """Serialized project document returned by API and MCP tools."""

    id: str
    user_id: str
    client_id: str
    client_name: str | None = None
    name: str
    description: str | None = None
    status: ProjectStatus
    budget: float | None = None
    currency: str
    deadline: datetime | None = None
    created_by: CreatedBy
    creation_source: CreationSource
    created_at: datetime
    updated_at: datetime
