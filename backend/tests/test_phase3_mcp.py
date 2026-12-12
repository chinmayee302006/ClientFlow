from contextlib import asynccontextmanager
import json
import os
from typing import Any

from bson import ObjectId
from httpx import ASGITransport, AsyncClient
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

os.environ.setdefault("MONGODB_URI", "mongodb://localhost:27017")
os.environ.setdefault("MONGODB_DB_NAME", "clientflow_test")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-for-clientflow-at-least-32-chars")

from app.core.config import get_settings
from app.core.database import get_database
from app.main import create_app


def _parse_tool_payload(result: Any) -> dict[str, Any]:
    """Extract JSON dict from an MCP CallToolResult."""
    if result.structuredContent is not None:
        return result.structuredContent
    assert result.content, "Expected text content in MCP tool result"
    return json.loads(result.content[0].text)


@asynccontextmanager
async def _mcp_test_env():
    """Spin up the full FastAPI + Streamable HTTP MCP app with two isolated users in one task."""
    get_settings.cache_clear()
    app = create_app()

    async with app.router.lifespan_context(app):
        db = get_database()
        for collection in (db.users, db.clients, db.projects, db.tasks):
            await collection.delete_many({})

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://testserver") as rest_client:
            user_a_resp = await rest_client.post(
                "/api/v1/auth/register",
                json={
                    "name": "Alice MCP",
                    "email": "alice.mcp@clientflow.io",
                    "password": "AlicePassword123!",
                },
            )
            user_b_resp = await rest_client.post(
                "/api/v1/auth/register",
                json={
                    "name": "Bob MCP",
                    "email": "bob.mcp@clientflow.io",
                    "password": "BobPassword123!",
                },
            )
            assert user_a_resp.status_code == 201
            assert user_b_resp.status_code == 201

            user_a = user_a_resp.json()
            user_b = user_b_resp.json()

            try:
                yield {
                    "app": app,
                    "db": db,
                    "rest": rest_client,
                    "user_a": user_a,
                    "user_b": user_b,
                }
            finally:
                for collection in (db.users, db.clients, db.projects, db.tasks):
                    await collection.delete_many({})


@asynccontextmanager
async def _open_mcp_session(app, mcp_token: str):
    """Connect an official MCP SDK ClientSession via Streamable HTTP to FastAPI."""
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport,
        base_url="http://testserver",
        headers={"Authorization": f"Bearer {mcp_token}"},
    ) as http_client:
        async with streamable_http_client(
            "http://testserver/mcp",
            http_client=http_client,
        ) as (read_stream, write_stream, _):
            async with ClientSession(read_stream, write_stream) as session:
                init_result = await session.initialize()
                yield session, init_result


async def test_mcp_auth_rejects_missing_invalid_rotated_and_revoked_tokens():
    async with _mcp_test_env() as mcp_env:
        app = mcp_env["app"]
        rest: AsyncClient = mcp_env["rest"]
        user_a = mcp_env["user_a"]
        jwt_a = user_a["access_token"]
        old_mcp_token = user_a["mcp_token"]

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://testserver") as raw_client:
            # Missing token
            no_auth = await raw_client.post(
                "/mcp",
                json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
            )
            assert no_auth.status_code == 401

            # Non-Bearer scheme
            bad_scheme = await raw_client.post(
                "/mcp",
                headers={"Authorization": f"Basic {old_mcp_token}"},
                json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
            )
            assert bad_scheme.status_code == 401

            # Invalid token
            invalid = await raw_client.post(
                "/mcp",
                headers={"Authorization": "Bearer cf_mcp_invalid_token_value"},
                json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
            )
            assert invalid.status_code == 401

        # Rotate token -> old token rejected, new token accepted
        rotate_resp = await rest.post(
            "/api/v1/auth/mcp-token",
            headers={"Authorization": f"Bearer {jwt_a}"},
        )
        assert rotate_resp.status_code == 200
        new_mcp_token = rotate_resp.json()["mcp_token"]

        async with AsyncClient(transport=transport, base_url="http://testserver") as raw_client:
            rotated_old = await raw_client.post(
                "/mcp",
                headers={"Authorization": f"Bearer {old_mcp_token}"},
                json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
            )
            assert rotated_old.status_code == 401

        async with _open_mcp_session(app, new_mcp_token) as (session, init_result):
            assert init_result.serverInfo.name == "ClientFlow"
            tools_result = await session.list_tools()
            assert len(tools_result.tools) == 16

        # Revoke token -> new token rejected too
        revoke_resp = await rest.delete(
            "/api/v1/auth/mcp-token",
            headers={"Authorization": f"Bearer {jwt_a}"},
        )
        assert revoke_resp.status_code == 200

        async with AsyncClient(transport=transport, base_url="http://testserver") as raw_client:
            revoked = await raw_client.post(
                "/mcp",
                headers={"Authorization": f"Bearer {new_mcp_token}"},
                json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
            )
            assert revoked.status_code == 401


