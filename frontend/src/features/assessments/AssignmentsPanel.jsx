import { useCallback, useState } from 'react'
import { listAll } from '../../api/academic'
import * as recordsApi from '../../api/records'
import BarChartCard from '../../components/charts/BarChartCard'
import Badge from '../../components/ui/Badge'
import Button from '../../components/ui/Button'
import Card, { CardHeader } from '../../components/ui/Card'
import DataTable from '../../components/ui/DataTable'
import EmptyState from '../../components/ui/EmptyState'
import Input from '../../components/ui/Input'
import Modal from '../../components/ui/Modal'
import Notice from '../../components/ui/Notice'
import Pagination from '../../components/ui/Pagination'
import Skeleton from '../../components/ui/Skeleton'
import { useToast } from '../../components/ui/useToast'
import { useAuth } from '../../hooks/useAuth'
import { usePagedList } from '../../hooks/usePagedList'
import { friendlyError } from '../../lib/errors'
import { WorkStatusBadge } from '../records/badges'
import { classLabel, formatDateTime, isoToLocalDateTime, localDateTimeToIso, num, pct } from '../records/format'
import { useLoad } from '../records/useLoad'
import { CompactSelect, ListError, Toolbar } from '../structure/shared'
import AssignmentForm from './AssignmentForm'
import { collectMarks } from './marks'
import MarksGrid from './MarksGrid'

const STATUS_OPTIONS = [
  { value: '', label: 'All statuses' },
  { value: 'active', label: 'Active' },
  { value: 'grading', label: 'Grading' },
  { value: 'completed', label: 'Completed' },
]

/** Marks entry for one assignment (design: "Quick Student Marks Entry"). Teachers edit; administrators read. */
function ScoresDialog({ assignmentId, canEdit, thresholds, onClose, onSaved }) {
  const toast = useToast()
  const detail = useLoad(() => recordsApi.getAssignment(assignmentId), [assignmentId])
  const [values, setValues] = useState(null)
  const [submitted, setSubmitted] = useState({})
  const [errors, setErrors] = useState({})
  const [failure, setFailure] = useState('')
  const [busy, setBusy] = useState(false)
  const a = detail.data
  const initial = a ? Object.fromEntries(a.scores.map((r) => [r.student.id, r.marks_obtained === null ? '' : String(r.marks_obtained)])) : {}
  const initialSubmitted = a ? Object.fromEntries(a.scores.map((r) => [r.student.id, isoToLocalDateTime(r.submitted_at)])) : {}
  const shown = values ?? initial
  const shownSubmitted = { ...initialSubmitted, ...submitted }

  async function save() {
    const { errors: found, entries } = collectMarks(a.scores, shown, initial, a.maximum_marks, { allowClear: true })
    const byId = Object.fromEntries(entries.map((e) => [e.student_id, e]))
    for (const r of a.scores) {
      const id = r.student.id
      if (submitted[id] !== undefined && submitted[id] !== initialSubmitted[id] && !byId[id] && (shown[id] ?? '') !== '') {
        byId[id] = { student_id: id, marks_obtained: Number(shown[id]) }
      }
    }
    const payload = Object.values(byId).map((e) => {
      const when = localDateTimeToIso(shownSubmitted[e.student_id])
      return e.marks_obtained === null ? e : { ...e, submitted_at: when || null }
    })
    setErrors(found)
    setFailure('')
    if (Object.keys(found).length) return
    if (!payload.length) {
      onClose()
      return
    }
    setBusy(true)
    try {
      const result = await recordsApi.saveAssignmentScores(a.id, payload)
      const s = result.saved
      toast.push({ title: 'Marks saved', message: `${s.added} added · ${s.changed} changed · ${s.removed} removed`, tone: 'success' })
      onSaved()
    } catch (error) {
      setFailure(friendlyError(error))
      setBusy(false)
    }
  }

  return (
    <Modal open onClose={busy ? () => {} : onClose} size="lg" title={a ? `Marks: ${a.title}` : 'Marks'}
      description={a ? `${classLabel(a.class)} · ${a.subject?.name} · Max ${num(a.maximum_marks)} · Deadline ${formatDateTime(a.deadline)}` : undefined}
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={busy}>{canEdit ? 'Cancel' : 'Close'}</Button>
          {canEdit ? <Button onClick={save} loading={busy} disabled={!a}>Save Marks</Button> : null}
        </>
      }>
      {detail.error ? <Notice tone="error">{friendlyError(detail.error)}</Notice> : null}
      {!a && !detail.error ? <Skeleton className="h-40 w-full" /> : null}
      {a ? (
        <div className="space-y-space-md">
          {a.scores.length === 0 ? <EmptyState title="No active students in this class" description="Students appear once they are enrolled." /> : (
            <MarksGrid caption={`Marks for ${a.title}`} rows={a.scores} values={shown} max={a.maximum_marks} thresholds={thresholds} errors={errors}
              disabled={!canEdit || busy} onChange={(id, v) => setValues((cur) => ({ ...(cur ?? initial), [id]: v }))}
              extra={{
                header: 'Submitted',
                render: (r) => (canEdit ? (
                  <Input aria-label={`Submitted at for ${r.student.full_name}`} type="datetime-local" value={shownSubmitted[r.student.id] ?? ''}
                    onChange={(e) => setSubmitted((cur) => ({ ...cur, [r.student.id]: e.target.value }))} className="h-10 w-52" disabled={busy} />
                ) : (
                  <span className="text-body-sm text-on-surface-variant">{r.submitted_at ? formatDateTime(r.submitted_at) : '—'}{r.late ? <Badge variant="warning" className="ml-1">Late</Badge> : null}</span>
                )),
              }} />
          )}
          <p className="text-body-sm text-on-surface-variant">
            {a.scored_active} of {a.roster_size} students graded. {canEdit ? 'Clear a value to remove that score. The submission time is optional and decides on-time or late.' : ''}
          </p>
          {failure ? <Notice tone="error">{failure}</Notice> : null}
        </div>
      ) : null}
    </Modal>
  )
}

