import { useState } from 'react'
import * as recordsApi from '../../api/records'
import Badge from '../../components/ui/Badge'
import Button from '../../components/ui/Button'
import Card from '../../components/ui/Card'
import DataTable from '../../components/ui/DataTable'
import EmptyState from '../../components/ui/EmptyState'
import Input from '../../components/ui/Input'
import Modal from '../../components/ui/Modal'
import Notice from '../../components/ui/Notice'
import Pagination from '../../components/ui/Pagination'
import Select from '../../components/ui/Select'
import Skeleton from '../../components/ui/Skeleton'
import { useToast } from '../../components/ui/useToast'
import { usePagedList } from '../../hooks/usePagedList'
import { fieldErrors, friendlyError } from '../../lib/errors'
import { WorkStatusBadge } from '../records/badges'
import { classLabel, EXAM_TYPE_LABEL, EXAM_TYPES, localToday, num, pct } from '../records/format'
import { useLoad } from '../records/useLoad'
import { useClassDetail, useTerms } from '../records/useLookups'
import { CompactSelect, ListError, Toolbar } from '../structure/shared'
import { formatDate } from '../structure/utils'
import { collectMarks } from './marks'
import MarksGrid from './MarksGrid'

const FIELDS = { class_id: 'classId', subject_id: 'subjectId', term_id: 'termId', exam_type: 'examType', exam_title: 'examTitle',
  exam_date: 'examDate', total_marks: 'totalMarks' }