async def test_mcp_initializes_and_lists_all_16_tools():
    async with _mcp_test_env() as mcp_env:
        app = mcp_env["app"]
        token_a = mcp_env["user_a"]["mcp_token"]

        async with _open_mcp_session(app, token_a) as (session, init_result):
            assert init_result.serverInfo.name == "ClientFlow"
            tools_result = await session.list_tools()
            tool_names = {tool.name for tool in tools_result.tools}
            expected_tools = {
                "create_client",
                "list_clients",
                "get_client",
                "update_client",
                "delete_client",
                "create_project",
                "list_projects",
                "get_project",
                "update_project",
                "delete_project",
                "create_task",
                "list_tasks",
                "get_task",
                "update_task",
                "delete_task",
                "get_dashboard_summary",
            }
            assert tool_names == expected_tools


async def test_mcp_crud_tools_tracking_and_rest_visibility():
    async with _mcp_test_env() as mcp_env:
        app = mcp_env["app"]
        rest: AsyncClient = mcp_env["rest"]
        user_a = mcp_env["user_a"]
        token_a = user_a["mcp_token"]
        jwt_a = user_a["access_token"]
        headers_a = {"Authorization": f"Bearer {jwt_a}"}

        async with _open_mcp_session(app, token_a) as (session, _):
            # 1. Client CRUD via MCP
            c_res = await session.call_tool(
                "create_client",
                {
                    "name": "Apex Robotics",
                    "email": "ops@apexrobotics.io",
                    "company": "Apex Robotics Inc",
                    "status": "active",
                    "notes": "Created during MCP session",
                },
            )
            assert c_res.isError is False
            client_data = _parse_tool_payload(c_res)["client"]
            client_id = client_data["id"]
            assert client_data["created_by"] == "claude_mcp"
            assert client_data["creation_source"] == "mcp"

            listed_clients = _parse_tool_payload(
                await session.call_tool("list_clients", {"search": "apex"})
            )
            assert listed_clients["count"] == 1
            assert listed_clients["clients"][0]["id"] == client_id

            fetched_client = _parse_tool_payload(
                await session.call_tool("get_client", {"client_id": client_id})
            )["client"]
            assert fetched_client["name"] == "Apex Robotics"

            updated_client = _parse_tool_payload(
                await session.call_tool(
                    "update_client",
                    {"client_id": client_id, "notes": "Updated via MCP"},
                )
            )["client"]
            assert updated_client["notes"] == "Updated via MCP"

            # 2. Project CRUD via MCP
            p_res = await session.call_tool(
                "create_project",
                {
                    "client_id": client_id,
                    "name": "Telemetry Portal",
                    "description": "Real-time fleet monitoring UI",
                    "status": "active",
                    "budget": 12000,
                    "currency": "usd",
                },
            )
            assert p_res.isError is False
            project_data = _parse_tool_payload(p_res)["project"]
            project_id = project_data["id"]
            assert project_data["client_name"] == "Apex Robotics"
            assert project_data["currency"] == "USD"
            assert project_data["created_by"] == "claude_mcp"
            assert project_data["creation_source"] == "mcp"

            listed_projects = _parse_tool_payload(
                await session.call_tool("list_projects", {"status": "active"})
            )
            assert listed_projects["count"] == 1

            fetched_project = _parse_tool_payload(
                await session.call_tool("get_project", {"project_id": project_id})
            )["project"]
            assert fetched_project["id"] == project_id

            updated_project = _parse_tool_payload(
                await session.call_tool(
                    "update_project",
                    {"project_id": project_id, "budget": 15000},
                )
            )["project"]
            assert updated_project["budget"] == 15000

            # 3. Task CRUD via MCP
            t1_res = await session.call_tool(
                "create_task",
                {
                    "project_id": project_id,
                    "title": "Build auth flow",
                    "status": "in_progress",
                    "priority": "high",
                    "estimated_hours": 6.0,
                },
            )
            assert t1_res.isError is False
            t1 = _parse_tool_payload(t1_res)["task"]
            assert t1["created_by"] == "claude_mcp"
            assert t1["creation_source"] == "mcp"
            assert t1["project_name"] == "Telemetry Portal"

            t2_res = await session.call_tool(
                "create_task",
                {
                    "project_id": project_id,
                    "title": "Write API docs",
                    "status": "done",
                    "priority": "low",
                },
            )
            t2 = _parse_tool_payload(t2_res)["task"]

            listed_tasks = _parse_tool_payload(
                await session.call_tool("list_tasks", {"status": "in_progress", "priority": "high"})
            )
            assert listed_tasks["count"] == 1
            assert listed_tasks["tasks"][0]["id"] == t1["id"]

            fetched_task = _parse_tool_payload(
                await session.call_tool("get_task", {"task_id": t1["id"]})
            )["task"]
            assert fetched_task["title"] == "Build auth flow"

            updated_task = _parse_tool_payload(
                await session.call_tool(
                    "update_task",
                    {"task_id": t1["id"], "status": "review"},
                )
            )["task"]
            assert updated_task["status"] == "review"

            # 4. Dashboard summary via MCP
            summary = _parse_tool_payload(
                await session.call_tool("get_dashboard_summary", {"recent_limit": 5})
            )
            assert summary["total_clients"] == 1
            assert summary["total_projects"] == 1
            assert summary["active_projects"] == 1
            assert summary["pending_tasks"] == 1
            assert summary["completed_tasks"] == 1
            assert len(summary["recent_projects"]) == 1
            assert len(summary["recent_tasks"]) == 2

            # Verify records created via MCP are immediately visible & editable via REST API
            rest_client_get = await rest.get(f"/api/v1/clients/{client_id}", headers=headers_a)
            assert rest_client_get.status_code == 200
            assert rest_client_get.json()["created_by"] == "claude_mcp"
            assert rest_client_get.json()["creation_source"] == "mcp"

            rest_patch_task = await rest.patch(
                f"/api/v1/tasks/{t1['id']}",
                headers=headers_a,
                json={"title": "Build auth flow (edited by user)"},
            )
            assert rest_patch_task.status_code == 200
            assert rest_patch_task.json()["title"] == "Build auth flow (edited by user)"

            # 5. Delete tools via MCP
            del_task = _parse_tool_payload(
                await session.call_tool("delete_task", {"task_id": t2["id"]})
            )
            assert del_task["deleted"] is True

            del_project = _parse_tool_payload(
                await session.call_tool("delete_project", {"project_id": project_id})
            )
            assert del_project["deleted"] is True

            del_client = _parse_tool_payload(
                await session.call_tool("delete_client", {"client_id": client_id})
            )
            assert del_client["deleted"] is True


