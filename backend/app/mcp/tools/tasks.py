from datetime import datetime
from typing import Any

from mcp.server.fastmcp import FastMCP

from app.core.database import get_database
from app.mcp.auth import get_current_mcp_user
from app.mcp.tools.common import run_mcp_operation
from app.schemas.task import TaskCreate, TaskPriority, TaskStatus, TaskUpdate
from app.services import task_service


def register_task_tools(mcp: FastMCP) -> None:
    """Register all task management MCP tools on the FastMCP server."""

    @mcp.tool(
        name="create_task",
        description="Create a new task inside an existing project owned by the authenticated user.",
    )
    async def create_task(
        project_id: str,
        title: str,
        description: str | None = None,
        status: TaskStatus = "todo",
        priority: TaskPriority = "medium",
        due_date: datetime | None = None,
        estimated_hours: float | None = None,
    ) -> dict[str, Any]:
        async def _op() -> dict[str, Any]:
            user = get_current_mcp_user()
            db = get_database()
            payload = TaskCreate(
                project_id=project_id,
                title=title,
                description=description,
                status=status,
                priority=priority,
                due_date=due_date,
                estimated_hours=estimated_hours,
            )
            task = await task_service.create_task(
                db,
                user.id,
                payload,
                created_by="claude_mcp",
            )
            return {"task": task.model_dump(mode="json")}

        return await run_mcp_operation(_op)

    @mcp.tool(
        name="list_tasks",
        description="List tasks belonging to the authenticated user, with optional status, priority, project_id, or client_id filters.",
    )
    async def list_tasks(
        status: TaskStatus | None = None,
        priority: TaskPriority | None = None,
        project_id: str | None = None,
        client_id: str | None = None,
        limit: int = 50,
    ) -> dict[str, Any]:
        async def _op() -> dict[str, Any]:
            user = get_current_mcp_user()
            db = get_database()
            bounded_limit = max(1, min(limit, 500))
            tasks = await task_service.list_tasks(
                db,
                user.id,
                status=status,
                priority=priority,
                project_id=project_id,
                client_id=client_id,
                limit=bounded_limit,
            )
            return {
                "count": len(tasks),
                "tasks": [t.model_dump(mode="json") for t in tasks],
            }

        return await run_mcp_operation(_op)

    @mcp.tool(
        name="get_task",
        description="Get full details of a single task by task_id.",
    )
    async def get_task(task_id: str) -> dict[str, Any]:
        async def _op() -> dict[str, Any]:
            user = get_current_mcp_user()
            db = get_database()
            task = await task_service.get_task(db, user.id, task_id)
            return {"task": task.model_dump(mode="json")}

        return await run_mcp_operation(_op)

    @mcp.tool(
        name="update_task",
        description="Update fields on an existing task owned by the authenticated user.",
    )
    async def update_task(
        task_id: str,
        project_id: str | None = None,
        title: str | None = None,
        description: str | None = None,
        status: TaskStatus | None = None,
        priority: TaskPriority | None = None,
        due_date: datetime | None = None,
        estimated_hours: float | None = None,
    ) -> dict[str, Any]:
        async def _op() -> dict[str, Any]:
            user = get_current_mcp_user()
            db = get_database()
            updates: dict[str, Any] = {}
            if project_id is not None:
                updates["project_id"] = project_id
            if title is not None:
                updates["title"] = title
            if description is not None:
                updates["description"] = description
            if status is not None:
                updates["status"] = status
            if priority is not None:
                updates["priority"] = priority
            if due_date is not None:
                updates["due_date"] = due_date
            if estimated_hours is not None:
                updates["estimated_hours"] = estimated_hours

            payload = TaskUpdate(**updates)
            task = await task_service.update_task(db, user.id, task_id, payload)
            return {"task": task.model_dump(mode="json")}

        return await run_mcp_operation(_op)

    @mcp.tool(
        name="delete_task",
        description="Delete a task owned by the authenticated user.",
    )
    async def delete_task(task_id: str) -> dict[str, Any]:
        async def _op() -> dict[str, Any]:
            user = get_current_mcp_user()
            db = get_database()
            result = await task_service.delete_task(db, user.id, task_id)
            return result.model_dump(mode="json")

        return await run_mcp_operation(_op)