/** "Add Examination Results": session details, then a numeric marks grid for the class roster (design addition). */
function NewSessionDialog({ classes, thresholds, onClose, onSaved }) {
  const toast = useToast()
  const terms = useTerms()
  const [today] = useState(localToday)
  const [step, setStep] = useState(1)
  const [values, setValues] = useState({ classId: '', subjectId: '', termId: '', examType: 'midterm', examTitle: '', examDate: today, totalMarks: '' })
  const [marks, setMarks] = useState({})
  const [errors, setErrors] = useState({})
  const [markErrors, setMarkErrors] = useState({})
  const [failure, setFailure] = useState('')
  const [busy, setBusy] = useState(false)
  const detail = useClassDetail(values.classId)
  const cls = classes.find((c) => c.id === values.classId)
  const subjects = (detail?.subjects ?? []).filter((s) => s.status === 'active')
  const yearTerms = (terms ?? []).filter((t) => !cls || t.academic_year === cls.academic_year)
  const termId = yearTerms.some((t) => t.id === values.termId) ? values.termId : (yearTerms.find((t) => t.is_current)?.id ?? yearTerms[0]?.id ?? '')
  const roster = useLoad(() => (step === 2 ? recordsApi.getRoster(values.classId) : Promise.resolve(null)), [step, values.classId])
  const set = (field) => (e) => setValues((v) => ({ ...v, [field]: e.target.value }))
  const total = Number(values.totalMarks)

  function next() {
    const found = {}
    if (!values.classId) found.classId = 'Choose a class.'
    if (!values.subjectId) found.subjectId = 'Choose a subject.'
    if (!termId) found.termId = 'Choose the academic term.'
    const title = values.examTitle.trim()
    if (title.length < 2 || title.length > 120) found.examTitle = 'Enter a title of 2 to 120 characters.'
    if (!values.examDate) found.examDate = 'Choose the exam date.'
    else if (values.examDate > today) found.examDate = 'Results cannot be entered for a future exam date.'
    if (!(total > 0 && total <= 1000)) found.totalMarks = 'Enter more than 0 and at most 1000.'
    setErrors(found)
    if (!Object.keys(found).length) setStep(2)
  }

  async function save() {
    const rows = (roster.data?.items ?? []).map((s) => ({ student: s }))
    const { errors: found, entries } = collectMarks(rows, marks, {}, total)
    setMarkErrors(found)
    setFailure('')
    if (Object.keys(found).length) return
    if (!entries.length) {
      setFailure('Enter marks for at least one student.')
      return
    }
    setBusy(true)
    try {
      const result = await recordsApi.createExamSession({
        class_id: values.classId, subject_id: values.subjectId, term_id: termId, exam_type: values.examType,
        exam_title: values.examTitle.trim(), exam_date: values.examDate, total_marks: total, records: entries,
      })
      toast.push({ title: 'Results saved', message: `${result.saved} results · average ${pct(result.avg_pct)}`, tone: 'success' })
      onSaved()
    } catch (error) {
      const mapped = fieldErrors(error, FIELDS)
      if (Object.keys(mapped).length && !Object.keys(mapped).some((k) => k.startsWith('records'))) {
        setErrors(mapped)
        setStep(1)
      } else setFailure(friendlyError(error))
      setBusy(false)
    }
  }

  return (
    <Modal open onClose={busy ? () => {} : onClose} size="lg" title="Add Examination Results"
      description={step === 1 ? 'Step 1 of 2: the exam session.' : `Step 2 of 2: marks out of ${num(total)}. Leave a student blank to enter their result later.`}
      footer={step === 1 ? (
        <>
          <Button variant="secondary" onClick={onClose}>Cancel</Button>
          <Button onClick={next} disabled={terms === null}>Next: enter marks</Button>
        </>
      ) : (
        <>
          <Button variant="secondary" onClick={() => setStep(1)} disabled={busy}>Back</Button>
          <Button onClick={save} loading={busy} disabled={!roster.data?.items.length}>Save results</Button>
        </>
      )}>
      {step === 1 ? (
        <div className="space-y-space-md">
          <div className="grid gap-space-md sm:grid-cols-2">
            <Select label="Class" value={values.classId} onChange={(e) => setValues((v) => ({ ...v, classId: e.target.value, subjectId: '' }))} error={errors.classId}
              options={[{ value: '', label: 'Choose a class' }, ...classes.map((c) => ({ value: c.id, label: classLabel(c) }))]} />
            <Select label="Subject" value={values.subjectId} onChange={set('subjectId')} error={errors.subjectId} disabled={!subjects.length}
              options={[{ value: '', label: values.classId ? 'Choose a subject' : 'Choose a class first' }, ...subjects.map((s) => ({ value: s.id, label: `${s.code} · ${s.name}` }))]} />
            <Select label="Academic term" value={termId} onChange={set('termId')} error={errors.termId}
              options={yearTerms.length ? yearTerms.map((t) => ({ value: t.id, label: `${t.label}${t.is_current ? ' (current)' : ''}` })) : [{ value: '', label: 'No term for this class year' }]} />
            <Select label="Exam type" value={values.examType} onChange={set('examType')} options={EXAM_TYPES}
              hint={values.examType === 'previous' ? 'Earlier examination marks. The date may be before the term.' : undefined} />
          </div>
          <Input label="Exam title" value={values.examTitle} onChange={set('examTitle')} error={errors.examTitle} placeholder="Midterm: ML Foundations" />
          <div className="grid gap-space-md sm:grid-cols-2">
            <Input label="Exam date" type="date" max={today} value={values.examDate} onChange={set('examDate')} error={errors.examDate} />
            <Input label="Total marks" type="number" inputMode="decimal" min="0" step="0.5" value={values.totalMarks} onChange={set('totalMarks')} error={errors.totalMarks} />
          </div>
          {failure ? <Notice tone="error">{failure}</Notice> : null}
        </div>
      ) : roster.data ? (
        <div className="space-y-space-md">
          {roster.data.items.length ? (
            <MarksGrid caption="Examination marks" rows={roster.data.items.map((s) => ({ student: s }))} values={marks} max={total} thresholds={thresholds}
              errors={markErrors} disabled={busy} onChange={(id, v) => setMarks((m) => ({ ...m, [id]: v }))} />
          ) : <EmptyState title="No active students in this class" description="Enroll students before entering results." />}
          {failure ? <Notice tone="error">{failure}</Notice> : null}
        </div>
      ) : <Skeleton className="h-40 w-full" />}
    </Modal>
  )
}

