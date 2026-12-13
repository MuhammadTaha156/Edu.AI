export const STATUS_OPTIONS = [
  { value: '', label: 'All statuses' },
  { value: 'active', label: 'Active' },
  { value: 'inactive', label: 'Inactive' },
]

/** "2025-08-01" -> "Aug 1, 2025" (dates are calendar dates, shown without time-zone shifts). */
export function formatDate(iso) {
  if (!iso) return '—'
  const [y, m, d] = iso.split('-').map(Number)
  return new Date(Date.UTC(y, m - 1, d)).toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: 'numeric', timeZone: 'UTC' })
}

/** ISO timestamp -> local date and time, or a dash. */
export function formatDateTime(iso) {
  if (!iso) return '—'
  const d = new Date(iso)
  return Number.isNaN(d.getTime()) ? '—' : d.toLocaleString(undefined, { year: 'numeric', month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' })
}

/** "2025-26" style academic year for a date: years start in July. */
export function academicYearFor(date = new Date()) {
  const y = date.getUTCFullYear()
  const start = date.getUTCMonth() >= 6 ? y : y - 1
  return `${start}-${String((start + 1) % 100).padStart(2, '0')}`
}

export const ACADEMIC_YEAR_PATTERN = /^(\d{4})-(\d{2})$/

/** Client-side check matching the server rule: consecutive years such as 2025-26. Returns an error message or ''. */
export function academicYearError(value) {
  const m = ACADEMIC_YEAR_PATTERN.exec(value.trim())
  if (!m) return 'Use the form 2025-26.'
  if (Number(m[2]) !== (Number(m[1]) + 1) % 100) return 'Use consecutive years, for example 2025-26.'
  return ''
}