async def test_mcp_cross_user_isolation_and_safe_errors():
    async with _mcp_test_env() as mcp_env:
        app = mcp_env["app"]
        token_a = mcp_env["user_a"]["mcp_token"]
        token_b = mcp_env["user_b"]["mcp_token"]

        # User A creates client, project, and task via MCP
        async with _open_mcp_session(app, token_a) as (session_a, _):
            c_a = _parse_tool_payload(
                await session_a.call_tool("create_client", {"name": "Private Client A"})
            )["client"]
            p_a = _parse_tool_payload(
                await session_a.call_tool(
                    "create_project",
                    {"client_id": c_a["id"], "name": "Private Project A"},
                )
            )["project"]
            t_a = _parse_tool_payload(
                await session_a.call_tool(
                    "create_task",
                    {"project_id": p_a["id"], "title": "Private Task A"},
                )
            )["task"]

        # User B cannot access, update, delete, or link against User A's records
        async with _open_mcp_session(app, token_b) as (session_b, _):
            b_clients = _parse_tool_payload(await session_b.call_tool("list_clients", {}))
            assert b_clients["count"] == 0

            b_summary = _parse_tool_payload(await session_b.call_tool("get_dashboard_summary", {}))
            assert b_summary["total_clients"] == 0
            assert b_summary["total_projects"] == 0
            assert b_summary["pending_tasks"] == 0

            # Cross-user access returns safe MCP ToolError
            cross_get_client = await session_b.call_tool("get_client", {"client_id": c_a["id"]})
            assert cross_get_client.isError is True
            assert "not found" in cross_get_client.content[0].text.lower()

            cross_upd_project = await session_b.call_tool(
                "update_project",
                {"project_id": p_a["id"], "name": "Hijack"},
            )
            assert cross_upd_project.isError is True

            cross_del_task = await session_b.call_tool("delete_task", {"task_id": t_a["id"]})
            assert cross_del_task.isError is True

            cross_create_proj = await session_b.call_tool(
                "create_project",
                {"client_id": c_a["id"], "name": "Cross-Tenant Project"},
            )
            assert cross_create_proj.isError is True

            # Malformed ObjectId and missing ObjectId return safe MCP ToolErrors
            bad_id_res = await session_b.call_tool("get_client", {"client_id": "invalid-object-id"})
            assert bad_id_res.isError is True
            assert "invalid" in bad_id_res.content[0].text.lower()

            missing_res = await session_b.call_tool("get_task", {"task_id": str(ObjectId())})
            assert missing_res.isError is True
            assert "not found" in missing_res.content[0].text.lower()


