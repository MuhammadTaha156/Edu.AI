import { useCallback } from 'react'
import * as recordsApi from '../../api/records'
import Badge from '../../components/ui/Badge'
import Card, { CardHeader } from '../../components/ui/Card'
import DataTable from '../../components/ui/DataTable'
import EmptyState from '../../components/ui/EmptyState'
import KpiCard from '../../components/ui/KpiCard'
import Notice from '../../components/ui/Notice'
import Pagination from '../../components/ui/Pagination'
import ProgressBar from '../../components/ui/ProgressBar'
import Skeleton from '../../components/ui/Skeleton'
import { usePagedList } from '../../hooks/usePagedList'
import { friendlyError } from '../../lib/errors'
import { CategoryBadge, SubmissionBadge } from './badges'
import { classLabel, EXAM_TYPE_LABEL, formatDateTime, num, pct } from './format'
import { useLoad } from './useLoad'
import { formatDate } from '../structure/utils'

/** Read views of one student's records. Used on the Student Profile and on the student's own pages (`studentId="me"`). */

export function LoadError({ error, onRetry }) {
  return (
    <Notice tone="error" title="Could not load this section">
      {friendlyError(error)}{' '}
      <button type="button" className="text-primary underline" onClick={onRetry}>Try again</button>
    </Notice>
  )
}
// ----------------------------------------------------------------------------- attendance tab
export function AttendanceTab({ studentId }) {
  const summary = useLoad(() => recordsApi.getAttendanceSummary(studentId), [studentId, 'att'])
  const fetchHistory = useCallback((q) => recordsApi.getStudentAttendance(studentId, q), [studentId])
  const history = usePagedList(fetchHistory, { pageSize: 15 })
  const s = summary.data
  const STATUS_VARIANT = { present: 'success', absent: 'danger', leave: 'warning' }
  return (
    <div className="space-y-space-lg">
      {summary.error ? <LoadError error={summary.error} onRetry={summary.reload} /> : null}
      {s ? (
        <div className="grid gap-space-lg lg:grid-cols-3">
          <KpiCard label="Overall attendance" icon="fact_check" value={pct(s.overall_pct)} delta={s.held ? `${s.attended} / ${s.held}` : undefined}
            helper={`${s.present} present · ${s.absent} absent · ${s.leave} leave`} deltaTone={s.below_threshold ? 'negative' : 'neutral'} />
          <Card className="lg:col-span-2">
            <CardHeader title="By subject" subtitle={`Leave counts as a held class that was not attended. Threshold ${num(s.threshold)}%.`} />
            {s.by_subject.length ? (
              <div className="space-y-space-sm">
                {s.by_subject.map((x) => (
                  <ProgressBar key={x.subject?.id} label={`${x.subject?.code} · ${x.subject?.name}`} value={x.pct ?? 0}
                    valueLabel={`${pct(x.pct)} (${x.attended}/${x.held})`} tone={x.pct !== null && x.pct < s.threshold ? 'danger' : 'primary'} />
                ))}
              </div>
            ) : <p className="text-body-md text-on-surface-variant">No attendance recorded yet.</p>}
          </Card>
        </div>
      ) : summary.loading ? <Skeleton className="h-32 w-full" /> : null}
      <Card padding="none">
        <div className="p-space-md"><h2 className="text-title-md text-on-surface">Attendance history</h2></div>
        <DataTable caption="Attendance history" rows={history.items} loading={history.loading}
          columns={[
            { key: 'date', header: 'Date', render: (r) => formatDate(r.date) },
            { key: 'subject', header: 'Subject', render: (r) => `${r.subject?.code ?? ''} · ${r.subject?.name ?? ''}` },
            { key: 'status', header: 'Status', render: (r) => <Badge variant={STATUS_VARIANT[r.status]}>{r.status[0].toUpperCase() + r.status.slice(1)}</Badge> },
            { key: 'recorded_by', header: 'Recorded by', render: (r) => r.recorded_by?.full_name ?? '—' },
          ]}
          emptyState={<EmptyState title="No attendance recorded" description="Records appear here once a teacher saves attendance." />} />
        {history.total > history.pageSize ? (
          <div className="border-t border-outline-variant p-space-md">
            <Pagination page={history.page} pageSize={history.pageSize} total={history.total} onPageChange={history.setPage} noun="records" />
          </div>
        ) : null}
      </Card>
    </div>
  )
}

