from datetime import datetime
from pydantic import BaseModel, EmailStr, Field, field_validator


class UserRegisterRequest(BaseModel):
    """Payload for registering a new ClientFlow workspace user."""

    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=72)
    company_name: str | None = Field(default=None, max_length=120)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Name must be at least 2 characters.")
        return cleaned

    @field_validator("company_name")
    @classmethod
    def clean_company_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    @field_validator("password")
    @classmethod
    def validate_password_bytes(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password cannot exceed 72 UTF-8 bytes.")
        return value


class UserLoginRequest(BaseModel):
    """Payload for logging in with email and password."""

    email: EmailStr
    password: str = Field(..., min_length=1, max_length=72)


class UserResponse(BaseModel):
    """Public user representation returned to the frontend."""

    id: str
    name: str
    email: EmailStr
    company_name: str | None = None
    has_mcp_token: bool
    mcp_token_last4: str | None = None
    mcp_token_created_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class AuthTokenResponse(BaseModel):
    """Response returned on successful login or registration."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse
    mcp_token: str | None = None


class MCPTokenResponse(BaseModel):
    """Response returned when generating or rotating a personal MCP Bearer token."""

    mcp_token: str
    token_type: str = "Bearer"
    mcp_token_last4: str
    created_at: datetime
    message: str


class MCPTokenStatusResponse(BaseModel):
    """Response returned when revoking an MCP Bearer token."""

    has_mcp_token: bool
    message: str
