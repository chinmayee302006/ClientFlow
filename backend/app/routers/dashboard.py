from fastapi import APIRouter, Depends, Query
from pymongo.asynchronous.database import AsyncDatabase

from app.core.database import get_database
from app.core.dependencies import get_current_user
from app.schemas.auth import UserResponse
from app.schemas.dashboard import DashboardSummaryResponse
from app.services import dashboard_service

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary", response_model=DashboardSummaryResponse)
async def get_dashboard_summary(
    recent_limit: int = Query(default=5, ge=1, le=20),
    current_user: UserResponse = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_database),
) -> DashboardSummaryResponse:
    """Return workspace counts and recent projects and tasks."""
    return await dashboard_service.get_dashboard_summary(db, current_user.id, recent_limit=recent_limit)
