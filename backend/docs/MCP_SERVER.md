# ClientFlow MCP Server Documentation

## Overview

ClientFlow exposes a **Model Context Protocol (MCP)** server built with the **Official Python MCP SDK** (`mcp`) and mounted inside the FastAPI backend. It enables external MCP clients (such as Claude) to create, read, update, and delete real ClientFlow records in MongoDB Atlas using the exact same business logic and tenant-isolation rules as the REST API.

> **Security & AI Separation:** ClientFlow contains **no** AI models, AI SDKs, or external AI API keys. It acts purely as a deterministic, authenticated MCP tool server.

---

## Endpoint & Transport

- **Endpoint Path:** `/mcp` (also accepts `/mcp/` without trailing-slash redirects)
  - Local URL: `http://127.0.0.1:8000/mcp`
  - Production URL (on Render): `https://<your-render-service>.onrender.com/mcp`
- **Transport Type:** **Streamable HTTP** (`stateless_http=True`)
  - Supports standard MCP Streamable HTTP requests (`POST`, `GET`, `DELETE`) without requiring sticky sessions across cloud instances.
- **DNS Rebinding Protection:** Enabled (`enable_dns_rebinding_protection=True`) using explicit `MCP_ALLOWED_HOSTS` and `MCP_ALLOWED_ORIGINS` allowlists (plus Render's `RENDER_EXTERNAL_HOSTNAME` when present).

---

## Authentication Method

The `/mcp` endpoint uses **per-user MCP Bearer Tokens**:

1. Every ClientFlow user receives an initial personal MCP Bearer token upon registration (`cf_mcp_...`), and can generate, rotate, or revoke it in the **MCP Settings** page (`/settings`) or via `POST /api/v1/auth/mcp-token` and `DELETE /api/v1/auth/mcp-token`.
2. MongoDB stores **only** the cryptographic SHA-256 hash (`mcp_token_hash`) — never the raw token.
3. Every HTTP request to `/mcp` must include:
   ```http
   Authorization: Bearer cf_mcp_<your_token>
   ```
4. `MCPBearerAuthASGIApp` validates the token via `auth_service.resolve_user_by_mcp_token`, binds the authenticated user into a request-scoped `ContextVar`, and rejects missing, invalid, rotated, or revoked tokens with `401 Unauthorized`.
5. Every record created through MCP is automatically tagged with:
   - `created_by: "claude_mcp"`
   - `creation_source: "mcp"`

---

## Available MCP Tools (16 Tools)

### Client Tools
| Tool Name | Arguments | Description |
| :--- | :--- | :--- |
| `create_client` | `name` (str, required), `email` (str?), `company` (str?), `phone` (str?), `status` (`"lead"` \| `"active"` \| `"inactive"`, default `"active"`), `notes` (str?) | Create a new client in the authenticated user's workspace. |
| `list_clients` | `search` (str?), `status` (`"lead"` \| `"active"` \| `"inactive"`?), `limit` (int, default `50`) | List or search clients owned by the user. |
| `get_client` | `client_id` (str, required) | Get details of a single client by ID. |
| `update_client` | `client_id` (str, required), `name`, `email`, `company`, `phone`, `status`, `notes` (all optional) | Update fields on an owned client. |
| `delete_client` | `client_id` (str, required) | Delete a client and cascade-delete its linked projects and tasks. |

### Project Tools
| Tool Name | Arguments | Description |
| :--- | :--- | :--- |
| `create_project` | `client_id` (str, required), `name` (str, required), `description` (str?), `status` (`"planning"` \| `"active"` \| `"on_hold"` \| `"completed"`, default `"planning"`), `budget` (float?), `currency` (str, default `"USD"`), `deadline` (ISO-8601 datetime?) | Create a project linked to an owned client. |
| `list_projects` | `status` (ProjectStatus?), `client_id` (str?), `limit` (int, default `50`) | List projects, optionally filtered by status or client. |
| `get_project` | `project_id` (str, required) | Get details of a single project by ID. |
| `update_project` | `project_id` (str, required), `client_id`, `name`, `description`, `status`, `budget`, `currency`, `deadline` (all optional) | Update fields on an owned project. |
| `delete_project` | `project_id` (str, required) | Delete a project and cascade-delete its linked tasks. |

### Task Tools
| Tool Name | Arguments | Description |
| :--- | :--- | :--- |
| `create_task` | `project_id` (str, required), `title` (str, required), `description` (str?), `status` (`"todo"` \| `"in_progress"` \| `"review"` \| `"done"`, default `"todo"`), `priority` (`"low"` \| `"medium"` \| `"high"`, default `"medium"`), `due_date` (ISO-8601 datetime?), `estimated_hours` (float?) | Create a task inside an owned project. |
| `list_tasks` | `status` (TaskStatus?), `priority` (TaskPriority?), `project_id` (str?), `client_id` (str?), `limit` (int, default `50`) | List tasks with optional status, priority, project, and client filters. |
| `get_task` | `task_id` (str, required) | Get details of a single task by ID. |
| `update_task` | `task_id` (str, required), `project_id`, `title`, `description`, `status`, `priority`, `due_date`, `estimated_hours` (all optional) | Update fields on an owned task. |
| `delete_task` | `task_id` (str, required) | Delete a task owned by the user. |

### Dashboard Tool
| Tool Name | Arguments | Description |
| :--- | :--- | :--- |
| `get_dashboard_summary` | `recent_limit` (int, default `5`) | Return `total_clients`, `total_projects`, `active_projects`, `pending_tasks`, `completed_tasks`, `recent_projects`, and `recent_tasks`. |

---

## Connecting Claude to the Remote MCP Server

1. **Generate an MCP Token in ClientFlow**:
   - Log in to the ClientFlow web app and open **MCP Settings** (`/settings`).
   - Click **Generate Token** (or **Rotate Token**), then copy the `cf_mcp_...` secret shown once.
2. **Add a Custom Connector in Claude**:
   - Open Claude's **Settings -> Connectors -> Add custom connector**.
   - **Name:** `ClientFlow`
   - **Remote MCP Server URL:** `https://<your-render-service>.onrender.com/mcp`
   - **Transport:** Streamable HTTP
   - **Authorization Header:** `Authorization: Bearer <your_cf_mcp_token>`
3. **Test All 16 MCP Tools in Claude**:
   - **Clients:** Ask Claude to *"Create a client named Northstar Studio (ops@northstar.dev), list clients matching Northstar, fetch its details, and update its notes."* (`create_client`, `list_clients`, `get_client`, `update_client`)
   - **Projects:** Ask Claude to *"Create an active project 'Q3 Rebrand' with a $6,500 budget under Northstar Studio, list active projects, view the project, and update its budget to $7,000."* (`create_project`, `list_projects`, `get_project`, `update_project`)
   - **Tasks:** Ask Claude to *"Create two tasks in 'Q3 Rebrand' (one high-priority 'Design System', one low-priority 'Kickoff Notes'), filter high-priority tasks, view 'Design System', and mark it 'in_progress'."* (`create_task`, `list_tasks`, `get_task`, `update_task`)
   - **Dashboard:** Ask Claude to *"Summarize my ClientFlow workspace."* (`get_dashboard_summary`)
   - **Deletes:** Create a temporary task/project/client and ask Claude to delete them (`delete_task`, `delete_project`, `delete_client`).
   - **Manual Sync Check:** Refresh ClientFlow in your browser to see Claude-created records marked with the **Claude MCP** badge and edit them manually.

---

## Rotating & Revoking MCP Tokens

- **Rotate Token:** In **MCP Settings** (`/settings`), click **Rotate Token** and confirm. The previous token stops authenticating immediately (`401 Unauthorized`). Update your Claude connector header with the newly displayed token.
- **Revoke Token:** Click **Revoke** and confirm. MongoDB removes `mcp_token_hash`, immediately disconnecting all MCP clients until you generate a new token.

---

## Testing the MCP Server Locally

1. **Run the automated test suite**:
   ```powershell
   cd c:\Users\Dell\clientflow\backend
   .\.venv\Scripts\python.exe -m pytest -v
   ```
2. **Start the local FastAPI + MCP server**:
   ```powershell
   cd c:\Users\Dell\clientflow\backend
   .\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
   ```
3. **Verify unauthenticated rejection**:
   ```powershell
   curl.exe -i -X POST http://127.0.0.1:8000/mcp -H "Content-Type: application/json" -d "{}"
   # Expected: HTTP 401 Unauthorized
   ```
