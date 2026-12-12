# ClientFlow Production Deployment Guide

This guide walks through deploying **ClientFlow** to production using **MongoDB Atlas** (database), **Render** (FastAPI + Streamable HTTP MCP server), and **Vercel** (React + Vite frontend), then connecting **Claude** via a remote MCP custom connector.

> **Important:** Do not commit `.env` files or real credentials to GitHub. Only `.env.example` files belong in version control.

---

## Values You Must Provide Manually

Before starting, keep a scratch note for the values you will create during setup:

| Value | Where You Get It | Where You Set It |
| :--- | :--- | :--- |
| `<ATLAS_MONGODB_URI>` | MongoDB Atlas Connect dialog (`mongodb+srv://...`) | Render env var `MONGODB_URI` |
| `<JWT_SECRET_KEY>` | Render auto-generates or `openssl rand -hex 32` (>= 32 chars) | Render env var `JWT_SECRET_KEY` |
| `<RENDER_SERVICE_URL>` | Render dashboard after backend deploy (e.g., `https://clientflow-api-xxxx.onrender.com`) | Vercel env vars (`VITE_API_BASE_URL`, `VITE_MCP_URL`) & Claude connector URL |
| `<RENDER_HOSTNAME>` | Domain only, without `https://` (e.g., `clientflow-api-xxxx.onrender.com`) | Render env var `MCP_ALLOWED_HOSTS` |
| `<VERCEL_APP_URL>` | Vercel dashboard after frontend deploy (e.g., `https://clientflow-xxxx.vercel.app`) | Render env vars (`CORS_ORIGINS`, `MCP_ALLOWED_ORIGINS`) |
| `<PERSONAL_MCP_TOKEN>` | Generated inside ClientFlow **MCP Settings** page (`cf_mcp_...`) | Claude custom connector Authorization header |

---

## 1. Create a MongoDB Atlas Database

