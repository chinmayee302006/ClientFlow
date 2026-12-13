# ClientFlow

ClientFlow is a client, project, and task management platform for freelancers, consultants, and small businesses, featuring an integrated **Streamable HTTP MCP server** so Claude can create and manage real workspace data alongside manual web UI editing.

> **Zero-AI-Key Architecture:** ClientFlow contains **no** AI models, AI SDKs, or external AI API keys. Claude runs externally and communicates with ClientFlow exclusively through the authenticated MCP server.


## Project Overview

ClientFlow is a full-stack SaaS platform designed to simplify client, project, and task management. It combines a React-based web application with a FastAPI backend and MongoDB database.

Its key highlight is an integrated MCP server that allows external AI clients to securely interact with workspace data through 16 available tools.

The platform supports secure authentication, CRUD operations, user-level data isolation, and cloud deployment.

## Tech Stack

- **Frontend:** React.js + Vite + Tailwind CSS + React Router + Axios (`frontend/`)
- **Backend:** Python + FastAPI + PyMongo Async (`AsyncMongoClient`) (`backend/`)
- **MCP Server:** Official Python MCP SDK (`mcp`) using **Streamable HTTP** mounted at `/mcp`
- **Database:** MongoDB / MongoDB Atlas
- **Hosting:** Vercel (Frontend), Render (Backend + MCP), GitHub (VCS)


## Key Features

- User registration and secure JWT-based authentication.
- Dashboard with client, project, and task summaries.
- Client management with create, read, update, and delete operations.
- Project management with client associations.
- Task management with status and priority tracking.
- MongoDB database integration with user-level data isolation.
- MCP integration using Streamable HTTP.
- 16 MCP tools for managing workspace data.
- Secure MCP authentication using bearer tokens.
- Responsive React frontend.
  

## Local Development

### 1. Backend & MCP Server
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```
- Health check: `http://localhost:8000/api/v1/health`
- MCP endpoint: `http://localhost:8000/mcp`

### 2. Frontend
```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```
- Web app: `http://localhost:5173`

---

## Testing

- **Backend tests (Auth, CRUD, Dashboard, Isolation, Streamable HTTP MCP):**
  ```powershell
  cd backend
  .\.venv\Scripts\python.exe -m pytest -v
  ```
- **Frontend tests & production build:**
  ```powershell
  cd frontend
  npm test
  npm run build
  ```

---

## Documentation

- **Production Deployment Guide:** [DEPLOYMENT.md](DEPLOYMENT.md)
- **MCP Server Reference & Remote Connector Guide:** [backend/docs/MCP_SERVER.md](backend/docs/MCP_SERVER.md)

  ## Live Demo

- Frontend: https://clientflow-frontend-fawn.vercel.app
- Backend API: https://clientflow-backend-fc9k.onrender.com
- MCP Endpoint: https://clientflow-backend-fc9k.onrender.com/mcp
