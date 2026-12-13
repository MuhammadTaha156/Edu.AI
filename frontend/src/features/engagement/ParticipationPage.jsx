import { useState } from 'react'
import * as recordsApi from '../../api/records'
import PageHeader from '../../components/layout/PageHeader'
import Avatar from '../../components/ui/Avatar'
import Badge from '../../components/ui/Badge'
import Button from '../../components/ui/Button'
import Card from '../../components/ui/Card'
import EmptyState from '../../components/ui/EmptyState'
import Notice from '../../components/ui/Notice'
import Select from '../../components/ui/Select'
import Skeleton from '../../components/ui/Skeleton'
import { useToast } from '../../components/ui/useToast'
import { useAuth } from '../../hooks/useAuth'
import { cn } from '../../lib/cn'
import { ROLES } from '../../lib/constants'
import { friendlyError } from '../../lib/errors'
import { classLabel, monthLabel, monthStart } from '../records/format'
import { useLoad } from '../records/useLoad'
import { useClassDetail, useClasses } from '../records/useLookups'
import CorrectEngagementDialog from './CorrectEngagementDialog'

const RUBRIC = [
  { range: '0–39', text: 'Rarely participates' },
  { range: '40–59', text: 'Participates occasionally' },
  { range: '60–79', text: 'Participates regularly' },
  { range: '80–100', text: 'Participates consistently' },
]
const NO_EDITS = Object.freeze({})

/**
 * Class participation grid (decision D-03; design addition). A teacher assigned to the class records one whole-number
 * score (0 to 100) per student, subject and month, for this month or last month. Administrators view and correct.
 */
