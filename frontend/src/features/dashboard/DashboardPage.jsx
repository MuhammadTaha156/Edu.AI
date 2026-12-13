import * as analyticsApi from '../../api/analytics'
import PageHeader from '../../components/layout/PageHeader'
import Card from '../../components/ui/Card'
import EmptyState from '../../components/ui/EmptyState'
import { useAuth } from '../../hooks/useAuth'
import { ROLES } from '../../lib/constants'
import { useLoad } from '../records/useLoad'
import AdminDashboard from './AdminDashboard'
import { DashboardError, DashboardSkeleton } from './DashboardParts'
import StudentDashboard from './StudentDashboard'
import TeacherDashboard from './TeacherDashboard'

const DESCRIPTION = {
  admin: 'Institution-wide figures',
  teacher: 'Your assigned classes and their students',
  student: 'Your own attendance, marks and progress',
}

/** The three role dashboards (Phase 6). The server scopes the data to the signed-in role. */
export default function DashboardPage() {
  const { role } = useAuth()
  const overview = useLoad(() => analyticsApi.getOverview(), ['overview', role])

  if (overview.error) {
    if (role === ROLES.STUDENT && overview.error.status === 404) {
      return (
        <div className="space-y-space-lg">
          <Card>
            <EmptyState icon="inbox" title="No student record is linked to your account"
              description="Your dashboard fills in once your account is linked to your student record (register with your Student ID and verify your email)." />
          </Card>
        </div>
      )
    }
    return <DashboardError error={overview.error} onRetry={overview.reload} />
  }
  if (!overview.data) return <DashboardSkeleton kpis={role === ROLES.ADMIN ? 6 : role === ROLES.TEACHER ? 5 : 4} />
  const data = overview.data
  return (
    <>
      <PageHeader description={`${DESCRIPTION[data.role]}${data.term ? ` for ${data.term.label}.` : '. No term is current, so the figures cover all records.'}`} />
      {data.role === 'admin' ? <AdminDashboard data={data} /> : data.role === 'teacher' ? <TeacherDashboard data={data} /> : <StudentDashboard data={data} />}
    </>
  )
}

