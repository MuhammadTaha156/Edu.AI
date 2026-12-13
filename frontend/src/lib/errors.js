/** Turn an ApiError into text for the user. Server messages are already written to be shown. */
export function friendlyError(error, fallback = 'Something went wrong. Try again.') {
  if (!error) return fallback
  switch (error.code) {
    case 'RATE_LIMITED':
      return 'Too many attempts. Wait a few minutes and try again.'
    case 'SERVICE_UNAVAILABLE':
      return 'The service is temporarily unavailable. Try again shortly.'
    case 'NETWORK_ERROR':
    case 'TIMEOUT':
      return error.message
    case 'INTERNAL_ERROR':
    case 'UNKNOWN_ERROR':
      return fallback
    default:
      return error.message || fallback
  }
}

/**
 * Map backend validation details ([{ field, message }]) to form fields.
 * `fieldMap` translates API field names to form field names, e.g. { student_code: 'studentId' }.
 */
export function fieldErrors(error, fieldMap = {}) {
  const result = {}
  // Validation errors, and conflicts that name a field (for example a duplicate department code).
  if (error?.code !== 'VALIDATION_ERROR' && error?.code !== 'CONFLICT') return result
  for (const detail of error.details ?? []) {
    const name = fieldMap[detail.field] ?? detail.field
    if (name && !result[name]) result[name] = detail.message
  }
  return result
}
