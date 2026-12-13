import { useState } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import * as recordsApi from '../../api/records'
import LineChartCard from '../../components/charts/LineChartCard'
import PageHeader from '../../components/layout/PageHeader'
import Avatar from '../../components/ui/Avatar'
import Badge from '../../components/ui/Badge'
import Button from '../../components/ui/Button'
import Card, { CardHeader } from '../../components/ui/Card'
import EmptyState from '../../components/ui/EmptyState'
import Icon from '../../components/ui/Icon'
import KpiCard from '../../components/ui/KpiCard'
import Notice from '../../components/ui/Notice'
import Skeleton from '../../components/ui/Skeleton'
import Tabs, { TabPanel } from '../../components/ui/Tabs'
import { useAuth } from '../../hooks/useAuth'
import { ROLES } from '../../lib/constants'
import { friendlyError } from '../../lib/errors'
import { CategoryBadge, StudentStatusBadge } from '../records/badges'
import { classLabel, num, pct } from '../records/format'
import { AssignmentsTab, AttendanceTab, ExaminationsTab, HistoryTab } from '../records/RecordTabs'
import { useLoad } from '../records/useLoad'
import { useClasses } from '../records/useLookups'
import { formatDate } from '../structure/utils'
import StudyHoursHistory from '../engagement/StudyHoursHistory'
import StudentForm from './StudentForm'

const TABS = [
  { id: 'overview', label: 'Overview' },
  { id: 'attendance', label: 'Attendance' },
  { id: 'assignments', label: 'Assignments' },
  { id: 'examinations', label: 'Examinations' },
  { id: 'history', label: 'Academic History' },
  { id: 'prediction', label: 'ML Prediction' },
  { id: 'interventions', label: 'Interventions' },
]
const ID_PREFIX = 'profile'
const INDICATOR = {
  on_track: { label: 'On Track', variant: 'primary', icon: 'check_circle', color: 'text-primary' },
  watch: { label: 'Watch', variant: 'warning', icon: 'info', color: 'text-warning' },
  no_data: { label: 'No data', variant: 'neutral', icon: 'info', color: 'text-on-surface-variant' },
}