function ClassChart({ filters, refresh }) {
  const all = useLoad(() => listAll(recordsApi.listAssignments, filters, 500), [filters, refresh])
  if (!all.data) return null
  const byClass = {}
  for (const a of all.data) {
    if (a.avg_pct === null || !a.class) continue
    const key = classLabel(a.class)
    byClass[key] = byClass[key] ?? { sum: 0, n: 0 }
    byClass[key].sum += a.avg_pct
    byClass[key].n += 1
  }
  const data = Object.entries(byClass).map(([name, v]) => ({ name, avg: Math.round((v.sum / v.n) * 10) / 10 }))
  if (!data.length) return null
  return (
    <BarChartCard title="Class-wise Performance" subtitle="Average assignment score per class (mean of each assignment's average)"
      data={data} series={[{ key: 'avg', label: 'Avg score' }]} valueSuffix="%" yDomain={[0, 100]} />
  )
}

/** Assignments tab (design: edu.ai_assignments_examinations). Teachers create, edit their own and enter marks. */
export default function AssignmentsPanel({ canEdit, classes, thresholds }) {
  const { user } = useAuth()
  const [classId, setClassId] = useState('')
  const [status, setStatus] = useState('')
  const filters = { class_id: classId, status }
  const list = usePagedList(recordsApi.listAssignments, { filters })
  const [dialog, setDialog] = useState(null) // { kind: 'create' | 'edit' | 'scores', assignment? }
  const [refresh, setRefresh] = useState(0)
  const reload = useCallback(() => {
    list.reload()
    setRefresh((r) => r + 1)
  }, [list])

  const columns = [
    { key: 'title', header: 'Title', render: (a) => <span className="font-medium">{a.title}</span> },
    { key: 'subject', header: 'Subject', render: (a) => a.subject?.name ?? '—' },
    { key: 'class', header: 'Class', render: (a) => classLabel(a.class) },
    { key: 'maximum_marks', header: 'Max marks', numeric: true, render: (a) => num(a.maximum_marks) },
    { key: 'deadline', header: 'Deadline', render: (a) => formatDateTime(a.deadline) },
    { key: 'graded', header: 'Graded', numeric: true, render: (a) => `${a.scored_active}/${a.roster_size}` },
    { key: 'avg_pct', header: 'Avg score', numeric: true, render: (a) => pct(a.avg_pct) },
    { key: 'status', header: 'Status', render: (a) => <WorkStatusBadge status={a.status} /> },
    {
      key: 'actions',
      header: 'Actions',
      align: 'right',
      render: (a) => (
        <div className="flex justify-end gap-space-xs">
          <Button size="sm" variant="ghost" onClick={() => setDialog({ kind: 'scores', assignment: a })} aria-label={`${canEdit ? 'Enter marks for' : 'View marks for'} ${a.title}`}>
            {canEdit ? 'Enter marks' : 'View marks'}
          </Button>
          {canEdit && a.created_by?.id === user?.id ? (
            <Button size="sm" variant="ghost" onClick={() => setDialog({ kind: 'edit', assignment: a })} aria-label={`Edit ${a.title}`}>Edit</Button>
          ) : null}
        </div>
      ),
    },
  ]
  const done = () => {
    setDialog(null)
    reload()
  }

  return (
    <>
      <Toolbar action={canEdit ? <Button icon="add" onClick={() => setDialog({ kind: 'create' })} disabled={!classes?.length}>Create Assignment</Button> : null}>
        <CompactSelect label="Filter by class" value={classId} onChange={setClassId}
          options={[{ value: '', label: 'All classes' }, ...(classes ?? []).map((c) => ({ value: c.id, label: classLabel(c) }))]} />
        <CompactSelect label="Filter by status" value={status} onChange={setStatus} options={STATUS_OPTIONS} />
      </Toolbar>
      <Card padding="none" className="mb-space-lg">
        <div className="flex items-start justify-between gap-space-md p-space-md">
          <CardHeader className="mb-0" title="Assignments" subtitle="Deadlines, average scores and grading progress across classes." />
          <Badge>{list.total} total</Badge>
        </div>
        <ListError error={list.error} onRetry={list.reload} />
        <DataTable caption="Assignments" columns={columns} rows={list.items} loading={list.loading}
          emptyState={<EmptyState title={classId || status ? 'No assignments match' : 'No assignments yet'}
            description={canEdit ? 'Create an assignment for one of your classes, then enter marks.' : 'Teachers create assignments for their classes.'} />} />
        {list.total > list.pageSize ? (
          <div className="border-t border-outline-variant p-space-md">
            <Pagination page={list.page} pageSize={list.pageSize} total={list.total} onPageChange={list.setPage} noun="assignments" />
          </div>
        ) : null}
      </Card>
      <ClassChart filters={{ class_id: classId }} refresh={refresh} />
      {dialog?.kind === 'create' ? <AssignmentForm classes={classes ?? []} onClose={() => setDialog(null)} onSaved={done} /> : null}
      {dialog?.kind === 'edit' ? <AssignmentForm assignment={dialog.assignment} classes={classes ?? []} onClose={() => setDialog(null)} onSaved={done} /> : null}
      {dialog?.kind === 'scores' ? (
        <ScoresDialog assignmentId={dialog.assignment.id} canEdit={canEdit} thresholds={thresholds} onClose={() => setDialog(null)} onSaved={done} />
      ) : null}
    </>
  )
}
