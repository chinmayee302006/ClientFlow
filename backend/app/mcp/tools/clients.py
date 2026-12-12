from typing import Any

from mcp.server.fastmcp import FastMCP

from app.core.database import get_database
from app.mcp.auth import get_current_mcp_user
from app.mcp.tools.common import run_mcp_operation
from app.schemas.client import ClientCreate, ClientStatus, ClientUpdate
from app.services import client_service


def register_client_tools(mcp: FastMCP) -> None:
    """Register all client management MCP tools on the FastMCP server."""

    @mcp.tool(
        name="create_client",
        description="Create a new client in the authenticated user's ClientFlow workspace.",
    )
    async def create_client(
        name: str,
        email: str | None = None,
        company: str | None = None,
        phone: str | None = None,
        status: ClientStatus = "active",
        notes: str | None = None,
    ) -> dict[str, Any]:
        async def _op() -> dict[str, Any]:
            user = get_current_mcp_user()
            db = get_database()
            payload = ClientCreate(
                name=name,
                email=email,
                company=company,
                phone=phone,
                status=status,
                notes=notes,
            )
            client = await client_service.create_client(
                db,
                user.id,
                payload,
                created_by="claude_mcp",
            )
            return {"client": client.model_dump(mode="json")}

        return await run_mcp_operation(_op)

    @mcp.tool(
        name="list_clients",
        description="List or search clients belonging to the authenticated user.",
    )
    async def list_clients(
        search: str | None = None,
        status: ClientStatus | None = None,
        limit: int = 50,
    ) -> dict[str, Any]:
        async def _op() -> dict[str, Any]:
            user = get_current_mcp_user()
            db = get_database()
            bounded_limit = max(1, min(limit, 500))
            clients = await client_service.list_clients(
                db,
                user.id,
                search=search,
                status=status,
                limit=bounded_limit,
            )
            return {
                "count": len(clients),
                "clients": [c.model_dump(mode="json") for c in clients],
            }

        return await run_mcp_operation(_op)

    @mcp.tool(
        name="get_client",
        description="Get full details of a single client by client_id.",
    )
    async def get_client(client_id: str) -> dict[str, Any]:
        async def _op() -> dict[str, Any]:
            user = get_current_mcp_user()
            db = get_database()
            client = await client_service.get_client(db, user.id, client_id)
            return {"client": client.model_dump(mode="json")}

        return await run_mcp_operation(_op)

    @mcp.tool(
        name="update_client",
        description="Update fields on an existing client owned by the authenticated user.",
    )
    async def update_client(
        client_id: str,
        name: str | None = None,
        email: str | None = None,
        company: str | None = None,
        phone: str | None = None,
        status: ClientStatus | None = None,
        notes: str | None = None,
    ) -> dict[str, Any]:
        async def _op() -> dict[str, Any]:
            user = get_current_mcp_user()
            db = get_database()
            updates: dict[str, Any] = {}
            if name is not None:
                updates["name"] = name
            if email is not None:
                updates["email"] = email
            if company is not None:
                updates["company"] = company
            if phone is not None:
                updates["phone"] = phone
            if status is not None:
                updates["status"] = status
            if notes is not None:
                updates["notes"] = notes

            payload = ClientUpdate(**updates)
            client = await client_service.update_client(db, user.id, client_id, payload)
            return {"client": client.model_dump(mode="json")}

        return await run_mcp_operation(_op)

    @mcp.tool(
        name="delete_client",
        description="Delete a client and cascade-delete its linked projects and tasks.",
    )
    async def delete_client(client_id: str) -> dict[str, Any]:
        async def _op() -> dict[str, Any]:
            user = get_current_mcp_user()
            db = get_database()
            result = await client_service.delete_client(db, user.id, client_id)
            return result.model_dump(mode="json")

        return await run_mcp_operation(_op)