// ----------------------------------------------------------------------------- overview
function Overview({ profile, studentId, role }) {
  const history = useLoad(() => recordsApi.getStudentHistory(studentId), [studentId, 'history'])
  const results = useLoad(() => recordsApi.getStudentResults(studentId), [studentId, 'results'])
  const k = profile.kpis
  const byTerm = (history.data?.terms ?? []).filter((t) => t.exam_avg !== null).map((t) => ({ name: t.term?.label ?? '—', score: t.exam_avg }))
  // With fewer than two terms a per-term line is a single point, so show each examination in date order instead.
  const byExam = [...(results.data?.items ?? [])].reverse().map((r) => ({ name: r.exam_title, score: r.pct }))
  const perTerm = byTerm.length >= 2
  const trend = perTerm ? byTerm : byExam
  return (
    <div className="space-y-space-lg">
      <div className="grid gap-space-lg sm:grid-cols-2 xl:grid-cols-4">
        <KpiCard label="Attendance Rate" icon="fact_check" value={pct(k.attendance.pct)}
          delta={k.attendance.held ? `${k.attendance.attended} / ${k.attendance.held}` : undefined}
          helper={k.attendance.pct === null ? 'No classes recorded yet' : `${k.attendance.below_threshold ? 'Below' : 'At or above'} ${num(k.attendance.threshold)}% threshold`}
          deltaTone={k.attendance.below_threshold ? 'negative' : 'neutral'} />
        <KpiCard label="Assignment Completion" icon="assignment" value={pct(k.assignments.completion_pct)}
          delta={k.assignments.due ? `${k.assignments.scored} / ${k.assignments.due}` : undefined}
          helper={k.assignments.due ? `${k.assignments.missing} missing · ${k.assignments.late} late` : 'No assignments due yet'}
          deltaTone={k.assignments.missing ? 'negative' : 'neutral'} />
        <KpiCard label="Average Exam Score" icon="quiz" value={pct(k.exams.avg_pct)}
          helper={k.exams.results ? `${k.exams.results} result${k.exams.results === 1 ? '' : 's'}${k.exams.category ? ` · ${k.exams.category}` : ''}` : 'No results yet'} />
        <KpiCard label="Average Assignment Score" icon="analytics" value={pct(k.assignments.avg_pct)}
          helper={profile.term ? profile.term.label : 'All terms'} />
      </div>
      <div className="grid gap-space-lg lg:grid-cols-3">
        <div className="lg:col-span-2">
          {trend.length ? (
            <LineChartCard title="Performance Trend" subtitle={perTerm ? 'Average examination score per academic term' : 'Examination scores in date order'} data={trend}
              series={[{ key: 'score', label: 'Student score' }]} area valueSuffix="%" yDomain={[0, 100]} />
          ) : (
            <Card>
              <CardHeader title="Performance Trend" subtitle="Average examination score per academic term" />
              {history.loading || results.loading ? <Skeleton className="h-48 w-full" /> : <EmptyState title="No examination results yet" description="The trend appears once results are recorded." />}
            </Card>
          )}
        </div>
        <Card>
          <CardHeader title="ML Prediction Summary" subtitle="End-of-term forecast" action={<Badge variant="warning">Pending</Badge>} />
          <Notice tone="warning" title="Machine learning is pending">{profile.prediction.note} No values are shown until then.</Notice>
        </Card>
      </div>
      <div className="grid gap-space-lg lg:grid-cols-2">
        <Card>
          <CardHeader title="Academic Indicators" subtitle={`Observed from recorded data${profile.term ? ` in ${profile.term.label}` : ''}. Not a risk prediction.`} />
          <ul className="divide-y divide-outline-variant">
            {profile.indicators.map((i) => {
              const s = INDICATOR[i.status]
              return (
                <li key={i.key} className="flex items-start justify-between gap-space-md py-space-sm">
                  <span className="flex min-w-0 gap-space-sm">
                    <Icon name={s.icon} size={18} className={`mt-0.5 ${s.color}`} />
                    <span>
                      <span className="block text-body-md text-on-surface">{i.label}</span>
                      <span className="block text-body-sm text-on-surface-variant">{i.detail}</span>
                    </span>
                  </span>
                  <Badge variant={s.variant}>{s.label}</Badge>
                </li>
              )
            })}
          </ul>
        </Card>
        <Card>
          <CardHeader title="Teacher Intervention History" subtitle="Advising notes and follow-ups" action={<Badge>Phase 12</Badge>} />
          <p className="text-body-md text-on-surface-variant">Interventions are recorded once the intervention module is built (Phase 12).</p>
        </Card>
      </div>
      {role !== ROLES.STUDENT ? <StudyHoursHistory studentId={studentId} canCorrect={role === ROLES.ADMIN} /> : null}
    </div>
  )
}

