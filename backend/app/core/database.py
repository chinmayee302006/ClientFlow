import logging

import certifi
from pymongo import ASCENDING, DESCENDING, AsyncMongoClient
from pymongo.asynchronous.database import AsyncDatabase

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class MongoManager:
    """Manages the PyMongo AsyncMongoClient lifecycle and database reference."""

    client: AsyncMongoClient | None = None
    db: AsyncDatabase | None = None


mongo_manager = MongoManager()


async def connect_to_mongo(
    uri: str | None = None,
    db_name: str | None = None,
) -> AsyncDatabase:
    """Connect to MongoDB (local or MongoDB Atlas) using AsyncMongoClient and ensure indexes."""
    settings = get_settings()
    target_uri = uri or settings.mongodb_uri
    target_db_name = db_name or settings.mongodb_db_name

    if settings.is_production and target_uri.startswith("mongodb://localhost"):
        logger.warning("Running in production mode with a localhost MongoDB URI.")

    client_kwargs: dict = {"serverSelectionTimeoutMS": 10000}
    if target_uri.startswith("mongodb+srv://") or "tls=true" in target_uri.lower():
        client_kwargs["tlsCAFile"] = certifi.where()

    client = AsyncMongoClient(target_uri, **client_kwargs)
    await client.admin.command("ping")

    db = client[target_db_name]
    mongo_manager.client = client
    mongo_manager.db = db

    await ensure_indexes(db)
    return db


async def ensure_indexes(db: AsyncDatabase) -> None:
    """Create required MongoDB indexes for performance and tenant isolation."""
    await db.users.create_index([("email", ASCENDING)], unique=True, name="uniq_user_email")
    await db.users.create_index(
        [("mcp_token_hash", ASCENDING)],
        unique=True,
        sparse=True,
        name="uniq_user_mcp_token_hash",
    )

    await db.clients.create_index(
        [("user_id", ASCENDING), ("created_at", DESCENDING)],
        name="idx_clients_user_created",
    )
    await db.clients.create_index(
        [("user_id", ASCENDING), ("status", ASCENDING)],
        name="idx_clients_user_status",
    )

    await db.projects.create_index(
        [("user_id", ASCENDING), ("client_id", ASCENDING)],
        name="idx_projects_user_client",
    )
    await db.projects.create_index(
        [("user_id", ASCENDING), ("status", ASCENDING)],
        name="idx_projects_user_status",
    )

    await db.tasks.create_index(
        [("user_id", ASCENDING), ("project_id", ASCENDING)],
        name="idx_tasks_user_project",
    )
    await db.tasks.create_index(
        [("user_id", ASCENDING), ("status", ASCENDING)],
        name="idx_tasks_user_status",
    )
    await db.tasks.create_index(
        [("user_id", ASCENDING), ("due_date", ASCENDING)],
        name="idx_tasks_user_due_date",
    )


async def close_mongo_connection() -> None:
    """Close the active MongoDB client connection."""
    if mongo_manager.client is not None:
        await mongo_manager.client.close()
        mongo_manager.client = None
        mongo_manager.db = None


async def ping_database() -> bool:
    """Check whether the MongoDB connection responds to a ping command."""
    if mongo_manager.client is None:
        return False
    try:
        await mongo_manager.client.admin.command("ping")
        return True
    except Exception:
        return False


def get_database() -> AsyncDatabase:
    """FastAPI dependency returning the active AsyncDatabase instance."""
    if mongo_manager.db is None:
        raise RuntimeError("Database connection has not been initialized.")
    return mongo_manager.db
