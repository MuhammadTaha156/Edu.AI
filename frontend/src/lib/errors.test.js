import { describe, expect, it } from 'vitest'
import { ApiError } from '../api/client'
import { fieldErrors, friendlyError } from './errors'

describe('friendlyError', () => {
  it('uses the server message for ordinary errors', () => {
    expect(friendlyError(new ApiError({ status: 401, code: 'INVALID_CREDENTIALS', message: 'Invalid email or password.' }))).toBe('Invalid email or password.')
  })

  it('rewrites rate limits and outages into plain advice', () => {
    expect(friendlyError(new ApiError({ status: 429, code: 'RATE_LIMITED', message: 'x' }))).toMatch(/Wait a few minutes/)
    expect(friendlyError(new ApiError({ status: 503, code: 'SERVICE_UNAVAILABLE', message: 'x' }))).toMatch(/temporarily unavailable/)
  })

  it('never shows internal error text', () => {
    expect(friendlyError(new ApiError({ status: 500, code: 'INTERNAL_ERROR', message: 'stack trace here' }), 'Try again.')).toBe('Try again.')
  })

  it('keeps the network message', () => {
    expect(friendlyError(new ApiError({ code: 'NETWORK_ERROR', message: 'Cannot reach the server.' }))).toBe('Cannot reach the server.')
  })
})

describe('fieldErrors', () => {
  const error = new ApiError({
    status: 422,
    code: 'VALIDATION_ERROR',
    message: 'invalid',
    details: [{ field: 'student_code', message: 'Bad code.' }, { field: 'password', message: 'Weak.' }, { field: 'password', message: 'second ignored' }],
  })

  it('maps API field names to form field names and keeps the first message per field', () => {
    expect(fieldErrors(error, { student_code: 'studentId' })).toEqual({ studentId: 'Bad code.', password: 'Weak.' })
  })

  it('returns nothing for other kinds of error', () => {
    expect(fieldErrors(new ApiError({ status: 401, code: 'UNAUTHENTICATED', message: 'x' }))).toEqual({})
    expect(fieldErrors(null)).toEqual({})
  })
})
