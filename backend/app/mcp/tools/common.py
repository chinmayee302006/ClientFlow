from collections.abc import Awaitable, Callable
from typing import TypeVar

from mcp.server.fastmcp.exceptions import ToolError
from pydantic import ValidationError as PydanticValidationError

from app.core.exceptions import AppError

T = TypeVar("T")


async def run_mcp_operation(operation: Callable[[], Awaitable[T]]) -> T:
    """Execute an async service operation and translate domain/validation errors into ToolError."""
    try:
        return await operation()
    except AppError as exc:
        raise ToolError(exc.message) from exc
    except PydanticValidationError as exc:
        first_error = exc.errors()[0] if exc.errors() else None
        msg = first_error.get("msg", "Invalid input.") if first_error else "Invalid input."
        raise ToolError(f"Validation error: {msg}") from exc
    except ValueError as exc:
        raise ToolError(f"Validation error: {exc}") from exc