1. Sign in to [MongoDB Atlas](https://www.mongodb.com/cloud/atlas) and create a project (e.g., `ClientFlow`).
2. Click **Build a Database** -> select **M0 Free** (or your preferred tier), choose a cloud region close to your Render region (e.g., `Oregon` / `us-west-2` or `Virginia` / `us-east-1`), and name the cluster `clientflow-cluster`.
3. Under **Database Access**, create a dedicated database user (e.g., `clientflow_app`) with a strong auto-generated password (**SCRAM** authentication). Grant **Read and write to any database** (or restrict to the `clientflow` database).
4. Click **Connect** -> **Drivers** -> **Python**, and copy the SRV connection string:
   ```text
   mongodb+srv://<username>:<password>@<cluster-hostname>/?retryWrites=true&w=majority&appName=clientflow-cluster
   ```
   Replace `<username>` and `<password>` (URL-encode special characters if any). This is your `<ATLAS_MONGODB_URI>`.
   - Note: ClientFlow initializes all required indexes automatically on FastAPI startup via `ensure_indexes()` in `backend/app/core/database.py`.

---

## 2. Configure Database Network Access Safely

1. In MongoDB Atlas, go to **Security -> Network Access**.
2. **Preferred (Paid Render plan with static outbound IPs):** Copy your Render service's static outbound IP addresses from the Render dashboard (**Connect -> Outbound**) and add each IP individually.
3. **Free Render tier (dynamic outbound IPs):** Render's free web services do not provide fixed outbound IPs. Add `0.0.0.0/0` temporarily for evaluation while relying on:
   - Strong random SCRAM credentials (`clientflow_app`),
   - Mandatory TLS encryption (`mongodb+srv://` verified with `certifi`), and
   - Strictly tenant-scoped database queries (`user_id` enforced on every collection).

---

## 3. Deploy FastAPI + MCP Backend to Render

1. Push the `clientflow` repository to **GitHub** (verify `git status` shows no `.env`, `.venv`, or `node_modules`).
2. Sign in to [Render](https://render.com) and either:
   - **Option A (Recommended — Blueprint):** Click **New -> Blueprint**, select your GitHub repo, and Render will automatically read `/render.yaml`.
   - **Option B (Manual Web Service):** Click **New -> Web Service**, select your GitHub repo, and configure:
     - **Root Directory:** `backend`
     - **Runtime:** `Python 3` (`PYTHON_VERSION=3.11.11`)
     - **Build Command:** `pip install -r requirements.txt`
     - **Start Command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
     - **Health Check Path:** `/api/v1/health`

---

## 4. Set Initial Render Environment Variables

In your Render service's **Environment** tab, configure:

| Key | Value |
| :--- | :--- |
| `APP_NAME` | `ClientFlow API` |
| `APP_ENV` | `production` |
| `PYTHON_VERSION` | `3.11.11` |
| `MONGODB_URI` | `<ATLAS_MONGODB_URI>` *(manual secret)* |
| `MONGODB_DB_NAME` | `clientflow` |
| `JWT_SECRET_KEY` | Strong random 32+ char string *(manual or Render generated secret)* |
| `JWT_ALGORITHM` | `HS256` |
| `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` | `1440` |
| `CORS_ORIGINS` | `http://localhost:5173` *(update in Step 7 once Vercel URL is known)* |
| `MCP_ALLOWED_HOSTS` | `<RENDER_HOSTNAME>` *(update in Step 7 once Render URL is assigned)* |
| `MCP_ALLOWED_ORIGINS` | `https://claude.ai` *(update in Step 7 with Vercel URL too)* |

Wait for Render to deploy and verify `https://<RENDER_HOSTNAME>/api/v1/health` returns:
```json
{"status":"ok","database":"connected"}
```

---

## 5. Deploy React Frontend to Vercel

1. Sign in to [Vercel](https://vercel.com) and click **Add New -> Project**.
2. Import the same GitHub repository.
3. Configure project settings:
   - **Framework Preset:** `Vite`
   - **Root Directory:** `frontend`
   - **Build Command:** `npm run build`
   - **Output Directory:** `dist`
   - SPA route rewrites are already configured in `frontend/vercel.json`.

---

## 6. Set Vercel Environment Variables

Before clicking **Deploy** (or in **Project Settings -> Environment Variables**), set:

| Key | Value |
| :--- | :--- |
| `VITE_API_BASE_URL` | `https://<RENDER_HOSTNAME>/api/v1` |
| `VITE_MCP_URL` | `https://<RENDER_HOSTNAME>/mcp` |

Deploy (or redeploy after setting env vars, since Vite bakes `VITE_*` variables at build time). Note your assigned `<VERCEL_APP_URL>` (e.g., `https://clientflow-xxxx.vercel.app`).

---

## 7. Update Production CORS and MCP Host/Origin Allowlists

Return to **Render -> Environment** and update these three variables with your exact deployed domains (no trailing slashes):

| Key | Value |
| :--- | :--- |
| `CORS_ORIGINS` | `https://<your-vercel-domain>.vercel.app` |
| `MCP_ALLOWED_HOSTS` | `<RENDER_HOSTNAME>` |
| `MCP_ALLOWED_ORIGINS` | `https://<your-vercel-domain>.vercel.app,https://claude.ai` |

> **Note:** `backend/app/core/config.py` keeps MCP DNS rebinding protection **enabled** (`enable_dns_rebinding_protection=True`) in production and also automatically includes `RENDER_EXTERNAL_HOSTNAME` if provided by Render. Updating `MCP_ALLOWED_HOSTS` explicitly ensures custom domains also work cleanly.

Save changes on Render so the backend restarts with the updated allowlists.

---

## 8. Generate a Personal MCP Bearer Token

1. Open your deployed frontend at `https://<your-vercel-domain>.vercel.app`.
2. Register an account (or sign in).
3. Go to **MCP Settings** (`/settings`) in the sidebar.
4. Click **Generate Token** (or **Rotate Token** if one already exists).
5. Copy the one-time raw token (`cf_mcp_...`) immediately—ClientFlow stores only its SHA-256 hash in MongoDB and will never show the raw token again.

---

## 9. Connect Claude to the Remote MCP Server

1. In **Claude** (Custom Connector / Remote MCP settings):
   - **Connector Name:** `ClientFlow`
   - **Remote MCP Server URL:** `https://<RENDER_HOSTNAME>/mcp`
   - **Transport:** Streamable HTTP
   - **Authentication / Custom Header:**
     ```http
     Authorization: Bearer <PERSONAL_MCP_TOKEN>
     ```
2. Save and enable the `ClientFlow` connector in a Claude conversation.
3. For detailed tool schemas, all 16 available tools, and token rotation/revocation instructions, see [backend/docs/MCP_SERVER.md](backend/docs/MCP_SERVER.md).

---

## 10. Test the Deployed Application

1. **API Health:** Visit `https://<RENDER_HOSTNAME>/api/v1/health` -> expect `{"status":"ok","database":"connected"}`.
2. **Website Auth & CRUD:**
   - Sign up / sign in on `https://<your-vercel-domain>.vercel.app`.
   - Create a client, project, and task; reload the page to confirm persistence in MongoDB Atlas.
3. **Remote Claude MCP -> Website Sync:**
   - Ask Claude: *"Create a client named Meridian Labs, create an active project 'API Audit' with a $4,000 budget, and add two tasks."*
   - Refresh the ClientFlow Dashboard / Clients / Projects / Tasks pages in your browser.
   - Verify the new records appear immediately with the **Claude MCP** source badge, and manually edit one of the tasks in the UI to confirm bidirectional editing.
4. **Token Rotation / Revocation:**
   - Rotate or revoke your token in **MCP Settings** (`/settings`) and confirm old tokens are immediately rejected (`401 Unauthorized`).
