from datetime import datetime, timezone

from bson import ObjectId
from pymongo import DESCENDING
from pymongo.asynchronous.database import AsyncDatabase

from app.core.exceptions import NotFoundError
from app.schemas.common import CreatedBy, DeleteResponse
from app.schemas.project import ProjectCreate, ProjectResponse, ProjectStatus, ProjectUpdate
from app.services.common import parse_object_id, resolve_creation_source


def _serialize_project(doc: dict, client_name: str | None = None) -> ProjectResponse:
    return ProjectResponse(
        id=str(doc["_id"]),
        user_id=str(doc["user_id"]),
        client_id=str(doc["client_id"]),
        client_name=client_name,
        name=doc["name"],
        description=doc.get("description"),
        status=doc["status"],
        budget=doc.get("budget"),
        currency=doc.get("currency", "USD"),
        deadline=doc.get("deadline"),
        created_by=doc.get("created_by", "user"),
        creation_source=doc.get("creation_source", "manual"),
        created_at=doc["created_at"],
        updated_at=doc["updated_at"],
    )


async def _verify_owned_client(db: AsyncDatabase, user_oid: ObjectId, client_id: str) -> dict:
    client_oid = parse_object_id(client_id, "client ID")
    client_doc = await db.clients.find_one(
        {"_id": client_oid, "user_id": user_oid},
        {"name": 1},
    )
    if not client_doc:
        raise NotFoundError("Referenced client not found.")
    return client_doc


async def _get_client_name_map(
    db: AsyncDatabase,
    user_oid: ObjectId,
    client_oids: list[ObjectId],
) -> dict[ObjectId, str]:
    if not client_oids:
        return {}
    unique_oids = list(set(client_oids))
    cursor = db.clients.find(
        {"_id": {"$in": unique_oids}, "user_id": user_oid},
        {"name": 1},
    )
    docs = await cursor.to_list(length=len(unique_oids))
    return {doc["_id"]: doc["name"] for doc in docs}


async def create_project(
    db: AsyncDatabase,
    user_id: str,
    payload: ProjectCreate,
    created_by: CreatedBy = "user",
) -> ProjectResponse:
    """Create a new project after verifying the linked client belongs to the user."""
    user_oid = parse_object_id(user_id, "user ID")
    client_doc = await _verify_owned_client(db, user_oid, payload.client_id)
    now = datetime.now(timezone.utc)

    doc = {
        "user_id": user_oid,
        "client_id": client_doc["_id"],
        "name": payload.name,
        "description": payload.description,
        "status": payload.status,
        "budget": payload.budget,
        "currency": payload.currency,
        "deadline": payload.deadline,
        "created_by": created_by,
        "creation_source": resolve_creation_source(created_by),
        "created_at": now,
        "updated_at": now,
    }
    result = await db.projects.insert_one(doc)
    doc["_id"] = result.inserted_id
    return _serialize_project(doc, client_name=client_doc["name"])


async def list_projects(
    db: AsyncDatabase,
    user_id: str,
    status: ProjectStatus | None = None,
    client_id: str | None = None,
    limit: int = 100,
) -> list[ProjectResponse]:
    """List projects belonging to the user, optionally filtered by status or client."""
    user_oid = parse_object_id(user_id, "user ID")
    query: dict = {"user_id": user_oid}

    if status is not None:
        query["status"] = status
    if client_id is not None:
        query["client_id"] = parse_object_id(client_id, "client ID")

    cursor = db.projects.find(query).sort("created_at", DESCENDING).limit(limit)
    docs = await cursor.to_list(length=limit)
    client_names = await _get_client_name_map(
        db,
        user_oid,
        [doc["client_id"] for doc in docs],
    )
    return [_serialize_project(doc, client_name=client_names.get(doc["client_id"])) for doc in docs]


async def get_project(db: AsyncDatabase, user_id: str, project_id: str) -> ProjectResponse:
    """Retrieve a single project by ID, enforcing user ownership."""
    user_oid = parse_object_id(user_id, "user ID")
    project_oid = parse_object_id(project_id, "project ID")

    doc = await db.projects.find_one({"_id": project_oid, "user_id": user_oid})
    if not doc:
        raise NotFoundError("Project not found.")

    client_names = await _get_client_name_map(db, user_oid, [doc["client_id"]])
    return _serialize_project(doc, client_name=client_names.get(doc["client_id"]))


async def update_project(
    db: AsyncDatabase,
    user_id: str,
    project_id: str,
    payload: ProjectUpdate,
) -> ProjectResponse:
    """Update a project owned by the user, re-validating client ownership if changed."""
    user_oid = parse_object_id(user_id, "user ID")
    project_oid = parse_object_id(project_id, "project ID")

    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        return await get_project(db, user_id, project_id)

    if "client_id" in updates:
        if updates["client_id"] is None:
            raise NotFoundError("Referenced client not found.")
        client_doc = await _verify_owned_client(db, user_oid, updates["client_id"])
        updates["client_id"] = client_doc["_id"]

    updates["updated_at"] = datetime.now(timezone.utc)
    updated = await db.projects.find_one_and_update(
        {"_id": project_oid, "user_id": user_oid},
        {"$set": updates},
        return_document=True,
    )
    if not updated:
        raise NotFoundError("Project not found.")

    # If client_id changed on the project, keep denormalized client_id on tasks synchronized.
    if "client_id" in updates:
        await db.tasks.update_many(
            {"user_id": user_oid, "project_id": project_oid},
            {"$set": {"client_id": updates["client_id"], "updated_at": updates["updated_at"]}},
        )

    client_names = await _get_client_name_map(db, user_oid, [updated["client_id"]])
    return _serialize_project(updated, client_name=client_names.get(updated["client_id"]))


async def delete_project(db: AsyncDatabase, user_id: str, project_id: str) -> DeleteResponse:
    """Delete a project and cascade-delete its tasks for the user."""
    user_oid = parse_object_id(user_id, "user ID")
    project_oid = parse_object_id(project_id, "project ID")

    deleted = await db.projects.find_one_and_delete({"_id": project_oid, "user_id": user_oid})
    if not deleted:
        raise NotFoundError("Project not found.")

    await db.tasks.delete_many({"user_id": user_oid, "project_id": project_oid})

    return DeleteResponse(
        id=project_id,
        message="Project and linked tasks deleted successfully.",
    )
