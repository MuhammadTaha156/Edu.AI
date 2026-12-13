import BarChartCard from '../../components/charts/BarChartCard'
import LineChartCard from '../../components/charts/LineChartCard'
import Badge from '../../components/ui/Badge'
import Card, { CardHeader } from '../../components/ui/Card'
import DataTable from '../../components/ui/DataTable'
import EmptyState from '../../components/ui/EmptyState'
import KpiCard from '../../components/ui/KpiCard'
import Notice from '../../components/ui/Notice'
import StudyHoursCard from '../engagement/StudyHoursCard'
import { CategoryBadge } from '../records/badges'
import { classLabel, EXAM_TYPE_LABEL, num, pct } from '../records/format'
import { formatDate } from '../structure/utils'
import { ChartOrEmpty } from './DashboardParts'
import { delta, monthShort } from './dashboardFormat'

/** Student Dashboard (design: edu.ai_student_dashboard). The signed-in student's own records only. */
export default function StudentDashboard({ data }) {
  const s = data.student
  const k = data.kpis
  const att = k.attendance
  const month = delta(att.this_month_pct, att.last_month_pct, 'last month')
  const progress = data.progress.map((p) => ({ name: monthShort(p.month), score: p.avg_pct }))
  const subjects = data.by_subject.map((x) => ({ name: x.subject?.code ?? '—', score: x.avg_pct, full: x.subject?.name }))
  const period = data.term?.label ?? 'all records'

  return (
    <div className="space-y-space-lg">
      <Card>
        <div className="flex flex-wrap items-start justify-between gap-space-md">
          <div>
            <div className="flex flex-wrap items-center gap-space-sm">
              <h2 className="text-headline-sm text-on-surface">Welcome back, {s.full_name}</h2>
              <Badge variant={s.status === 'active' ? 'primary' : 'neutral'} dot>Semester {s.semester} · {s.status === 'active' ? 'Active' : 'Inactive'}</Badge>
            </div>
            <p className="mt-space-xs text-body-md text-on-surface-variant">
              {s.program}{s.department ? `, ${s.department.name}` : ''} · Class {classLabel(s.class)} · Student ID {s.student_code}
            </p>
          </div>
          <Badge>{data.term?.label ?? 'No current term'}</Badge>
        </div>
      </Card>

      <div className="grid gap-space-lg sm:grid-cols-2 xl:grid-cols-4">
        <KpiCard label="Attendance" icon="fact_check" value={pct(att.pct)}
          badge={att.pct === null ? undefined : att.below_threshold ? { label: 'Below threshold', variant: 'danger' } : { label: 'On Track', variant: 'primary' }}
          delta={month?.text} deltaTone={month?.tone} helper={month ? month.helper : att.held ? `${att.attended} of ${att.held} classes · ${period}` : 'No classes recorded yet'} />
        <KpiCard label="Assignment Performance" icon="assignment" value={pct(k.assignments.avg_pct)}
          helper={k.assignments.due ? `${k.assignments.scored} of ${k.assignments.due} graded · ${k.assignments.missing} missing${k.assignments.late ? ` · ${k.assignments.late} late` : ''}` : 'No assignments due yet'} />
        <KpiCard label="Examination Average" icon="quiz" value={pct(k.exams.avg_pct)}
          helper={k.exams.results ? `${k.exams.results} result${k.exams.results === 1 ? '' : 's'}${k.exams.category ? ` · ${k.exams.category}` : ''}` : 'No results yet'} />
        <KpiCard label="Predicted Performance" icon="psychology" value="—" badge={{ label: 'Pending', variant: 'warning' }}
          helper="Predictions appear once a trained model is available." />
      </div>

      <div className="grid gap-space-lg xl:grid-cols-[3fr_2fr]">
        <ChartOrEmpty title="Academic Progress Over Time" subtitle="Monthly average of your examination and assignment scores" hasData={progress.length > 0}
          emptyText="Your progress appears once marks are recorded."
          table={{ columns: ['Month', 'Average'], rows: progress.map((p) => [p.name, pct(p.score)]) }}>
          <LineChartCard title="Academic Progress Over Time" subtitle="Monthly average of your examination and assignment scores" data={progress}
            series={[{ key: 'score', label: 'Your score' }]} valueSuffix="%" yDomain={[0, 100]} />
        </ChartOrEmpty>
        <Card padding="none">
          <div className="p-space-md">
            <h2 className="text-title-md text-on-surface">Recent Examination &amp; Assignment Results</h2>
            <p className="text-body-sm text-on-surface-variant">Latest graded work</p>
          </div>
          <DataTable caption="Recent results" rows={data.recent_results.map((r, i) => ({ ...r, id: `${r.kind}-${i}` }))}
            columns={[
              { key: 'title', header: 'Assessment', render: (r) => (
                <span><span className="block font-medium">{r.title}</span>
                  <span className="block text-body-sm text-on-surface-variant">{r.kind === 'exam' ? EXAM_TYPE_LABEL[r.exam_type] : 'Assignment'} · {r.subject?.code} · {formatDate(r.date)}</span></span>) },
              { key: 'score', header: 'Score', numeric: true, render: (r) => `${num(r.marks)} / ${num(r.max)}` },
              { key: 'category', header: 'Category', render: (r) => <CategoryBadge category={r.category} /> },
            ]}
            emptyState={<EmptyState title="No graded work yet" description="Results appear once your teachers enter marks." />} />
        </Card>
      </div>

      <div className="grid gap-space-lg xl:grid-cols-2">
        <ChartOrEmpty title="Subject-wise Performance" subtitle={`Your average by subject · ${period}`} hasData={subjects.length > 0}
          emptyText="Subject averages appear once marks are recorded."
          table={{ columns: ['Subject', 'Average'], rows: subjects.map((x) => [`${x.name} (${x.full})`, pct(x.score)]) }}>
          <BarChartCard title="Subject-wise Performance" subtitle={`Your average by subject · ${period}`} data={subjects}
            series={[{ key: 'score', label: 'Your average' }]} valueSuffix="%" yDomain={[0, 100]} />
        </ChartOrEmpty>
        <StudyHoursCard />
      </div>

      <Card>
        <CardHeader title="Teacher Recommendations" subtitle="Support notes your teachers have shared with you" />
        {data.recommendations.length ? (
          <div className="grid gap-space-md md:grid-cols-3">
            {data.recommendations.map((r) => (
              <div key={r.id} className="rounded-lg border border-outline-variant p-space-md">
                <p className="text-label-md text-on-surface-variant">{r.teacher?.full_name ?? 'Teacher'}</p>
                <p className="mt-space-xs text-body-md text-on-surface">{r.recommended_action ?? r.description}</p>
              </div>
            ))}
          </div>
        ) : (
          <EmptyState icon="interventions" title="No recommendations yet" description="When a teacher shares a recommendation with you, it appears here." />
        )}
      </Card>
      <Notice tone="info">Predicted performance and risk levels come from machine-learning models, which are not available yet. Nothing is estimated in their place.</Notice>
    </div>
  )
}
