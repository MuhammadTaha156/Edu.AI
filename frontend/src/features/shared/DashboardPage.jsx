import { useAuth } from '../../hooks/useAuth'
import { ROLES } from '../../lib/constants'
import StudyHoursCard from '../engagement/StudyHoursCard'
import PlaceholderPage from './PlaceholderPage'

/**
 * The dashboards are built in Phase 6. Until then every role sees the documented placeholder; students also get the
 * "Log study hours" card, which D-03 places on the Student Dashboard and Phase 5 delivers.
 */
export default function DashboardPage() {
  const { role } = useAuth()
  if (role !== ROLES.STUDENT) return <PlaceholderPage pageKey="dashboard" />
  return (
    <div className="space-y-space-lg">
      <div className="max-w-3xl">
        <StudyHoursCard />
      </div>
      <PlaceholderPage pageKey="dashboard" />
    </div>
  )
}
