import apiClient from "./client";

export async function fetchClients(params = {}) {
  const cleanParams = {};
  if (params.search?.trim()) cleanParams.search = params.search.trim();
  if (params.status) cleanParams.status = params.status;
  if (params.limit) cleanParams.limit = params.limit;
  const { data } = await apiClient.get("/clients", { params: cleanParams });
  return data;
}

export async function fetchClientById(clientId) {
  const { data } = await apiClient.get(`/clients/${clientId}`);
  return data;
}

export async function createClient(payload) {
  const { data } = await apiClient.post("/clients", payload);
  return data;
}

export async function updateClient(clientId, payload) {
  const { data } = await apiClient.patch(`/clients/${clientId}`, payload);
  return data;
}

export async function deleteClient(clientId) {
  const { data } = await apiClient.delete(`/clients/${clientId}`);
  return data;
}
