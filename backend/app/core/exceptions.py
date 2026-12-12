class AppError(Exception):
    """Base domain exception shared by REST API and MCP service layers."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class AuthenticationError(AppError):
    """Raised when credentials or tokens are missing, invalid, or expired."""

    def __init__(self, message: str = "Invalid authentication credentials.") -> None:
        super().__init__(message=message, status_code=401)


class ConflictError(AppError):
    """Raised when attempting to create a duplicate unique resource."""

    def __init__(self, message: str = "Resource already exists.") -> None:
        super().__init__(message=message, status_code=409)


class NotFoundError(AppError):
    """Raised when a requested resource does not exist or is not owned by user."""

    def __init__(self, message: str = "Resource not found.") -> None:
        super().__init__(message=message, status_code=404)


class ValidationError(AppError):
    """Raised when domain-level input validation fails."""

    def __init__(self, message: str = "Invalid request data.") -> None:
        super().__init__(message=message, status_code=422)
