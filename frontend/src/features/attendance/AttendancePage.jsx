import { useMemo, useState } from 'react'
import { listAll } from '../../api/academic'
import * as recordsApi from '../../api/records'
import PageHeader from '../../components/layout/PageHeader'
import Avatar from '../../components/ui/Avatar'
import Badge from '../../components/ui/Badge'
import Button from '../../components/ui/Button'
import Card from '../../components/ui/Card'
import EmptyState from '../../components/ui/EmptyState'
import Icon from '../../components/ui/Icon'
import Input from '../../components/ui/Input'
import Notice from '../../components/ui/Notice'
import Select from '../../components/ui/Select'
import Skeleton from '../../components/ui/Skeleton'
import { useToast } from '../../components/ui/useToast'
import { useAuth } from '../../hooks/useAuth'
import { cn } from '../../lib/cn'
import { ROLES } from '../../lib/constants'
import { friendlyError } from '../../lib/errors'
import { classLabel, localToday, num, pct } from '../records/format'
import { AttendanceTab } from '../records/RecordTabs'
import { useLoad } from '../records/useLoad'
import { useClassDetail, useClasses } from '../records/useLookups'
import { formatDate } from '../structure/utils'

const NO_EDITS = Object.freeze({})
const STATUSES = [
  { value: 'present', label: 'Present', on: 'bg-primary-container text-on-primary' },
  { value: 'absent', label: 'Absent', on: 'bg-error text-on-error' },
  { value: 'leave', label: 'Leave', on: 'bg-warning text-on-primary' },
]

function StatusToggle({ name, value, onChange, disabled }) {
  return (
    <div role="radiogroup" aria-label={`Attendance for ${name}`} className="inline-flex rounded-lg border border-outline-variant p-0.5">
      {STATUSES.map((s) => (
        <button key={s.value} type="button" role="radio" aria-checked={value === s.value} disabled={disabled}
          onClick={() => onChange(s.value)}
          className={cn('rounded-md px-space-sm py-1 text-label-md transition-colors disabled:cursor-not-allowed',
            value === s.value ? s.on : 'text-on-surface-variant hover:bg-surface-container-low')}>
          {s.label}
        </button>
      ))}
    </div>
  )
}

/** Tiny line for the 30-day trend card (decorative; the value and the table carry the information). */
function Sparkline({ points }) {
  if (points.length < 2) return null
  const w = 120
  const h = 32
  const xs = points.map((_, i) => (i / (points.length - 1)) * w)
  const ys = points.map((p) => h - (p / 100) * h)
  return (
    <svg aria-hidden="true" width={w} height={h} viewBox={`0 0 ${w} ${h}`} className="text-primary-container">
      <polyline fill="none" stroke="currentColor" strokeWidth="2" points={xs.map((x, i) => `${x},${ys[i]}`).join(' ')} />
    </svg>
  )
}

function SummaryCards({ dayPct, summary }) {
  return (
    <div className="mb-space-lg grid gap-space-lg md:grid-cols-3">
      <Card padding="md">
        <div className="flex items-start justify-between">
          <div>
            <p className="text-label-md text-on-surface-variant">Selected day&apos;s attendance</p>
            <p className="tabular text-headline-md text-on-surface">{pct(dayPct)}</p>
            <p className="text-label-md text-on-surface-variant">Present ÷ (present + absent + leave)</p>
          </div>
          <span className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary-fixed text-primary"><Icon name="fact_check" size={20} /></span>
        </div>
      </Card>
      <Card padding="md">
        <div className="flex items-start justify-between">
          <div>
            <p className="text-label-md text-on-surface-variant">Low-attendance alerts</p>
            <p className="tabular text-headline-md text-on-surface">{summary ? `${summary.low_attendance.count} Student${summary.low_attendance.count === 1 ? '' : 's'}` : '—'}</p>
            {summary ? <Badge variant="danger">&lt; {num(summary.threshold)}% threshold</Badge> : null}
          </div>
          <span className="flex h-10 w-10 items-center justify-center rounded-lg bg-danger-container text-danger"><Icon name="warning" size={20} /></span>
        </div>
        {summary?.low_attendance.count ? (
          <p className="mt-space-xs truncate text-body-sm text-on-surface-variant">{summary.low_attendance.students.map((s) => s.full_name).join(', ')}</p>
        ) : null}
      </Card>
      <Card padding="md">
        <p className="text-label-md text-on-surface-variant">30-day trend</p>
        <div className="flex items-end justify-between gap-space-sm">
          <p className="tabular text-headline-md text-on-surface">{pct(summary?.last_30_days.pct)} <span className="text-body-sm text-on-surface-variant">30-day avg</span></p>
          <Sparkline points={(summary?.trend ?? []).map((t) => t.pct ?? 0)} />
        </div>
      </Card>
    </div>
  )
}

