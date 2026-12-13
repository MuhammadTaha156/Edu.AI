import axios from 'axios'

/**
 * Single Axios instance for the Edu.AI backend (implementation_plan.md 6.2).
 *
 * Phase 2 scope: base URL from VITE_API_BASE_URL, an Authorization hook, and mapping of the standard
 * error envelope {"error": {"code", "message", "details"}} to an ApiError. No authentication logic lives
 * here yet: the token provider returns nothing until Phase 3 registers one.
 * No backend endpoints beyond GET /health (api/health.js) are called in Phase 2.
 */
export const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000').replace(/\/+$/, '')

/** Versioned prefix for application endpoints (added by each feature's api module from Phase 3). */
export const API_PREFIX = '/api/v1'

export class ApiError extends Error {
  constructor({ status = 0, code = 'NETWORK_ERROR', message = 'Request failed.', details = [] } = {}) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.details = details
  }
}

/** Convert any Axios failure to an ApiError using the backend's standard envelope when present. */
export function normalizeError(error) {
  if (error instanceof ApiError) return error
  if (axios.isAxiosError(error)) {
    if (!error.response) {
      return new ApiError({
        status: 0,
        code: error.code === 'ECONNABORTED' ? 'TIMEOUT' : 'NETWORK_ERROR',
        message: 'Cannot reach the server. Check your connection and try again.',
      })
    }
    const body = error.response.data?.error
    return new ApiError({
      status: error.response.status,
      code: body?.code || 'HTTP_ERROR',
      message: body?.message || 'The request could not be completed.',
      details: body?.details || [],
    })
  }
  return new ApiError({ code: 'UNKNOWN_ERROR', message: 'An unexpected error occurred.' })
}

let tokenProvider = () => null
let unauthorizedHandler = null

/** Phase 3 registers the function that returns the current access token (or null). */
export function setTokenProvider(fn) {
  tokenProvider = typeof fn === 'function' ? fn : () => null
}

/** Phase 3 registers what happens on a 401 (clear the session, go to sign-in). */
export function setUnauthorizedHandler(fn) {
  unauthorizedHandler = typeof fn === 'function' ? fn : null
}

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 15000,
  headers: { Accept: 'application/json' },
})

apiClient.interceptors.request.use((config) => {
  const token = tokenProvider()
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    const apiError = normalizeError(error)
    if (apiError.status === 401 && unauthorizedHandler) unauthorizedHandler(apiError)
    return Promise.reject(apiError)
  },
)
