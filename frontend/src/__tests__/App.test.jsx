import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import apiClient from "../api/client";

function createBackendState() {
  return {
    user: {
      id: "user-1",
      name: "Alex Rivera",
      email: "alex@clientflow.io",
      company_name: "Rivera Advisory",
      has_mcp_token: true,
      mcp_token_last4: "a1b2",
      mcp_token_created_at: "2026-12-12T00:00:00Z",
      created_at: "2026-12-12T00:00:00Z",
      updated_at: "2026-12-12T00:00:00Z",
    },
    clients: [
      {
        id: "client-1",
        user_id: "user-1",
        name: "Acme Corp",
        email: "ops@acme.com",
        company: "Acme Industries",
        phone: "+1-555-0100",
        status: "active",
        notes: "Retainer account",
        created_by: "claude_mcp",
        creation_source: "mcp",
        created_at: "2026-12-12T01:00:00Z",
        updated_at: "2026-12-12T01:00:00Z",
      },
    ],
    projects: [
      {
        id: "project-1",
        user_id: "user-1",
        client_id: "client-1",
        client_name: "Acme Corp",
        name: "Website Redesign",
        description: "Marketing site overhaul",
        status: "active",
        budget: 5000,
        currency: "USD",
        deadline: "2026-12-31T00:00:00Z",
        created_by: "claude_mcp",
        creation_source: "mcp",
        created_at: "2026-12-12T01:10:00Z",
        updated_at: "2026-12-12T01:10:00Z",
      },
    ],
    tasks: [
      {
        id: "task-1",
        user_id: "user-1",
        project_id: "project-1",
        project_name: "Website Redesign",
        client_id: "client-1",
        title: "Design Homepage",
        description: "Hero and pricing grid",
        status: "in_progress",
        priority: "high",
        due_date: "2026-12-20T00:00:00Z",
        estimated_hours: 6,
        created_by: "claude_mcp",
        creation_source: "mcp",
        created_at: "2026-12-12T01:20:00Z",
        updated_at: "2026-12-12T01:20:00Z",
      },
      {
        id: "task-2",
        user_id: "user-1",
        project_id: "project-1",
        project_name: "Website Redesign",
        client_id: "client-1",
        title: "Setup Repository",
        description: null,
        status: "done",
        priority: "low",
        due_date: null,
        estimated_hours: 2,
        created_by: "user",
        creation_source: "manual",
        created_at: "2026-12-12T01:15:00Z",
        updated_at: "2026-12-12T01:15:00Z",
      },
    ],
  };
}