function StaffAttendance({ canRecord }) {
  const toast = useToast()
  const classes = useClasses()
  const [today] = useState(localToday)
  const [classId, setClassId] = useState('')
  const [chosenSubject, setSubjectId] = useState('')
  const [date, setDate] = useState(today)
  const [edits, setEdits] = useState({ key: '', statuses: {} })
  const [saving, setSaving] = useState(false)
  const [revision, setRevision] = useState(0)
  const detail = useClassDetail(classId)
  const subjects = detail?.subjects ?? []
  // A different class has different subjects: fall back to its first subject.
  const subjectId = subjects.some((s) => s.id === chosenSubject) ? chosenSubject : (subjects[0]?.id ?? '')
  const ready = Boolean(classId && subjectId && date && date <= today)
  const sheetKey = `${classId}|${subjectId}|${date}|${revision}`

  const sheet = useLoad(async () => {
    if (!ready) return null
    const [roster, saved, summary] = await Promise.all([
      recordsApi.getRoster(classId, { subject_id: subjectId }),
      listAll(recordsApi.listAttendance, { class_id: classId, subject_id: subjectId, date_from: date, date_to: date }, 300),
      recordsApi.getAttendanceClassSummary({ class_id: classId, subject_id: subjectId, date }),
    ])
    return { roster, saved: Object.fromEntries(saved.map((r) => [r.student.id, r.status])), summary }
  }, [sheetKey, ready])

  const statuses = edits.key === sheetKey ? edits.statuses : NO_EDITS
  const current = useMemo(() => {
    const out = {}
    for (const s of sheet.data?.roster.items ?? []) out[s.id] = statuses[s.id] ?? sheet.data.saved[s.id] ?? null
    return out
  }, [sheet.data, statuses])
  const marked = Object.values(current).filter(Boolean)
  const dayPct = marked.length ? (marked.filter((v) => v === 'present').length / marked.length) * 100 : null
  const unsaved = Object.keys(statuses).some((id) => statuses[id] !== sheet.data?.saved[id])
  const allMarked = (sheet.data?.roster.items.length ?? 0) > 0 && marked.length === sheet.data.roster.items.length

  const setStatus = (id, value) => setEdits((e) => ({ key: sheetKey, statuses: { ...(e.key === sheetKey ? e.statuses : {}), [id]: value } }))
  const markAllPresent = () => setEdits({ key: sheetKey, statuses: Object.fromEntries((sheet.data?.roster.items ?? []).map((s) => [s.id, 'present'])) })

  async function save() {
    setSaving(true)
    try {
      const records = sheet.data.roster.items.map((s) => ({ student_id: s.id, status: current[s.id] }))
      const result = await recordsApi.saveAttendance({ class_id: classId, subject_id: subjectId, date, records })
      toast.push({ title: 'Attendance saved', message: `${result.saved} students · ${pct(result.summary.pct)} present on ${formatDate(date)}`, tone: 'success' })
      setEdits({ key: '', statuses: {} })
      setRevision((r) => r + 1)
    } catch (error) {
      toast.push({ title: 'Attendance not saved', message: friendlyError(error), tone: 'error' })
    } finally {
      setSaving(false)
    }
  }

  const classOptions = [{ value: '', label: classes === null ? 'Loading classes…' : 'Choose a class' },
    ...(classes ?? []).map((c) => ({ value: c.id, label: `${classLabel(c)} (${c.department?.code ?? ''} · Sem ${c.semester})` }))]
  const subjectOptions = subjects.length ? subjects.map((s) => ({ value: s.id, label: `${s.code} · ${s.name}` })) : [{ value: '', label: classId ? 'No subjects in this class' : 'Choose a class first' }]

  return (
    <>
      <Card padding="md" className="mb-space-lg">
        <div className="grid items-end gap-space-md md:grid-cols-[1fr_1fr_1fr_auto]">
          <Select label="Select class" value={classId} onChange={(e) => setClassId(e.target.value)} options={classOptions} />
          <Select label="Select subject" value={subjectId} onChange={(e) => setSubjectId(e.target.value)} options={subjectOptions} disabled={!subjects.length} />
          <Input label="Select date" type="date" max={today} value={date} onChange={(e) => setDate(e.target.value)}
            error={date > today ? 'Attendance cannot be recorded for a future date.' : undefined} />
          {canRecord ? (
            <Button icon="check" onClick={save} loading={saving} disabled={!sheet.data || !allMarked || !sheet.data.roster.items.length}>Save Attendance</Button>
          ) : null}
        </div>
        {classes && classes.length === 0 ? (
          <p className="mt-space-sm text-body-sm text-on-surface-variant">
            {canRecord ? 'You are not assigned to any active class yet. An administrator assigns teachers to classes.' : 'No active classes exist yet.'}
          </p>
        ) : null}
        {!canRecord ? <p className="mt-space-sm text-body-sm text-on-surface-variant">Administrators can view attendance. Teachers assigned to the class record it.</p> : null}
      </Card>

      {!ready ? (
        <Card><EmptyState icon="fact_check" title="Choose a class, subject and date" description="The class roster appears here with each student's attendance for the subject." /></Card>
      ) : sheet.error ? (
        <Notice tone="error" title="Could not load the class roster">
          {friendlyError(sheet.error)} <button type="button" className="text-primary underline" onClick={sheet.reload}>Try again</button>
        </Notice>
      ) : !sheet.data ? (
        <Skeleton className="h-64 w-full" />
      ) : (
        <>
          <SummaryCards dayPct={dayPct} summary={sheet.data.summary} />
          {sheet.data.summary.term === null ? <Notice tone="warning" className="mb-space-md">No academic term covers this date, so attendance cannot be saved for it.</Notice> : null}
          <Card padding="none">
            <div className="flex flex-wrap items-center justify-between gap-space-sm p-space-md">
              <div className="flex items-center gap-space-sm">
                <h2 className="text-title-md text-on-surface">Class Roster</h2>
                <Badge>{sheet.data.roster.total} Students</Badge>
                {unsaved ? <Badge variant="warning">Unsaved changes</Badge> : null}
                {!unsaved && Object.keys(sheet.data.saved).length ? <Badge variant="success">Saved</Badge> : null}
              </div>
              {canRecord ? <Button variant="secondary" icon="check" onClick={markAllPresent} disabled={!sheet.data.roster.items.length}>Mark All Present</Button> : null}
            </div>
            {sheet.data.roster.items.length === 0 ? (
              <EmptyState title="No active students in this class" description="Add students to the class from the Students page." />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full min-w-[640px] border-collapse text-body-md">
                  <caption className="sr-only">Attendance for {formatDate(date)}</caption>
                  <thead>
                    <tr className="border-b border-t border-outline-variant bg-surface">
                      {['Student ID', 'Student name', 'Current attendance %', 'Status'].map((h, i) => (
                        <th key={h} scope="col" className={cn('px-space-md py-space-sm text-label-sm uppercase text-on-surface-variant', i === 3 ? 'text-right' : 'text-left')}>{h}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-outline-variant">
                    {sheet.data.roster.items.map((s) => {
                      const low = s.below_threshold
                      return (
                        <tr key={s.id} className="hover:bg-surface">
                          <td className="tabular px-space-md py-space-md">{s.student_code}</td>
                          <td className="px-space-md py-space-md">
                            <span className="flex items-center gap-space-sm"><Avatar name={s.full_name} size="sm" />{s.full_name}</span>
                          </td>
                          <td className="px-space-md py-space-md">
                            <span className="flex items-center gap-space-sm">
                              <span className={cn('tabular w-14', low && 'text-error')}>{pct(s.attendance_pct)}</span>
                              <span className="h-1.5 w-28 overflow-hidden rounded-full bg-surface-container" aria-hidden="true">
                                <span className={cn('block h-full rounded-full', low ? 'bg-error' : 'bg-primary-container')} style={{ width: `${s.attendance_pct ?? 0}%` }} />
                              </span>
                            </span>
                          </td>
                          <td className="px-space-md py-space-md text-right">
                            <StatusToggle name={s.full_name} value={current[s.id]} onChange={(v) => setStatus(s.id, v)} disabled={!canRecord || saving} />
                          </td>
                        </tr>
                      )
                    })}
                  </tbody>
                </table>
              </div>
            )}
            {canRecord && sheet.data.roster.items.length && !allMarked ? (
              <p className="border-t border-outline-variant p-space-md text-body-sm text-on-surface-variant">Mark every student before saving ({marked.length} of {sheet.data.roster.items.length} marked).</p>
            ) : null}
          </Card>
        </>
      )}
    </>
  )
}

/** Attendance Management (design: edu.ai_attendance_management). Teachers record; administrators view; students see their own. */
export default function AttendancePage() {
  const { role } = useAuth()
  if (role === ROLES.STUDENT) {
    return (
      <>
        <PageHeader description="Your attendance by subject and day. Leave counts as a held class that was not attended." />
        <AttendanceTab studentId="me" />
      </>
    )
  }
  return <StaffAttendance canRecord={role === ROLES.TEACHER} />
}
