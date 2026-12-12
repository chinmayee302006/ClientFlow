import asyncio

from pymongo.asynchronous.database import AsyncDatabase

from app.schemas.dashboard import DashboardSummaryResponse
from app.services import project_service, task_service
from app.services.common import parse_object_id


async def get_dashboard_summary(
    db: AsyncDatabase,
    user_id: str,
    recent_limit: int = 5,
) -> DashboardSummaryResponse:
    """Aggregate workspace metrics and recent activity for the user."""
    user_oid = parse_object_id(user_id, "user ID")

    (
        total_clients,
        total_projects,
        active_projects,
        pending_tasks,
        completed_tasks,
        recent_projects,
        recent_tasks,
    ) = await asyncio.gather(
        db.clients.count_documents({"user_id": user_oid}),
        db.projects.count_documents({"user_id": user_oid}),
        db.projects.count_documents({"user_id": user_oid, "status": "active"}),
        db.tasks.count_documents({"user_id": user_oid, "status": {"$ne": "done"}}),
        db.tasks.count_documents({"user_id": user_oid, "status": "done"}),
        project_service.list_projects(db, user_id=user_id, limit=recent_limit),
        task_service.list_tasks(db, user_id=user_id, limit=recent_limit),
    )

    return DashboardSummaryResponse(
        total_clients=total_clients,
        total_projects=total_projects,
        active_projects=active_projects,
        pending_tasks=pending_tasks,
        completed_tasks=completed_tasks,
        recent_projects=recent_projects,
        recent_tasks=recent_tasks,
    )
