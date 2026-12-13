import { apiClient } from './client'

/** GET /health (implemented in backend Phase 1). Public, returns service, database and model status. */
export async function getHealth(signal) {
  const { data } = await apiClient.get('/health', { signal, timeout: 6000 })
  return data
}
