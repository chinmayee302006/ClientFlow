from contextvars import ContextVar
import logging

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from app.core.database import get_database
from app.core.exceptions import AuthenticationError
from app.schemas.auth import UserResponse
from app.services import auth_service

logger = logging.getLogger(__name__)

_current_mcp_user: ContextVar[UserResponse | None] = ContextVar("current_mcp_user", default=None)


def get_current_mcp_user() -> UserResponse:
    """Return the authenticated ClientFlow user bound to the current MCP request."""
    user = _current_mcp_user.get()
    if user is None:
        raise AuthenticationError("Authenticated MCP user context is missing.")
    return user


def _extract_bearer_token(scope: Scope) -> str:
    """Extract Bearer token from ASGI HTTP headers without logging raw credentials."""
    headers = scope.get("headers") or []
    auth_value: str | None = None
    for name, value in headers:
        if name.lower() == b"authorization":
            auth_value = value.decode("latin-1").strip()
            break

    if not auth_value:
        raise AuthenticationError("Missing Authorization header.")

    scheme, _, token = auth_value.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        raise AuthenticationError("Authorization header must use Bearer scheme.")

    return token.strip()


class MCPBearerAuthASGIApp:
    """ASGI wrapper authenticating /mcp requests with per-user MCP Bearer tokens."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        # Allow CORS preflight requests to pass cleanly without credentials.
        if scope.get("method", "").upper() == "OPTIONS":
            await self.app(scope, receive, send)
            return

        try:
            raw_token = _extract_bearer_token(scope)
            db = get_database()
            user = await auth_service.resolve_user_by_mcp_token(db, raw_token)
        except AuthenticationError as exc:
            logger.warning("Rejected unauthenticated MCP request: %s", exc.message)
            response = JSONResponse(
                status_code=401,
                content={"detail": exc.message},
                headers={"WWW-Authenticate": "Bearer"},
            )
            await response(scope, receive, send)
            return
        except Exception:
            logger.exception("Unexpected error during MCP authentication.")
            response = JSONResponse(
                status_code=500,
                content={"detail": "MCP authentication service error."},
            )
            await response(scope, receive, send)
            return

        token_ctx = _current_mcp_user.set(user)
        try:
            await self.app(scope, receive, send)
        finally:
            _current_mcp_user.reset(token_ctx)
