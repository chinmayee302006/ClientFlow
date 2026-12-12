import apiClient from "./client";

export async function fetchDashboardSummary(recentLimit = 5) {
  const { data } = await apiClient.get("/dashboard/summary", {
    params: { recent_limit: recentLimit },
  });
  return data;
}