// ----------------------------------------------------------------------------- assignments / exams / history tabs
export function AssignmentsTab({ studentId }) {
  const r = useLoad(() => recordsApi.getStudentAssignments(studentId), [studentId, 'asg'])
  if (r.error) return <LoadError error={r.error} onRetry={r.reload} />
  return (
    <Card padding="none">
      <div className="flex items-center justify-between p-space-md">
        <h2 className="text-title-md text-on-surface">Assignments</h2>
        {r.data ? <span className="text-body-sm text-on-surface-variant">Average score {pct(r.data.average_pct)}</span> : null}
      </div>
      <DataTable caption="Assignments" rows={r.data?.items ?? []} loading={r.loading}
        columns={[
          { key: 'title', header: 'Title', render: (a) => <span className="font-medium">{a.title}</span> },
          { key: 'subject', header: 'Subject', render: (a) => a.subject?.name ?? '—' },
          { key: 'deadline', header: 'Deadline', render: (a) => formatDateTime(a.deadline) },
          { key: 'marks', header: 'Marks', numeric: true, render: (a) => (a.marks_obtained === null ? '—' : `${num(a.marks_obtained)} / ${num(a.maximum_marks)}`) },
          { key: 'pct', header: 'Score', numeric: true, render: (a) => pct(a.pct) },
          { key: 'category', header: 'Category', render: (a) => <CategoryBadge category={a.category} /> },
          { key: 'state', header: 'Status', render: (a) => <SubmissionBadge state={a.state} /> },
        ]}
        emptyState={<EmptyState title="No assignments yet" description="Assignments for this student's class appear here." />} />
    </Card>
  )
}

export function ExaminationsTab({ studentId }) {
  const r = useLoad(() => recordsApi.getStudentResults(studentId), [studentId, 'exam'])
  if (r.error) return <LoadError error={r.error} onRetry={r.reload} />
  return (
    <Card padding="none">
      <div className="flex items-center justify-between p-space-md">
        <h2 className="text-title-md text-on-surface">Examination results</h2>
        {r.data ? <span className="flex items-center gap-space-sm text-body-sm text-on-surface-variant">Average {pct(r.data.average_pct)} <CategoryBadge category={r.data.category} /></span> : null}
      </div>
      <DataTable caption="Examination results" rows={r.data?.items ?? []} loading={r.loading}
        columns={[
          { key: 'exam_title', header: 'Examination', render: (x) => <span className="font-medium">{x.exam_title}</span> },
          { key: 'exam_type', header: 'Type', render: (x) => EXAM_TYPE_LABEL[x.exam_type] },
          { key: 'subject', header: 'Subject', render: (x) => x.subject?.name ?? '—' },
          { key: 'term', header: 'Term', render: (x) => x.term?.label ?? '—' },
          { key: 'exam_date', header: 'Date', render: (x) => formatDate(x.exam_date) },
          { key: 'marks', header: 'Marks', numeric: true, render: (x) => `${num(x.marks_obtained)} / ${num(x.total_marks)}` },
          { key: 'pct', header: 'Score', numeric: true, render: (x) => pct(x.pct) },
          { key: 'category', header: 'Category', render: (x) => <CategoryBadge category={x.category} /> },
        ]}
        emptyState={<EmptyState title="No examination results yet" description="Results appear once a teacher enters them." />} />
    </Card>
  )
}

export function HistoryTab({ studentId }) {
  const r = useLoad(() => recordsApi.getStudentHistory(studentId), [studentId, 'history'])
  if (r.error) return <LoadError error={r.error} onRetry={r.reload} />
  if (r.loading) return <Skeleton className="h-48 w-full" />
  if (!r.data.terms.length) return <Card><EmptyState title="No academic history yet" description="Terms appear here once attendance, assignment scores or results are recorded." /></Card>
  return (
    <div className="space-y-space-lg">
      {[...r.data.terms].reverse().map((t) => (
        <Card key={t.term?.id ?? 'none'} padding="none">
          <div className="flex flex-wrap items-center justify-between gap-space-sm p-space-md">
            <div>
              <h2 className="text-title-md text-on-surface">{t.term?.label ?? 'Unknown term'}</h2>
              <p className="text-body-sm text-on-surface-variant">{classLabel(t.class)}{t.semester ? ` · Semester ${t.semester}` : ''}</p>
            </div>
            <div className="flex flex-wrap items-center gap-space-sm text-body-sm text-on-surface-variant">
              <span>Exams {pct(t.exam_avg)}</span><span>Assignments {pct(t.assignment_avg)}</span><span>Attendance {pct(t.attendance.pct)}</span>
              <CategoryBadge category={t.category} />
            </div>
          </div>
          <DataTable caption={`Subjects in ${t.term?.label ?? 'term'}`} rows={t.subjects} rowKey="key"
            columns={[
              { key: 'subject', header: 'Subject', render: (x) => `${x.subject?.code ?? ''} · ${x.subject?.name ?? ''}` },
              { key: 'exam_avg', header: 'Exam average', numeric: true, render: (x) => (x.exam_count ? `${pct(x.exam_avg)} (${x.exam_count})` : '—') },
              { key: 'assignment_avg', header: 'Assignment average', numeric: true, render: (x) => (x.assignment_count ? `${pct(x.assignment_avg)} (${x.assignment_count})` : '—') },
              { key: 'attendance', header: 'Attendance', numeric: true, render: (x) => (x.attendance.held ? `${pct(x.attendance.pct)} (${x.attendance.attended}/${x.attendance.held})` : '—') },
              { key: 'category', header: 'Category', render: (x) => <CategoryBadge category={x.category} /> },
            ]} />
        </Card>
      ))}
    </div>
  )
}

