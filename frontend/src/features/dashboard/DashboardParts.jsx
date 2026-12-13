import { useState } from 'react'
import { Link } from 'react-router-dom'
import Badge from '../../components/ui/Badge'
import Card, { CardHeader } from '../../components/ui/Card'
import DataTable from '../../components/ui/DataTable'
import EmptyState from '../../components/ui/EmptyState'
import Icon from '../../components/ui/Icon'
import Notice from '../../components/ui/Notice'
import Skeleton from '../../components/ui/Skeleton'
import { friendlyError } from '../../lib/errors'
import { CategoryBadge } from '../records/badges'
import { classLabel, pct } from '../records/format'
import { nowMs, REASON_LABEL, relativeTime } from './dashboardFormat'

/** Skeleton in the shape of a dashboard: a KPI row and two chart rows. */
export function DashboardSkeleton({ kpis = 5 }) {
  return (
    <div className="space-y-space-lg" aria-busy="true" aria-label="Loading dashboard">
      <div className="grid gap-space-lg sm:grid-cols-2 xl:grid-cols-5">
        {Array.from({ length: kpis }, (_, i) => <Skeleton key={i} className="h-32 w-full" />)}
      </div>
      <div className="grid gap-space-lg lg:grid-cols-2"><Skeleton className="h-72 w-full" /><Skeleton className="h-72 w-full" /></div>
    </div>
  )
}

export function DashboardError({ error, onRetry }) {
  return (
    <Notice tone="error" title="Could not load the dashboard">
      {friendlyError(error)}{' '}
      <button type="button" className="text-primary underline" onClick={onRetry}>Try again</button>
    </Notice>
  )
}

/** A chart with a screen-reader table of the same values, or an empty state when there is nothing to plot. */
export function ChartOrEmpty({ title, subtitle, action, hasData, emptyText, table, children, className = '' }) {
  if (!hasData) {
    return (
      <Card className={className}>
        <CardHeader title={title} subtitle={subtitle} action={action} />
        <EmptyState icon="analytics" title="No data yet" description={emptyText} />
      </Card>
    )
  }
  return (
    <div className={className}>
      {children}
      {table ? <DataSummary {...table} caption={title} /> : null}
    </div>
  )
}

/** Visually hidden table with the plotted values (charts are not readable by screen readers). */
export function DataSummary({ caption, columns, rows }) {
  return (
    <table className="sr-only">
      <caption>{caption}</caption>
      <thead><tr>{columns.map((c) => <th key={c} scope="col">{c}</th>)}</tr></thead>
      <tbody>{rows.map((r, i) => <tr key={i}>{r.map((v, j) => <td key={j}>{v}</td>)}</tr>)}</tbody>
    </table>
  )
}

/** Recent activity from the audit log (titles and counts only). */
export function ActivityList({ title = 'Recent Activities', items, emptyText }) {
  const [now] = useState(nowMs)
  return (
    <Card>
      <CardHeader title={title} subtitle="From the audit log" />
      {items.length === 0 ? (
        <EmptyState icon="schedule" title="No activity yet" description={emptyText} />
      ) : (
        <ul className="divide-y divide-outline-variant">
          {items.map((a) => (
            <li key={a.id} className="flex gap-space-sm py-space-sm">
              <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-primary-fixed text-primary"><Icon name={a.icon} size={16} /></span>
              <span className="min-w-0">
                <span className="block text-body-md text-on-surface"><span className="font-medium">{a.title}</span>{a.detail ? ` · ${a.detail}` : ''}</span>
                <span className="block text-body-sm text-on-surface-variant">
                  {a.actor ? `${a.actor.full_name} · ` : ''}<time dateTime={a.created_at}>{relativeTime(a.created_at, now)}</time>
                </span>
              </span>
            </li>
          ))}
        </ul>
      )}
    </Card>
  )
}

/** Interim "needs attention" list: low attendance or At Risk marks. Not a risk level (predictions are pending). */
export function AttentionTable({ title, subtitle, rows, total, showClass = false }) {
  const columns = [
    { key: 'student_code', header: 'Student ID', className: 'whitespace-nowrap', render: (r) => <span className="tabular">{r.student_code}</span> },
    { key: 'full_name', header: 'Name', render: (r) => <span className="font-medium">{r.full_name}</span> },
    ...(showClass ? [{ key: 'class', header: 'Class', className: 'whitespace-nowrap', render: (r) => classLabel(r.class) }] : []),
    { key: 'attendance_pct', header: 'Attendance', numeric: true, render: (r) => <span className={r.reasons.includes('low_attendance') ? 'text-error' : ''}>{pct(r.attendance_pct)}</span> },
    { key: 'avg_marks', header: 'Avg marks', numeric: true, render: (r) => pct(r.avg_marks) },
    { key: 'reasons', header: 'Why', render: (r) => <span className="flex flex-wrap gap-1">{r.reasons.map((x) => <Badge key={x} variant={x === 'low_attendance' ? 'warning' : 'danger'}>{REASON_LABEL[x]}</Badge>)}</span> },
    { key: 'category', header: 'Category', render: (r) => <CategoryBadge category={r.category} /> },
    { key: 'action', header: 'Action', align: 'right', render: (r) => <Link to={`/students/${r.id}`} className="text-primary hover:underline" aria-label={`View profile of ${r.full_name}`}>View Profile</Link> },
  ]
  return (
    <Card padding="none">
      <div className="flex flex-wrap items-start justify-between gap-space-md p-space-md">
        <div>
          <h2 className="text-title-md text-on-surface">{title}</h2>
          <p className="text-body-sm text-on-surface-variant">{subtitle}</p>
        </div>
        {total > rows.length ? <span className="text-body-sm text-on-surface-variant">Showing {rows.length} of {total}</span> : null}
      </div>
      <DataTable caption={title} columns={columns} rows={rows}
        emptyState={<EmptyState icon="check_circle" title="No students need attention" description="Nobody is below the attendance threshold or in the At Risk marks band." />} />
    </Card>
  )
}

export function PredictionPendingNote() {
  return (
    <p className="text-body-sm text-on-surface-variant">
      Risk levels come from ML predictions, which are pending. This list uses recorded attendance and marks only.
    </p>
  )
}