function installMockAdapter(state) {
  let idCounter = 10;

  apiClient.defaults.adapter = async (config) => {
    const method = (config.method || "get").toUpperCase();
    const url = config.url || "";
    const params = config.params || {};
    const body = typeof config.data === "string" ? JSON.parse(config.data) : config.data;
    const authHeader = config.headers?.Authorization || config.headers?.authorization || "";

    const reply = (status, data) => ({
      data,
      status,
      statusText: String(status),
      headers: {},
      config,
    });

    const rejectWith = (status, detail) => {
      const error = new Error(detail);
      error.config = config;
      error.response = { status, data: { detail } };
      return Promise.reject(error);
    };

    if (method === "POST" && url === "/auth/register") {
      return reply(201, {
        access_token: "jwt-token-registered",
        token_type: "bearer",
        expires_in: 86400,
        user: { ...state.user, name: body.name, email: body.email },
        mcp_token: "cf_mcp_initial_secret_token_9999",
      });
    }

    if (method === "POST" && url === "/auth/login") {
      if (body.password !== "StrongPassword123!") {
        return rejectWith(401, "Invalid email or password.");
      }
      return reply(200, {
        access_token: "jwt-token-logged-in",
        token_type: "bearer",
        expires_in: 86400,
        user: state.user,
      });
    }

    if (!authHeader.startsWith("Bearer ")) {
      return rejectWith(401, "Missing Bearer access token.");
    }

    if (method === "GET" && url === "/auth/me") {
      return reply(200, state.user);
    }

    if (method === "POST" && url === "/auth/mcp-token") {
      state.user = {
        ...state.user,
        has_mcp_token: true,
        mcp_token_last4: "z8y9",
      };
      return reply(200, {
        mcp_token: "cf_mcp_rotated_secret_token_z8y9",
        token_type: "Bearer",
        mcp_token_last4: "z8y9",
        created_at: "2026-12-12T02:00:00Z",
        message: "Copied once.",
      });
    }

    if (method === "DELETE" && url === "/auth/mcp-token") {
      state.user = {
        ...state.user,
        has_mcp_token: false,
        mcp_token_last4: null,
        mcp_token_created_at: null,
      };
      return reply(200, {
        has_mcp_token: false,
        message: "MCP Bearer token revoked.",
      });
    }

    if (method === "GET" && url === "/dashboard/summary") {
      return reply(200, {
        total_clients: state.clients.length,
        total_projects: state.projects.length,
        active_projects: state.projects.filter((p) => p.status === "active").length,
        pending_tasks: state.tasks.filter((t) => t.status !== "done").length,
        completed_tasks: state.tasks.filter((t) => t.status === "done").length,
        recent_projects: state.projects.slice(0, 5),
        recent_tasks: state.tasks.slice(0, 5),
      });
    }

    if (method === "GET" && url === "/clients") {
      let items = [...state.clients];
      if (params.status) items = items.filter((c) => c.status === params.status);
      if (params.search) {
        const q = params.search.toLowerCase();
        items = items.filter(
          (c) =>
            c.name.toLowerCase().includes(q) ||
            (c.email && c.email.toLowerCase().includes(q)) ||
            (c.company && c.company.toLowerCase().includes(q))
        );
      }
      return reply(200, items);
    }

    if (method === "POST" && url === "/clients") {
      idCounter += 1;
      const created = {
        id: `client-${idCounter}`,
        user_id: "user-1",
        ...body,
        created_by: "user",
        creation_source: "manual",
        created_at: "2026-12-12T03:00:00Z",
        updated_at: "2026-12-12T03:00:00Z",
      };
      state.clients.unshift(created);
      return reply(201, created);
    }

    if (method === "PATCH" && url.startsWith("/clients/")) {
      const id = url.split("/").pop();
      state.clients = state.clients.map((c) => (c.id === id ? { ...c, ...body } : c));
      return reply(200, state.clients.find((c) => c.id === id));
    }

    if (method === "DELETE" && url.startsWith("/clients/")) {
      const id = url.split("/").pop();
      state.clients = state.clients.filter((c) => c.id !== id);
      return reply(200, { deleted: true, id, message: "Deleted" });
    }

    if (method === "GET" && url === "/projects") {
      let items = [...state.projects];
      if (params.status) items = items.filter((p) => p.status === params.status);
      if (params.client_id) items = items.filter((p) => p.client_id === params.client_id);
      return reply(200, items);
    }

    if (method === "POST" && url === "/projects") {
      idCounter += 1;
      const linkedClient = state.clients.find((c) => c.id === body.client_id);
      const created = {
        id: `project-${idCounter}`,
        user_id: "user-1",
        client_name: linkedClient?.name || null,
        ...body,
        created_by: "user",
        creation_source: "manual",
        created_at: "2026-12-12T03:00:00Z",
        updated_at: "2026-12-12T03:00:00Z",
      };
      state.projects.unshift(created);
      return reply(201, created);
    }

    if (method === "PATCH" && url.startsWith("/projects/")) {
      const id = url.split("/").pop();
      state.projects = state.projects.map((p) => (p.id === id ? { ...p, ...body } : p));
      return reply(200, state.projects.find((p) => p.id === id));
    }

    if (method === "DELETE" && url.startsWith("/projects/")) {
      const id = url.split("/").pop();
      state.projects = state.projects.filter((p) => p.id !== id);
      return reply(200, { deleted: true, id, message: "Deleted" });
    }

    if (method === "GET" && url === "/tasks") {
      let items = [...state.tasks];
      if (params.status) items = items.filter((t) => t.status === params.status);
      if (params.priority) items = items.filter((t) => t.priority === params.priority);
      if (params.project_id) items = items.filter((t) => t.project_id === params.project_id);
      if (params.client_id) items = items.filter((t) => t.client_id === params.client_id);
      return reply(200, items);
    }

    if (method === "POST" && url === "/tasks") {
      idCounter += 1;
      const linkedProj = state.projects.find((p) => p.id === body.project_id);
      const created = {
        id: `task-${idCounter}`,
        user_id: "user-1",
        project_name: linkedProj?.name || null,
        client_id: linkedProj?.client_id || "client-1",
        ...body,
        created_by: "user",
        creation_source: "manual",
        created_at: "2026-12-12T03:00:00Z",
        updated_at: "2026-12-12T03:00:00Z",
      };
      state.tasks.unshift(created);
      return reply(201, created);
    }

    if (method === "PATCH" && url.startsWith("/tasks/")) {
      const id = url.split("/").pop();
      state.tasks = state.tasks.map((t) => (t.id === id ? { ...t, ...body } : t));
      return reply(200, state.tasks.find((t) => t.id === id));
    }

    if (method === "DELETE" && url.startsWith("/tasks/")) {
      const id = url.split("/").pop();
      state.tasks = state.tasks.filter((t) => t.id !== id);
      return reply(200, { deleted: true, id, message: "Deleted" });
    }

    return rejectWith(404, `Unhandled route: ${method} ${url}`);
  };
}

