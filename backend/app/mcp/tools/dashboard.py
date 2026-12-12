from typing import Any

from mcp.server.fastmcp import FastMCP

from app.core.database import get_database
from app.mcp.auth import get_current_mcp_user
from app.mcp.tools.common import run_mcp_operation
from app.services import dashboard_service


def register_dashboard_tools(mcp: FastMCP) -> None:
    """Register dashboard summary MCP tool on the FastMCP server."""

    @mcp.tool(
        name="get_dashboard_summary",
        description="Get workspace statistics (total clients, total/active projects, pending/completed tasks) and recent projects and tasks.",
    )
    async def get_dashboard_summary(recent_limit: int = 5) -> dict[str, Any]:
        async def _op() -> dict[str, Any]:
            user = get_current_mcp_user()
            db = get_database()
            bounded_limit = max(1, min(recent_limit, 20))
            summary = await dashboard_service.get_dashboard_summary(
                db,
                user.id,
                recent_limit=bounded_limit,
            )
            return summary.model_dump(mode="json")

        return await run_mcp_operation(_op)
