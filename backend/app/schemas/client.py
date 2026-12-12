from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.schemas.common import CreatedBy, CreationSource

ClientStatus = Literal["lead", "active", "inactive"]


class ClientCreate(BaseModel):
    """Payload for creating a new client."""

    name: str = Field(..., min_length=1, max_length=120)
    email: EmailStr | None = None
    company: str | None = Field(default=None, max_length=120)
    phone: str | None = Field(default=None, max_length=40)
    status: ClientStatus = "active"
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Client name cannot be empty.")
        return cleaned

    @field_validator("company", "phone", "notes")
    @classmethod
    def clean_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class ClientUpdate(BaseModel):
    """Payload for updating an existing client."""

    name: str | None = Field(default=None, min_length=1, max_length=120)
    email: EmailStr | None = None
    company: str | None = Field(default=None, max_length=120)
    phone: str | None = Field(default=None, max_length=40)
    status: ClientStatus | None = None
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Client name cannot be empty.")
        return cleaned

    @field_validator("company", "phone", "notes")
    @classmethod
    def clean_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class ClientResponse(BaseModel):
    """Serialized client document returned by API and MCP tools."""

    id: str
    user_id: str
    name: str
    email: EmailStr | None = None
    company: str | None = None
    phone: str | None = None
    status: ClientStatus
    notes: str | None = None
    created_by: CreatedBy
    creation_source: CreationSource
    created_at: datetime
    updated_at: datetime
