import os

import pytest_asyncio
from bson import ObjectId
from httpx import ASGITransport, AsyncClient

os.environ.setdefault("MONGODB_URI", "mongodb://localhost:27017")
os.environ.setdefault("MONGODB_DB_NAME", "clientflow_test")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-for-clientflow-at-least-32-chars")

from app.core.config import get_settings
from app.core.database import close_mongo_connection, connect_to_mongo
from app.main import create_app
from app.schemas.client import ClientCreate
from app.services import client_service


@pytest_asyncio.fixture
async def phase2_env():
    """Initialize clean test collections and two isolated authenticated users."""
    get_settings.cache_clear()
    settings = get_settings()
    db = await connect_to_mongo(uri=settings.mongodb_uri, db_name="clientflow_test")

    for collection in (db.users, db.clients, db.projects, db.tasks):
        await collection.delete_many({})

    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        user_a_resp = await ac.post(
            "/api/v1/auth/register",
            json={
                "name": "Alice Consultant",
                "email": "alice@clientflow.io",
                "password": "AlicePassword123!",
                "company_name": "Alice Advisory",
            },
        )
        user_b_resp = await ac.post(
            "/api/v1/auth/register",
            json={
                "name": "Bob Freelancer",
                "email": "bob@clientflow.io",
                "password": "BobPassword123!",
                "company_name": "Bob Studio",
            },
        )
        assert user_a_resp.status_code == 201
        assert user_b_resp.status_code == 201

        user_a = user_a_resp.json()
        user_b = user_b_resp.json()

        try:
            yield {
                "client": ac,
                "db": db,
                "user_a": user_a,
                "user_b": user_b,
                "headers_a": {"Authorization": f"Bearer {user_a['access_token']}"},
                "headers_b": {"Authorization": f"Bearer {user_b['access_token']}"},
            }
        finally:
            for collection in (db.users, db.clients, db.projects, db.tasks):
                await collection.delete_many({})
            await close_mongo_connection()


async def test_phase2_endpoints_require_authentication(phase2_env):
    ac: AsyncClient = phase2_env["client"]
    fake_id = str(ObjectId())

    unauth_calls = [
        ac.get("/api/v1/clients"),
        ac.post("/api/v1/clients", json={"name": "No Auth"}),
        ac.get(f"/api/v1/clients/{fake_id}"),
        ac.patch(f"/api/v1/clients/{fake_id}", json={"name": "Updated"}),
        ac.delete(f"/api/v1/clients/{fake_id}"),
        ac.get("/api/v1/projects"),
        ac.post("/api/v1/projects", json={"client_id": fake_id, "name": "No Auth"}),
        ac.get(f"/api/v1/projects/{fake_id}"),
        ac.patch(f"/api/v1/projects/{fake_id}", json={"name": "Updated"}),
        ac.delete(f"/api/v1/projects/{fake_id}"),
        ac.get("/api/v1/tasks"),
        ac.post("/api/v1/tasks", json={"project_id": fake_id, "title": "No Auth"}),
        ac.get(f"/api/v1/tasks/{fake_id}"),
        ac.patch(f"/api/v1/tasks/{fake_id}", json={"title": "Updated"}),
        ac.delete(f"/api/v1/tasks/{fake_id}"),
        ac.get("/api/v1/dashboard/summary"),
    ]
    for coro in unauth_calls:
        resp = await coro
        assert resp.status_code == 401


