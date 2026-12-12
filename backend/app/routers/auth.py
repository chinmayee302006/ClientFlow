from fastapi import APIRouter, Depends, status
from pymongo.asynchronous.database import AsyncDatabase

from app.core.database import get_database
from app.core.dependencies import get_current_user
from app.schemas.auth import (
    AuthTokenResponse,
    MCPTokenResponse,
    MCPTokenStatusResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=AuthTokenResponse, status_code=status.HTTP_201_CREATED)
async def register(
    payload: UserRegisterRequest,
    db: AsyncDatabase = Depends(get_database),
) -> AuthTokenResponse:
    """Register a new ClientFlow user and issue a JWT + initial MCP Bearer token."""
    return await auth_service.register_user(db, payload)


@router.post("/login", response_model=AuthTokenResponse)
async def login(
    payload: UserLoginRequest,
    db: AsyncDatabase = Depends(get_database),
) -> AuthTokenResponse:
    """Authenticate an existing user and issue a JWT access token."""
    return await auth_service.authenticate_user(db, payload)


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: UserResponse = Depends(get_current_user)) -> UserResponse:
    """Return the authenticated user's profile and MCP token status."""
    return current_user


@router.post("/mcp-token", response_model=MCPTokenResponse)
async def generate_or_rotate_mcp_token(
    current_user: UserResponse = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_database),
) -> MCPTokenResponse:
    """Generate or rotate the authenticated user's personal MCP Bearer token."""
    return await auth_service.rotate_mcp_token(db, current_user.id)


@router.delete("/mcp-token", response_model=MCPTokenStatusResponse)
async def revoke_mcp_token(
    current_user: UserResponse = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_database),
) -> MCPTokenStatusResponse:
    """Revoke the authenticated user's current MCP Bearer token."""
    return await auth_service.revoke_mcp_token(db, current_user.id)
