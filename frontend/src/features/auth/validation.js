/**
 * Client-side form checks for the auth screens. They only improve the experience.
 * The backend repeats and enforces every rule (implementation_plan.md Phase 3).
 * Password policy: at least 8 characters, a letter and a number, at most 72 bytes (bcrypt limit).
 */
export const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
export const STUDENT_ID_PATTERN = /^[A-Za-z0-9][A-Za-z0-9\-_/]{2,31}$/
export const PASSWORD_MAX_BYTES = 72

export function validateEmail(value) {
  const v = value.trim()
  if (!v) return 'Enter your email address.'
  if (!EMAIL_PATTERN.test(v)) return 'Enter a valid email address.'
  return ''
}

export function validateStudentId(value) {
  const v = value.trim()
  if (!v) return 'Enter your Student ID.'
  if (!STUDENT_ID_PATTERN.test(v)) return 'Enter your Student ID exactly as issued by your institution.'
  return ''
}

export function passwordChecks(password) {
  return {
    length: password.length >= 8,
    letter: /[A-Za-z]/.test(password),
    number: /\d/.test(password),
  }
}

export function validateNewPassword(password) {
  if (!password) return 'Create a password.'
  const checks = passwordChecks(password)
  if (!checks.length || !checks.letter || !checks.number) return 'Use at least 8 characters with a letter and a number.'
  if (new TextEncoder().encode(password).length > PASSWORD_MAX_BYTES) return 'Use at most 72 characters.'
  return ''
}

export function validateConfirm(password, confirm) {
  if (!confirm) return 'Re-enter your password.'
  if (password !== confirm) return 'The passwords do not match.'
  return ''
}

export function validateLoginPassword(password) {
  return password ? '' : 'Enter your password.'
}

/** Runs validators and returns { errors, valid }. validators is { field: () => message }. */
export function runValidators(validators) {
  const errors = {}
  for (const [field, check] of Object.entries(validators)) {
    const message = check()
    if (message) errors[field] = message
  }
  return { errors, valid: Object.keys(errors).length === 0 }
}
