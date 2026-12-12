import os
from datetime import datetime, timedelta, timezone

import jwt
import pytest
import pytest_asyncio
from bson import ObjectId
from httpx import ASGITransport, AsyncClient

os.environ.setdefault("MONGODB_URI", "mongodb://localhost:27017")
os.environ.setdefault("MONGODB_DB_NAME", "clientflow_test")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-for-clientflow-at-least-32-chars")

from app.core.config import get_settings
from app.core.database import close_mongo_connection, connect_to_mongo, get_database
from app.core.exceptions import AuthenticationError
from app.core.security import (
    create_access_token,
    decode_access_token,
    generate_mcp_token,
    hash_mcp_token,
    hash_password,
    verify_mcp_token_hash,
    verify_password,
)
from app.main import create_app
from app.services import auth_service


@pytest_asyncio.fixture
async def test_app():
    """Initialize a clean test MongoDB database and FastAPI app per test."""
    get_settings.cache_clear()
    settings = get_settings()
    db = await connect_to_mongo(uri=settings.mongodb_uri, db_name="clientflow_test")
    await db.users.delete_many({})

    app = create_app()
    try:
        yield app, db
    finally:
        await db.users.delete_many({})
        await close_mongo_connection()


@pytest_asyncio.fixture
async def client(test_app):
    """Async HTTPX client bound directly to the FastAPI ASGI app."""
    app, _ = test_app
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as async_client:
        yield async_client


def test_security_password_jwt_and_mcp_token_helpers():
    hashed = hash_password("StrongPass123!")
    assert hashed != "StrongPass123!"
    assert verify_password("StrongPass123!", hashed) is True
    assert verify_password("WrongPass123!", hashed) is False

    token, expires_in = create_access_token("507f1f77bcf86cd799439011", "alex@example.com")
    assert expires_in > 0
    decoded = decode_access_token(token)
    assert decoded["sub"] == "507f1f77bcf86cd799439011"
    assert decoded["email"] == "alex@example.com"

    settings = get_settings()
    expired_token = jwt.encode(
        {
            "sub": "507f1f77bcf86cd799439011",
            "email": "alex@example.com",
            "type": "access",
            "iat": int((datetime.now(timezone.utc) - timedelta(hours=2)).timestamp()),
            "exp": int((datetime.now(timezone.utc) - timedelta(hours=1)).timestamp()),
        },
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )
    with pytest.raises(AuthenticationError, match="expired"):
        decode_access_token(expired_token)

    raw_mcp, mcp_hash, last4 = generate_mcp_token()
    assert raw_mcp.startswith("cf_mcp_")
    assert raw_mcp != mcp_hash
    assert raw_mcp.endswith(last4)
    assert verify_mcp_token_hash(raw_mcp, mcp_hash) is True
    assert verify_mcp_token_hash("cf_mcp_wrong_token", mcp_hash) is False


async def test_health_endpoint_connects_to_mongodb(client: AsyncClient):
    response = await client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "connected"}


