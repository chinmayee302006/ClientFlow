from pydantic import BaseModel

from app.schemas.project import ProjectResponse
from app.schemas.task import TaskResponse


class DashboardSummaryResponse(BaseModel):
    """Aggregated workspace statistics and recent activity."""

    total_clients: int
    total_projects: int
    active_projects: int
    pending_tasks: int
    completed_tasks: int
    recent_projects: list[ProjectResponse]
    recent_tasks: list[TaskResponse]