async def test_client_crud_and_search(phase2_env):
    ac: AsyncClient = phase2_env["client"]
    headers = phase2_env["headers_a"]

    # Create two clients
    c1_resp = await ac.post(
        "/api/v1/clients",
        headers=headers,
        json={
            "name": "Acme Corp",
            "email": "ops@acme.com",
            "company": "Acme Industries",
            "phone": "+1-555-0100",
            "status": "active",
            "notes": "Retainer client",
        },
    )
    assert c1_resp.status_code == 201
    c1 = c1_resp.json()
    assert c1["name"] == "Acme Corp"
    assert c1["created_by"] == "user"
    assert c1["creation_source"] == "manual"

    c2_resp = await ac.post(
        "/api/v1/clients",
        headers=headers,
        json={
            "name": "Beacon Labs",
            "email": "hello@beacon.dev",
            "company": "Beacon Biotech",
            "status": "lead",
        },
    )
    assert c2_resp.status_code == 201
    c2 = c2_resp.json()

    # List all clients
    all_resp = await ac.get("/api/v1/clients", headers=headers)
    assert all_resp.status_code == 200
    assert len(all_resp.json()) == 2

    # Search by name, company, and email (case-insensitive)
    search_name = await ac.get("/api/v1/clients?search=acme", headers=headers)
    assert search_name.status_code == 200
    assert [item["id"] for item in search_name.json()] == [c1["id"]]

    search_company = await ac.get("/api/v1/clients?search=biotech", headers=headers)
    assert search_company.status_code == 200
    assert [item["id"] for item in search_company.json()] == [c2["id"]]

    # Filter by status
    status_resp = await ac.get("/api/v1/clients?status=lead", headers=headers)
    assert status_resp.status_code == 200
    assert [item["id"] for item in status_resp.json()] == [c2["id"]]

    # Get by ID
    get_resp = await ac.get(f"/api/v1/clients/{c1['id']}", headers=headers)
    assert get_resp.status_code == 200
    assert get_resp.json()["email"] == "ops@acme.com"

    # Update client
    patch_resp = await ac.patch(
        f"/api/v1/clients/{c1['id']}",
        headers=headers,
        json={"status": "inactive", "notes": None},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["status"] == "inactive"
    assert patch_resp.json()["notes"] is None

    # Delete client
    del_resp = await ac.delete(f"/api/v1/clients/{c1['id']}", headers=headers)
    assert del_resp.status_code == 200
    assert del_resp.json()["deleted"] is True

    # Deleted client returns 404
    missing_resp = await ac.get(f"/api/v1/clients/{c1['id']}", headers=headers)
    assert missing_resp.status_code == 404


async def test_project_crud_status_filter_and_relationship_validation(phase2_env):
    ac: AsyncClient = phase2_env["client"]
    headers = phase2_env["headers_a"]

    # Create client
    c_resp = await ac.post(
        "/api/v1/clients",
        headers=headers,
        json={"name": "Northstar Media", "status": "active"},
    )
    client_id = c_resp.json()["id"]

    # Invalid client_id format -> 422
    bad_fmt = await ac.post(
        "/api/v1/projects",
        headers=headers,
        json={"client_id": "not-an-object-id", "name": "Bad Project"},
    )
    assert bad_fmt.status_code == 422

    # Non-existent client_id -> 404
    missing_client = await ac.post(
        "/api/v1/projects",
        headers=headers,
        json={"client_id": str(ObjectId()), "name": "Orphan Project"},
    )
    assert missing_client.status_code == 404

    # Create two projects with different statuses
    p1_resp = await ac.post(
        "/api/v1/projects",
        headers=headers,
        json={
            "client_id": client_id,
            "name": "Brand Refresh",
            "description": "Logo and web guidelines",
            "status": "active",
            "budget": 4500,
            "currency": "usd",
        },
    )
    assert p1_resp.status_code == 201
    p1 = p1_resp.json()
    assert p1["client_name"] == "Northstar Media"
    assert p1["currency"] == "USD"
    assert p1["created_by"] == "user"
    assert p1["creation_source"] == "manual"

    p2_resp = await ac.post(
        "/api/v1/projects",
        headers=headers,
        json={
            "client_id": client_id,
            "name": "Q4 Campaign",
            "status": "planning",
            "budget": 2000,
        },
    )
    assert p2_resp.status_code == 201
    p2 = p2_resp.json()

    # Filter projects by status
    active_resp = await ac.get("/api/v1/projects?status=active", headers=headers)
    assert active_resp.status_code == 200
    assert [p["id"] for p in active_resp.json()] == [p1["id"]]

    # Get by ID
    get_p1 = await ac.get(f"/api/v1/projects/{p1['id']}", headers=headers)
    assert get_p1.status_code == 200
    assert get_p1.json()["name"] == "Brand Refresh"

    # Update project
    upd_p1 = await ac.patch(
        f"/api/v1/projects/{p1['id']}",
        headers=headers,
        json={"status": "completed", "budget": 5000},
    )
    assert upd_p1.status_code == 200
    assert upd_p1.json()["status"] == "completed"
    assert upd_p1.json()["budget"] == 5000

    # Create task under p2, then delete p2 -> verify cascade task deletion
    t_resp = await ac.post(
        "/api/v1/tasks",
        headers=headers,
        json={"project_id": p2["id"], "title": "Draft brief"},
    )
    assert t_resp.status_code == 201
    task_id = t_resp.json()["id"]

    del_p2 = await ac.delete(f"/api/v1/projects/{p2['id']}", headers=headers)
    assert del_p2.status_code == 200

    task_after_del = await ac.get(f"/api/v1/tasks/{task_id}", headers=headers)
    assert task_after_del.status_code == 404


async def test_task_crud_filters_and_relationship_validation(phase2_env):
    ac: AsyncClient = phase2_env["client"]
    headers = phase2_env["headers_a"]

    client_id = (
        await ac.post("/api/v1/clients", headers=headers, json={"name": "Cobalt Co"})
    ).json()["id"]
    project_id = (
        await ac.post(
            "/api/v1/projects",
            headers=headers,
            json={"client_id": client_id, "name": "Portal Build", "status": "active"},
        )
    ).json()["id"]

    # Invalid project_id format -> 422
    bad_task = await ac.post(
        "/api/v1/tasks",
        headers=headers,
        json={"project_id": "invalid-id", "title": "Broken"},
    )
    assert bad_task.status_code == 422

    # Non-existent project_id -> 404
    missing_proj_task = await ac.post(
        "/api/v1/tasks",
        headers=headers,
        json={"project_id": str(ObjectId()), "title": "Orphan"},
    )
    assert missing_proj_task.status_code == 404

    # Create tasks
    t1 = (
        await ac.post(
            "/api/v1/tasks",
            headers=headers,
            json={
                "project_id": project_id,
                "title": "Design schema",
                "status": "in_progress",
                "priority": "high",
                "estimated_hours": 4.5,
            },
        )
    ).json()
    assert t1["project_name"] == "Portal Build"
    assert t1["client_id"] == client_id
    assert t1["created_by"] == "user"
    assert t1["creation_source"] == "manual"

    t2 = (
        await ac.post(
            "/api/v1/tasks",
            headers=headers,
            json={
                "project_id": project_id,
                "title": "Write docs",
                "status": "done",
                "priority": "low",
            },
        )
    ).json()

    # Filter by status and priority
    filtered = await ac.get("/api/v1/tasks?status=in_progress&priority=high", headers=headers)
    assert filtered.status_code == 200
    assert [t["id"] for t in filtered.json()] == [t1["id"]]

    # Get by ID
    get_t2 = await ac.get(f"/api/v1/tasks/{t2['id']}", headers=headers)
    assert get_t2.status_code == 200
    assert get_t2.json()["status"] == "done"

    # Update task
    upd_t1 = await ac.patch(
        f"/api/v1/tasks/{t1['id']}",
        headers=headers,
        json={"status": "done", "priority": "medium"},
    )
    assert upd_t1.status_code == 200
    assert upd_t1.json()["status"] == "done"
    assert upd_t1.json()["priority"] == "medium"

    # Delete task
    del_t2 = await ac.delete(f"/api/v1/tasks/{t2['id']}", headers=headers)
    assert del_t2.status_code == 200
    assert (await ac.get(f"/api/v1/tasks/{t2['id']}", headers=headers)).status_code == 404


async def test_dashboard_summary_counts_and_recent_items(phase2_env):
    ac: AsyncClient = phase2_env["client"]
    db = phase2_env["db"]
    headers = phase2_env["headers_a"]
    user_a_id = phase2_env["user_a"]["user"]["id"]

    # Create 1 manual client and 1 MCP-sourced client via shared service
    c_manual = (
        await ac.post("/api/v1/clients", headers=headers, json={"name": "Manual Client"})
    ).json()
    c_mcp = await client_service.create_client(
        db,
        user_a_id,
        ClientCreate(name="Claude Created Client", status="active"),
        created_by="claude_mcp",
    )
    assert c_mcp.created_by == "claude_mcp"
    assert c_mcp.creation_source == "mcp"

    p_active = (
        await ac.post(
            "/api/v1/projects",
            headers=headers,
            json={"client_id": c_manual["id"], "name": "Active App", "status": "active"},
        )
    ).json()
    await ac.post(
        "/api/v1/projects",
        headers=headers,
        json={"client_id": c_mcp.id, "name": "Planned Site", "status": "planning"},
    )

    await ac.post(
        "/api/v1/tasks",
        headers=headers,
        json={"project_id": p_active["id"], "title": "Pending Task 1", "status": "todo"},
    )
    await ac.post(
        "/api/v1/tasks",
        headers=headers,
        json={"project_id": p_active["id"], "title": "Pending Task 2", "status": "review"},
    )
    await ac.post(
        "/api/v1/tasks",
        headers=headers,
        json={"project_id": p_active["id"], "title": "Done Task", "status": "done"},
    )

    summary_resp = await ac.get("/api/v1/dashboard/summary", headers=headers)
    assert summary_resp.status_code == 200
    summary = summary_resp.json()

    assert summary["total_clients"] == 2
    assert summary["total_projects"] == 2
    assert summary["active_projects"] == 1
    assert summary["pending_tasks"] == 2
    assert summary["completed_tasks"] == 1
    assert len(summary["recent_projects"]) == 2
    assert len(summary["recent_tasks"]) == 3


async def test_cross_user_isolation_and_invalid_ids(phase2_env):
    ac: AsyncClient = phase2_env["client"]
    headers_a = phase2_env["headers_a"]
    headers_b = phase2_env["headers_b"]

    # User A creates client -> project -> task
    c_a = (await ac.post("/api/v1/clients", headers=headers_a, json={"name": "User A Client"})).json()
    p_a = (
        await ac.post(
            "/api/v1/projects",
            headers=headers_a,
            json={"client_id": c_a["id"], "name": "User A Project", "status": "active"},
        )
    ).json()
    t_a = (
        await ac.post(
            "/api/v1/tasks",
            headers=headers_a,
            json={"project_id": p_a["id"], "title": "User A Task"},
        )
    ).json()

    # User B sees empty lists and zero dashboard counts
    assert (await ac.get("/api/v1/clients", headers=headers_b)).json() == []
    assert (await ac.get("/api/v1/projects", headers=headers_b)).json() == []
    assert (await ac.get("/api/v1/tasks", headers=headers_b)).json() == []
    b_dash = (await ac.get("/api/v1/dashboard/summary", headers=headers_b)).json()
    assert b_dash["total_clients"] == 0
    assert b_dash["total_projects"] == 0
    assert b_dash["pending_tasks"] == 0

    # User B cannot read, update, or delete User A's records
    assert (await ac.get(f"/api/v1/clients/{c_a['id']}", headers=headers_b)).status_code == 404
    assert (
        await ac.patch(f"/api/v1/clients/{c_a['id']}", headers=headers_b, json={"name": "Hijack"})
    ).status_code == 404
    assert (await ac.delete(f"/api/v1/clients/{c_a['id']}", headers=headers_b)).status_code == 404

    assert (await ac.get(f"/api/v1/projects/{p_a['id']}", headers=headers_b)).status_code == 404
    assert (
        await ac.patch(f"/api/v1/projects/{p_a['id']}", headers=headers_b, json={"name": "Hijack"})
    ).status_code == 404
    assert (await ac.delete(f"/api/v1/projects/{p_a['id']}", headers=headers_b)).status_code == 404

    assert (await ac.get(f"/api/v1/tasks/{t_a['id']}", headers=headers_b)).status_code == 404
    assert (
        await ac.patch(f"/api/v1/tasks/{t_a['id']}", headers=headers_b, json={"title": "Hijack"})
    ).status_code == 404
    assert (await ac.delete(f"/api/v1/tasks/{t_a['id']}", headers=headers_b)).status_code == 404

    # User B cannot create a project under User A's client or a task under User A's project
    cross_proj = await ac.post(
        "/api/v1/projects",
        headers=headers_b,
        json={"client_id": c_a["id"], "name": "Cross Tenant Project"},
    )
    assert cross_proj.status_code == 404

    cross_task = await ac.post(
        "/api/v1/tasks",
        headers=headers_b,
        json={"project_id": p_a["id"], "title": "Cross Tenant Task"},
    )
    assert cross_task.status_code == 404

    # Malformed ObjectIds return 422
    assert (await ac.get("/api/v1/clients/bad-id", headers=headers_a)).status_code == 422
    assert (await ac.get("/api/v1/projects/bad-id", headers=headers_a)).status_code == 422
    assert (await ac.get("/api/v1/tasks/bad-id", headers=headers_a)).status_code == 422

    # Non-existent valid ObjectIds return 404
    missing_oid = str(ObjectId())
    assert (await ac.get(f"/api/v1/clients/{missing_oid}", headers=headers_a)).status_code == 404
    assert (await ac.get(f"/api/v1/projects/{missing_oid}", headers=headers_a)).status_code == 404
    assert (await ac.get(f"/api/v1/tasks/{missing_oid}", headers=headers_a)).status_code == 404
