import { num } from '../records/format'

/** Client checks before sending marks. Returns { errors, entries } where entries are the changed, valid values. */
export function collectMarks(rows, values, initial, max, { allowClear = false } = {}) {
  const errors = {}
  const entries = []
  for (const r of rows) {
    const id = r.student.id
    const raw = (values[id] ?? '').toString().trim()
    const before = initial[id] ?? ''
    if (raw === String(before)) continue
    if (raw === '') {
      if (allowClear && before !== '') entries.push({ student_id: id, marks_obtained: null })
      continue
    }
    const value = Number(raw)
    if (!Number.isFinite(value) || value < 0) errors[id] = 'Enter 0 or more.'
    else if (value > max) errors[id] = `At most ${num(max)}.`
    else entries.push({ student_id: id, marks_obtained: value })
  }
  return { errors, entries }
}
