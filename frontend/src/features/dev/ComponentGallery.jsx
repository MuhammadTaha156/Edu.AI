import { useState } from 'react'
import PageHeader from '../../components/layout/PageHeader'
import { BarChartCard, CHART_COLORS, LineChartCard, ScatterChartCard, ScoreRing } from '../../components/charts'
import {
  Avatar,
  Badge,
  Button,
  Card,
  CardHeader,
  Checkbox,
  DataTable,
  EmptyState,
  Icon,
  IconButton,
  Input,
  KpiCard,
  Modal,
  Notice,
  Pagination,
  PasswordInput,
  ProgressBar,
  Radio,
  Select,
  Skeleton,
  Slider,
  TabPanel,
  Tabs,
  Textarea,
  Toggle,
  Tooltip,
  useToast,
} from '../../components/ui'
import { PERFORMANCE_CATEGORY_VARIANT, RISK_LEVEL_VARIANT } from '../../lib/constants'

/*
  DEVELOPMENT ONLY (route /dev/components, not included in production builds).
  Every number below is MOCK DATA to exercise layout and styling. It is not institution data,
  not a model result and not a design claim.
*/
const DISTRIBUTION = [
  { name: '<60', students: 12 },
  { name: '60-69', students: 22 },
  { name: '70-79', students: 34 },
  { name: '80-89', students: 21 },
  { name: '90-100', students: 11 },
]
const DISTRIBUTION_COLORS = ['#FCA5A5', '#FDBA74', '#C3C0FF', '#4F46E5', '#3730A3']
const SUBJECTS = [
  { name: 'Maths', current: 82, prior: 78 },
  { name: 'Physics', current: 78, prior: 80 },
  { name: 'Chem', current: 71, prior: 69 },
  { name: 'CS', current: 85, prior: 81 },
  { name: 'Stats', current: 68, prior: 70 },
]
const DEPARTMENTS = [
  { name: 'Computer Science', score: 84 },
  { name: 'Data Analytics', score: 81 },
  { name: 'Mathematics', score: 77 },
  { name: 'Life Sciences', score: 72 },
]
const TREND = [
  { name: 'Term 1', score: 71, classAvg: 69 },
  { name: 'Term 2', score: 74, classAvg: 70 },
  { name: 'Term 3', score: 73, classAvg: 71 },
  { name: 'Term 4', score: 78, classAvg: 72 },
  { name: 'Term 5', score: 80, classAvg: 73 },
  { name: 'Term 6', score: 83, classAvg: 74 },
]
const SCATTER = [
  { key: 'low', label: 'High risk', color: CHART_COLORS.danger, data: [{ x: 58, y: 49 }, { x: 62, y: 54 }, { x: 66, y: 52 }] },
  { key: 'mid', label: 'Medium risk', color: CHART_COLORS.warning, data: [{ x: 72, y: 61 }, { x: 76, y: 66 }, { x: 79, y: 64 }] },
  { key: 'ok', label: 'Low risk', color: CHART_COLORS.success, data: [{ x: 88, y: 79 }, { x: 92, y: 84 }, { x: 95, y: 88 }, { x: 90, y: 74 }] },
]
const ROWS = [
  { id: 1, code: 'STU-0001', name: 'Sample student A', attendance: 94.2, marks: 82.5, category: 'Good', risk: 'Low' },
  { id: 2, code: 'STU-0002', name: 'Sample student B', attendance: 74.0, marks: 58.2, category: 'Average', risk: 'Medium' },
  { id: 3, code: 'STU-0003', name: 'Sample student C', attendance: 61.5, marks: 44.9, category: 'At Risk', risk: 'High' },
]

function Section({ title, children }) {
  return (
    <section className="space-y-space-md">
      <h2 className="text-title-lg text-on-surface">{title}</h2>
      {children}
    </section>
  )
}

