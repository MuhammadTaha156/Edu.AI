import { useNavigate } from 'react-router-dom'
import PageHeader from '../../components/layout/PageHeader'
import Tabs, { TabPanel } from '../../components/ui/Tabs'
import { useAuth } from '../../hooks/useAuth'
import { ROLES } from '../../lib/constants'
import { AssignmentsTab, ExaminationsTab } from '../records/RecordTabs'
import { useClasses, useThresholds } from '../records/useLookups'
import AssignmentsPanel from './AssignmentsPanel'
import ExaminationsPanel from './ExaminationsPanel'

const TABS = [
  { id: 'assignments', label: 'Assignments', path: '/assignments' },
  { id: 'examinations', label: 'Examinations', path: '/examinations' },
]
const ID_PREFIX = 'assessments'

function StaffAssessments({ tab }) {
  const { role } = useAuth()
  const classes = useClasses()
  const thresholds = useThresholds()
  return tab === 'assignments' ? (
    <AssignmentsPanel canEdit={role === ROLES.TEACHER} classes={classes} thresholds={thresholds} />
  ) : (
    <ExaminationsPanel role={role} classes={classes} thresholds={thresholds} />
  )
}

/**
 * Assignments & Examinations (design: edu.ai_assignments_examinations). The two tabs are the sidebar's Assignments and
 * Examinations pages. Teachers manage; administrators view and correct exam marks; students see their own, read-only.
 */
export default function AssessmentsPage({ tab }) {
  const { role } = useAuth()
  const navigate = useNavigate()
  const isStudent = role === ROLES.STUDENT
  return (
    <>
      {isStudent ? <PageHeader description="Your assignments and examination results. Read-only." /> : null}
      <Tabs label="Assignments and examinations" idPrefix={ID_PREFIX} variant="pill" tabs={TABS} value={tab} className="mb-space-lg"
        onChange={(id) => navigate(TABS.find((t) => t.id === id).path)} />
      <TabPanel idPrefix={ID_PREFIX} tab={tab} active>
        {isStudent ? (tab === 'assignments' ? <AssignmentsTab studentId="me" /> : <ExaminationsTab studentId="me" />) : <StaffAssessments tab={tab} />}
      </TabPanel>
    </>
  )
}
