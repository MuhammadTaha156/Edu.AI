import { AxiosError } from 'axios'
import { describe, expect, it } from 'vitest'
import { ApiError, normalizeError } from './client'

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
    const result = normalizeError(new AxiosError('Network Error', 'ERR_NETWORK'))
    expect(result).toMatchObject({ status: 0, code: 'NETWORK_ERROR' })
  })

  it('reports a timeout distinctly', () => {
    const result = normalizeError(new AxiosError('timeout', 'ECONNABORTED'))
    expect(result.code).toBe('TIMEOUT')
  })

  it('wraps unknown errors and passes ApiError through', () => {
    expect(normalizeError(new Error('boom')).code).toBe('UNKNOWN_ERROR')
    const existing = new ApiError({ status: 403, code: 'FORBIDDEN', message: 'No.' })
    expect(normalizeError(existing)).toBe(existing)
  })
})
