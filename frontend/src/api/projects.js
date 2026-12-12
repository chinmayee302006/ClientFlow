import apiClient from "./client";

export async function fetchProjects(params = {}) {
  const cleanParams = {};
  if (params.status) cleanParams.status = params.status;
  if (params.client_id) cleanParams.client_id = params.client_id;
  if (params.limit) cleanParams.limit = params.limit;
  const { data } = await apiClient.get("/projects", { params: cleanParams });
  return data;
}

export async function fetchProjectById(projectId) {
  const { data } = await apiClient.get(`/projects/${projectId}`);
  return data;
}

export async function createProject(payload) {
  const { data } = await apiClient.post("/projects", payload);
  return data;
}

export async function updateProject(projectId, payload) {
  const { data } = await apiClient.patch(`/projects/${projectId}`, payload);
  return data;
}

export async function deleteProject(projectId) {
  const { data } = await apiClient.delete(`/projects/${projectId}`);
  return data;
}
