/**
 * Settings groups: field layout and client-side checks that mirror the backend rules
 * (backend/app/schemas/settings.py). The server re-checks everything.
 * Values in forms are strings keyed by dotted path within the group, for example "weights.model".
 */
export const GROUPS = {
  category_thresholds: {
    title: 'Performance categories',
    subtitle: 'Marks below the first value are At Risk, from the second value they are Good, Average in between (D-04).',
    fields: [
      { path: 'at_risk_below', label: 'At Risk below', suffix: '%', min: 0, max: 100, step: 0.5 },
      { path: 'good_from', label: 'Good from', suffix: '%', min: 0, max: 100, step: 0.5 },
    ],
  },
  attendance: {
    title: 'Attendance',
    subtitle: 'Students below the threshold are flagged. The target is shown as the goal on charts.',
    fields: [
      { path: 'threshold', label: 'Threshold', suffix: '%', min: 0, max: 100, step: 0.5 },
      { path: 'target', label: 'Target', suffix: '%', min: 0, max: 100, step: 0.5 },
    ],
  },
  risk_policy: {
    title: 'Risk scoring policy',
    subtitle: 'How the risk score combines its factors. Every change creates a new policy version; past predictions keep theirs.',
    fields: [
      { path: 'weights.model', label: 'Model outlook (max points)', suffix: 'points', min: 0, max: 100, step: 1 },
      { path: 'weights.attendance', label: 'Attendance (max points)', suffix: 'points', min: 0, max: 100, step: 1 },
      { path: 'weights.trend', label: 'Performance trend (max points)', suffix: 'points', min: 0, max: 100, step: 1 },
      { path: 'weights.assignments', label: 'Assignment completion (max points)', suffix: 'points', min: 0, max: 100, step: 1 },
      { path: 'attendance_gap', label: 'Attendance gap', suffix: 'points', min: 0, max: 100, step: 0.5, hint: 'Points below the threshold that count as the full attendance factor.' },
      { path: 'declining_drop_points', label: 'Declining drop', suffix: 'points', min: 0, max: 100, step: 0.5, hint: 'A fall in marks of at least this many points counts as declining.' },
      { path: 'medium_from', label: 'Medium risk from', suffix: 'score', min: 0, max: 100, step: 1 },
      { path: 'high_from', label: 'High risk from', suffix: 'score', min: 0, max: 100, step: 1 },
    ],
  },
  engagement_rules: {
    title: 'Engagement inputs',
    subtitle: 'Limits for weekly study hours. Participation is always a whole number from 0 to 100 (D-03).',
    fields: [
      { path: 'study_hours_max', label: 'Maximum study hours per week', suffix: 'h', min: 1, max: 168, step: 1 },
      {
        path: 'study_hours_step',
        label: 'Study hours step',
        suffix: 'h',
        options: [
          { value: '0.25', label: '0.25' },
          { value: '0.5', label: '0.5' },
          { value: '1', label: '1' },
        ],
      },
    ],
  },
}

export const GROUP_ORDER = ['category_thresholds', 'attendance', 'risk_policy', 'engagement_rules']

function read(obj, path) {
  return path.split('.').reduce((o, k) => (o == null ? undefined : o[k]), obj)
}

/** Settings group from the API -> form strings. */
export function toFormValues(group, data) {
  const values = {}
  for (const f of GROUPS[group].fields) {
    const v = read(data, f.path)
    values[f.path] = v === undefined || v === null ? '' : String(v)
  }
  return values
}

/** Form strings -> request body for the group (numbers, nested where the path has a dot). */
export function toBody(values) {
  const body = {}
  for (const [path, raw] of Object.entries(values)) {
    const parts = path.split('.')
    let target = body
    for (const p of parts.slice(0, -1)) target = target[p] ??= {}
    target[parts.at(-1)] = Number(raw)
  }
  return body
}

/** Returns { errors: { path: message }, problem: message for the whole group or '' }. */
export function validateGroup(group, values) {
  const errors = {}
  const num = {}
  for (const f of GROUPS[group].fields) {
    const raw = String(values[f.path] ?? '').trim()
    const n = Number(raw)
    if (raw === '' || !Number.isFinite(n)) {
      errors[f.path] = 'Enter a number.'
      continue
    }
    num[f.path] = n
    if (f.min !== undefined && (n < f.min || n > f.max)) errors[f.path] = `Use ${f.min} to ${f.max}.`
  }
  let problem = ''
  const has = (...paths) => paths.every((p) => p in num && !errors[p])
  if (group === 'category_thresholds') {
    if (has('at_risk_below') && (num.at_risk_below <= 0 || num.at_risk_below >= 100)) errors.at_risk_below = 'Use more than 0 and less than 100.'
    if (has('good_from') && num.good_from <= 0) errors.good_from = 'Use more than 0.'
    if (has('at_risk_below', 'good_from') && num.at_risk_below >= num.good_from) problem = 'At Risk below must be lower than Good from.'
  }
  if (group === 'attendance' && has('threshold', 'target') && num.threshold > num.target) problem = 'The threshold must not be higher than the target.'
  if (group === 'risk_policy') {
    for (const p of ['attendance_gap', 'declining_drop_points', 'medium_from', 'high_from']) {
      if (has(p) && num[p] <= 0) errors[p] = 'Use more than 0.'
    }
    const weights = ['weights.model', 'weights.attendance', 'weights.trend', 'weights.assignments']
    if (has(...weights)) {
      const total = weights.reduce((s, p) => s + num[p], 0)
      if (Math.abs(total - 100) > 1e-9) problem = `The weights must add up to 100. They add up to ${Number(total.toFixed(4))}.`
    }
    if (!problem && has('medium_from', 'high_from') && num.medium_from >= num.high_from) problem = 'Medium risk from must be lower than High risk from.'
  }
  return { errors, problem }
}

export function weightTotal(values) {
  const total = ['weights.model', 'weights.attendance', 'weights.trend', 'weights.assignments'].reduce((s, p) => s + (Number(values[p]) || 0), 0)
  return Number(total.toFixed(4))
}