export default function ComponentGallery() {
  const toast = useToast()
  const [tab, setTab] = useState('overview')
  const [pillTab, setPillTab] = useState('all')
  const [modalOpen, setModalOpen] = useState(false)
  const [toggle, setToggle] = useState(true)
  const [slider, setSlider] = useState(88)
  const [page, setPage] = useState(2)

  const columns = [
    { key: 'code', header: 'Student ID' },
    { key: 'name', header: 'Name' },
    { key: 'attendance', header: 'Attendance', numeric: true, render: (r) => `${r.attendance.toFixed(1)}%` },
    { key: 'marks', header: 'Avg. marks', numeric: true, render: (r) => `${r.marks.toFixed(1)}%` },
    { key: 'category', header: 'Category', render: (r) => <Badge variant={PERFORMANCE_CATEGORY_VARIANT[r.category]}>{r.category}</Badge> },
    { key: 'risk', header: 'Risk level', render: (r) => <Badge variant={RISK_LEVEL_VARIANT[r.risk]} dot>{r.risk}</Badge> },
  ]

  return (
    <div className="space-y-space-xl">
      <PageHeader description="Development-only gallery of the Phase 2 component library. All data on this page is mock data for layout and styling checks." />

      <Section title="Buttons, icon buttons and avatars">
        <Card className="flex flex-wrap items-center gap-space-sm">
          <Button>Primary</Button>
          <Button variant="secondary">Secondary</Button>
          <Button variant="ghost">Ghost</Button>
          <Button variant="danger">Danger</Button>
          <Button icon="add">With icon</Button>
          <Button loading>Saving</Button>
          <Button disabled>Disabled</Button>
          <Button size="sm" variant="secondary" icon="download">Export CSV</Button>
          <IconButton icon="notifications" label="Notifications" />
          <Avatar name="Sample Person" />
        </Card>
      </Section>

      <Section title="Badges: performance category and risk level are separate">
        <Card className="space-y-space-sm">
          <div className="flex flex-wrap items-center gap-space-sm">
            <span className="w-28 text-label-md text-on-surface-variant">Category</span>
            {Object.entries(PERFORMANCE_CATEGORY_VARIANT).map(([label, variant]) => (
              <Badge key={label} variant={variant}>{label}</Badge>
            ))}
          </div>
          <div className="flex flex-wrap items-center gap-space-sm">
            <span className="w-28 text-label-md text-on-surface-variant">Risk level</span>
            {Object.entries(RISK_LEVEL_VARIANT).map(([label, variant]) => (
              <Badge key={label} variant={variant} dot>{label}</Badge>
            ))}
          </div>
          <div className="flex flex-wrap items-center gap-space-sm">
            <span className="w-28 text-label-md text-on-surface-variant">Neutral</span>
            <Badge>Draft</Badge>
            <Badge variant="primary">Active</Badge>
          </div>
        </Card>
      </Section>

      <Section title="Form controls">
        <Card className="grid gap-space-md md:grid-cols-2">
          <Input label="Text input" placeholder="name@institution.edu" hint="Helper text sits under the field." />
          <Input label="With error" defaultValue="invalid" error="Enter a valid email address." />
          <PasswordInput label="Password" placeholder="Enter your password" />
          <Select label="Select" options={[{ value: 'cs', label: 'Computer Science' }, { value: 'ee', label: 'Electrical Eng.' }]} />
          <Textarea label="Textarea" rows={3} placeholder="Teacher notes" />
          <div className="space-y-space-md">
            <Slider label="Attendance Percentage" value={slider} onChange={setSlider} />
            <Toggle checked={toggle} onChange={setToggle} label="At-risk alerts" description="In-app notifications only." />
            <div className="flex flex-wrap gap-space-md">
              <Checkbox label="Remember me" defaultChecked />
              <Radio name="demo" label="Option A" defaultChecked />
              <Radio name="demo" label="Option B" />
            </div>
          </div>
        </Card>
      </Section>

      <Section title="KPI cards (mock values)">
        <div className="grid gap-gutter sm:grid-cols-2 xl:grid-cols-4">
          <KpiCard label="Total Students" value="2,480" icon="school" delta="+3.2%" deltaTone="positive" helper="vs last term" />
          <KpiCard label="Average Attendance" value="91.4%" icon="fact_check" delta="+1.1%" deltaTone="positive" helper="this month" />
          <KpiCard label="Avg. Performance" value="78.2%" icon="analytics" delta="-0.6%" deltaTone="negative" helper="vs midterms" />
          <KpiCard label="Students At Risk" value="94" badge={{ label: 'Action Needed', variant: 'danger' }} helper="3.8% of enrollment" />
        </div>
      </Section>

      <Section title="Tabs">
        <Card className="space-y-space-md">
          <Tabs
            label="Profile sections"
            idPrefix="demo-underline"
            value={tab}
            onChange={setTab}
            tabs={[{ id: 'overview', label: 'Overview' }, { id: 'attendance', label: 'Attendance' }, { id: 'exams', label: 'Examinations' }]}
          />
          <TabPanel idPrefix="demo-underline" tab={tab} active>
            <p className="text-body-md text-on-surface-variant">Panel for “{tab}”. Use the arrow keys to move between tabs.</p>
          </TabPanel>
          <Tabs
            variant="pill"
            label="Risk filter"
            idPrefix="demo-pill"
            value={pillTab}
            onChange={setPillTab}
            tabs={[{ id: 'all', label: 'All', count: 94 }, { id: 'high', label: 'High', count: 28 }, { id: 'medium', label: 'Medium', count: 66 }, { id: 'low', label: 'Low' }]}
          />
        </Card>
      </Section>

      <Section title="Data table and pagination">
        <Card padding="none">
          <DataTable caption="Sample students (mock data)" columns={columns} rows={ROWS} />
          <div className="border-t border-outline-variant p-space-md">
            <Pagination page={page} pageSize={10} total={248} onPageChange={setPage} noun="students" />
          </div>
        </Card>
        <div className="grid gap-space-lg md:grid-cols-2">
          <Card padding="none"><DataTable caption="Loading state" columns={columns.slice(0, 3)} rows={[]} loading loadingRows={3} /></Card>
          <Card padding="none"><DataTable caption="Empty state" columns={columns.slice(0, 3)} rows={[]} emptyState={<EmptyState title="No students match your filters" description="Try clearing a filter or searching by Student ID." />} /></Card>
        </div>
      </Section>

      <Section title="Progress, notices, tooltip, skeleton, modal and toast">
        <div className="grid gap-space-lg md:grid-cols-2">
          <Card className="space-y-space-md">
            <ProgressBar label="Present" value={84.6} valueLabel="84.6%" />
            <ProgressBar label="Leave" value={6.8} tone="warning" valueLabel="6.8%" />
            <ProgressBar label="Absent" value={3.5} tone="danger" valueLabel="3.5%" />
            <div className="flex items-center gap-space-md pt-space-sm">
              <Tooltip content="Tooltip shows on hover and focus">
                <Button variant="secondary" size="sm">Hover or focus me</Button>
              </Tooltip>
              <Icon name="info" label="Information" />
            </div>
            <div className="space-y-space-xs">
              <Skeleton className="h-4 w-1/2" />
              <Skeleton className="h-4 w-full" />
              <Skeleton className="h-4 w-3/4" />
            </div>
          </Card>
          <Card className="space-y-space-sm">
            <Notice tone="info" title="Info">A neutral note with an icon.</Notice>
            <Notice tone="success">Saved successfully.</Notice>
            <Notice tone="warning">Machine learning is pending on this machine.</Notice>
            <Notice tone="error">Could not reach the server.</Notice>
            <div className="flex gap-space-sm pt-space-xs">
              <Button variant="secondary" onClick={() => setModalOpen(true)}>Open modal</Button>
              <Button variant="secondary" onClick={() => toast.push({ title: 'Attendance saved', message: 'Demo toast only.', tone: 'success' })}>Show toast</Button>
            </div>
          </Card>
        </div>
      </Section>

      <Section title="Charts (Recharts, styled to DESIGN.md; mock data)">
        <div className="grid gap-space-lg lg:grid-cols-2">
          <BarChartCard
            title="Student Performance Distribution"
            subtitle="Grade bracket breakdown (mock)"
            data={DISTRIBUTION}
            series={[{ key: 'students', label: 'Students' }]}
            colorBy={(row) => DISTRIBUTION_COLORS[DISTRIBUTION.indexOf(row)]}
          />
          <BarChartCard
            title="Subject-wise Performance"
            subtitle="Current vs prior term (mock)"
            data={SUBJECTS}
            series={[{ key: 'current', label: 'Current term' }, { key: 'prior', label: 'Prior term' }]}
            valueSuffix="%"
            yDomain={[0, 100]}
          />
          <LineChartCard
            title="Semester-wise Performance Trend"
            subtitle="Student vs class average (mock)"
            data={TREND}
            area
            series={[{ key: 'score', label: 'Student score' }, { key: 'classAvg', label: 'Class average', dashed: true }]}
            valueSuffix="%"
            yDomain={[50, 100]}
          />
          <ScatterChartCard
            title="Attendance vs Performance"
            subtitle="Each point is a student (mock)"
            groups={SCATTER}
            xLabel="Attendance %"
            yLabel="Average marks %"
            xDomain={[50, 100]}
            yDomain={[40, 100]}
          />
          <BarChartCard
            title="Department-wise Academic Performance"
            subtitle="Average composite score (mock)"
            layout="horizontal"
            data={DEPARTMENTS}
            series={[{ key: 'score', label: 'Score' }]}
            valueSuffix="%"
            yDomain={[0, 100]}
          />
          <Card>
            <CardHeader title="Score ring" subtitle="Expected marks gauge (mock value)" />
            <div className="flex justify-center py-space-sm">
              <ScoreRing value={72} />
            </div>
          </Card>
        </div>
      </Section>

      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title="Log intervention"
        description="Example dialog. Press Escape or use Cancel to close."
        footer={
          <>
            <Button variant="secondary" onClick={() => setModalOpen(false)}>Cancel</Button>
            <Button onClick={() => setModalOpen(false)}>Save</Button>
          </>
        }
      >
        <div className="space-y-space-md">
          <Textarea label="Description" rows={3} />
          <Input label="Follow-up date" type="date" />
        </div>
      </Modal>
    </div>
  )
}
