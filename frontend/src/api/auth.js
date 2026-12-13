import { API_PREFIX, apiClient } from './client'

/**
 * Authentication endpoints (backend Phase 3). Request and response shapes are the backend's (snake_case);
 * these functions take camelCase from the UI and return the backend's JSON unchanged.
 * Errors arrive as ApiError (see api/client.js).
 */
const base = `${API_PREFIX}/auth`

export async function login({ email, password }) {
  const { data } = await apiClient.post(`${base}/login`, { email, password })
  return data // { access_token, token_type, expires_in, user }
}

export async function logout() {
  await apiClient.post(`${base}/logout`)
}

export async function getMe() {
  const { data } = await apiClient.get(`${base}/me`)
  return data
}

export async function updateProfile({ fullName, phone }) {
  const body = {}
  if (fullName !== undefined) body.full_name = fullName
  if (phone !== undefined) body.phone = phone
  const { data } = await apiClient.patch(`${base}/me`, body)
  return data
}

/** Student self-registration. The response is the same whether or not the details matched a record. */
export async function register({ studentCode, email, password }) {
  const { data } = await apiClient.post(`${base}/register`, { student_code: studentCode, email, password })
  return data // { message, email_delivery: 'log_only' | 'smtp' }
}

export async function verifyEmail({ token, password }) {
  await apiClient.post(`${base}/verify-email`, { token, password })
}

export async function forgotPassword({ email }) {
  const { data } = await apiClient.post(`${base}/forgot-password`, { email })
  return data // { message, email_delivery }
}

export async function resetPassword({ token, newPassword }) {
  await apiClient.post(`${base}/reset-password`, { token, new_password: newPassword })
}

export async function changePassword({ currentPassword, newPassword }) {
  const { data } = await apiClient.post(`${base}/change-password`, {
    current_password: currentPassword,
    new_password: newPassword,
  })
  return data // { access_token, token_type, expires_in }: the current session continues with this token
}
