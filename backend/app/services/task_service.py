from datetime import datetime, timezone

from bson import ObjectId
from pymongo import DESCENDING
from pymongo.asynchronous.database import AsyncDatabase

from app.core.exceptions import NotFoundError
from app.schemas.common import CreatedBy, DeleteResponse
from app.schemas.task import TaskCreate, TaskPriority, TaskResponse, TaskStatus, TaskUpdate
from app.services.common import parse_object_id, resolve_creation_source


def _serialize_task(doc: dict, project_name: str | None = None) -> TaskResponse:
    return TaskResponse(
        id=str(doc["_id"]),
        user_id=str(doc["user_id"]),
        project_id=str(doc["project_id"]),
        project_name=project_name,
        client_id=str(doc["client_id"]),
        title=doc["title"],
        description=doc.get("description"),
        status=doc["status"],
        priority=doc["priority"],
        due_date=doc.get("due_date"),
        estimated_hours=doc.get("estimated_hours"),
        created_by=doc.get("created_by", "user"),
        creation_source=doc.get("creation_source", "manual"),
        created_at=doc["created_at"],
        updated_at=doc["updated_at"],
    )


async def _verify_owned_project(db: AsyncDatabase, user_oid: ObjectId, project_id: str) -> dict:
    project_oid = parse_object_id(project_id, "project ID")
    project_doc = await db.projects.find_one(
        {"_id": project_oid, "user_id": user_oid},
        {"name": 1, "client_id": 1},
    )
    if not project_doc:
        raise NotFoundError("Referenced project not found.")
    return project_doc


async def _get_project_name_map(
    db: AsyncDatabase,
    user_oid: ObjectId,
    project_oids: list[ObjectId],
) -> dict[ObjectId, str]:
    if not project_oids:
        return {}
    unique_oids = list(set(project_oids))
    cursor = db.projects.find(
        {"_id": {"$in": unique_oids}, "user_id": user_oid},
        {"name": 1},
    )
    docs = await cursor.to_list(length=len(unique_oids))
    return {doc["_id"]: doc["name"] for doc in docs}


async def create_task(
    db: AsyncDatabase,
    user_id: str,
    payload: TaskCreate,
    created_by: CreatedBy = "user",
) -> TaskResponse:
    """Create a task after verifying the linked project belongs to the user."""
    user_oid = parse_object_id(user_id, "user ID")
    project_doc = await _verify_owned_project(db, user_oid, payload.project_id)
    now = datetime.now(timezone.utc)

    doc = {
        "user_id": user_oid,
        "project_id": project_doc["_id"],
        "client_id": project_doc["client_id"],
        "title": payload.title,
        "description": payload.description,
        "status": payload.status,
        "priority": payload.priority,
        "due_date": payload.due_date,
        "estimated_hours": payload.estimated_hours,
        "created_by": created_by,
        "creation_source": resolve_creation_source(created_by),
        "created_at": now,
        "updated_at": now,
    }
    result = await db.tasks.insert_one(doc)
    doc["_id"] = result.inserted_id
    return _serialize_task(doc, project_name=project_doc["name"])


async def list_tasks(
    db: AsyncDatabase,
    user_id: str,
    status: TaskStatus | None = None,
    priority: TaskPriority | None = None,
    project_id: str | None = None,
    client_id: str | None = None,
    limit: int = 100,
) -> list[TaskResponse]:
    """List tasks belonging to the user, with optional status, priority, project, and client filters."""
    user_oid = parse_object_id(user_id, "user ID")
    query: dict = {"user_id": user_oid}

    if status is not None:
        query["status"] = status
    if priority is not None:
        query["priority"] = priority
    if project_id is not None:
        query["project_id"] = parse_object_id(project_id, "project ID")
    if client_id is not None:
        query["client_id"] = parse_object_id(client_id, "client ID")

    cursor = db.tasks.find(query).sort("created_at", DESCENDING).limit(limit)
    docs = await cursor.to_list(length=limit)
    project_names = await _get_project_name_map(
        db,
        user_oid,
        [doc["project_id"] for doc in docs],
    )
    return [_serialize_task(doc, project_name=project_names.get(doc["project_id"])) for doc in docs]


async def get_task(db: AsyncDatabase, user_id: str, task_id: str) -> TaskResponse:
    """Retrieve a single task by ID, enforcing user ownership."""
    user_oid = parse_object_id(user_id, "user ID")
    task_oid = parse_object_id(task_id, "task ID")

    doc = await db.tasks.find_one({"_id": task_oid, "user_id": user_oid})
    if not doc:
        raise NotFoundError("Task not found.")

    project_names = await _get_project_name_map(db, user_oid, [doc["project_id"]])
    return _serialize_task(doc, project_name=project_names.get(doc["project_id"]))


async def update_task(
    db: AsyncDatabase,
    user_id: str,
    task_id: str,
    payload: TaskUpdate,
) -> TaskResponse:
    """Update a task owned by the user, re-validating project ownership if moved."""
    user_oid = parse_object_id(user_id, "user ID")
    task_oid = parse_object_id(task_id, "task ID")

    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        return await get_task(db, user_id, task_id)

    if "project_id" in updates:
        if updates["project_id"] is None:
            raise NotFoundError("Referenced project not found.")
        project_doc = await _verify_owned_project(db, user_oid, updates["project_id"])
        updates["project_id"] = project_doc["_id"]
        updates["client_id"] = project_doc["client_id"]

    updates["updated_at"] = datetime.now(timezone.utc)
    updated = await db.tasks.find_one_and_update(
        {"_id": task_oid, "user_id": user_oid},
        {"$set": updates},
        return_document=True,
    )
    if not updated:
        raise NotFoundError("Task not found.")

    project_names = await _get_project_name_map(db, user_oid, [updated["project_id"]])
    return _serialize_task(updated, project_name=project_names.get(updated["project_id"]))


async def delete_task(db: AsyncDatabase, user_id: str, task_id: str) -> DeleteResponse:
    """Delete a task owned by the user."""
    user_oid = parse_object_id(user_id, "user ID")
    task_oid = parse_object_id(task_id, "task ID")

    deleted = await db.tasks.find_one_and_delete({"_id": task_oid, "user_id": user_oid})
    if not deleted:
        raise NotFoundError("Task not found.")

    return DeleteResponse(
        id=task_id,
        message="Task deleted successfully.",
    )
