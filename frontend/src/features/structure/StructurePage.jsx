import { useSearchParams } from 'react-router-dom'
import PageHeader from '../../components/layout/PageHeader'
import Tabs, { TabPanel } from '../../components/ui/Tabs'
import { useAuth } from '../../hooks/useAuth'
import { ROLES } from '../../lib/constants'
import ClassesTab from './ClassesTab'
import DepartmentsTab from './DepartmentsTab'
import SubjectsTab from './SubjectsTab'
import TermsTab from './TermsTab'

const TABS = [
  { id: 'classes', label: 'Classes', Component: ClassesTab },
  { id: 'subjects', label: 'Subjects', Component: SubjectsTab },
  { id: 'departments', label: 'Departments', Component: DepartmentsTab },
  { id: 'terms', label: 'Academic terms', Component: TermsTab },
]
const ID_PREFIX = 'structure'

/**
 * Academic structure (implementation_plan.md Phase 4; design addition, no Stitch screen).
 * Administrators manage classes, subjects, departments and terms in tabs. Teachers see their own classes, read-only.
 * The open tab is kept in the URL (?tab=) so it survives a reload and can be linked.
 */
export default function StructurePage() {
  const { user } = useAuth()
  const [params, setParams] = useSearchParams()

  if (user?.role !== ROLES.ADMIN) {
    return (
      <>
        <PageHeader description="The classes you are assigned to, with their subjects and teachers. An administrator manages assignments." />
        <ClassesTab canEdit={false} />
      </>
    )
  }

  const requested = params.get('tab')
  const active = TABS.some((t) => t.id === requested) ? requested : 'classes'

  return (
    <>
      <PageHeader description="Set up departments, subjects and academic terms, then create classes and assign their teachers and subjects." />
      <Tabs label="Academic structure" idPrefix={ID_PREFIX} tabs={TABS} value={active} className="mb-space-lg"
        onChange={(id) => setParams(id === 'classes' ? {} : { tab: id }, { replace: true })} />
      {TABS.map(({ id, Component }) => (
        <TabPanel key={id} idPrefix={ID_PREFIX} tab={id} active={id === active}>
          <Component canEdit />
        </TabPanel>
      ))}
    </>
  )
}
