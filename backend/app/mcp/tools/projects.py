from datetime import datetime
from typing import Any

from mcp.server.fastmcp import FastMCP

from app.core.database import get_database
from app.mcp.auth import get_current_mcp_user
from app.mcp.tools.common import run_mcp_operation
from app.schemas.project import ProjectCreate, ProjectStatus, ProjectUpdate
from app.services import project_service


def register_project_tools(mcp: FastMCP) -> None:
    """Register all project management MCP tools on the FastMCP server."""

    @mcp.tool(
        name="create_project",
        description="Create a new project linked to an existing client owned by the authenticated user.",
    )
    async def create_project(
        client_id: str,
        name: str,
        description: str | None = None,
        status: ProjectStatus = "planning",
        budget: float | None = None,
        currency: str = "USD",
        deadline: datetime | None = None,
    ) -> dict[str, Any]:
        async def _op() -> dict[str, Any]:
            user = get_current_mcp_user()
            db = get_database()
            payload = ProjectCreate(
                client_id=client_id,
                name=name,
                description=description,
                status=status,
                budget=budget,
                currency=currency,
                deadline=deadline,
            )
            project = await project_service.create_project(
                db,
                user.id,
                payload,
                created_by="claude_mcp",
            )
            return {"project": project.model_dump(mode="json")}

        return await run_mcp_operation(_op)

    @mcp.tool(
        name="list_projects",
        description="List projects belonging to the authenticated user, optionally filtered by status or client_id.",
    )
    async def list_projects(
        status: ProjectStatus | None = None,
        client_id: str | None = None,
        limit: int = 50,
    ) -> dict[str, Any]:
        async def _op() -> dict[str, Any]:
            user = get_current_mcp_user()
            db = get_database()
            bounded_limit = max(1, min(limit, 500))
            projects = await project_service.list_projects(
                db,
                user.id,
                status=status,
                client_id=client_id,
                limit=bounded_limit,
            )
            return {
                "count": len(projects),
                "projects": [p.model_dump(mode="json") for p in projects],
            }

        return await run_mcp_operation(_op)

    @mcp.tool(
        name="get_project",
        description="Get full details of a single project by project_id.",
    )
    async def get_project(project_id: str) -> dict[str, Any]:
        async def _op() -> dict[str, Any]:
            user = get_current_mcp_user()
            db = get_database()
            project = await project_service.get_project(db, user.id, project_id)
            return {"project": project.model_dump(mode="json")}

        return await run_mcp_operation(_op)

    @mcp.tool(
        name="update_project",
        description="Update fields on an existing project owned by the authenticated user.",
    )
    async def update_project(
        project_id: str,
        client_id: str | None = None,
        name: str | None = None,
        description: str | None = None,
        status: ProjectStatus | None = None,
        budget: float | None = None,
        currency: str | None = None,
        deadline: datetime | None = None,
    ) -> dict[str, Any]:
        async def _op() -> dict[str, Any]:
            user = get_current_mcp_user()
            db = get_database()
            updates: dict[str, Any] = {}
            if client_id is not None:
                updates["client_id"] = client_id
            if name is not None:
                updates["name"] = name
            if description is not None:
                updates["description"] = description
            if status is not None:
                updates["status"] = status
            if budget is not None:
                updates["budget"] = budget
            if currency is not None:
                updates["currency"] = currency
            if deadline is not None:
                updates["deadline"] = deadline

            payload = ProjectUpdate(**updates)
            project = await project_service.update_project(db, user.id, project_id, payload)
            return {"project": project.model_dump(mode="json")}

        return await run_mcp_operation(_op)

    @mcp.tool(
        name="delete_project",
        description="Delete a project and cascade-delete all of its linked tasks.",
    )
    async def delete_project(project_id: str) -> dict[str, Any]:
        async def _op() -> dict[str, Any]:
            user = get_current_mcp_user()
            db = get_database()
            result = await project_service.delete_project(db, user.id, project_id)
            return result.model_dump(mode="json")

        return await run_mcp_operation(_op)
