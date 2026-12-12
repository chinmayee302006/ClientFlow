from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pymongo.asynchronous.database import AsyncDatabase

from app.core.database import get_database
from app.core.exceptions import AuthenticationError, NotFoundError
from app.core.security import decode_access_token
from app.schemas.auth import UserResponse
from app.services import auth_service

bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncDatabase = Depends(get_database),
) -> UserResponse:
    """Authenticate an incoming REST request using a Bearer JWT access token."""
    if credentials is None or credentials.scheme.lower() != "bearer" or not credentials.credentials:
        raise AuthenticationError("Missing Bearer access token.")

    payload = decode_access_token(credentials.credentials)
    user_id = payload.get("sub")
    if not user_id:
        raise AuthenticationError("Token subject is missing.")

    try:
        return await auth_service.get_user_by_id(db, user_id)
    except NotFoundError as exc:
        raise AuthenticationError("User account no longer exists.") from exc