async def test_mcp_dns_rebinding_protection_enforces_host_allowlist(monkeypatch):
    """Verify DNS rebinding protection allows configured hosts and rejects untrusted hosts."""
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("MCP_ALLOWED_HOSTS", "clientflow-api.onrender.com,localhost:*")

    async with _mcp_test_env() as mcp_env:
        app = mcp_env["app"]
        token_a = mcp_env["user_a"]["mcp_token"]

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://testserver") as raw_client:
            # Untrusted Host header must be rejected with 421 Misdirected Request
            disallowed = await raw_client.post(
                "/mcp",
                headers={
                    "Authorization": f"Bearer {token_a}",
                    "Host": "evil.attacker.com",
                    "Content-Type": "application/json",
                },
                json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
            )
            assert disallowed.status_code == 421

            # Explicit production host and localhost port wildcard pass DNS rebinding check
            for allowed_host in ("clientflow-api.onrender.com", "localhost:8000"):
                allowed = await raw_client.post(
                    "/mcp",
                    headers={
                        "Authorization": f"Bearer {token_a}",
                        "Host": allowed_host,
                        "Content-Type": "application/json",
                        "Accept": "application/json, text/event-stream",
                    },
                    json={
                        "jsonrpc": "2.0",
                        "id": 1,
                        "method": "initialize",
                        "params": {
                            "protocolVersion": "2024-11-05",
                            "capabilities": {},
                            "clientInfo": {"name": "test-client", "version": "1.0.0"},
                        },
                    },
                )
                assert allowed.status_code == 200

