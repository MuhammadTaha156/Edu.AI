import { useState } from 'react'
import * as recordsApi from '../../api/records'
import Button from '../../components/ui/Button'
import Card, { CardHeader } from '../../components/ui/Card'
import Notice from '../../components/ui/Notice'
import Skeleton from '../../components/ui/Skeleton'
import { friendlyError } from '../../lib/errors'
import { addDays, num } from '../records/format'
import { useLoad } from '../records/useLoad'
import { formatDate } from '../structure/utils'
import CorrectEngagementDialog from './CorrectEngagementDialog'

/** A student's self-reported weekly study hours (D-03), shown to staff on the profile. Administrators can correct a week. */
export default function StudyHoursHistory({ studentId, canCorrect }) {
  const history = useLoad(() => recordsApi.getStudyHours(studentId), [studentId, 'study'])
  const [correcting, setCorrecting] = useState(null)
  return (
    <Card>
      <CardHeader title="Study hours (self-reported)" subtitle="Weekly hours the student reported. Self-reported values can be inaccurate." />
      {history.error ? <Notice tone="error">{friendlyError(history.error)}</Notice> : null}
      {history.loading ? <Skeleton className="h-16 w-full" /> : null}
      {history.data && history.data.items.length === 0 ? <p className="text-body-md text-on-surface-variant">Nothing reported yet.</p> : null}
      {history.data && history.data.items.length ? (
        <ul className="divide-y divide-outline-variant">
          {history.data.items.slice(0, 6).map((i) => (
            <li key={i.id} className="flex items-center justify-between gap-space-sm py-2 text-body-md">
              <span>{formatDate(i.period_start)} – {formatDate(addDays(i.period_start, 6))}</span>
              <span className="flex items-center gap-space-sm">
                <span className="tabular">{num(i.value)} h</span>
                {i.source === 'admin_correction' ? <span className="text-body-sm text-on-surface-variant">corrected</span> : null}
                {canCorrect ? <Button size="sm" variant="ghost" onClick={() => setCorrecting(i)} aria-label={`Correct week of ${formatDate(i.period_start)}`}>Correct</Button> : null}
              </span>
            </li>
          ))}
        </ul>
      ) : null}
      {correcting ? (
        <CorrectEngagementDialog record={correcting} label={`Week of ${formatDate(correcting.period_start)}`} unit="hours"
          onClose={() => setCorrecting(null)} onSaved={() => { setCorrecting(null); history.reload() }} />
      ) : null}
    </Card>
  )
}
