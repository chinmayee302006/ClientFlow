from fastapi import APIRouter, Depends, Query, status
from pymongo.asynchronous.database import AsyncDatabase

from app.core.database import get_database
from app.core.dependencies import get_current_user
from app.schemas.auth import UserResponse
from app.schemas.common import DeleteResponse
from app.schemas.project import ProjectCreate, ProjectResponse, ProjectStatus, ProjectUpdate
from app.services import project_service

router = APIRouter(prefix="/projects", tags=["Projects"])


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    payload: ProjectCreate,
    current_user: UserResponse = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_database),
) -> ProjectResponse:
    """Create a new project linked to an owned client."""
    return await project_service.create_project(db, current_user.id, payload, created_by="user")


@router.get("", response_model=list[ProjectResponse])
async def list_projects(
    status_filter: ProjectStatus | None = Query(default=None, alias="status"),
    client_id: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    current_user: UserResponse = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_database),
) -> list[ProjectResponse]:
    """List projects belonging to the authenticated user, with optional status or client filter."""
    return await project_service.list_projects(
        db,
        current_user.id,
        status=status_filter,
        client_id=client_id,
        limit=limit,
    )


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: str,
    current_user: UserResponse = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_database),
) -> ProjectResponse:
    """Get a single project by ID."""
    return await project_service.get_project(db, current_user.id, project_id)


@router.patch("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: str,
    payload: ProjectUpdate,
    current_user: UserResponse = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_database),
) -> ProjectResponse:
    """Update a project owned by the authenticated user."""
    return await project_service.update_project(db, current_user.id, project_id, payload)


@router.delete("/{project_id}", response_model=DeleteResponse)
async def delete_project(
    project_id: str,
    current_user: UserResponse = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_database),
) -> DeleteResponse:
    """Delete a project and its linked tasks."""
    return await project_service.delete_project(db, current_user.id, project_id)
