import { AxiosError } from 'axios'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { ApiError, apiClient, normalizeError, setTokenProvider, setUnauthorizedHandler } from './client'

function httpError(status, data) {
  const error = new AxiosError('Request failed', 'ERR_BAD_REQUEST')
  error.response = { status, data }
  return error
}

describe('normalizeError', () => {
  it('maps the backend error envelope', () => {
    const result = normalizeError(
      httpError(422, { error: { code: 'VALIDATION_ERROR', message: 'The request data is invalid.', details: [{ field: 'email' }] } }),
    )
    expect(result).toBeInstanceOf(ApiError)
    expect(result).toMatchObject({ status: 422, code: 'VALIDATION_ERROR', message: 'The request data is invalid.' })
    expect(result.details).toEqual([{ field: 'email' }])
  })

  it('falls back to a generic message when the body has no envelope', () => {
    const result = normalizeError(httpError(500, '<html>oops</html>'))
    expect(result).toMatchObject({ status: 500, code: 'HTTP_ERROR' })
    expect(result.message).not.toContain('oops')
  })

  it('reports an unreachable server without a status', () => {
    expect(normalizeError(new AxiosError('Network Error', 'ERR_NETWORK'))).toMatchObject({ status: 0, code: 'NETWORK_ERROR' })
  })

  it('reports a timeout distinctly', () => {
    expect(normalizeError(new AxiosError('timeout', 'ECONNABORTED')).code).toBe('TIMEOUT')
  })

  it('wraps unknown errors and passes ApiError through', () => {
    expect(normalizeError(new Error('boom')).code).toBe('UNKNOWN_ERROR')
    const existing = new ApiError({ status: 403, code: 'FORBIDDEN', message: 'No.' })
    expect(normalizeError(existing)).toBe(existing)
  })
})

describe('request and response interceptors', () => {
  const originalAdapter = apiClient.defaults.adapter

  afterEach(() => {
    apiClient.defaults.adapter = originalAdapter
    setTokenProvider(null)
    setUnauthorizedHandler(null)
  })

  /** Replace the network with a function that records the request config and answers as told. */
  function fakeNetwork(respond) {
    const seen = []
    apiClient.defaults.adapter = async (config) => {
      seen.push(config)
      const { status = 200, data = {} } = respond(config)
      if (status >= 400) {
        const error = new AxiosError('Request failed', 'ERR_BAD_REQUEST', config, null, { status, data, config, headers: {} })
        throw error
      }
      return { status, data, headers: {}, config, statusText: 'OK' }
    }
    return seen
  }

  it('adds the Authorization header only when a token exists', async () => {
    const seen = fakeNetwork(() => ({}))
    await apiClient.get('/x')
    expect(seen[0].headers.Authorization).toBeUndefined()
    setTokenProvider(() => 'tok-123')
    await apiClient.get('/x')
    expect(seen[1].headers.Authorization).toBe('Bearer tok-123')
  })

  it('never puts the token in the URL or query string', async () => {
    const seen = fakeNetwork(() => ({}))
    setTokenProvider(() => 'tok-123')
    await apiClient.get('/x')
    expect(String(seen[0].url) + JSON.stringify(seen[0].params ?? {})).not.toContain('tok-123')
  })

  it('rejects with an ApiError built from the envelope', async () => {
    fakeNetwork(() => ({ status: 403, data: { error: { code: 'FORBIDDEN', message: 'You do not have permission to do this.', details: [] } } }))
    await expect(apiClient.get('/x')).rejects.toMatchObject({ name: 'ApiError', status: 403, code: 'FORBIDDEN' })
  })

  it('calls the unauthorized handler on a 401', async () => {
    const handler = vi.fn()
    setUnauthorizedHandler(handler)
    fakeNetwork(() => ({ status: 401, data: { error: { code: 'UNAUTHENTICATED', message: 'Authentication required.', details: [] } } }))
    await expect(apiClient.get('/x')).rejects.toMatchObject({ status: 401 })
    expect(handler).toHaveBeenCalledTimes(1)
  })

  it('does not call the unauthorized handler for other errors', async () => {
    const handler = vi.fn()
    setUnauthorizedHandler(handler)
    fakeNetwork(() => ({ status: 403, data: { error: { code: 'FORBIDDEN', message: 'No.', details: [] } } }))
    await expect(apiClient.get('/x')).rejects.toBeInstanceOf(ApiError)
    expect(handler).not.toHaveBeenCalled()
  })
})