/** One exam session: teachers add missing results or correct marks; administrators correct with a reason. Every correction is audited. */
function SessionDialog({ groupId, role, thresholds, onClose, onSaved }) {
  const toast = useToast()
  const session = useLoad(() => recordsApi.getExamSession(groupId), [groupId])
  const [values, setValues] = useState(null)
  const [reason, setReason] = useState('')
  const [errors, setErrors] = useState({})
  const [failure, setFailure] = useState('')
  const [busy, setBusy] = useState(false)
  const s = session.data
  const initial = s ? Object.fromEntries(s.results.map((r) => [r.student.id, r.marks_obtained === null ? '' : String(r.marks_obtained)])) : {}
  const shown = values ?? initial
  const canEdit = role === 'teacher' || role === 'admin'

  async function save() {
    const { errors: found, entries } = collectMarks(s.results, shown, initial, s.total_marks)
    setErrors(found)
    setFailure('')
    if (Object.keys(found).length) return
    if (!entries.length) {
      onClose()
      return
    }
    setBusy(true)
    try {
      if (role === 'teacher') {
        const result = await recordsApi.saveExamResults(groupId, entries)
        toast.push({ title: 'Results saved', message: `${result.saved.added} added · ${result.saved.corrected} corrected`, tone: 'success' })
      } else {
        const byStudent = Object.fromEntries(s.results.map((r) => [r.student.id, r]))
        const corrections = entries.filter((e) => byStudent[e.student_id].record_id)
        if (corrections.length !== entries.length) {
          setFailure('Administrators can correct existing marks only. Teachers of the class enter new results.')
          setBusy(false)
          return
        }
        for (const e of corrections) await recordsApi.correctRecord(byStudent[e.student_id].record_id, { marks_obtained: e.marks_obtained, reason: reason.trim() || null })
        toast.push({ title: 'Marks corrected', message: `${corrections.length} result${corrections.length === 1 ? '' : 's'} changed`, tone: 'success' })
      }
      onSaved()
    } catch (error) {
      setFailure(friendlyError(error))
      setBusy(false)
    }
  }

  return (
    <Modal open onClose={busy ? () => {} : onClose} size="lg" title={s ? s.exam_title : 'Exam session'}
      description={s ? `${EXAM_TYPE_LABEL[s.exam_type]} · ${classLabel(s.class)} · ${s.subject?.name} · ${formatDate(s.exam_date)} · out of ${num(s.total_marks)}` : undefined}
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={busy}>{canEdit ? 'Cancel' : 'Close'}</Button>
          {canEdit ? <Button onClick={save} loading={busy} disabled={!s}>{role === 'admin' ? 'Save corrections' : 'Save results'}</Button> : null}
        </>
      }>
      {session.error ? <Notice tone="error">{friendlyError(session.error)}</Notice> : null}
      {!s && !session.error ? <Skeleton className="h-40 w-full" /> : null}
      {s ? (
        <div className="space-y-space-md">
          <div className="flex flex-wrap items-center gap-space-sm text-body-sm text-on-surface-variant">
            <WorkStatusBadge status={s.status} /><span>{s.recorded} of {s.roster_size} recorded</span><span>Average {pct(s.avg_pct)}</span>
          </div>
          <MarksGrid caption={`Results for ${s.exam_title}`} rows={s.results} values={shown} max={s.total_marks} thresholds={thresholds} errors={errors}
            disabled={!canEdit || busy} onChange={(id, v) => setValues((cur) => ({ ...(cur ?? initial), [id]: v }))}
            extra={{ header: 'Note', render: (r) => (r.corrected_at ? <Badge>Corrected</Badge> : r.record_id ? null : <span className="text-body-sm text-on-surface-variant">Not recorded</span>) }} />
          {role === 'admin' ? <Input label="Reason for the correction" value={reason} onChange={(e) => setReason(e.target.value)} hint="Recorded in the audit log." /> : null}
          <p className="text-body-sm text-on-surface-variant">Results are never deleted. Changing a recorded mark is a correction and is written to the audit log with the old and new value.</p>
          {failure ? <Notice tone="error">{failure}</Notice> : null}
        </div>
      ) : null}
    </Modal>
  )
}

