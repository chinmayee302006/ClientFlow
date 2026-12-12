from fastapi import APIRouter, Depends, Query, status
from pymongo.asynchronous.database import AsyncDatabase

from app.core.database import get_database
from app.core.dependencies import get_current_user
from app.schemas.auth import UserResponse
from app.schemas.client import ClientCreate, ClientResponse, ClientStatus, ClientUpdate
from app.schemas.common import DeleteResponse
from app.services import client_service

router = APIRouter(prefix="/clients", tags=["Clients"])


@router.post("", response_model=ClientResponse, status_code=status.HTTP_201_CREATED)
async def create_client(
    payload: ClientCreate,
    current_user: UserResponse = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_database),
) -> ClientResponse:
    """Create a new client in the authenticated user's workspace."""
    return await client_service.create_client(db, current_user.id, payload, created_by="user")


@router.get("", response_model=list[ClientResponse])
async def list_clients(
    search: str | None = Query(default=None, max_length=100),
    status_filter: ClientStatus | None = Query(default=None, alias="status"),
    limit: int = Query(default=100, ge=1, le=500),
    current_user: UserResponse = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_database),
) -> list[ClientResponse]:
    """List or search clients belonging to the authenticated user."""
    return await client_service.list_clients(
        db,
        current_user.id,
        search=search,
        status=status_filter,
        limit=limit,
    )


@router.get("/{client_id}", response_model=ClientResponse)
async def get_client(
    client_id: str,
    current_user: UserResponse = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_database),
) -> ClientResponse:
    """Get a single client by ID."""
    return await client_service.get_client(db, current_user.id, client_id)


@router.patch("/{client_id}", response_model=ClientResponse)
async def update_client(
    client_id: str,
    payload: ClientUpdate,
    current_user: UserResponse = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_database),
) -> ClientResponse:
    """Update a client owned by the authenticated user."""
    return await client_service.update_client(db, current_user.id, client_id, payload)


@router.delete("/{client_id}", response_model=DeleteResponse)
async def delete_client(
    client_id: str,
    current_user: UserResponse = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_database),
) -> DeleteResponse:
    """Delete a client and its linked projects and tasks."""
    return await client_service.delete_client(db, current_user.id, client_id)
