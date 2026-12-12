import apiClient from "./client";

export async function registerUser(payload) {
  const { data } = await apiClient.post("/auth/register", payload);
  return data;
}

export async function loginUser(payload) {
  const { data } = await apiClient.post("/auth/login", payload);
  return data;
}

export async function fetchCurrentUser() {
  const { data } = await apiClient.get("/auth/me");
  return data;
}

export async function generateOrRotateMcpToken() {
  const { data } = await apiClient.post("/auth/mcp-token");
  return data;
}

export async function revokeMcpToken() {
  const { data } = await apiClient.delete("/auth/mcp-token");
  return data;
}
