import { API_PREFIX, apiClient } from './client'

/** Administrator user management (backend Phase 3, implementation_plan.md 10.2). */
export async function listUsers({ page = 1, pageSize = 20, role, status, q } = {}) {
  const params = { page, page_size: pageSize }
  if (role) params.role = role
  if (status) params.status = status
  if (q) params.q = q
  const { data } = await apiClient.get(`${API_PREFIX}/users`, { params })
  return data
}

/** Returns { user, setup: { temporary_password, expires_at, note } }. The password is shown once and never again. */
export async function createUser(body) {
  const { data } = await apiClient.post(`${API_PREFIX}/users`, body)
  return data
}

/** Returns { user, setup } where setup is present only when a temporary password was issued. */
export async function updateUser(id, body) {
  const { data } = await apiClient.patch(`${API_PREFIX}/users/${id}`, body)
  return data
}

export async function deactivateUser(id) {
  await apiClient.delete(`${API_PREFIX}/users/${id}`)
}
