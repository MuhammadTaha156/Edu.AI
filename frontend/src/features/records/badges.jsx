import Badge from '../../components/ui/Badge'
import { PERFORMANCE_CATEGORY_VARIANT } from '../../lib/constants'

/** Observed performance category from marks (D-04). Not a prediction and not a risk level. */
export function CategoryBadge({ category }) {
  if (!category) return <span className="text-on-surface-variant">—</span>
  return <Badge variant={PERFORMANCE_CATEGORY_VARIANT[category]}>{category}</Badge>
}

const STATUS = {
  active: { label: 'Active', variant: 'primary' },
  grading: { label: 'Grading', variant: 'warning' },
  completed: { label: 'Completed', variant: 'success' },
}

/** Derived assignment / exam-session status. "Upcoming" and "Scheduled" are not part of v1. */
export function WorkStatusBadge({ status }) {
  const s = STATUS[status]
  return s ? <Badge variant={s.variant}>{s.label}</Badge> : null
}

const STATE = {
  graded: { label: 'Graded', variant: 'success' },
  late: { label: 'Graded (late)', variant: 'warning' },
  missing: { label: 'Missing', variant: 'danger' },
  open: { label: 'Open', variant: 'primary' },
}

export function SubmissionBadge({ state }) {
  const s = STATE[state]
  return s ? <Badge variant={s.variant}>{s.label}</Badge> : null
}

export function StudentStatusBadge({ status }) {
  return <Badge variant={status === 'active' ? 'success' : 'neutral'}>{status === 'active' ? 'Active' : 'Inactive'}</Badge>
}