async def test_register_login_and_me_flow(client: AsyncClient, test_app):
    _, db = test_app

    register_resp = await client.post(
        "/api/v1/auth/register",
        json={
            "name": "Alex Rivera",
            "email": "Alex@ClientFlow.io",
            "password": "SecurePassword123!",
            "company_name": "Rivera Consulting",
        },
    )
    assert register_resp.status_code == 201
    data = register_resp.json()
    assert data["token_type"] == "bearer"
    assert data["access_token"]
    assert data["mcp_token"].startswith("cf_mcp_")
    assert data["user"]["email"] == "alex@clientflow.io"
    assert data["user"]["has_mcp_token"] is True
    assert data["user"]["mcp_token_last4"] == data["mcp_token"][-4:]

    # Verify MongoDB stores hashed password and ONLY hashed MCP token
    stored_user = await db.users.find_one({"_id": ObjectId(data["user"]["id"])})
    assert stored_user is not None
    assert stored_user["password_hash"] != "SecurePassword123!"
    assert stored_user["mcp_token_hash"] == hash_mcp_token(data["mcp_token"])
    assert "mcp_token" not in stored_user

    # Duplicate email returns 409
    dup_resp = await client.post(
        "/api/v1/auth/register",
        json={
            "name": "Alex Clone",
            "email": "alex@clientflow.io",
            "password": "AnotherPassword123!",
        },
    )
    assert dup_resp.status_code == 409

    # Login with valid credentials
    login_resp = await client.post(
        "/api/v1/auth/login",
        json={"email": "alex@clientflow.io", "password": "SecurePassword123!"},
    )
    assert login_resp.status_code == 200
    login_data = login_resp.json()
    assert login_data["access_token"]
    assert login_data["user"]["id"] == data["user"]["id"]

    # Wrong password returns 401
    bad_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "alex@clientflow.io", "password": "WrongPassword!"},
    )
    assert bad_login.status_code == 401

    # Protected /me endpoint requires valid JWT
    unauth_me = await client.get("/api/v1/auth/me")
    assert unauth_me.status_code == 401

    me_resp = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {login_data['access_token']}"},
    )
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == "alex@clientflow.io"


async def test_mcp_token_rotation_resolution_and_revocation(client: AsyncClient, test_app):
    _, db = test_app

    register_resp = await client.post(
        "/api/v1/auth/register",
        json={
            "name": "Sam Taylor",
            "email": "sam@studio.dev",
            "password": "StudioPassword123!",
        },
    )
    assert register_resp.status_code == 201
    reg_data = register_resp.json()
    jwt_token = reg_data["access_token"]
    initial_mcp_token = reg_data["mcp_token"]

    # Initial MCP token resolves to the owning user
    resolved_user = await auth_service.resolve_user_by_mcp_token(db, initial_mcp_token)
    assert resolved_user.id == reg_data["user"]["id"]

    # Rotate MCP token
    rotate_resp = await client.post(
        "/api/v1/auth/mcp-token",
        headers={"Authorization": f"Bearer {jwt_token}"},
    )
    assert rotate_resp.status_code == 200
    rotated_data = rotate_resp.json()
    new_mcp_token = rotated_data["mcp_token"]
    assert new_mcp_token.startswith("cf_mcp_")
    assert new_mcp_token != initial_mcp_token
    assert rotated_data["mcp_token_last4"] == new_mcp_token[-4:]

    # Old token must no longer authenticate; new token must authenticate
    with pytest.raises(AuthenticationError):
        await auth_service.resolve_user_by_mcp_token(db, initial_mcp_token)

    resolved_after_rotate = await auth_service.resolve_user_by_mcp_token(db, new_mcp_token)
    assert resolved_after_rotate.id == reg_data["user"]["id"]

    # Revoke MCP token
    revoke_resp = await client.delete(
        "/api/v1/auth/mcp-token",
        headers={"Authorization": f"Bearer {jwt_token}"},
    )
    assert revoke_resp.status_code == 200
    assert revoke_resp.json()["has_mcp_token"] is False

    with pytest.raises(AuthenticationError):
        await auth_service.resolve_user_by_mcp_token(db, new_mcp_token)

    me_resp = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {jwt_token}"},
    )
    assert me_resp.status_code == 200
    assert me_resp.json()["has_mcp_token"] is False
    assert me_resp.json()["mcp_token_last4"] is None


async def test_validation_errors_and_lifespan_startup():
    """Verify input validation (422) and FastAPI lifespan MongoDB connect/close."""
    get_settings.cache_clear()
    os.environ["MONGODB_DB_NAME"] = "clientflow_test"
    app = create_app()

    async with app.router.lifespan_context(app):
        db = get_database()
        await db.users.delete_many({})
        try:
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
                health = await ac.get("/api/v1/health")
                assert health.status_code == 200
                assert health.json() == {"status": "ok", "database": "connected"}

                bad_reg = await ac.post(
                    "/api/v1/auth/register",
                    json={"name": "A", "email": "not-an-email", "password": "short"},
                )
                assert bad_reg.status_code == 422
        finally:
            await db.users.delete_many({})

