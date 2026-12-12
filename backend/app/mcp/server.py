from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.server import StreamableHTTPASGIApp
from mcp.server.transport_security import TransportSecuritySettings

from app.core.config import get_settings
from app.mcp.auth import MCPBearerAuthASGIApp
from app.mcp.tools.clients import register_client_tools
from app.mcp.tools.dashboard import register_dashboard_tools
from app.mcp.tools.projects import register_project_tools
from app.mcp.tools.tasks import register_task_tools


def create_mcp_server() -> FastMCP:
    """Create and configure the ClientFlow FastMCP server for Streamable HTTP."""
    settings = get_settings()
    transport_security = TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=settings.mcp_allowed_hosts_list,
        allowed_origins=settings.mcp_allowed_origins_list,
    )

    mcp = FastMCP(
        name="ClientFlow",
        instructions=(
            "Manage clients, projects, tasks, and workspace summaries in ClientFlow. "
            "All operations are strictly scoped to the authenticated user."
        ),
        host="0.0.0.0",
        streamable_http_path="/mcp",
        stateless_http=True,
        transport_security=transport_security,
    )

    register_client_tools(mcp)
    register_project_tools(mcp)
    register_task_tools(mcp)
    register_dashboard_tools(mcp)

    # Initialize the underlying StreamableHTTPSessionManager so lifespan can run it.
    mcp.streamable_http_app()
    return mcp


def build_authenticated_mcp_asgi_app(mcp: FastMCP) -> MCPBearerAuthASGIApp:
    """Wrap the MCP Streamable HTTP ASGI handler with Bearer token authentication."""
    streamable_http_handler = StreamableHTTPASGIApp(mcp.session_manager)
    return MCPBearerAuthASGIApp(streamable_http_handler)