export default function ParticipationPage() {
  const toast = useToast()
  const { role } = useAuth()
  const isTeacher = role === ROLES.TEACHER
  const classes = useClasses()
  const [months] = useState(() => [monthStart(), monthStart(undefined, -1)])
  const [classId, setClassId] = useState('')
  const [chosenSubject, setSubjectId] = useState('')
  const [month, setMonth] = useState(months[0])
  const [edits, setEdits] = useState({ key: '', values: {} })
  const [errors, setErrors] = useState({})
  const [busy, setBusy] = useState(false)
  const [correcting, setCorrecting] = useState(null)
  const detail = useClassDetail(classId)
  const subjects = detail?.subjects ?? []
  const subjectId = subjects.some((s) => s.id === chosenSubject) ? chosenSubject : (subjects[0]?.id ?? '')
  const key = `${classId}|${subjectId}|${month}`
  const grid = useLoad(() => (classId && subjectId ? recordsApi.getParticipation({ class_id: classId, subject_id: subjectId, period_start: month }) : Promise.resolve(null)), [key])
  const values = edits.key === key ? edits.values : NO_EDITS
  const valueOf = (item) => values[item.student.id] ?? (item.score === null ? '' : String(item.score))
  const editable = isTeacher && grid.data?.editable

  async function save() {
    const found = {}
    const records = []
    for (const item of grid.data.items) {
      const raw = valueOf(item).trim()
      if (raw === '' || raw === String(item.score ?? '')) continue
      const n = Number(raw)
      if (!Number.isInteger(n) || n < 0 || n > 100) found[item.student.id] = 'Whole number 0–100.'
      else records.push({ student_id: item.student.id, score: n })
    }
    setErrors(found)
    if (Object.keys(found).length || !records.length) return
    setBusy(true)
    try {
      const r = await recordsApi.saveParticipation({ class_id: classId, subject_id: subjectId, period_start: month, records })
      toast.push({ title: 'Participation saved', message: `${r.created} new · ${r.updated} updated for ${monthLabel(month)}`, tone: 'success' })
      setEdits({ key: '', values: {} })
      grid.reload()
    } catch (error) {
      toast.push({ title: 'Participation not saved', message: friendlyError(error), tone: 'error' })
    } finally {
      setBusy(false)
    }
  }

  return (
    <>
      <PageHeader description="Monthly class participation per student and subject, recorded by the class's teachers (D-03). It is a teacher's judgement, so use the rubric consistently." />
      <Card padding="md" className="mb-space-lg">
        <div className="grid items-end gap-space-md md:grid-cols-[1fr_1fr_1fr_auto]">
          <Select label="Class" value={classId} onChange={(e) => setClassId(e.target.value)}
            options={[{ value: '', label: classes === null ? 'Loading classes…' : 'Choose a class' }, ...(classes ?? []).map((c) => ({ value: c.id, label: classLabel(c) }))]} />
          <Select label="Subject" value={subjectId} onChange={(e) => setSubjectId(e.target.value)} disabled={!subjects.length}
            options={subjects.length ? subjects.map((s) => ({ value: s.id, label: `${s.code} · ${s.name}` })) : [{ value: '', label: 'Choose a class first' }]} />
          <Select label="Month" value={month} onChange={(e) => setMonth(e.target.value)}
            options={months.map((m, i) => ({ value: m, label: `${monthLabel(m)}${i === 0 ? ' (this month)' : ''}` }))} />
          {isTeacher ? <Button onClick={save} loading={busy} disabled={!editable}>Save participation</Button> : null}
        </div>
        <div className="mt-space-md flex flex-wrap gap-space-sm" aria-label="Rubric">
          {RUBRIC.map((r) => <Badge key={r.range}>{r.range}: {r.text}</Badge>)}
        </div>
      </Card>
      {!classId || !subjectId ? (
        <Card><EmptyState icon="group" title="Choose a class and subject" description={classes?.length === 0 ? 'You are not assigned to any active class yet.' : 'The students of the class appear here with this month’s score.'} /></Card>
      ) : grid.error ? (
        <Notice tone="error" title="Could not load participation">{friendlyError(grid.error)}</Notice>
      ) : !grid.data ? <Skeleton className="h-48 w-full" /> : (
        <Card padding="none">
          <div className="flex flex-wrap items-center justify-between gap-space-sm p-space-md">
            <h2 className="text-title-md text-on-surface">{monthLabel(month)} · {grid.data.subject?.name}</h2>
            <Badge>{grid.data.items.length} Students</Badge>
          </div>
          {grid.data.items.length === 0 ? <EmptyState title="No active students in this class" description="Enroll students first." /> : (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[560px] border-collapse text-body-md">
                <caption className="sr-only">Participation scores</caption>
                <thead>
                  <tr className="border-b border-t border-outline-variant bg-surface">
                    {['Student ID', 'Student name', 'Score (0–100)', 'Recorded'].map((h) => (
                      <th key={h} scope="col" className="px-space-md py-space-sm text-left text-label-sm uppercase text-on-surface-variant">{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-outline-variant">
                  {grid.data.items.map((item) => (
                    <tr key={item.student.id}>
                      <td className="tabular px-space-md py-space-sm">{item.student.student_code}</td>
                      <td className="px-space-md py-space-sm"><span className="flex items-center gap-space-sm"><Avatar name={item.student.full_name} size="sm" />{item.student.full_name}</span></td>
                      <td className="px-space-md py-space-sm">
                        <input type="number" inputMode="numeric" min="0" max="100" step="1" value={valueOf(item)} disabled={!editable || busy}
                          aria-label={`Participation for ${item.student.full_name}`} aria-invalid={errors[item.student.id] ? true : undefined}
                          onChange={(e) => setEdits((cur) => ({ key, values: { ...(cur.key === key ? cur.values : {}), [item.student.id]: e.target.value } }))}
                          className={cn('tabular h-10 w-24 rounded-lg border bg-surface-container-lowest px-space-sm text-right disabled:bg-surface',
                            errors[item.student.id] ? 'border-error' : 'border-outline-variant')} />
                        {errors[item.student.id] ? <p role="alert" className="mt-1 text-body-sm text-error">{errors[item.student.id]}</p> : null}
                      </td>
                      <td className="px-space-md py-space-sm text-body-sm text-on-surface-variant">
                        {item.record_id ? (
                          <span className="flex items-center gap-space-sm">
                            {item.source === 'admin_correction' ? 'Corrected' : 'Recorded'}{item.revision > 1 ? ` · revision ${item.revision}` : ''}
                            {role === ROLES.ADMIN ? <Button size="sm" variant="ghost" onClick={() => setCorrecting(item)} aria-label={`Correct ${item.student.full_name}`}>Correct</Button> : null}
                          </span>
                        ) : 'Not recorded'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          <p className="border-t border-outline-variant p-space-md text-body-sm text-on-surface-variant">
            {isTeacher ? (grid.data.editable ? 'Scores for this month and last month can be changed. Each change is kept in the audit log.' : 'This month is outside the entry window.') : 'Administrators correct individual values with a reason.'}
          </p>
        </Card>
      )}
      {correcting ? (
        <CorrectEngagementDialog record={{ id: correcting.record_id, value: correcting.score }} label={`${correcting.student.full_name}, ${monthLabel(month)}`} unit="points"
          onClose={() => setCorrecting(null)} onSaved={() => { setCorrecting(null); grid.reload() }} />
      ) : null}
      <p className="mt-space-md text-body-sm text-on-surface-variant">These values become prediction inputs from Phase 10. They are recorded now so the history exists.</p>
    </>
  )
}