/** Examinations tab: exam sessions grouped from academic records (no scheduling in v1, so no "Upcoming"). */
export default function ExaminationsPanel({ role, classes, thresholds }) {
  const [classId, setClassId] = useState('')
  const [examType, setExamType] = useState('')
  const list = usePagedList(recordsApi.listExamSessions, { filters: { class_id: classId, exam_type: examType } })
  const [dialog, setDialog] = useState(null)
  const canRecord = role === 'teacher'
  const columns = [
    { key: 'exam_title', header: 'Examination', render: (x) => <span className="font-medium">{x.exam_title}</span> },
    { key: 'exam_type', header: 'Type', render: (x) => EXAM_TYPE_LABEL[x.exam_type] },
    { key: 'subject', header: 'Subject', render: (x) => x.subject?.name ?? '—' },
    { key: 'class', header: 'Class', render: (x) => classLabel(x.class) },
    { key: 'exam_date', header: 'Date', render: (x) => formatDate(x.exam_date) },
    { key: 'total_marks', header: 'Total', numeric: true, render: (x) => num(x.total_marks) },
    { key: 'recorded', header: 'Recorded', numeric: true, render: (x) => `${x.recorded}/${x.roster_size}` },
    { key: 'avg_pct', header: 'Average', numeric: true, render: (x) => pct(x.avg_pct) },
    { key: 'status', header: 'Status', render: (x) => <WorkStatusBadge status={x.status} /> },
    {
      key: 'actions', header: 'Actions', align: 'right',
      render: (x) => <Button size="sm" variant="ghost" onClick={() => setDialog({ kind: 'session', groupId: x.exam_group_id })} aria-label={`Open results for ${x.exam_title}`}>Open</Button>,
    },
  ]
  const done = () => {
    setDialog(null)
    list.reload()
  }
  return (
    <>
      <Toolbar action={canRecord ? <Button icon="add" onClick={() => setDialog({ kind: 'new' })} disabled={!classes?.length}>Add Examination Results</Button> : null}>
        <CompactSelect label="Filter by class" value={classId} onChange={setClassId}
          options={[{ value: '', label: 'All classes' }, ...(classes ?? []).map((c) => ({ value: c.id, label: classLabel(c) }))]} />
        <CompactSelect label="Filter by exam type" value={examType} onChange={setExamType} options={[{ value: '', label: 'All types' }, ...EXAM_TYPES]} />
      </Toolbar>
      <Card padding="none">
        <ListError error={list.error} onRetry={list.reload} />
        <DataTable caption="Exam sessions" columns={columns} rows={list.items} rowKey="exam_group_id" loading={list.loading}
          emptyState={<EmptyState title="No examination results yet" description={canRecord ? 'Use Add Examination Results to enter marks for a quiz, midterm, final or previous examination.' : 'Teachers enter results for their classes.'} />} />
        {list.total > list.pageSize ? (
          <div className="border-t border-outline-variant p-space-md">
            <Pagination page={list.page} pageSize={list.pageSize} total={list.total} onPageChange={list.setPage} noun="sessions" />
          </div>
        ) : null}
      </Card>
      {dialog?.kind === 'new' ? <NewSessionDialog classes={classes ?? []} thresholds={thresholds} onClose={() => setDialog(null)} onSaved={done} /> : null}
      {dialog?.kind === 'session' ? <SessionDialog groupId={dialog.groupId} role={role} thresholds={thresholds} onClose={() => setDialog(null)} onSaved={done} /> : null}
    </>
  )
}
