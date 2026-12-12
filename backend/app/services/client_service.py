from datetime import datetime, timezone
import re

from pymongo import DESCENDING
from pymongo.asynchronous.database import AsyncDatabase

from app.core.exceptions import NotFoundError
from app.schemas.client import ClientCreate, ClientResponse, ClientStatus, ClientUpdate
from app.schemas.common import CreatedBy, DeleteResponse
from app.services.common import parse_object_id, resolve_creation_source


def _serialize_client(doc: dict) -> ClientResponse:
    return ClientResponse(
        id=str(doc["_id"]),
        user_id=str(doc["user_id"]),
        name=doc["name"],
        email=doc.get("email"),
        company=doc.get("company"),
        phone=doc.get("phone"),
        status=doc["status"],
        notes=doc.get("notes"),
        created_by=doc.get("created_by", "user"),
        creation_source=doc.get("creation_source", "manual"),
        created_at=doc["created_at"],
        updated_at=doc["updated_at"],
    )


async def create_client(
    db: AsyncDatabase,
    user_id: str,
    payload: ClientCreate,
    created_by: CreatedBy = "user",
) -> ClientResponse:
    """Create a new client scoped to the owning user."""
    user_oid = parse_object_id(user_id, "user ID")
    now = datetime.now(timezone.utc)

    doc = {
        "user_id": user_oid,
        "name": payload.name,
        "email": payload.email.strip().lower() if payload.email else None,
        "company": payload.company,
        "phone": payload.phone,
        "status": payload.status,
        "notes": payload.notes,
        "created_by": created_by,
        "creation_source": resolve_creation_source(created_by),
        "created_at": now,
        "updated_at": now,
    }
    result = await db.clients.insert_one(doc)
    doc["_id"] = result.inserted_id
    return _serialize_client(doc)


async def list_clients(
    db: AsyncDatabase,
    user_id: str,
    search: str | None = None,
    status: ClientStatus | None = None,
    limit: int = 100,
) -> list[ClientResponse]:
    """List clients belonging to the user, with optional search and status filters."""
    user_oid = parse_object_id(user_id, "user ID")
    query: dict = {"user_id": user_oid}

    if status is not None:
        query["status"] = status

    if search and search.strip():
        escaped = re.escape(search.strip())
        regex = {"$regex": escaped, "$options": "i"}
        query["$or"] = [
            {"name": regex},
            {"email": regex},
            {"company": regex},
        ]

    cursor = db.clients.find(query).sort("created_at", DESCENDING).limit(limit)
    docs = await cursor.to_list(length=limit)
    return [_serialize_client(doc) for doc in docs]


async def get_client(db: AsyncDatabase, user_id: str, client_id: str) -> ClientResponse:
    """Retrieve a single client by ID, enforcing user ownership."""
    user_oid = parse_object_id(user_id, "user ID")
    client_oid = parse_object_id(client_id, "client ID")

    doc = await db.clients.find_one({"_id": client_oid, "user_id": user_oid})
    if not doc:
        raise NotFoundError("Client not found.")
    return _serialize_client(doc)


async def update_client(
    db: AsyncDatabase,
    user_id: str,
    client_id: str,
    payload: ClientUpdate,
) -> ClientResponse:
    """Update an existing client owned by the user."""
    user_oid = parse_object_id(user_id, "user ID")
    client_oid = parse_object_id(client_id, "client ID")

    updates = payload.model_dump(exclude_unset=True)
    if "email" in updates and updates["email"] is not None:
        updates["email"] = updates["email"].strip().lower()

    if not updates:
        return await get_client(db, user_id, client_id)

    updates["updated_at"] = datetime.now(timezone.utc)
    updated = await db.clients.find_one_and_update(
        {"_id": client_oid, "user_id": user_oid},
        {"$set": updates},
        return_document=True,
    )
    if not updated:
        raise NotFoundError("Client not found.")
    return _serialize_client(updated)


async def delete_client(db: AsyncDatabase, user_id: str, client_id: str) -> DeleteResponse:
    """Delete a client and cascade-delete its projects and tasks for the user."""
    user_oid = parse_object_id(user_id, "user ID")
    client_oid = parse_object_id(client_id, "client ID")

    deleted = await db.clients.find_one_and_delete({"_id": client_oid, "user_id": user_oid})
    if not deleted:
        raise NotFoundError("Client not found.")

    await db.tasks.delete_many({"user_id": user_oid, "client_id": client_oid})
    await db.projects.delete_many({"user_id": user_oid, "client_id": client_oid})

    return DeleteResponse(
        id=client_id,
        message="Client and linked projects/tasks deleted successfully.",
    )
