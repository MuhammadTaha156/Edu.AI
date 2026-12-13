import { API_PREFIX, apiClient } from './client'

/** GET /settings: administrators get the full document, teachers and students the thresholds and current term. */
export async function getSettings() {
  const { data } = await apiClient.get(`${API_PREFIX}/settings`)
  return data
}

/** PATCH /settings (administrator). Send whole groups; the server validates and versions the risk policy. */
export async function updateSettings(groups) {
  const { data } = await apiClient.patch(`${API_PREFIX}/settings`, groups)
  return data
}
