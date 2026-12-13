import BarChartCard from '../../components/charts/BarChartCard'
import LineChartCard from '../../components/charts/LineChartCard'
import Badge from '../../components/ui/Badge'
import Card from '../../components/ui/Card'
import EmptyState from '../../components/ui/EmptyState'
import KpiCard from '../../components/ui/KpiCard'
import { num, pct } from '../records/format'
import { ActivityList, AttentionTable, ChartOrEmpty, PredictionPendingNote } from './DashboardParts'
import { monthShort, weekLabel } from './dashboardFormat'

/** Teacher Dashboard (design: edu.ai_teacher_dashboard). Only the teacher's assigned classes and their students. */
export default function TeacherDashboard({ data }) {
  const k = data.kpis
  const period = data.term?.label ?? 'all records'
  if (k.classes === 0) {
    return (
      <Card>
        <EmptyState icon="class" title="You are not assigned to a class yet"
          description="An administrator assigns teachers to classes. Your students, attendance and marks appear here once you are." />
      </Card>
    )
  }
  const weekly = data.weekly_trend.map((w) => ({ name: weekLabel(w.week_start), score: w.avg_pct }))
  const subjects = data.by_subject.map((s) => ({ name: s.subject?.code ?? '—', score: s.avg_pct, full: s.subject?.name }))
  const monthly = data.monthly_attendance.map((m) => ({ name: monthShort(m.month), presence: m.pct }))
  const att = k.attendance

  return (
    <div className="space-y-space-lg">
      <div className="grid gap-space-lg sm:grid-cols-2 xl:grid-cols-5">
        <KpiCard label="Assigned Students" icon="school" value={num(k.students)} helper="Active, in your classes" />
        <KpiCard label="Assigned Classes" icon="class" value={num(k.classes)} helper={`${k.subjects} subject${k.subjects === 1 ? '' : 's'}`} />
        <KpiCard label="Average Class Performance" icon="analytics" value={pct(k.performance.avg_pct)}
          helper={k.performance.results ? `${k.performance.results} examination results · ${period}` : 'No results recorded'} />
        <KpiCard label="Average Attendance" icon="fact_check" value={pct(att.pct)} delta={`Target ${num(att.target)}%`}
          deltaTone={att.pct !== null && att.pct < att.threshold ? 'negative' : 'neutral'} helper={att.held ? `${att.held} student-classes` : 'No attendance recorded'} />
        <KpiCard label="Students Needing Attention" value={num(k.needs_attention.count)}
          badge={k.needs_attention.count ? { label: 'Needs review', variant: 'danger' } : undefined} icon={k.needs_attention.count ? undefined : 'check_circle'}
          helper="Low attendance or At Risk marks" />
      </div>

      <div className="grid gap-space-lg xl:grid-cols-3">
        <ChartOrEmpty title="Class Performance Trends" subtitle="Weekly average of examination and assignment scores" hasData={weekly.some((w) => w.score !== null)}
          emptyText="Trends appear once marks are entered for your classes." action={<Badge variant="primary">Last 8 weeks</Badge>}
          table={{ columns: ['Week of', 'Average'], rows: weekly.map((w) => [w.name, pct(w.score)]) }}>
          <LineChartCard title="Class Performance Trends" subtitle="Weekly average of examination and assignment scores" action={<Badge variant="primary">Last 8 weeks</Badge>}
            data={weekly} series={[{ key: 'score', label: 'Average score' }]} valueSuffix="%" yDomain={[0, 100]} />
        </ChartOrEmpty>
        <ChartOrEmpty title="Subject-wise Performance" subtitle={`Mean score by subject · ${period}`} hasData={subjects.length > 0}
          emptyText="Subject averages appear once marks are entered."
          table={{ columns: ['Subject', 'Average'], rows: subjects.map((s) => [`${s.name} (${s.full})`, pct(s.score)]) }}>
          <BarChartCard title="Subject-wise Performance" subtitle={`Mean score by subject · ${period}`} data={subjects}
            series={[{ key: 'score', label: 'Average score' }]} valueSuffix="%" yDomain={[0, 100]} />
        </ChartOrEmpty>
        <ChartOrEmpty title="Attendance Trends" subtitle="Monthly presence rate" hasData={monthly.length > 0}
          emptyText="Monthly rates appear once attendance is recorded."
          table={{ columns: ['Month', 'Presence'], rows: monthly.map((m) => [m.name, pct(m.presence)]) }}>
          <LineChartCard title="Attendance Trends" subtitle="Monthly presence rate" data={monthly} series={[{ key: 'presence', label: 'Presence' }]}
            valueSuffix="%" yDomain={[0, 100]} />
        </ChartOrEmpty>
      </div>

      <div className="grid gap-space-lg xl:grid-cols-[3fr_2fr]">
        <div className="space-y-space-sm">
          <AttentionTable title="Students Requiring Attention" subtitle="Flagged by low attendance or At Risk marks in your classes"
            rows={data.needs_attention} total={k.needs_attention.count} showClass />
          <PredictionPendingNote />
        </div>
        <ActivityList title="Recent Academic Activities" items={data.activity} emptyText="Attendance, marks and assignments in your classes appear here." />
      </div>
    </div>
  )
}
