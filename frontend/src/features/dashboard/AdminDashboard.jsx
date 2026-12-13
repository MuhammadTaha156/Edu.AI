import BarChartCard from '../../components/charts/BarChartCard'
import { CHART_COLORS } from '../../components/charts/chartTheme'
import LineChartCard from '../../components/charts/LineChartCard'
import Badge from '../../components/ui/Badge'
import Card, { CardHeader } from '../../components/ui/Card'
import EmptyState from '../../components/ui/EmptyState'
import KpiCard from '../../components/ui/KpiCard'
import ProgressBar from '../../components/ui/ProgressBar'
import { num, pct } from '../records/format'
import { ActivityList, AttentionTable, ChartOrEmpty, PredictionPendingNote } from './DashboardParts'
import { delta } from './dashboardFormat'

// Bucket colours follow the design: warm for the low brackets, indigo for the high ones.
const BUCKET_COLORS = ['#FECACA', '#FED7AA', '#C7D2FE', CHART_COLORS.primary, CHART_COLORS.primaryDark]

/** Administrator Dashboard (design: edu.ai_administrator_dashboard). Institution-wide; every value comes from the API. */
export default function AdminDashboard({ data }) {
  const k = data.kpis
  const termLabel = data.term?.label
  const att = delta(k.attendance.pct, k.attendance.previous_pct)
  const perf = delta(k.performance.avg_pct, k.performance.previous_avg_pct)
  const distribution = data.distribution.map((b, i) => ({ name: b.bucket, students: b.students, pct: b.pct ?? 0, color: BUCKET_COLORS[i] }))
  const hasDistribution = data.distribution.some((b) => b.students > 0)
  const trend = data.trend.map((t) => ({ name: t.term?.label ?? '—', score: t.avg_pct, attendance: t.attendance_pct }))
  const a = data.attendance_breakdown
  const share = (n) => (a.held ? Math.round((n / a.held) * 1000) / 10 : 0)
  const period = termLabel ?? 'all records'

  return (
    <div className="space-y-space-lg">
      <div className="grid gap-space-lg sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
        <KpiCard label="Total Students" icon="school" value={num(k.students)} helper="Active student records" />
        <KpiCard label="Total Teachers" icon="users" value={num(k.teachers)}
          helper={k.students_per_teacher === null ? 'No active teachers' : `${num(k.students_per_teacher)}:1 student ratio`} />
        <KpiCard label="Total Classes" icon="class" value={num(k.classes)} helper={`${k.departments} active department${k.departments === 1 ? '' : 's'}`} />
        <KpiCard label="Average Attendance" icon="fact_check" value={pct(k.attendance.pct)}
          delta={att?.text} deltaTone={att?.tone} helper={att ? att.helper : (k.attendance.held ? `${k.attendance.held} classes held · ${period}` : 'No attendance recorded')} />
        <KpiCard label="Avg. Performance" icon="analytics" value={pct(k.performance.avg_pct)}
          delta={perf?.text} deltaTone={perf?.tone} helper={perf ? perf.helper : (k.performance.results ? `${k.performance.results} examination results` : 'No results recorded')} />
        <KpiCard label="Students Needing Attention" value={num(k.needs_attention.count)}
          badge={k.needs_attention.count ? { label: 'Action Needed', variant: 'danger' } : undefined} icon={k.needs_attention.count ? undefined : 'check_circle'}
          helper={k.needs_attention.pct === null ? 'No active students' : `${pct(k.needs_attention.pct)} of active students`} />
      </div>

      <div className="grid gap-space-lg lg:grid-cols-2">
        <ChartOrEmpty title="Student Performance Distribution" subtitle="Students by average examination score" hasData={hasDistribution}
          emptyText="The distribution appears once examination results are recorded." action={<Badge>{period}</Badge>}
          table={{ columns: ['Bracket', 'Students', 'Share'], rows: distribution.map((d) => [d.name, d.students, `${d.pct}%`]) }}>
          <BarChartCard title="Student Performance Distribution" subtitle="Students by average examination score" action={<Badge>{period}</Badge>}
            data={distribution} series={[{ key: 'pct', label: 'Share of students' }]} colorBy={(row) => row.color} valueSuffix="%" yDomain={[0, 100]} />
        </ChartOrEmpty>
        <ChartOrEmpty title="Semester-wise Performance Trends" subtitle="Average examination score and attendance per academic term" hasData={trend.length > 0}
          emptyText="Trends appear once results or attendance exist for a term."
          table={{ columns: ['Term', 'Average score', 'Attendance'], rows: trend.map((t) => [t.name, pct(t.score), pct(t.attendance)]) }}>
          <LineChartCard title="Semester-wise Performance Trends" subtitle="Average examination score and attendance per academic term" data={trend} area
            series={[{ key: 'score', label: 'Average score' }, { key: 'attendance', label: 'Attendance', dashed: true }]} valueSuffix="%" yDomain={[0, 100]} />
        </ChartOrEmpty>
      </div>

      <div className="grid gap-space-lg lg:grid-cols-2">
        <Card>
          <CardHeader title="Attendance Overview" subtitle={`Share of held classes · ${period}. Leave counts as held, not attended.`}
            action={<span className="tabular text-title-lg text-on-surface">{pct(a.pct)}</span>} />
          {a.held ? (
            <div className="space-y-space-md">
              <ProgressBar label="Present" value={share(a.present)} valueLabel={`${share(a.present)}%`} tone="primary" />
              <ProgressBar label="Absent" value={share(a.absent)} valueLabel={`${share(a.absent)}%`} tone="danger" />
              <ProgressBar label="Leave" value={share(a.leave)} valueLabel={`${share(a.leave)}%`} tone="warning" />
              <p className="text-body-sm text-on-surface-variant">{a.held} student-classes recorded. Threshold {num(data.attendance_threshold)}%.</p>
            </div>
          ) : <EmptyState icon="fact_check" title="No attendance yet" description="Teachers record attendance from the Attendance page." />}
        </Card>
        <Card>
          <CardHeader title="Department-wise Academic Performance" subtitle={`Average examination score · ${period}`}
            action={<span className="text-body-sm text-on-surface-variant">Target: {num(data.target_pct)}%</span>} />
          {data.by_department.length ? (
            <div className="space-y-space-md">
              {data.by_department.map((d) => (
                <ProgressBar key={d.department.id} label={d.department.name} value={d.avg_pct} valueLabel={`${pct(d.avg_pct)} (${d.results})`}
                  tone={d.avg_pct >= data.target_pct ? 'primary' : 'warning'} />
              ))}
              <p className="text-body-sm text-on-surface-variant">The target is the “Good” threshold from Settings. The number in brackets is the count of results.</p>
            </div>
          ) : <EmptyState icon="school" title="No results yet" description="Department averages appear once examination results are recorded." />}
        </Card>
      </div>

      <div className="grid gap-space-lg xl:grid-cols-[2fr_3fr]">
        <ActivityList items={data.activity} emptyText="Changes to students, classes, attendance and marks appear here." />
        <div className="space-y-space-sm">
          <AttentionTable title="Students Needing Attention" subtitle="Attendance below the threshold or average marks in the At Risk band"
            rows={data.needs_attention} total={k.needs_attention.count} showClass />
          <PredictionPendingNote />
        </div>
      </div>
    </div>
  )
}