describe("ClientFlow Frontend Integration", () => {
  beforeEach(() => {
    localStorage.clear();
    window.history.pushState({}, "", "/");
    Object.defineProperty(navigator, "clipboard", {
      value: { writeText: vi.fn().mockResolvedValue(undefined) },
      configurable: true,
    });
  });

  afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
  });

  it("protects private routes and supports login error handling, registration, and logout", async () => {
    const state = createBackendState();
    installMockAdapter(state);

    render(<App />);

    // Unauthenticated user on "/" is redirected to /login
    expect(await screen.findByText(/sign in to your workspace/i)).toBeInTheDocument();

    // Failed login displays backend error
    fireEvent.change(screen.getByLabelText(/email address/i), {
      target: { value: "alex@clientflow.io" },
    });
    fireEvent.change(screen.getByLabelText(/password/i), {
      target: { value: "WrongPass" },
    });
    fireEvent.click(screen.getByRole("button", { name: /sign in/i }));
    expect(await screen.findByText(/invalid email or password/i)).toBeInTheDocument();

    // Navigate to registration page
    fireEvent.click(screen.getByRole("link", { name: /create an account/i }));
    expect(await screen.findByText(/create your clientflow account/i)).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText(/full name/i), { target: { value: "Alex Rivera" } });
    fireEvent.change(screen.getByLabelText(/email address/i), {
      target: { value: "alex@clientflow.io" },
    });
    fireEvent.change(screen.getByLabelText(/^password/i), {
      target: { value: "StrongPassword123!" },
    });
    fireEvent.change(screen.getByLabelText(/confirm password/i), {
      target: { value: "StrongPassword123!" },
    });
    fireEvent.click(screen.getByRole("button", { name: /create account/i }));

    // Lands on Dashboard with live metrics and MCP signup banner
    expect(await screen.findByText(/welcome back, alex/i)).toBeInTheDocument();
    expect(screen.getByText(/your personal mcp bearer token was generated/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Website Redesign" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Design Homepage" })).toBeInTheDocument();

    // Sign out via user menu
    fireEvent.click(screen.getByRole("button", { name: /alex rivera/i }));
    fireEvent.click(screen.getByRole("button", { name: /sign out/i }));
    expect(await screen.findByText(/sign in to your workspace/i)).toBeInTheDocument();
    expect(localStorage.getItem("clientflow_access_token")).toBeNull();
  });

  it("supports Client, Project, Task CRUD and MCP token management", async () => {
    const state = createBackendState();
    installMockAdapter(state);
    localStorage.setItem("clientflow_access_token", "jwt-token-valid");

    render(<App />);

    // Dashboard loads
    expect(await screen.findByText(/welcome back, alex/i)).toBeInTheDocument();

    // --- CLIENTS PAGE ---
    fireEvent.click(screen.getByRole("link", { name: /^clients$/i }));
    expect(await screen.findByText("Acme Corp")).toBeInTheDocument();
    expect(screen.getByText("Claude MCP")).toBeInTheDocument();

    // Add client
    fireEvent.click(screen.getByRole("button", { name: /add client/i }));
    const clientDialog = await screen.findByRole("dialog");
    fireEvent.change(within(clientDialog).getByPlaceholderText(/acme corporation/i), {
      target: { value: "Beacon Labs" },
    });
    fireEvent.click(within(clientDialog).getByRole("button", { name: /create client/i }));
    expect(await screen.findByText("Beacon Labs")).toBeInTheDocument();

    // Delete Beacon Labs with confirmation
    const beaconRow = screen.getByText("Beacon Labs").closest("tr");
    fireEvent.click(within(beaconRow).getByTitle(/delete client/i));
    const confirmClientDel = await screen.findByRole("dialog");
    fireEvent.click(within(confirmClientDel).getByRole("button", { name: /delete client/i }));
    await waitFor(() => {
      expect(screen.queryByText("Beacon Labs")).not.toBeInTheDocument();
    });

    // Edit Acme Corp (created via Claude MCP)
    const acmeRow = screen.getByText("Acme Corp").closest("tr");
    fireEvent.click(within(acmeRow).getByTitle(/edit client/i));
    const editClientDialog = await screen.findByRole("dialog");
    fireEvent.change(within(editClientDialog).getByPlaceholderText(/acme corporation/i), {
      target: { value: "Acme Global" },
    });
    fireEvent.click(within(editClientDialog).getByRole("button", { name: /save changes/i }));
    expect(await screen.findByText("Acme Global")).toBeInTheDocument();

    // --- PROJECTS PAGE ---
    fireEvent.click(screen.getByRole("link", { name: /^projects$/i }));
    expect(await screen.findByText("Website Redesign")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /new project/i }));
    const projDialog = await screen.findByRole("dialog");
    fireEvent.change(within(projDialog).getByPlaceholderText(/website redesign/i), {
      target: { value: "Mobile App" },
    });
    fireEvent.click(within(projDialog).getByRole("button", { name: /create project/i }));
    expect(await screen.findByText("Mobile App")).toBeInTheDocument();

    // Edit Mobile App
    const mobileRow = screen.getByText("Mobile App").closest("tr");
    fireEvent.click(within(mobileRow).getByTitle(/edit project/i));
    const editProjDialog = await screen.findByRole("dialog");
    fireEvent.change(within(editProjDialog).getByPlaceholderText(/website redesign/i), {
      target: { value: "Mobile App v2" },
    });
    fireEvent.click(within(editProjDialog).getByRole("button", { name: /save changes/i }));
    expect(await screen.findByText("Mobile App v2")).toBeInTheDocument();

    // --- TASKS PAGE ---
    fireEvent.click(screen.getByRole("link", { name: /^tasks$/i }));
    expect(await screen.findByText("Design Homepage")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /new task/i }));
    const taskDialog = await screen.findByRole("dialog");
    fireEvent.change(within(taskDialog).getByPlaceholderText(/finalize homepage wireframes/i), {
      target: { value: "Publish Changelog" },
    });
    fireEvent.click(within(taskDialog).getByRole("button", { name: /create task/i }));
    expect(await screen.findByText("Publish Changelog")).toBeInTheDocument();

    // Quick status update
    fireEvent.change(screen.getByLabelText(/change status for publish changelog/i), {
      target: { value: "done" },
    });
    await waitFor(() => {
      expect(
        screen.getByLabelText(/change status for publish changelog/i).value
      ).toBe("done");
    });

    // --- MCP SETTINGS PAGE ---
    fireEvent.click(screen.getByRole("link", { name: /mcp settings/i }));
    expect(await screen.findByText(/mcp connection settings/i)).toBeInTheDocument();
    expect(screen.getAllByText(/••••a1b2/).length).toBeGreaterThanOrEqual(1);

    // Rotate token
    fireEvent.click(screen.getByRole("button", { name: /rotate token/i }));
    const rotateDialog = await screen.findByRole("dialog");
    fireEvent.click(within(rotateDialog).getByRole("button", { name: /rotate token/i }));
    expect(
      await screen.findByDisplayValue("cf_mcp_rotated_secret_token_z8y9")
    ).toBeInTheDocument();

    // Copy token
    fireEvent.click(screen.getByRole("button", { name: /copy token/i }));
    expect(navigator.clipboard.writeText).toHaveBeenCalledWith(
      "cf_mcp_rotated_secret_token_z8y9"
    );

    // Revoke token
    fireEvent.click(screen.getByRole("button", { name: /revoke/i }));
    const revokeDialog = await screen.findByRole("dialog");
    fireEvent.click(within(revokeDialog).getByRole("button", { name: /revoke token/i }));
    expect(await screen.findByText(/not configured/i)).toBeInTheDocument();
  });
});
