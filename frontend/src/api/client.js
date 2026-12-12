import axios from "axios";

const TOKEN_STORAGE_KEY = "clientflow_access_token";

const DEFAULT_DEV_API_URL = import.meta.env.DEV ? "http://localhost:8000/api/v1" : "";

export const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || DEFAULT_DEV_API_URL
).replace(/\/+$/, "");

export const MCP_ENDPOINT_URL = (
  import.meta.env.VITE_MCP_URL ||
  (API_BASE_URL ? API_BASE_URL.replace(/\/api\/v1$/, "/mcp") : "/mcp")
).replace(/\/+$/, "");

export function getStoredToken() {
  return localStorage.getItem(TOKEN_STORAGE_KEY);
}

export function setStoredToken(token) {
  localStorage.setItem(TOKEN_STORAGE_KEY, token);
}

export function clearStoredToken() {
  localStorage.removeItem(TOKEN_STORAGE_KEY);
}

export function extractApiError(error) {
  if (error?.response) {
    const { data, status } = error.response;
    if (typeof data?.detail === "string") {
      return data.detail;
    }
    if (Array.isArray(data?.detail) && data.detail.length > 0) {
      return data.detail.map((item) => item.msg || "Validation error").join(", ");
    }
    if (status === 401) {
      return "Your session has expired. Please sign in again.";
    }
    return `Request failed (${status}).`;
  }
  if (error?.request) {
    return "Network error: unable to reach the ClientFlow API server.";
  }
  return error?.message || "An unexpected error occurred.";
}

const apiClient = axios.create({
  baseURL: API_BASE_URL || undefined,
  timeout: 15000,
  headers: {
    "Content-Type": "application/json",
  },
});

apiClient.interceptors.request.use((config) => {
  if (!API_BASE_URL && !import.meta.env.VITEST) {
    return Promise.reject(
      new Error("VITE_API_BASE_URL is not configured for this environment.")
    );
  }
  const token = getStoredToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    const requestUrl = error?.config?.url || "";
    const isAuthAttempt =
      requestUrl.includes("/auth/login") || requestUrl.includes("/auth/register");

    if (error?.response?.status === 401 && !isAuthAttempt) {
      clearStoredToken();
      window.dispatchEvent(new CustomEvent("clientflow:unauthorized"));
    }

    error.friendlyMessage = extractApiError(error);
    return Promise.reject(error);
  }
);

export default apiClient;
