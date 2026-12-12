from fastapi import APIRouter, Depends, Query, status
from pymongo.asynchronous.database import AsyncDatabase

from app.core.database import get_database
from app.core.dependencies import get_current_user
from app.schemas.auth import UserResponse
from app.schemas.common import DeleteResponse
from app.schemas.task import TaskCreate, TaskPriority, TaskResponse, TaskStatus, TaskUpdate
from app.services import task_service

router = APIRouter(prefix="/tasks", tags=["Tasks"])


@router.post("", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(
    payload: TaskCreate,
    current_user: UserResponse = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_database),
) -> TaskResponse:
    """Create a new task inside an owned project."""
    return await task_service.create_task(db, current_user.id, payload, created_by="user")


@router.get("", response_model=list[TaskResponse])
async def list_tasks(
    status_filter: TaskStatus | None = Query(default=None, alias="status"),
    priority: TaskPriority | None = Query(default=None),
    project_id: str | None = Query(default=None),
    client_id: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    current_user: UserResponse = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_database),
) -> list[TaskResponse]:
    """List tasks belonging to the authenticated user with status, priority, project, and client filters."""
    return await task_service.list_tasks(
        db,
        current_user.id,
        status=status_filter,
        priority=priority,
        project_id=project_id,
        client_id=client_id,
        limit=limit,
    )


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(
    task_id: str,
    current_user: UserResponse = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_database),
) -> TaskResponse:
    """Get a single task by ID."""
    return await task_service.get_task(db, current_user.id, task_id)


@router.patch("/{task_id}", response_model=TaskResponse)
async def update_task(
    task_id: str,
    payload: TaskUpdate,
    current_user: UserResponse = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_database),
) -> TaskResponse:
    """Update a task owned by the authenticated user."""
    return await task_service.update_task(db, current_user.id, task_id, payload)


@router.delete("/{task_id}", response_model=DeleteResponse)
async def delete_task(
    task_id: str,
    current_user: UserResponse = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_database),
) -> DeleteResponse:
    """Delete a task owned by the authenticated user."""
    return await task_service.delete_task(db, current_user.id, task_id)
