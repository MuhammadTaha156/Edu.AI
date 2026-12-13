import { API_PREFIX, apiClient } from './client'

/** GET /analytics/overview: the dashboard for the signed-in role. The server decides the scope (10.9). */
export async function getOverview() {
  const { data } = await apiClient.get(`${API_PREFIX}/analytics/overview`)
  return data
}
