import apiClient from "./client";

export async function fetchTasks(params = {}) {
  const cleanParams = {};
  if (params.status) cleanParams.status = params.status;
  if (params.priority) cleanParams.priority = params.priority;
  if (params.project_id) cleanParams.project_id = params.project_id;
  if (params.client_id) cleanParams.client_id = params.client_id;
  if (params.limit) cleanParams.limit = params.limit;
  const { data } = await apiClient.get("/tasks", { params: cleanParams });
  return data;
}

export async function fetchTaskById(taskId) {
  const { data } = await apiClient.get(`/tasks/${taskId}`);
  return data;
}

export async function createTask(payload) {
  const { data } = await apiClient.post("/tasks", payload);
  return data;
}

export async function updateTask(taskId, payload) {
  const { data } = await apiClient.patch(`/tasks/${taskId}`, payload);
  return data;
}

export async function deleteTask(taskId) {
  const { data } = await apiClient.delete(`/tasks/${taskId}`);
  return data;
}
