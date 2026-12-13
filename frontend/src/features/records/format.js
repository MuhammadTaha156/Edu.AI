/** Formatting and date helpers shared by the Phase 5 screens. Dates are calendar dates ("YYYY-MM-DD"). */

export function pct(value, digits = 1) {
  return value === null || value === undefined ? '—' : `${Number(value).toFixed(digits).replace(/\.0$/, '')}%`
}

export function num(value) {
  return value === null || value === undefined ? '—' : String(Number(value)).replace(/\.0$/, '')
}

function pad(n) {
  return String(n).padStart(2, '0')
}

/** Today in the browser's time zone, as YYYY-MM-DD. */
export function localToday() {
  const d = new Date()
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
}

/** Monday of the week containing `iso` (default: today), as YYYY-MM-DD. */
export function mondayOf(iso = localToday()) {
  const [y, m, d] = iso.split('-').map(Number)
  const date = new Date(Date.UTC(y, m - 1, d))
  date.setUTCDate(date.getUTCDate() - ((date.getUTCDay() + 6) % 7))
  return date.toISOString().slice(0, 10)
}

export function addDays(iso, days) {
  const [y, m, d] = iso.split('-').map(Number)
  const date = new Date(Date.UTC(y, m - 1, d + days))
  return date.toISOString().slice(0, 10)
}

/** First day of the month containing `iso`, or `offset` months away. */
export function monthStart(iso = localToday(), offset = 0) {
  const [y, m] = iso.split('-').map(Number)
  const date = new Date(Date.UTC(y, m - 1 + offset, 1))
  return date.toISOString().slice(0, 10)
}

export function monthLabel(iso) {
  const [y, m] = iso.split('-').map(Number)
  return new Date(Date.UTC(y, m - 1, 1)).toLocaleDateString(undefined, { month: 'long', year: 'numeric', timeZone: 'UTC' })
}

/** "2026-11-25T17:00" from <input type="datetime-local"> -> ISO string with the browser's offset. */
export function localDateTimeToIso(value) {
  if (!value) return ''
  const d = new Date(value)
  return Number.isNaN(d.getTime()) ? '' : d.toISOString()
}

/** ISO datetime -> value for <input type="datetime-local"> in the browser's time zone. */
export function isoToLocalDateTime(iso) {
  if (!iso) return ''
  const d = new Date(iso)
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`
}

export function formatDateTime(iso) {
  if (!iso) return '—'
  const d = new Date(iso)
  return d.toLocaleString(undefined, { year: 'numeric', month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' })
}

export function classLabel(c) {
  return c ? `${c.class_name} · ${c.section}` : '—'
}

/** Category from settings thresholds (D-04), for live feedback while typing marks. The server computes the stored one. */
export function categoryFor(percent, thresholds) {
  if (percent === null || percent === undefined || Number.isNaN(percent) || !thresholds) return null
  if (percent < thresholds.at_risk_below) return 'At Risk'
  if (percent >= thresholds.good_from) return 'Good'
  return 'Average'
}

export const EXAM_TYPES = [
  { value: 'quiz', label: 'Quiz' },
  { value: 'midterm', label: 'Midterm' },
  { value: 'final', label: 'Final' },
  { value: 'previous', label: 'Previous examination' },
]

export const EXAM_TYPE_LABEL = Object.fromEntries(EXAM_TYPES.map((t) => [t.value, t.label]))
