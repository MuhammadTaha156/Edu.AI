/** Dashboard formatting helpers. They only format values from the API; nothing here produces a statistic. */

/** "+2.4 pts vs Spring 2025-26" when both values exist, otherwise null (no comparison is shown). */
export function delta(current, previous, label) {
  if (current === null || current === undefined || previous === null || previous === undefined) return null
  const d = Math.round((current - previous) * 10) / 10
  return { text: `${d > 0 ? '+' : ''}${d} pts`, helper: label ? `vs ${label}` : 'vs previous term', tone: d > 0 ? 'positive' : d < 0 ? 'negative' : 'neutral' }
}

export function weekLabel(iso) {
  const [y, m, d] = iso.split('-').map(Number)
  return new Date(Date.UTC(y, m - 1, d)).toLocaleDateString(undefined, { month: 'short', day: 'numeric', timeZone: 'UTC' })
}

export function monthShort(ym) {
  const [y, m] = ym.split('-').map(Number)
  return new Date(Date.UTC(y, m - 1, 1)).toLocaleDateString(undefined, { month: 'short', year: '2-digit', timeZone: 'UTC' })
}

export const REASON_LABEL = { low_attendance: 'Low attendance', at_risk_marks: 'At Risk marks' }

/** Relative time for the activity feed ("5 minutes ago", "Yesterday", then a date). `now` is passed in (no clock in render). */
export function relativeTime(iso, now) {
  const then = new Date(iso).getTime()
  const minutes = Math.round((now - then) / 60000)
  if (minutes < 1) return 'Just now'
  if (minutes < 60) return `${minutes} minute${minutes === 1 ? '' : 's'} ago`
  const hours = Math.round(minutes / 60)
  if (hours < 24) return `${hours} hour${hours === 1 ? '' : 's'} ago`
  if (hours < 48) return 'Yesterday'
  return new Date(iso).toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' })
}

export function nowMs() {
  return Date.now()
}
