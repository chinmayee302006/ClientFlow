from contextlib import AsyncExitStack, asynccontextmanager
import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.routing import Route

from app.core.config import get_settings
from app.core.database import close_mongo_connection, connect_to_mongo
from app.core.exceptions import AppError
from app.mcp.server import build_authenticated_mcp_asgi_app, create_mcp_server
from app.routers import auth, clients, dashboard, health, projects, tasks

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    """Build and configure the FastAPI application with REST APIs and Streamable HTTP MCP."""
    settings = get_settings()
    mcp_server = create_mcp_server()
    mcp_asgi_app = build_authenticated_mcp_asgi_app(mcp_server)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        """Manage startup and shutdown of MongoDB and the MCP Streamable HTTP session manager."""
        async with AsyncExitStack() as stack:
            await connect_to_mongo()
            stack.push_async_callback(close_mongo_connection)
            await stack.enter_async_context(mcp_server.session_manager.run())
            yield

    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        debug=False,
        docs_url=None if settings.is_production else "/docs",
        redoc_url=None if settings.is_production else "/redoc",
        openapi_url=None if settings.is_production else "/openapi.json",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["Mcp-Session-Id"],
    )

    @app.exception_handler(AppError)
    async def app_error_handler(_: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.message},
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled internal error: %s", type(exc).__name__)
        return JSONResponse(
            status_code=500,
            content={"detail": "An internal server error occurred."},
        )

    app.include_router(health.router)
    app.include_router(health.router, prefix="/api/v1")
    app.include_router(auth.router, prefix="/api/v1")
    app.include_router(clients.router, prefix="/api/v1")
    app.include_router(projects.router, prefix="/api/v1")
    app.include_router(tasks.router, prefix="/api/v1")
    app.include_router(dashboard.router, prefix="/api/v1")

    # Expose Streamable HTTP MCP endpoint without trailing-slash redirect issues.
    mcp_methods = ["GET", "POST", "DELETE", "OPTIONS"]
    app.router.routes.append(
        Route("/mcp", endpoint=mcp_asgi_app, methods=mcp_methods, include_in_schema=False)
    )
    app.router.routes.append(
        Route("/mcp/", endpoint=mcp_asgi_app, methods=mcp_methods, include_in_schema=False)
    )

    return app


app = create_app()