// ----------------------------------------------------------------------------- page
/** Student Profile (design: edu.ai_student_profile). Staff open /students/:id; a student opens /my-record. */
export default function StudentProfilePage() {
  const { studentId: routeId } = useParams()
  const { role } = useAuth()
  const studentId = routeId ?? 'me'
  const [params, setParams] = useSearchParams()
  const profile = useLoad(() => recordsApi.getStudent(studentId), [studentId, 'profile'])
  const classes = useClasses()
  const [editing, setEditing] = useState(false)
  const requested = params.get('tab')
  const active = TABS.some((t) => t.id === requested) ? requested : 'overview'
  const isStaff = role === ROLES.ADMIN || role === ROLES.TEACHER

  if (profile.error) {
    const missing = profile.error.status === 404
    return (
      <Card>
        <EmptyState icon={missing ? 'inbox' : 'error'}
          title={missing ? (studentId === 'me' ? 'No student record is linked to your account' : 'Student not found') : 'Could not load the profile'}
          description={missing ? (studentId === 'me' ? 'Your record is linked when you register with your Student ID and verify your email.' : 'It may not exist, or it belongs to a class you do not teach.') : friendlyError(profile.error)}
          action={isStaff ? <Button as={Link} to="/students" variant="secondary">Back to students</Button> : null} />
      </Card>
    )
  }
  if (!profile.data) return <Skeleton className="h-64 w-full" />
  const p = profile.data

  return (
    <>
      {studentId === 'me' ? <PageHeader description="Your attendance, assignments, examination results and academic history. Read-only." /> : null}
      <Card className="mb-space-lg">
        <div className="flex flex-wrap items-start justify-between gap-space-lg">
          <div className="flex min-w-0 items-start gap-space-lg">
            <Avatar name={p.full_name} className="h-16 w-16 text-title-lg" />
            <div className="min-w-0 space-y-space-xs">
              <div className="flex flex-wrap items-center gap-space-sm">
                <h2 className="text-headline-sm text-on-surface">{p.full_name}</h2>
                <StudentStatusBadge status={p.status} />
                {p.kpis.attendance.pct !== null ? (
                  <Badge variant={p.kpis.attendance.below_threshold ? 'danger' : 'neutral'}>{pct(p.kpis.attendance.pct)} Attendance</Badge>
                ) : null}
                <CategoryBadge category={p.performance_status} />
              </div>
              <p className="tabular text-body-md text-on-surface">Student ID: {p.student_code}</p>
              <div className="grid gap-x-space-lg gap-y-space-xs text-body-sm text-on-surface-variant sm:grid-cols-2">
                <span className="flex items-center gap-space-xs"><Icon name="school" size={16} />{p.department?.name ?? '—'}</span>
                <span className="flex items-center gap-space-xs"><Icon name="class" size={16} />{p.program} · Class {classLabel(p.class)}</span>
                <span className="flex items-center gap-space-xs"><Icon name="schedule" size={16} />Semester {p.semester} · Enrolled {formatDate(p.enrollment_date)}</span>
                <span className="flex items-center gap-space-xs"><Icon name="mail" size={16} />{p.email}{p.phone ? ` · ${p.phone}` : ''}</span>
              </div>
              {!p.account_linked && isStaff ? <p className="text-body-sm text-on-surface-variant">The student has not registered an account yet.</p> : null}
            </div>
          </div>
          {isStaff ? <Button variant="secondary" onClick={() => setEditing(true)} disabled={!classes}>Edit student</Button> : null}
        </div>
      </Card>
      <Tabs label="Student profile sections" idPrefix={ID_PREFIX} tabs={TABS} value={active} className="mb-space-lg"
        onChange={(id) => setParams(id === 'overview' ? {} : { tab: id }, { replace: true })} />
      <TabPanel idPrefix={ID_PREFIX} tab="overview" active={active === 'overview'}><Overview profile={p} studentId={studentId} role={role} /></TabPanel>
      <TabPanel idPrefix={ID_PREFIX} tab="attendance" active={active === 'attendance'}><AttendanceTab studentId={studentId} /></TabPanel>
      <TabPanel idPrefix={ID_PREFIX} tab="assignments" active={active === 'assignments'}><AssignmentsTab studentId={studentId} /></TabPanel>
      <TabPanel idPrefix={ID_PREFIX} tab="examinations" active={active === 'examinations'}><ExaminationsTab studentId={studentId} /></TabPanel>
      <TabPanel idPrefix={ID_PREFIX} tab="history" active={active === 'history'}><HistoryTab studentId={studentId} /></TabPanel>
      <TabPanel idPrefix={ID_PREFIX} tab="prediction" active={active === 'prediction'}>
        <Notice tone="warning" title="Machine learning is pending">
          Predictions depend on scikit-learn and SHAP, which cannot run on the current development machine. This tab shows a student's
          prediction history once a trained model exists (Phases 8 to 11).
        </Notice>
      </TabPanel>
      <TabPanel idPrefix={ID_PREFIX} tab="interventions" active={active === 'interventions'}>
        <Card><EmptyState title="Interventions arrive in Phase 12" description="Teachers will log and track support actions for the student here." /></Card>
      </TabPanel>
      {editing && classes ? (
        <StudentForm student={p} classes={classes} onClose={() => setEditing(false)} onSaved={() => { setEditing(false); profile.reload() }} />
      ) : null}
    </>
  )
}
