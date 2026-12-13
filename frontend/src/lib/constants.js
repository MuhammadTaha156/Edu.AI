export const ROLES = Object.freeze({
  ADMIN: 'admin',
  TEACHER: 'teacher',
  STUDENT: 'student',
})

export const ROLE_LABELS = Object.freeze({
  admin: 'Administrator',
  teacher: 'Teacher',
  student: 'Student',
})

/**
 * Performance category = academic outcome in marks (decision D-04, thresholds 50 / 70).
 * Risk level = separate result from the risk scoring policy (implementation_plan.md 4.2.2).
 * They are two different fields and use different colour mappings so they are not confused.
 * Values here only drive labels and colours. The backend computes both.
 */
export const PERFORMANCE_CATEGORY_VARIANT = Object.freeze({
  'At Risk': 'danger',
  Average: 'primary',
  Good: 'success',
})

export const RISK_LEVEL_VARIANT = Object.freeze({
  High: 'danger',
  Medium: 'warning',
  Low: 'success',
})

/** Shown wherever a form is a static preview and no backend call is made yet. */
export const AUTH_PREVIEW_NOTICE =
  'This form is a static preview. Sign-in, registration and password reset are connected to the backend in Phase 3.'
