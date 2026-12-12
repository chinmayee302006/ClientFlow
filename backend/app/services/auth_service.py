from datetime import datetime, timezone

from bson import ObjectId
from bson.errors import InvalidId
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

from app.core.exceptions import AuthenticationError, ConflictError, NotFoundError
from app.core.security import (
    create_access_token,
    generate_mcp_token,
    hash_mcp_token,
    hash_password,
    verify_mcp_token_hash,
    verify_password,
)
from app.schemas.auth import (
    AuthTokenResponse,
    MCPTokenResponse,
    MCPTokenStatusResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)


def _serialize_user(doc: dict) -> UserResponse:
    return UserResponse(
        id=str(doc["_id"]),
        name=doc["name"],
        email=doc["email"],
        company_name=doc.get("company_name"),
        has_mcp_token=bool(doc.get("mcp_token_hash")),
        mcp_token_last4=doc.get("mcp_token_last4"),
        mcp_token_created_at=doc.get("mcp_token_created_at"),
        created_at=doc["created_at"],
        updated_at=doc["updated_at"],
    )


def _parse_object_id(raw_id: str) -> ObjectId:
    try:
        return ObjectId(raw_id)
    except (InvalidId, TypeError) as exc:
        raise AuthenticationError("Invalid user identifier.") from exc


async def register_user(db: AsyncDatabase, payload: UserRegisterRequest) -> AuthTokenResponse:
    """Create a new user account with a hashed password and an initial hashed MCP token."""
    normalized_email = payload.email.strip().lower()
    now = datetime.now(timezone.utc)
    raw_mcp_token, mcp_token_hash, mcp_last4 = generate_mcp_token()

    user_doc = {
        "name": payload.name,
        "email": normalized_email,
        "password_hash": hash_password(payload.password),
        "company_name": payload.company_name,
        "mcp_token_hash": mcp_token_hash,
        "mcp_token_last4": mcp_last4,
        "mcp_token_created_at": now,
        "created_at": now,
        "updated_at": now,
    }

    try:
        result = await db.users.insert_one(user_doc)
    except DuplicateKeyError as exc:
        raise ConflictError("An account with this email already exists.") from exc

    user_doc["_id"] = result.inserted_id
    access_token, expires_in = create_access_token(
        user_id=str(result.inserted_id),
        email=normalized_email,
    )
    return AuthTokenResponse(
        access_token=access_token,
        expires_in=expires_in,
        user=_serialize_user(user_doc),
        mcp_token=raw_mcp_token,
    )


async def authenticate_user(db: AsyncDatabase, payload: UserLoginRequest) -> AuthTokenResponse:
    """Authenticate an existing user by email and password and issue a JWT."""
    normalized_email = payload.email.strip().lower()
    user_doc = await db.users.find_one({"email": normalized_email})
    if not user_doc or not verify_password(payload.password, user_doc["password_hash"]):
        raise AuthenticationError("Invalid email or password.")

    access_token, expires_in = create_access_token(
        user_id=str(user_doc["_id"]),
        email=user_doc["email"],
    )
    return AuthTokenResponse(
        access_token=access_token,
        expires_in=expires_in,
        user=_serialize_user(user_doc),
    )


async def get_user_by_id(db: AsyncDatabase, user_id: str) -> UserResponse:
    """Retrieve a user profile by string ObjectId."""
    oid = _parse_object_id(user_id)
    user_doc = await db.users.find_one({"_id": oid})
    if not user_doc:
        raise NotFoundError("User account not found.")
    return _serialize_user(user_doc)


async def rotate_mcp_token(db: AsyncDatabase, user_id: str) -> MCPTokenResponse:
    """Generate a new personal MCP Bearer token, storing only its SHA-256 hash."""
    oid = _parse_object_id(user_id)
    now = datetime.now(timezone.utc)
    raw_token, token_hash, last4 = generate_mcp_token()

    updated = await db.users.find_one_and_update(
        {"_id": oid},
        {
            "$set": {
                "mcp_token_hash": token_hash,
                "mcp_token_last4": last4,
                "mcp_token_created_at": now,
                "updated_at": now,
            }
        },
        return_document=True,
    )
    if not updated:
        raise NotFoundError("User account not found.")

    return MCPTokenResponse(
        mcp_token=raw_token,
        mcp_token_last4=last4,
        created_at=now,
        message="Copy this MCP token now. For security, it will not be shown again.",
    )


async def revoke_mcp_token(db: AsyncDatabase, user_id: str) -> MCPTokenStatusResponse:
    """Revoke the user's current MCP Bearer token."""
    oid = _parse_object_id(user_id)
    now = datetime.now(timezone.utc)
    updated = await db.users.find_one_and_update(
        {"_id": oid},
        {
            "$unset": {
                "mcp_token_hash": "",
                "mcp_token_last4": "",
                "mcp_token_created_at": "",
            },
            "$set": {"updated_at": now},
        },
        return_document=True,
    )
    if not updated:
        raise NotFoundError("User account not found.")

    return MCPTokenStatusResponse(
        has_mcp_token=False,
        message="MCP Bearer token revoked. Existing Claude connections using it will no longer authenticate.",
    )


async def resolve_user_by_mcp_token(db: AsyncDatabase, raw_token: str) -> UserResponse:
    """Resolve an MCP Bearer token to its owning user via SHA-256 hash lookup."""
    cleaned = raw_token.strip()
    if not cleaned:
        raise AuthenticationError("Missing MCP Bearer token.")

    token_hash = hash_mcp_token(cleaned)
    user_doc = await db.users.find_one({"mcp_token_hash": token_hash})
    if not user_doc or not user_doc.get("mcp_token_hash"):
        raise AuthenticationError("Invalid or revoked MCP Bearer token.")

    if not verify_mcp_token_hash(cleaned, user_doc["mcp_token_hash"]):
        raise AuthenticationError("Invalid or revoked MCP Bearer token.")

    return _serialize_user(user_doc)
